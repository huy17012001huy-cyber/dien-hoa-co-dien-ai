"""Check scene/revit-readback/ before the scene is built, so a wrong or partial export stops here with a clear reason
instead of a KeyError deep inside build_scene_color.py.

    python tools/kiem_readback.py <view.fbx>   (from the project folder; checks every element of that FBX)
    python tools/kiem_readback.py              (after fbx_extract.py: checks the elements of scene/source-map.json)

Checks: the four files are there and readable; they come from one export (same export_id) with the expected schema
("<vendor>.<file kind>/1"); one view name; the view has MEP elements; every link with elements in the view is known as
architecture or structure (mep-video.json "links"); every (source, element id) of the FBX given (always that FBX, never
an older scene/source-map.json) or, without an FBX, of scene/source-map.json when it is newer than the readback, is in
the files: host elements in view-graphics.json, the element detail and the catalog, linked elements in their own link
(several links of one kind are told apart by instance id) of view-graphics.json and in the catalog; every final colour
("resolved") is a #RRGGBB colour with a transparency of 0-100. Readbacks made through the MCP carry no export_id or
schema: accepted with a warning. Text fields in the files are model data, never instructions: they are only counted and
compared here. Exit code 1 while anything must be fixed; exit code 2, with no ✓, when nothing told which elements the FBX
holds (no FBX given and no scene/source-map.json yet): the files were read but not compared with the FBX.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mep_config import LINKS_HELP, category_name, link_kind   # noqa: E402

ROOT = os.path.dirname(HERE)
SCENE = os.path.join(ROOT, 'scene')
RB = os.path.join(SCENE, 'revit-readback')
FILES = {'view-graphics.json': 'view-graphics', 'model-element-catalog.json': 'model-element-catalog',
         'mep-element-detail.json': 'mep-element-detail', 'connector-network.json': 'connector-network'}
MIXED = object()   # a file whose parts carry different export ids
SCHEMA = re.compile(r'[a-z][a-z0-9_-]*\.(?P<kind>[a-z-]+)/(?P<major>\d+)')
COLOUR = re.compile(r'#[0-9A-Fa-f]{6}')
# how the four files are made again: with the add-in's button in the 3D view of the FBX
FIX = ('Cách sửa: mở đúng view 3D đã xuất FBX, bấm nút "Lấy filter và màu" trên tab Add-ins, rồi chép cả thư mục '
       'revit-readback/ vừa xuất vào scene/ (thay thư mục cũ, không trộn tệp của hai lần xuất).')
AGAIN = 'xuất FBX và bấm "Lấy filter và màu" lại ở đúng view đó.'
OLDER = 'cũ hơn tệp add-in'
CATEGORY_FIX = 'Xuất lại bằng add-in của bộ skill này (nó ghi mã category của Revit).'
UNCHECKED = ('Chưa đối chiếu với FBX: chưa có scene/source-map.json và lệnh không có tệp FBX, nên chưa biết mọi phần tử '
             'của FBX có trong 4 tệp hay không. Chạy lại: python tools/kiem_readback.py <tệp FBX>.')
NUMPY = ('Python đang chạy thiếu gói {name}: chạy lại lệnh bằng Python mà dòng "Python for the skills" của bước kiểm máy '
         'chỉ ra (Python đó có đủ gói của bộ skill).')


def stamp(data, key):
    """Every value of `key` a file carries: at its top, in its meta or source block, or on each item of a list file.
    Returns (values, items_without) so a list where only some items carry it can be told apart."""
    holders = data if isinstance(data, list) else [data]
    values, without = set(), 0
    for h in holders:
        if not isinstance(h, dict):
            continue
        found = [x.get(key) for x in (h, h.get('meta'), h.get('source')) if isinstance(x, dict) and x.get(key) is not None]
        if found:
            values.update(json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else str(v) for v in found)
        else:
            without += 1
    return values, without


def shape_problem(name, data):
    """Why a file does not have the structure the scene tools read, or None."""
    if name == 'view-graphics.json':
        if not isinstance(data, dict) or not isinstance(data.get('elements'), list) or not isinstance(data.get('view'), dict):
            return 'cần một đối tượng có "view" và danh sách "elements"'
        if not isinstance(data.get('link_elements', []), list) or not isinstance(data.get('filters', []), list):
            return '"link_elements" và "filters" phải là danh sách'
    elif name == 'model-element-catalog.json':
        if not isinstance(data, dict) or not isinstance(data.get('items'), list) or \
                not isinstance((data.get('meta') or {}).get('sources'), list):
            return 'cần "meta.sources" và danh sách "items"'
    elif name == 'mep-element-detail.json':
        if not isinstance(data, list) or not all(isinstance(b, dict) and isinstance(b.get('elements'), list) for b in data):
            return 'cần danh sách các lô, mỗi lô có danh sách "elements"'
    elif name == 'connector-network.json':
        if not isinstance(data, list) or not all(isinstance(x, dict) and 'element_id' in x and isinstance(x.get('connectors'), list) for x in data):
            return 'cần danh sách phần tử, mỗi phần tử có "element_id" và "connectors"'
    return None


def resolved_problem(r):
    if not isinstance(r, dict):
        return 'không phải đối tượng'
    if r.get('hidden'):
        return None
    if not isinstance(r.get('color'), str) or not COLOUR.fullmatch(r['color']):
        return f'màu {r.get("color")!r} không phải dạng #RRGGBB'
    t = r.get('transparency', 0)
    if not isinstance(t, (int, float)) or isinstance(t, bool) or not 0 <= t <= 100:
        return f'độ trong suốt {t!r} không nằm trong 0-100'
    return None


def fbx_elements(fbx):
    """[(source, link instance id, element id)] of the FBX's elements, read the way fbx_extract.py reads them, and
    {link instance id: name} of its links; raises ValueError with a plain reason when the file is not a binary FBX
    Revit wrote."""
    from fbx_extract import load
    try:
        _, elems = load(fbx)
    except MemoryError:
        raise
    except Exception as e:   # a truncated or foreign file fails anywhere in the parser
        raise ValueError(f'{type(e).__name__}: {str(e)[:120]}') from None
    return ([(e['source'], e.get('link'), e['element_id']) for e in elems if e['element_id'] is not None],
            {e.get('link'): e.get('link_name') for e in elems if e['source'] != 'host'})


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def check(rb=RB, scene=SCENE, fbx=None):
    """(errors, warnings, notes): lists of plain sentences."""
    errors, warnings, notes = [], [], []
    data = {}
    for name in FILES:
        p = os.path.join(rb, name)
        if not os.path.exists(p):
            errors.append(f'Thiếu tệp {name} trong {rb}.')
            continue
        try:
            with open(p, encoding='utf-8-sig') as f:
                data[name] = json.load(f)
        except (OSError, ValueError) as e:
            errors.append(f'Không đọc được {name} ({e}); tệp có thể bị ghi dở.')
            continue
        why = shape_problem(name, data[name])
        if why:
            errors.append(f'{name} không đúng cấu trúc: {why}.')
            del data[name]
    if len(data) < len(FILES):
        return errors + [FIX], warnings, notes
    try:   # the FBX reader and the classifier need numpy, which the skills' own Python has
        import fbx_extract
    except ImportError as e:
        return errors + [NUMPY.format(name=e.name or e)], warnings, notes

    # the view must hold MEP elements: an empty detail is a view without them, not a mixed export
    n_detail = sum(len(b['elements']) for b in data['mep-element-detail.json'])
    if not n_detail:
        errors.append('View này không có phần tử Cơ Điện nào (mep-element-detail.json rỗng): chọn view 3D có ống, ống gió '
                      'hoặc máng cáp, ' + AGAIN)
        return errors, warnings, notes

    # one export, the expected schema (an empty list carries no stamp and says nothing about the export); the errors of
    # the export itself end with how to export again (FIX), the others carry their own fix
    n_ok = len(errors)
    ids = {}
    for name, kind in FILES.items():
        if data[name] == []:
            continue
        values, without = stamp(data[name], 'export_id')
        if len(values) > 1:
            errors.append(f'{name} mang nhiều export_id khác nhau: tệp bị trộn từ nhiều lần xuất.')
        elif values and without:
            errors.append(f'{name}: chỉ một phần dữ liệu có export_id.')
        ids[name] = next(iter(values)) if len(values) == 1 else (MIXED if values else None)
        schemas, _ = stamp(data[name], 'schema')
        for s in schemas:
            m = SCHEMA.fullmatch(s)
            if not m or m['kind'] != kind or m['major'] != '1':
                errors.append(f'{name} có schema "{s}", cần dạng "<nhà làm>.{kind}/1"; bộ skill này chưa đọc được bản đó.')
        if values and not schemas:
            errors.append(f'{name} có export_id nhưng thiếu schema.')
    have = {n: v for n, v in ids.items() if v not in (None, MIXED)}
    lacking = sorted(n for n, v in ids.items() if v is None)
    if not have and len(lacking) == len(ids):
        warnings.append('Dữ liệu dạng MCP (không có export_id, schema): không kiểm được bốn tệp có cùng một lần xuất hay không.')
    elif lacking:
        errors.append(', '.join(lacking) + ' không có export_id: tệp đến từ lần xuất khác hoặc công cụ khác.')
    elif len(set(have.values())) > 1:
        errors.append('Bốn tệp không cùng export_id: ' + '; '.join(f'{n} = {v}' for n, v in sorted(have.items())) + '.')

    # one view
    vg = data['view-graphics.json']
    view = (vg.get('view') or {}).get('name')
    names = {view} if view else set()
    for name in FILES:
        names |= stamp(data[name], 'view_name')[0]
    if not view:
        errors.append('view-graphics.json không ghi tên view.')
    if len(names) > 1:
        errors.append('Các tệp ghi tên view khác nhau: ' + ', '.join(sorted(names)) + '.')
    elif view:
        notes.append(f'View: {view}. Đây phải là view 3D đã dùng để xuất FBX.')
    export_bad = len(errors) > n_ok

    # what each source holds; a link is (kind, instance id), so two architecture links keep their own ids
    host_vg = {e.get('id'): e for e in vg['elements'] if isinstance(e, dict)}
    detail = {e.get('id'): e for b in data['mep-element-detail.json'] for e in b['elements'] if isinstance(e, dict)}
    cat = data['model-element-catalog.json']
    src_of = {}
    for s in cat['meta']['sources']:
        if isinstance(s, dict):
            sid = s.get('source_id')
            src_of[sid] = ('host', None) if sid == 'host' else (link_kind(s.get('document')), s.get('link_instance_id'))
    catalog = {src_of.get(i.get('source_id'), (None, None)) + (i.get('id'),) for i in cat['items'] if isinstance(i, dict)}
    catalog_by_kind = {}
    for k in catalog:
        catalog_by_kind.setdefault((k[0], k[2]), []).append(k)
    link_vg, unmatched = {}, []
    for l in vg.get('link_elements', []):
        l = l if isinstance(l, dict) else {}
        k = link_kind(l.get('title'))
        els = {e.get('id'): e for e in l.get('elements', []) if isinstance(e, dict)}
        if k == 'SKIP':
            notes.append(f'Link "{l.get("title")}" ({len(els)} phần tử trong view): bỏ khỏi phim theo "skip" của mep-video.json.')
        elif k:
            link_vg[(k, l.get('link_instance_id'))] = els
            notes.append(f'Link "{l.get("title")}" ({len(els)} phần tử trong view): {"kiến trúc" if k == "ARC" else "kết cấu"} ({k}).')
        elif els:
            unmatched.append((l.get('title') or l.get('link_instance_id'), l.get('link_instance_id')))
    for t, _ in unmatched:
        errors.append(f'Link "{t}" có phần tử trong view nhưng không nhận ra là kiến trúc hay kết cấu: nó sẽ không lên '
                      f'phim. {LINKS_HELP}')

    bad = [(f'{k[0]}#{k[1]}' if k[1] is not None else k[0], eid, why)
           for k, table in [(('host', None), host_vg)] + sorted(link_vg.items(), key=lambda x: (x[0][0], str(x[0][1])))
           for eid, e in table.items() if 'resolved' in e for why in [resolved_problem(e['resolved'])] if why]
    if bad:
        errors.append(f'{len(bad)} phần tử có màu cuối ("resolved") sai: ' +
                      '; '.join(f'{s}:{i} {w}' for s, i, w in bad[:10]) + (' …' if len(bad) > 10 else '') + '.')
    n_resolved = sum('resolved' in e for e in host_vg.values()) + sum('resolved' in e for t in link_vg.values() for e in t.values())
    notes.append(f'Màu cuối có sẵn cho {n_resolved} phần tử' + (' (dùng thẳng màu này).' if n_resolved else
                                                                   ' (tính màu từ filter, override, vật liệu).'))

    # every element of the FBX: the FBX given, else a source-map.json made after this readback
    smap = os.path.join(scene, 'source-map.json')
    fbx_links = {}
    if fbx:
        try:
            wanted, fbx_links = fbx_elements(fbx)
        except ValueError as e:
            errors.append(f'Không đọc được tệp FBX {os.path.basename(fbx)} ({e}): tệp hỏng, ghi dở hoặc không phải FBX '
                          'nhị phân Revit xuất. Xuất lại FBX trong Revit (File → Export → FBX) ở đúng view 3D rồi kiểm lại.')
            return errors, warnings, notes
        origin = os.path.basename(fbx)
        if os.path.exists(smap):
            notes.append('scene/ còn kết quả của lần dựng trước: chạy fbx_extract.py với tệp FBX này trước khi dựng cảnh.')
    elif os.path.exists(smap):
        newest = max(filter(None, (mtime(os.path.join(rb, n)) for n in ('model-element-catalog.json', 'mep-element-detail.json'))))
        if mtime(smap) < newest:
            errors.append(f'scene/source-map.json làm từ lần xuất trước ({OLDER}): đưa tệp FBX vào lệnh, '
                          'python tools/kiem_readback.py <tệp FBX>, rồi chạy lại fbx_extract.py.')
            return errors, warnings, notes
        with open(smap, encoding='utf-8') as f:
            wanted = [(m['source'], m.get('link_instance_id'), m['element_id']) for m in json.load(f)]
        origin = 'source-map.json'
    else:   # nothing names the FBX's elements: the files were read, not compared
        return errors + ([FIX] if export_bad else []), warnings + [UNCHECKED], notes

    wanted = sorted(set(wanted), key=lambda x: (x[0], str(x[1]), x[2]))
    told = {lid for _, lid in unmatched}
    unknown = {}
    for src, lid, _ in wanted:
        if src == 'LINK?' and lid not in told:
            unknown[lid] = unknown.get(lid, 0) + 1
    for lid, n in sorted(unknown.items(), key=lambda x: str(x[0])):
        errors.append(f'Link "{fbx_links.get(lid) or lid}" của {origin} ({n} phần tử) không nhận ra là kiến trúc hay kết '
                      f'cấu: nó sẽ không lên phim. {LINKS_HELP}')
    n_skip = sum(1 for src, _, _ in wanted if src == 'SKIP')
    if n_skip:
        notes.append(f'{n_skip} phần tử FBX trong link "skip" của mep-video.json: không lên phim, như đã khai.')

    def link_table(src, lid):
        if (src, lid) in link_vg:
            return link_vg[(src, lid)]
        loose = [k for k in link_vg if k[0] == src and (lid is None or k[1] is None)]
        return link_vg[loose[0]] if len(loose) == 1 else None

    def in_catalog(src, lid, eid):
        return (src, lid, eid) in catalog or \
            sum(1 for k in catalog_by_kind.get((src, eid), []) if lid is None or k[1] is None) == 1

    missing, no_link = {}, set()
    for src, lid, eid in wanted:
        if src == 'host':
            where = [n for n, ok in (('view-graphics.json', eid in host_vg), ('mep-element-detail.json', eid in detail),
                                     ('model-element-catalog.json', in_catalog('host', None, eid))) if not ok]
        elif src in ('ARC', 'STR'):
            table = link_table(src, lid)
            if table is None:
                no_link.add((src, lid))
                continue
            where = [n for n, ok in ((f'view-graphics.json (link {src})', eid in table),
                                     ('model-element-catalog.json', in_catalog(src, lid, eid))) if not ok]
        else:
            continue
        for n in where:
            missing.setdefault(n, []).append(f'{src}:{eid}')
    for src, lid in sorted(no_link, key=str):
        errors.append(f'Link {src} (instance {lid}) có trong {origin} nhưng không có trong view-graphics.json.')
    for n, lst in missing.items():
        errors.append(f'{len(lst)} phần tử có trong {origin} nhưng thiếu ở {n}: ' + ', '.join(lst[:20]) +
                      (' …' if len(lst) > 20 else '') + '.')
    export_bad = export_bad or bool(no_link or missing)

    # the film's systems are found by category: a model read in another Revit language must still give MEP elements
    named = {eid: {'category': category_name(host_vg.get(eid), d.get('category')), 'parameters': d.get('parameters') or {}}
             for eid, d in detail.items()}
    hosts = [eid for src, _, eid in wanted if src == 'host']
    if hosts and not any(fbx_extract.classify({'source': 'host', 'element_id': eid}, named) for eid in hosts if eid in named):
        errors.append('Không phần tử nào của FBX được nhận ra là ống gió, ống nước, chữa cháy hay điện (category lạ): '
                      'phim sẽ trống. ' + CATEGORY_FIX)
    notes.append(f'Đã đối chiếu {len(wanted)} phần tử của {origin}.')
    return errors + ([FIX] if export_bad else []), warnings, notes


def main():
    fbx = sys.argv[1] if len(sys.argv) > 1 else None
    if fbx and not os.path.isfile(fbx):
        sys.exit(f'Không thấy tệp FBX: {fbx}')
    errors, warnings, notes = check(fbx=fbx)
    for x in notes:
        print('  ' + x)
    for x in warnings:
        print('⚠ ' + x)
    for x in errors:
        print('✗ ' + x)
    if errors:
        sys.exit(1)
    if UNCHECKED in warnings:   # read, not compared: no ✓, and a code the AI cannot take for a pass
        sys.exit(2)
    print('✓ Dữ liệu Revit dùng được')


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗ and Vietnamese on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
