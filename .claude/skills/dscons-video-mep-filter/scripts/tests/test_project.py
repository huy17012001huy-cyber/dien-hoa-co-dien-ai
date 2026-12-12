"""Tests for the project template tools (no Revit, no browser).

    python -m unittest discover -s scripts/tests
"""
import io, json, os, shutil, struct, subprocess, sys, tempfile, time, unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
sys.path.insert(0, os.path.join(SKILL, 'assets', 'project', 'studio', 'tools'))
sys.path.insert(0, os.path.join(SKILL, 'assets', 'project', 'tools'))
from new_project import copy_tree, write_skills_path, TEMPLATE  # noqa: E402
import skills_dir  # noqa: E402
from prepare_scene import glb_bounds, project_values  # noqa: E402
import build_scene_color as bsc  # noqa: E402
import kiem_readback  # noqa: E402
import fbx_extract  # noqa: E402
from mep_config import category_name, link_kind, system_prefixes  # noqa: E402


def tiny_glb(path, lo, hi):
    g = {'meshes': [{'primitives': [{'attributes': {'POSITION': 0}}]}], 'accessors': [{'min': lo, 'max': hi}]}
    js = json.dumps(g).encode()
    js += b' ' * ((-len(js)) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 20 + len(js)) + struct.pack('<II', len(js), 0x4E4F534A) + js)


class NewProject(unittest.TestCase):
    def test_template_has_the_core(self):
        for rel in ('mep-video.json', 'tools/fbx_extract.py', 'tools/build_scene_color.py', 'tools/mep_config.py',
                    'tools/kiem_readback.py', 'studio/video/scene-color.js',
                    'studio/video/lib/three.module.js', 'studio/tools/prepare_scene.py', 'studio/tools/finish_video.py'):
            self.assertTrue(os.path.exists(os.path.join(TEMPLATE, rel)), rel)

    def test_never_overwrites_without_force(self):
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as dst:
            open(os.path.join(src, 'a.txt'), 'w').write('new')
            open(os.path.join(dst, 'a.txt'), 'w').write('mine')
            self.assertEqual(copy_tree(src, dst, False), (0, 1))
            self.assertEqual(open(os.path.join(dst, 'a.txt')).read(), 'mine')
            self.assertEqual(copy_tree(src, dst, True), (1, 0))

    def test_project_records_where_the_skills_are(self):
        with tempfile.TemporaryDirectory() as dst:
            write_skills_path(dst, os.path.join(dst, 'old'))
            write_skills_path(dst, os.path.join(dst, 'kit'))   # rewritten every run
            self.assertEqual(open(os.path.join(dst, 'skills-path.txt'), encoding='utf-8').read(), os.path.join(dst, 'kit') + '\n')
            self.assertEqual(skills_dir.edit_video(dst), os.path.join(dst, 'kit', 'edit-video', 'scripts'))


class SkillsDir(unittest.TestCase):
    def setUp(self):
        self.env = os.environ.pop('VMEP_EDIT_VIDEO', None)

    def tearDown(self):
        os.environ.pop('VMEP_EDIT_VIDEO', None)
        if self.env is not None:
            os.environ['VMEP_EDIT_VIDEO'] = self.env

    def test_environment_wins_over_the_project_file(self):
        with tempfile.TemporaryDirectory() as dst:
            write_skills_path(dst, os.path.join(dst, 'kit'))
            os.environ['VMEP_EDIT_VIDEO'] = os.path.join(dst, 'mine')
            self.assertEqual(skills_dir.edit_video(dst), os.path.join(dst, 'mine'))

    def test_without_the_file_the_user_skills_folder_is_used(self):
        with tempfile.TemporaryDirectory() as dst:
            first = os.path.join(os.path.expanduser(skills_dir.USER_SKILLS[0]), 'edit-video', 'scripts')
            found = [os.path.join(os.path.expanduser(d), 'edit-video', 'scripts') for d in skills_dir.USER_SKILLS]
            self.assertIn(skills_dir.edit_video(dst), found)
            if not any(os.path.isdir(d) for d in found):
                self.assertEqual(skills_dir.edit_video(dst), first)

    def test_template_tools_find_it(self):
        # the project's tools import the helper from studio/tools, so it must ship in the template
        self.assertTrue(os.path.exists(os.path.join(TEMPLATE, 'studio', 'tools', 'skills_dir.py')))


class PrepareScene(unittest.TestCase):
    def test_bounds_from_accessors(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'm.glb')
            tiny_glb(p, [0, 0, 0], [24120, 19700, 7000])
            self.assertEqual(glb_bounds(p), ([0, 0, 0], [24120, 19700, 7000]))

    def test_cut_and_centre_follow_the_revit_elevation(self):
        centre, cut = project_values({'cut_elevation_revit_mm': 21050}, [38000, 21000, 17000], [0, 0, 0], [24120, 19700, 7000])
        self.assertEqual(cut, 4050)
        self.assertEqual(centre[:2], [12060, 9850])

    def test_given_centre_wins(self):
        centre, _ = project_values({'cut_elevation_revit_mm': 21050, 'centre_scene_mm': [1, 2, 3]}, [0, 0, 17000], [0, 0, 0], [9, 9, 9])
        self.assertEqual(centre, [1, 2, 3])


FILTERS = [{'name': 'CHW', 'visible': True, 'overrides': {'surface_foreground_color': '#00A0E0'}},
           {'name': 'HIDE', 'visible': False, 'overrides': {}}]


class ResolveHost(unittest.TestCase):
    def test_fittings_and_valves_use_their_own_filter(self):
        for system in ('DSC_F_FFS', 'DSC_P_S_CW', 'DSC_M_P_CHWS'):
            for category in ('Pipe Fittings', 'Pipe Accessories'):
                filters = [dict(name=system, visible=True, overrides={'surface_foreground_color': '#ff0000'}),
                           dict(name='DSC_P_FIT+ACC', visible=True, overrides={'surface_foreground_color': '#c0c0c0'})]
                e = dict(category=category, filters=[0, 1], materials=[],
                         resolved=dict(hidden=False, color='#ff0000', source='filter'))
                self.assertEqual(bsc.resolve_host(e, filters, {}, {})[0], '#c0c0c0')
                self.assertIsNone(bsc.resolve_host(dict(e, resolved={'hidden': True}), filters, {}, {})[0])
                self.assertEqual(bsc.resolve_host(dict(e, category='Pipes'), filters, {}, {})[0], '#ff0000')

    def test_resolved_colour_wins_over_the_filters(self):
        e = {'id': 1, 'category': 'Pipes', 'filters': [0], 'materials': [],
             'resolved': {'hidden': False, 'color': '#112233', 'transparency': 40, 'source': 'filter', 'source_name': 'X'}}
        self.assertEqual(bsc.resolve_host(e, FILTERS, {}, {}), ('#112233', 40, 'filter X'))

    def test_resolved_hidden_hides(self):
        e = {'id': 1, 'category': 'Pipes', 'filters': [], 'materials': [], 'resolved': {'hidden': True, 'source': 'filter'}}
        self.assertIsNone(bsc.resolve_host(e, FILTERS, {}, {})[0])

    def test_without_resolved_the_view_rules_apply(self):
        e = {'id': 1, 'category': 'Pipes', 'filters': [0], 'materials': []}
        self.assertEqual(bsc.resolve_host(e, FILTERS, {}, {})[:2], ('#00A0E0', 0))
        self.assertIsNone(bsc.resolve_host(dict(e, filters=[1, 0]), FILTERS, {}, {})[0])

    def test_video_colour_overrides_a_resolved_colour(self):
        old = dict(bsc.VIDEO_COLOURS)
        bsc.VIDEO_COLOURS.clear(); bsc.VIDEO_COLOURS['Conduits'] = '#F4F0E6'
        try:
            e = {'id': 1, 'category': 'Conduits', 'filters': [], 'materials': [], 'resolved': {'color': '#A0A0A0', 'source': 'default'}}
            self.assertEqual(bsc.resolve_host(e, FILTERS, {}, {})[0], '#F4F0E6')
        finally:
            bsc.VIDEO_COLOURS.clear(); bsc.VIDEO_COLOURS.update(old)


class Conventions(unittest.TestCase):
    def test_link_kind_default_and_configured(self):
        self.assertEqual(link_kind('Linked Revit Model 02.X_ARC_R19.rvt'), 'ARC')
        self.assertEqual(link_kind('01.X_STR_R19'), 'STR')
        self.assertIsNone(link_kind('Nha_MEP_L4.rvt'))
        cfg = {'links': {'ARC': ['Nha A'], 'STR': ['KetCau']}}
        self.assertEqual(link_kind('nha-a.rvt', cfg), 'ARC')
        self.assertIsNone(link_kind('02.X_ARC', cfg))

    def test_link_words_are_whole_words_any_case(self):
        self.assertIsNone(link_kind('CONSTRUCTION_SEARCH_MARCH.rvt'))   # STR, ARC inside other words
        self.assertEqual(link_kind('du-an_kt_tang2.rvt'), 'ARC')
        self.assertEqual(link_kind('Du An KC.rvt'), 'STR')
        self.assertEqual(link_kind('Linked Revit Model 01.X_str_R19.rvt : 29 : location <Not Shared> [5]'), 'STR')

    def test_common_link_names_are_known(self):
        arc = ['Project_Architecture.rvt', 'Architectural Model', 'PRJ-ARC01', 'KT1_Tang5', 'Kiến trúc tầng 5', 'KIEN TRUC',
               'kien-truc_T5.rvt', 'KienTruc01', 'Linked Revit Model 02.X_ARCH_R19.rvt : 30 : location <Not Shared> [9]',
               'A_ARCHI_2026', '02.ABC_NHA9_ARC_TY_R19']
        struct_ = ['Structure.rvt', 'Structural_L5', 'PRJ_STRUCT', 'STR01_Tang5', 'KC1', 'Kết cấu tầng 5', 'Ket Cau',
                   'KẾT CẤU', 'KETCAU-02', '01.ABC_NHA9_STR_TY_R19']
        for n in arc:
            self.assertEqual(link_kind(n), 'ARC', n)
        for n in struct_:
            self.assertEqual(link_kind(n), 'STR', n)

    def test_words_inside_other_words_are_not_links(self):
        for n in ('CONSTRUCTION_SEARCH_MARCH.rvt', 'ARCHIVE_2025', 'Nha_MEP_L4.rvt', 'KTX_Tang2', 'KCN_Long_Hau', 'STRAND',
                  'Monarch', 'Superstructure', 'ARC_B', 'Linked Revit Model Nha_MEP_L4.rvt : 3 : location <Not Shared> [4]',
                  'KT_A', 'Kiến', 'trúc', 'MEP_R19', ''):
            self.assertEqual(link_kind(n), {'ARC_B': 'ARC', 'KT_A': 'ARC'}.get(n), n)
        self.assertIsNone(link_kind(None))
        self.assertIsNone(link_kind('ARCA'))   # a letter after the word: another word
        self.assertIsNone(link_kind('01ARC'))  # the number only after the word

    def test_skip_beats_architecture_and_structure(self):
        cfg = {'links': {'skip': ['cu']}}
        self.assertEqual(link_kind('KT_cu', cfg), 'SKIP')
        self.assertEqual(link_kind('KT_moi', cfg), 'ARC')
        self.assertEqual(link_kind('Nha_MEP_L4.rvt', {'links': {'skip': ['MEP L4']}}), 'SKIP')
        self.assertIsNone(link_kind('Nha_MEP_L5.rvt', {'links': {'skip': ['MEP L4']}}))
        self.assertEqual(link_kind('Bản cũ kết cấu', {'links': {'skip': ['Bản cũ']}}), 'SKIP')   # accents ignored

    def test_category_names_in_any_language(self):
        self.assertEqual(category_name({'category': 'Canalisations', 'category_id': -2008044}), 'Pipes')
        self.assertEqual(category_name({'category': 'Gaines', 'category_bic': 'OST_DuctCurves'}), 'Ducts')
        self.assertEqual(category_name({'category': 'Ống', 'category_key': 'OST_PipeFitting'}), 'Pipe Fittings')
        self.assertEqual(category_name({'category': 'Pipes'}), 'Pipes')
        self.assertEqual(category_name(None, 'Ducts'), 'Ducts')

    def test_system_prefixes(self):
        self.assertEqual(system_prefixes('chw'), ('M_',))
        self.assertEqual(system_prefixes('chw', {'system_groups': {'chw': ['CHW']}}), ('CHW',))


def readback(d, export_id=None, resolved=None, link_ids=(7,), links=None, smap=True, category=None):
    """A readback in the add-in's layout; links: [(title, instance id, element ids in the view, ids in the catalog)]."""
    rb = os.path.join(d, 'scene', 'revit-readback'); os.makedirs(rb)
    stamp = (lambda kind: {'export_id': export_id, 'schema': 'acme.' + kind + '/1'}) if export_id else (lambda kind: {})
    el = dict(category or {'category': 'Pipes'}, id=1, filters=[], materials=[])
    if resolved:
        el['resolved'] = resolved
    links = links if links is not None else [('A_ARC', None, link_ids, (7,))]
    files = {
        'view-graphics.json': dict(stamp('view-graphics'), view={'name': '3D'}, filters=[], elements=[el],
                                   link_elements=[{'title': t, 'link_instance_id': i, 'elements': [{'id': x} for x in ids]}
                                                  for t, i, ids, _ in links]),
        'model-element-catalog.json': dict(stamp('model-element-catalog'), meta={'sources': [
            {'source_id': 'host', 'document': 'H'}] + [{'source_id': f'L{n}', 'document': t, 'link_instance_id': i}
                                                     for n, (t, i, _, _) in enumerate(links)]},
            items=[{'source_id': 'host', 'id': 1}] + [{'source_id': f'L{n}', 'id': x}
                                                    for n, (_, _, _, ids) in enumerate(links) for x in ids]),
        'mep-element-detail.json': [dict(stamp('mep-element-detail'), elements=[{'id': 1, 'parameters': {}}])],
        'connector-network.json': [dict(stamp('connector-network'), element_id=1, connectors=[])],
    }
    for n, v in files.items():
        json.dump(v, open(os.path.join(rb, n), 'w', encoding='utf8'))
    if smap:
        json.dump([{'source': 'host', 'element_id': 1}, {'source': 'ARC', 'element_id': 7}],
                  open(os.path.join(d, 'scene', 'source-map.json'), 'w', encoding='utf8'))
    return rb, os.path.join(d, 'scene')


def fbx_prop(p):
    if isinstance(p, int):
        return b'L' + struct.pack('<q', p)
    if isinstance(p, str):
        b = p.encode('utf-8')
        return b'S' + struct.pack('<I', len(b)) + b
    kind, values = p   # ('d', [...]) doubles or ('i', [...]) int32
    raw = struct.pack(f'<{len(values)}{kind}', *values)
    return kind.encode() + struct.pack('<III', len(values), 0, len(raw)) + raw


def fbx_node(name, props=(), kids=(), at=0):
    """One binary FBX 7.4 record, written at offset `at` (its end offset is absolute)."""
    pb = b''.join(fbx_prop(p) for p in props)
    body = at + 13 + len(name) + len(pb)
    kb = b''
    for k in kids:
        kb += fbx_node(*k, at=body + len(kb))
    if kids:
        kb += b'\0' * 13
    return struct.pack('<IIIB', body + len(kb), len(props), len(pb), len(name)) + name.encode() + pb + kb


def tiny_fbx(path, host_ids=(1,), links=(('A_ARC', 71, (7,)),)):
    """A binary FBX the way Revit writes one: an element node 'Name [id]' with a triangle, link elements under a
    'Linked Revit Model <file> [instance id]' node."""
    objects, conns, nid = [], [], [1000]

    def new():
        nid[0] += 1
        return nid[0]

    def element(eid, parent):
        m, g = new(), new()
        objects.append(('Model', (m, f'Elem [{eid}]\x00\x01Model', 'Mesh')))
        objects.append(('Geometry', (g, 'G\x00\x01Geometry', 'Mesh'), (('Vertices', (('d', [0.0, 0, 0, 1, 0, 0, 0, 1, 0]),)),
                                                                     ('PolygonVertexIndex', (('i', [0, 1, -3]),)))))
        conns.append(('C', ('OO', m, parent)))
        conns.append(('C', ('OO', g, m)))
    for eid in host_ids:
        element(eid, 0)
    for title, lid, ids in links:
        l = new()
        objects.append(('Model', (l, f'Linked Revit Model {title}.rvt : 1 : location <Not Shared> [{lid}]\x00\x01Model', 'Null')))
        conns.append(('C', ('OO', l, 0)))
        for eid in ids:
            element(eid, l)
    head = b'Kaydara FBX Binary  \x00\x1a\x00' + struct.pack('<I', 7400)
    body = fbx_node('Objects', (), objects, at=len(head))
    body += fbx_node('Connections', (), conns, at=len(head) + len(body))
    with open(path, 'wb') as f:
        f.write(head + body + b'\0' * 13 + b'\0' * 160)


class KiemReadback(unittest.TestCase):
    def test_mcp_format_passes_with_a_warning(self):
        with tempfile.TemporaryDirectory() as d:
            errors, warnings, _ = kiem_readback.check(*readback(d))
            self.assertEqual(errors, [])
            self.assertTrue(any('MCP' in w for w in warnings))

    def test_one_export_passes(self):
        with tempfile.TemporaryDirectory() as d:
            errors, warnings, _ = kiem_readback.check(*readback(d, 'e1', {'color': '#00A0E0', 'transparency': 0}))
            self.assertEqual((errors, warnings), ([], []))

    def test_mixed_exports_fail(self):
        with tempfile.TemporaryDirectory() as d:
            rb, scene = readback(d, 'e1')
            p = os.path.join(rb, 'connector-network.json')
            net = json.load(open(p, encoding='utf8')); net[0]['export_id'] = 'e2'
            json.dump(net, open(p, 'w', encoding='utf8'))
            self.assertTrue(any('export_id' in e for e in kiem_readback.check(rb, scene)[0]))

    def test_missing_ids_are_listed(self):
        with tempfile.TemporaryDirectory() as d:
            errors = kiem_readback.check(*readback(d, link_ids=(8,)))[0]
            self.assertTrue(any('ARC:7' in e for e in errors), errors)

    def test_bad_resolved_colour_fails(self):
        with tempfile.TemporaryDirectory() as d:
            errors = kiem_readback.check(*readback(d, 'e1', {'color': 'blue'}))[0]
            self.assertTrue(any('resolved' in e for e in errors), errors)

    def test_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as d:
            rb, scene = readback(d)
            os.remove(os.path.join(rb, 'connector-network.json'))
            self.assertTrue(any('connector-network.json' in e for e in kiem_readback.check(rb, scene)[0]))

    def test_the_fbx_given_wins_over_an_old_source_map(self):
        with tempfile.TemporaryDirectory() as d:
            rb, scene = readback(d)   # source-map.json of an earlier build matches this readback
            fbx = os.path.join(d, 'new.fbx')
            tiny_fbx(fbx, host_ids=(1, 2))   # the new FBX has element 2, which the readback lacks
            self.assertEqual(kiem_readback.check(rb, scene)[0], [])
            errors = kiem_readback.check(rb, scene, fbx)[0]
            self.assertTrue(any('host:2' in e and 'new.fbx' in e for e in errors), errors)

    def test_a_broken_fbx_fails_clearly(self):
        with tempfile.TemporaryDirectory() as d:
            rb, scene = readback(d)
            fbx = os.path.join(d, 'khac.fbx')
            open(fbx, 'w', encoding='utf-8').write('rác, không phải FBX')
            errors = kiem_readback.check(rb, scene, fbx)[0]
            self.assertTrue(any('Không đọc được tệp FBX khac.fbx' in e for e in errors), errors)
            open(fbx, 'wb').write(open(fbx, 'rb').read()[:10] + b'Kaydara FBX Binary  \x00\x1a\x00')   # cut short
            self.assertTrue(kiem_readback.check(rb, scene, fbx)[0])

    def test_a_source_map_older_than_the_readback_is_not_trusted(self):
        with tempfile.TemporaryDirectory() as d:
            rb, scene = readback(d)
            old = time.time() - 3600
            os.utime(os.path.join(scene, 'source-map.json'), (old, old))
            errors = kiem_readback.check(rb, scene)[0]
            self.assertTrue(any('source-map.json' in e and 'FBX' in e for e in errors), errors)

    def test_two_links_of_one_kind_keep_their_own_elements(self):
        two = [('A_ARC_T1', 71, (7, 8), (7, 8)), ('A_ARC_T2', 72, (7,), (7,))]   # element 7 in both links
        with tempfile.TemporaryDirectory() as d:
            rb, scene = readback(d, links=two, smap=False)
            fbx = os.path.join(d, 'v.fbx')
            tiny_fbx(fbx, links=(('A_ARC_T1', 71, (7, 8)), ('A_ARC_T2', 72, (7,))))
            errors, _, notes = kiem_readback.check(rb, scene, fbx)
            self.assertEqual(errors, [])
            self.assertEqual(sum('A_ARC_T' in n for n in notes), 2)
        with tempfile.TemporaryDirectory() as d:   # element 8 only in the first link: the second one misses it
            rb, scene = readback(d, links=two, smap=False)
            fbx = os.path.join(d, 'v.fbx')
            tiny_fbx(fbx, links=(('A_ARC_T1', 71, (7,)), ('A_ARC_T2', 72, (7, 8))))
            errors = kiem_readback.check(rb, scene, fbx)[0]
            self.assertTrue(any('ARC:8' in e for e in errors), errors)

    def test_the_build_reads_each_link_by_instance(self):
        two = [{'title': 'A_ARC_T1', 'link_instance_id': 71, 'elements': [{'id': 7, 'category': 'Walls'}]},
               {'title': 'A_ARC_T2', 'link_instance_id': 72, 'elements': [{'id': 7, 'category': 'Floors'}]}]
        links, key = bsc.link_tables(two)
        self.assertEqual(links[key({'source': 'ARC', 'link_instance_id': 72, 'element_id': 7})]['title'], 'A_ARC_T2')
        with self.assertRaises(SystemExit):   # an old source-map.json cannot say which ARC link
            key({'source': 'ARC', 'element_id': 7})
        one = bsc.link_tables(two[:1])[1]
        self.assertEqual(one({'source': 'ARC', 'element_id': 7}), ('ARC', 71))

    def test_an_unknown_link_in_the_view_stops_with_how_to_name_it(self):
        links = [('A_ARC', None, (7,), (7,)), ('Nha_MEP_L4', 90, (5,), (5,))]
        with tempfile.TemporaryDirectory() as d:
            errors = kiem_readback.check(*readback(d, links=links))[0]
            self.assertTrue(any('Nha_MEP_L4' in e and 'mep-video.json' in e for e in errors), errors)

    def test_a_skipped_link_is_left_out_even_when_named_arc(self):
        links = [('A_ARC', None, (7,), (7,)), ('KT_cu', 90, (5,), (5,))]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(kiem_readback, 'link_kind',
                                                                   lambda n: link_kind(n, {'links': {'skip': ['cu']}})):
            errors, _, notes = kiem_readback.check(*readback(d, links=links))
            self.assertEqual(errors, [])
            self.assertTrue(any('KT_cu' in n and 'skip' in n for n in notes), notes)

    def test_an_unknown_link_of_the_fbx_stops_the_check(self):
        with tempfile.TemporaryDirectory() as d:
            rb, scene = readback(d, smap=False)
            fbx = os.path.join(d, 'v.fbx')
            tiny_fbx(fbx, links=(('A_ARC', 71, (7,)), ('Nha_MEP_L4', 90, (5,))))   # not in the view's links
            errors = kiem_readback.check(rb, scene, fbx)[0]
            self.assertTrue(any('Nha_MEP_L4' in e and 'không lên phim' in e for e in errors), errors)
            self.assertNotIn(kiem_readback.FIX, errors)   # naming, not the export: no "export again"

    def test_a_naming_error_does_not_ask_to_export_again(self):
        links = [('A_ARC', None, (7,), (7,)), ('Nha_MEP_L4', 90, (5,), (5,))]
        with tempfile.TemporaryDirectory() as d:
            errors = kiem_readback.check(*readback(d, links=links))[0]
            self.assertTrue(errors)
            self.assertNotIn(kiem_readback.FIX, errors)
        with tempfile.TemporaryDirectory() as d:   # missing ids are the export's fault: export again
            self.assertIn(kiem_readback.FIX, kiem_readback.check(*readback(d, link_ids=(8,)))[0])

    def test_without_fbx_or_source_map_nothing_is_compared(self):
        with tempfile.TemporaryDirectory() as d:
            errors, warnings, _ = kiem_readback.check(*readback(d, 'e1', smap=False))
            self.assertEqual(errors, [])
            self.assertIn(kiem_readback.UNCHECKED, warnings)

    def test_without_numpy_it_says_which_python(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(sys.modules, {'numpy': None}):
            sys.modules.pop('fbx_extract', None)   # imported again, without numpy (restored after the test)
            errors = kiem_readback.check(*readback(d))[0]
            self.assertEqual(len(errors), 1, errors)
            self.assertIn('numpy', errors[0])
            self.assertIn('Python for the skills', errors[0])

    def test_the_build_steps_name_an_unknown_link(self):
        vg = [{'title': 'A_ARC', 'link_instance_id': 1, 'elements': [{'id': 7}]},
              {'title': 'Nha_MEP_L4', 'link_instance_id': 2, 'elements': [{'id': 5}]}]
        links, _ = bsc.link_tables(vg)
        self.assertEqual(list(links), [('ARC', 1)])
        with mock.patch.object(bsc, 'link_kind', lambda n: link_kind(n, {'links': {'skip': ['A ARC']}})):
            self.assertEqual(bsc.link_tables(vg)[0], {})   # skip beats ARC in the build too
        with tempfile.TemporaryDirectory() as d:   # fbx_extract prints ⚠ with the link's name
            readback(d, links=[('A_ARC', 71, (7,), (7,))], smap=False)
            rb = os.path.join(d, 'scene', 'revit-readback')
            cat_path = os.path.join(rb, 'model-element-catalog.json')
            cat = json.load(open(cat_path, encoding='utf8'))
            for i in cat['items']:   # what fbx_extract.py compares the meshes with
                i.update(category='Pipes', unique_id=f'u{i["id"]}', bounding_box_mm={'min': [0, 0, 0], 'max': [304.8, 304.8, 0]})
            json.dump(cat, open(cat_path, 'w', encoding='utf8'))
            fbx = os.path.join(d, 'v.fbx')
            tiny_fbx(fbx, links=(('A_ARC', 71, (7,)), ('Nha_MEP_L4', 90, (5,))))
            out = io.StringIO()
            with redirect_stdout(out):
                fbx_extract.main(fbx, os.path.join(rb, 'mep-element-detail.json'),
                                 os.path.join(rb, 'model-element-catalog.json'), os.path.join(d, 'scene'))
            last = out.getvalue().rstrip().splitlines()[-1]
            self.assertTrue(last.startswith('⚠') and 'Nha_MEP_L4' in last and 'KHÔNG lên phim' in last, last)

    def test_a_view_without_mep_elements_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            rb, scene = readback(d, 'e1')
            json.dump([], open(os.path.join(rb, 'mep-element-detail.json'), 'w', encoding='utf8'))
            json.dump([], open(os.path.join(rb, 'connector-network.json'), 'w', encoding='utf8'))
            errors = kiem_readback.check(rb, scene)[0]
            self.assertEqual(len(errors), 1)
            self.assertIn('không có phần tử Cơ Điện', errors[0])

    def test_categories_from_another_revit_language(self):
        with tempfile.TemporaryDirectory() as d:   # French names, Revit's own id: still a pipe
            fr = {'category': 'Canalisations', 'category_id': -2008044}
            self.assertEqual(kiem_readback.check(*readback(d, category=fr))[0], [])
        with tempfile.TemporaryDirectory() as d:   # a name the tools cannot place, and no id: the film would be empty
            errors = kiem_readback.check(*readback(d, category={'category': 'Canalisations'}))[0]
            self.assertTrue(any('category' in e for e in errors), errors)


# the scripts print ✓, ✗ and Vietnamese: they must not die when the AI reads them through a pipe on a cp1252 console
CP1252 = ('import io, os, runpy, sys; sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="cp1252"); '
          'sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="cp1252"); sys.argv = sys.argv[1:]; '
          'sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0]))); runpy.run_path(sys.argv[0], run_name="__main__")')


def run_cp1252(args, cwd=None):
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONIOENCODING', 'PYTHONUTF8')}
    r = subprocess.run([sys.executable, '-X', 'utf8=0', '-c', CP1252, *args], capture_output=True, cwd=cwd, env=env)
    return r.returncode, r.stdout.decode('utf-8'), r.stderr.decode('utf-8', 'replace')


class Cp1252Console(unittest.TestCase):
    def test_new_project_and_skills_dir(self):
        with tempfile.TemporaryDirectory() as d:
            project = os.path.join(d, 'Nguyễn Văn A', 'dự án 1')
            code, out, err = run_cp1252([os.path.join(SKILL, 'scripts', 'new_project.py'), project])
            self.assertEqual(code, 0, err)
            self.assertIn('✓ ' + project, out)
            self.assertEqual(open(os.path.join(project, 'skills-path.txt'), encoding='utf-8').read(), os.path.dirname(SKILL) + '\n')
            kit = os.path.join(d, 'Nguyễn Văn A', 'bộ skill')
            write_skills_path(project, kit)
            code, out, err = run_cp1252([os.path.join(project, 'studio', 'tools', 'skills_dir.py')])
            self.assertEqual((code, out), (0, os.path.join(kit, 'edit-video', 'scripts')), err)

    def test_kiem_readback_pass_and_fail(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(os.path.join(TEMPLATE, 'tools'), os.path.join(d, 'tools'))
            readback(d, 'e1', {'color': '#00A0E0', 'transparency': 0})
            code, out, err = run_cp1252([os.path.join(d, 'tools', 'kiem_readback.py')])
            self.assertEqual(code, 0, err)
            self.assertTrue(out.rstrip().endswith('✓ Dữ liệu Revit dùng được'), out)
            os.remove(os.path.join(d, 'scene', 'source-map.json'))   # nothing to compare with: no ✓, code 2
            code, out, err = run_cp1252([os.path.join(d, 'tools', 'kiem_readback.py')])
            self.assertEqual(code, 2, err)
            self.assertNotIn('✓', out)
            self.assertIn('⚠ Chưa đối chiếu với FBX', out)
            fbx = os.path.join(d, 'khác.fbx')
            open(fbx, 'wb').write(b'not an fbx')
            code, out, err = run_cp1252([os.path.join(d, 'tools', 'kiem_readback.py'), fbx])
            self.assertEqual(code, 1, err)
            self.assertIn('✗ Không đọc được tệp FBX khác.fbx', out)
            self.assertNotIn('Traceback', err)


if __name__ == '__main__':
    unittest.main()
