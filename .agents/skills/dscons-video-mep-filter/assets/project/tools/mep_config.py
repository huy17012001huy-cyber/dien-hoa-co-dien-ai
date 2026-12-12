"""The project's naming conventions, read once from mep-video.json, so a model named another way needs no code change.

    "links":         which linked model is architecture and which is structure: words its file name contains
                     (defaults in LINKS: ARC, ARCH, Architecture, KT, Kiến trúc…; STR, STRUCT, Structure, KC, Kết cấu…),
                     compared word by word whatever the case and the accents, a number glued after the word allowed
                     ("STR" matches "01.X_STR_R19" and "STR01" but not "CONSTRUCTION"; "Kiến trúc" matches "KIEN TRUC");
                     "skip": words of links to leave out of the film on purpose, checked first so it beats ARC and STR.
                     A link matching none of them stops kiem_readback.py and is named by fbx_extract.py and
                     build_scene_color.py: it is never left out without a word.
    "system_groups": System Type prefixes: "chw" (chilled water and condensate, drawn apart from plumbing, default ["M_"]),
                     "fire" (fire fighting, default ["F_"]), "water_first" (plumbing drawn first: supply, default
                     ["P_COLD", "P_HOT", "P_DRINKING"]).
    "system_labels": label text per System Type, added to (or replacing) the built-in table of label_points.py.
    "video_colours": colour per Revit category for the film only (see references/doc-mau-revit.md).

Every key is optional; the defaults are the conventions the sample model was built with.
Revit names categories in its own language; the tools compare the English names, found from the category's built-in
id (category_bic / category_key / category_id in the readback), so a model read in any Revit language is classified alike.
"""
import json, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'mep-video.json')
LINKS = {'ARC': ['ARC', 'ARCH', 'ARCHI', 'ARCHITECTURE', 'ARCHITECTURAL', 'KT', 'KIENTRUC', 'Kiến trúc'],
         'STR': ['STR', 'STRUCT', 'STRUCTURE', 'STRUCTURAL', 'KC', 'KETCAU', 'Kết cấu']}
LINKS_HELP = ('Khai link đó trong mep-video.json của dự án, ví dụ "links": {"ARC": ["KT"], "STR": ["KC"]} (chữ có trong '
              'tên tệp link), hoặc "links": {"skip": ["<chữ trong tên link>"]} để cố ý bỏ link khỏi phim.')
SYSTEM_GROUPS = {'chw': ['M_'], 'fire': ['F_'], 'water_first': ['P_COLD', 'P_HOT', 'P_DRINKING']}
WORD = re.compile(r'[^\W_]+')
# Revit's built-in categories the tools read, by key and by id, with their English names (as English Revit writes them)
CATEGORIES = {
    'OST_DuctCurves': (-2008000, 'Ducts'), 'OST_DuctFitting': (-2008010, 'Duct Fittings'),
    'OST_DuctAccessory': (-2008016, 'Duct Accessories'), 'OST_FlexDuctCurves': (-2008020, 'Flex Ducts'),
    'OST_DuctTerminal': (-2008013, 'Air Terminals'), 'OST_MechanicalEquipment': (-2001140, 'Mechanical Equipment'),
    'OST_PipeCurves': (-2008044, 'Pipes'), 'OST_PipeFitting': (-2008049, 'Pipe Fittings'),
    'OST_PipeAccessory': (-2008055, 'Pipe Accessories'), 'OST_FlexPipeCurves': (-2008050, 'Flex Pipes'),
    'OST_PlumbingFixtures': (-2001160, 'Plumbing Fixtures'), 'OST_Sprinklers': (-2008099, 'Sprinklers'),
    'OST_PipeInsulations': (-2008122, 'Pipe Insulations'), 'OST_CableTray': (-2008130, 'Cable Trays'),
    'OST_CableTrayFitting': (-2008126, 'Cable Tray Fittings'), 'OST_Conduit': (-2008132, 'Conduits'),
    'OST_ConduitFitting': (-2008128, 'Conduit Fittings'), 'OST_ElectricalFixtures': (-2001060, 'Electrical Fixtures'),
    'OST_ElectricalEquipment': (-2001040, 'Electrical Equipment'), 'OST_LightingFixtures': (-2001120, 'Lighting Fixtures'),
    'OST_LightingDevices': (-2008087, 'Lighting Devices'), 'OST_StructuralColumns': (-2001330, 'Structural Columns'),
    'OST_StructuralFraming': (-2001320, 'Structural Framing'), 'OST_Floors': (-2000032, 'Floors'),
    'OST_Ceilings': (-2000038, 'Ceilings'), 'OST_Walls': (-2000011, 'Walls'), 'OST_Doors': (-2000023, 'Doors'),
    'OST_CurtainWallPanels': (-2000170, 'Curtain Panels'), 'OST_CurtainWallMullions': (-2000171, 'Curtain Wall Mullions'),
}
CATEGORY_IDS = {cid: name for cid, name in CATEGORIES.values()}


def load(path=PATH):
    """mep-video.json as a dict ({} when the project has none); a broken file stops with the reason."""
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding='utf8') as f:
            data = json.load(f)
    except ValueError as e:
        raise SystemExit(f'mep-video.json is not valid JSON ({e}); fix the file and run again')
    if not isinstance(data, dict):
        raise SystemExit('mep-video.json must hold one JSON object')
    return data


CONFIG = load()


def _words(table, key, default):
    words = (table or {}).get(key, default)
    if isinstance(words, str):
        words = [words]
    if not isinstance(words, list) or not all(isinstance(w, str) and WORD.search(w) for w in words):
        raise SystemExit(f'mep-video.json: "{key}" must be a list of non-empty texts')
    return tuple(words)


def words(text):
    """The words of a name, lower case and without accents: '02.Nhà_Kiến trúc_R19.rvt' → ['02', 'nha', 'kien', 'truc',
    'r19', 'rvt']."""
    plain = ''.join(c for c in unicodedata.normalize('NFD', text or '') if unicodedata.category(c) != 'Mn')
    return [w.casefold() for w in WORD.findall(plain.replace('đ', 'd').replace('Đ', 'D'))]


def _has(name_words, word):
    """The words of `word` in a row in the name; the last one may carry a number glued after it (ARC01, KT1)."""
    want = words(word)
    if not want:
        return False
    head, last = want[:-1], want[-1]
    for i in range(len(name_words) - len(want) + 1):
        w = name_words[i + len(head)]
        if name_words[i:i + len(head)] == head and (w == last or (w.startswith(last) and w[len(last):].isdigit())):
            return True
    return False


def link_words(config=None):
    """{'skip': (...), 'ARC': (...), 'STR': (...)}: the words that mark each kind of linked model, in the order tried."""
    table = (CONFIG if config is None else config).get('links')
    if table is not None and not isinstance(table, dict):
        raise SystemExit('mep-video.json: "links" must map ARC, STR (and skip) to lists of words')
    return dict({'skip': _words(table, 'skip', [])}, **{k: _words(table, k, v) for k, v in LINKS.items()})


def link_kind(name, config=None):
    """'ARC', 'STR', 'SKIP' (listed under "links": {"skip": [...]}, left out of the film on purpose) or None for a linked
    model's file name or title. Skip is tried first, then architecture, then structure."""
    found = words(name)
    for kind, ws in link_words(config).items():
        if any(_has(found, w) for w in ws):
            return kind.upper()
    return None


def unknown_links(names):
    """The warning for links that are neither architecture, structure nor skipped: they are not in the film."""
    return (f'⚠ Link không nhận ra là kiến trúc hay kết cấu, KHÔNG lên phim: {", ".join(sorted(map(str, names)))}. '
            f'{LINKS_HELP}')


def category_name(e, fallback=None):
    """The English category name of a readback element, from its built-in category (any Revit language), else its own."""
    if not isinstance(e, dict):
        return fallback
    key = e.get('category_bic') or e.get('category_key')
    if key in CATEGORIES:
        return CATEGORIES[key][1]
    try:
        cid = int(e.get('category_id'))
    except (TypeError, ValueError):
        cid = None
    return CATEGORY_IDS.get(cid) or e.get('category') or fallback


def system_prefixes(group, config=None):
    """The System Type prefixes of one of SYSTEM_GROUPS."""
    return _words((CONFIG if config is None else config).get('system_groups'), group, SYSTEM_GROUPS[group])


def system_labels(config=None):
    labels = (CONFIG if config is None else config).get('system_labels') or {}
    if not isinstance(labels, dict):
        raise SystemExit('mep-video.json: "system_labels" must map a System Type to its label')
    return labels
