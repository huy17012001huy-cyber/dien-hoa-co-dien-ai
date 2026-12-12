"""Apply colours exported by the DSCons Revit add-in to this cursor-video scene.

Run after build_scene.py:
    python apply_filter_colours.py <page/scene> <revit-readback>

The FBX and readback must come from the same 3D view. Nothing is written if an
element cannot be matched unambiguously. The add-in's resolved result takes
precedence. No Revit connection is needed.
"""
import argparse
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

import fbx_model


def norm_id(value):
    return None if value is None else str(value)


def colour_of(element, graphics):
    resolved = element.get("resolved")
    if isinstance(resolved, dict):
        if resolved.get("hidden"):
            return None, True
        colour = resolved.get("color")
        if isinstance(colour, str) and len(colour) == 7 and colour.startswith("#"):
            try:
                int(colour[1:], 16)
                return colour.upper(), False
            except ValueError:
                pass
        raise ValueError("phần tử thiếu màu hợp lệ trong kết quả của add-in")
    filters = graphics.get("filters") or []
    for index in element.get("filters") or []:
        try:
            rule = filters[int(index)]
        except (ValueError, IndexError, TypeError):
            raise ValueError("chỉ số filter không hợp lệ") from None
        if not rule.get("visible", True):
            return None, True
        override = rule.get("overrides") or {}
        colour = override.get("surface_foreground_color")
        if colour and override.get("surface_foreground_visible", True):
            return colour, False
    cat = (graphics.get("category_overrides") or {}).get(str(element.get("category_id"))) or {}
    if cat.get("surface_foreground_color"):
        return cat["surface_foreground_color"], False
    mats = element.get("materials") or []
    mid = mats[0].get("id") if mats else element.get("category_material_id")
    mat = (graphics.get("materials") or {}).get(str(mid)) or {}
    colour = ((mat.get("appearance") or {}).get("color")
              if mat.get("use_render_appearance") else mat.get("color"))
    if colour:
        return colour, False
    raise ValueError("phần tử không có màu trong dữ liệu add-in")


def apply(scene_dir, readback_dir, rules_path=None):
    scene = Path(scene_dir) / "elements.json"
    view = Path(readback_dir) / "view-graphics.json"
    data = json.loads(scene.read_text(encoding="utf8"))
    graphics = json.loads(view.read_text(encoding="utf8"))
    if not isinstance(data.get("elements"), list) or not isinstance(graphics.get("elements"), list):
        raise ValueError("tệp cảnh hoặc dữ liệu màu không có danh sách phần tử")
    rules_file = Path(rules_path) if rules_path else Path(__file__).with_name("rules.json")
    rules = json.loads(rules_file.read_text(encoding="utf8"))
    for kind, names in rules.get("links", {}).items():
        fbx_model.LINKS[kind] = names
    host = {norm_id(e.get("id")): e for e in graphics["elements"]}
    links = defaultdict(list)
    for link in graphics.get("link_elements") or []:
        kind = fbx_model.link_kind(link.get("title") or "")
        if kind in ("ARC", "STR"):
            links[kind].append(link)
    result, errors, stats = [], [], Counter()
    for original in data["elements"]:
        e = dict(original)
        src = e.get("src")
        eid = norm_id(e.get("id"))
        colour_data = graphics
        if src == "host":
            match = host.get(eid)
        elif src in ("ARC", "STR"):
            lid = norm_id(e.get("link_instance_id"))
            candidates = links[src]
            exact = [link for link in candidates if lid is not None and norm_id(link.get("link_instance_id")) == lid]
            if exact:
                candidates = exact
            elif lid is not None and any(link.get("link_instance_id") is not None for link in candidates):
                candidates = []
            if len(candidates) != 1:
                errors.append(f"{src}, mã link {lid}, phần tử {eid}: không xác định được tệp link")
                continue
            matches = [item for item in (candidates[0].get("elements") or []) if norm_id(item.get("id")) == eid]
            match = matches[0] if len(matches) == 1 else None
            colour_data = dict(graphics, materials=candidates[0].get("materials") or {})
        else:
            errors.append(f"nguồn {src}, phần tử {eid}: không nhận diện được")
            continue
        if match is None:
            errors.append(f"{src}, phần tử {eid}: không có trong dữ liệu add-in")
            continue
        try:
            colour, hidden = colour_of(match, colour_data)
        except ValueError as exc:
            errors.append(f"{src}, phần tử {eid}: {exc}")
            continue
        e.pop("col", None)
        e.pop("hide", None)
        e["sys"] = e.get("g")
        if hidden:
            e["hide"] = True
            stats["ẩn"] += 1
        else:
            e["col"] = colour
            stats["có màu"] += 1
        result.append(e)
    if errors:
        raise ValueError(f"{len(errors)} phần tử chưa khớp. Dùng lại FBX và dữ liệu add-in của cùng khung nhìn. "
                         + "; ".join(errors[:5]))
    data["elements"] = result
    temp = scene.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    os.replace(temp, scene)
    print(f"Đã áp dụng màu cho {stats['có màu']} phần tử, ẩn {stats['ẩn']} phần tử.")


def main():
    parser = argparse.ArgumentParser(description="Áp dụng màu từ add-in DSCons cho video con trỏ.")
    parser.add_argument("scene", help="thư mục page/scene đã dựng từ FBX")
    parser.add_argument("readback", help="thư mục revit-readback do add-in xuất")
    parser.add_argument("--rules", help="bản quy tắc đã dùng khi dựng cảnh từ FBX")
    args = parser.parse_args()
    try:
        apply(args.scene, args.readback, args.rules)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        parser.exit(1, f"Không áp dụng màu: {exc}\n")


if __name__ == "__main__":
    main()
