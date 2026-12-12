"""Tests for kiem_may.py outside Blender (no Blender, no install, nothing downloaded).

    python -m unittest discover -s scripts/tests
"""
import json, os, sys, tempfile, unittest
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kiem_may as K  # noqa: E402

PS = json.dumps({'gpu': {'Name': 'NVIDIA Quadro P1000', 'AdapterRAM': 4293918720, 'DriverVersion': '32.0.15.8216'},
                 'cpu': [{'Name': 'Intel(R) Xeon(R) W-2123', 'NumberOfCores': 4, 'NumberOfLogicalProcessors': 8}],
                 'ram': 34359738368,
                 'disk': [{'DeviceID': 'C:', 'Size': 500 * 1024 ** 3, 'FreeSpace': 120 * 1024 ** 3},
                          {'DeviceID': 'E:', 'Size': 1000 * 1024 ** 3, 'FreeSpace': 12 * 1024 ** 3}]})

FULL = [('Blender', True, 'Blender 5.3'), ('Node.js', True, 'v22'), ('FFmpeg', True, 'ffmpeg 7'), ('Python', True, '3.12'),
        ('Git', True, 'git 2.47'), ('Giọng VieNeu', False, 'chưa có'), ('Trình duyệt Edge hoặc Chrome', True, 'msedge.exe')]


class CauHinh(unittest.TestCase):
    def test_reads_windows_json_and_prefers_nvidia_smi_memory(self):
        ch = K.phan_tich_cau_hinh(PS, 'NVIDIA Quadro P1000, 4096\n')
        self.assertEqual(ch['ram_gb'], 32.0)
        self.assertEqual(ch['gpu'][0]['vram_gb'], 4.0)
        self.assertEqual(ch['gpu'][0]['vram_tu'], 'nvidia-smi')
        self.assertEqual(ch['cpu'][0]['nhan'], 4)
        self.assertEqual([d['o'] for d in ch['o_dia']], ['C:', 'E:'])

    def test_without_nvidia_smi_says_windows_caps_the_memory(self):
        ch = K.phan_tich_cau_hinh(PS)
        self.assertEqual(ch['gpu'][0]['vram_tu'], 'Windows (tối đa 4 GB)')

    def test_empty_output_gives_an_empty_machine_not_a_crash(self):
        self.assertEqual(K.phan_tich_cau_hinh(''), {'gpu': [], 'cpu': [], 'ram_gb': None, 'o_dia': []})


class UocTinh(unittest.TestCase):
    DO = {'eevee': {'res': [1920, 1080], 'giay_moi_khung': [9.2, 5.5, 5.6, 5.7]},
          'cycles': {'res': [960, 540], 'samples': 32, 'thiet_bi': 'GPU', 'giay': 20.0}}

    def test_first_frame_is_left_out_and_a_minute_is_1800_frames(self):
        e = K.uoc_tinh(self.DO)['eevee']
        self.assertEqual(e['giay_moi_khung'], 5.6)
        self.assertEqual(e['phut_phim_giay'], round(5.6 * 1800))

    def test_cycles_scales_by_pixels_and_samples(self):
        c = K.uoc_tinh(self.DO)['cycles']
        self.assertEqual(c['anh_full_hd_giay'], round(20 * 4 * 4))
        self.assertEqual(c['poster_giay'], round(20 * (2480 * 3508) / (960 * 540) * 4))

    def test_nothing_measured_gives_nothing(self):
        self.assertEqual(K.uoc_tinh(None), {})
        self.assertEqual(K.gio(None), 'chưa đo')

    def test_hours_are_written_plainly(self):
        self.assertEqual(K.gio(10080), 'khoảng 2 giờ 48 phút')
        self.assertEqual(K.gio(45), 'khoảng 45 giây')
        self.assertEqual(K.gio(600), 'khoảng 10 phút')


class KetLuan(unittest.TestCase):
    def ch(self, ram=32.0):
        return {'gpu': [], 'cpu': [], 'ram_gb': ram, 'o_dia': []}

    def muc(self, rows, dang):
        return next(m for d, m, _ in rows if d.startswith(dang))

    def test_levels_follow_the_measured_hours(self):
        nhanh = K.uoc_tinh({'eevee': {'res': [1920, 1080], 'giay_moi_khung': [3, 1, 1]}})
        cham = K.uoc_tinh({'eevee': {'res': [1920, 1080], 'giay_moi_khung': [30, 30, 30]}})
        self.assertEqual(self.muc(K.ket_luan(self.ch(), FULL, nhanh), 'Video Blender'), 'Hợp')
        self.assertEqual(self.muc(K.ket_luan(self.ch(), FULL, cham), 'Video Blender'), 'Nặng')

    def test_not_measured_is_unknown_never_a_guess(self):
        rows = K.ket_luan(self.ch(), FULL, {})
        self.assertEqual(self.muc(rows, 'Video Blender'), 'Chưa biết')
        self.assertEqual(self.muc(rows, 'Ảnh poster'), 'Chưa biết')
        self.assertEqual(self.muc(rows, 'Video nhanh'), 'Hợp')

    def test_missing_software_is_named_and_not_installed(self):
        pm = [(t, ok if t != 'FFmpeg' else False, i) for t, ok, i in FULL]
        ly = K.luu_y(self.ch(8.0), pm, None)
        self.assertTrue(any('Còn thiếu: FFmpeg' in x and 'không tự cài' in x for x in ly))
        self.assertTrue(any('RAM 8.0 GB' in x for x in ly))
        self.assertTrue(any('VieNeu' in x for x in ly))


class DuAn(unittest.TestCase):
    def test_finds_the_course_folder_and_the_newest_model(self):
        with tempfile.TemporaryDirectory() as t:
            goc = os.path.join(t, 'DIEN HOA CO DIEN BANG AI')
            sau = os.path.join(goc, '02 SAN PHAM', 'VIDEO', 'TU REVIT', 'tang 5', 'scene')
            os.makedirs(sau)
            os.makedirs(os.path.join(goc, '01 CHUAN BI', 'DU LIEU'))
            glb = os.path.join(sau, 'model-color.glb')
            open(glb, 'wb').close()
            self.assertEqual(K.tim_goc(sau), goc)
            self.assertEqual(K.tim_glb(goc), glb)
            self.assertIsNone(K.tim_goc(t))

    def test_reuses_check_machine_of_edit_video(self):
        skills = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        if not os.path.isdir(os.path.join(skills, 'edit-video')):
            self.skipTest('edit-video không nằm cạnh (chạy trong nguon/)')
        cm = K.nap_check_machine()
        self.assertTrue(callable(cm.blender) and callable(cm.voice_status) and cm.VIENEU_GITHUB.startswith('https://'))


class ChayKhongDo(unittest.TestCase):
    def test_no_measure_writes_the_table_and_opens_no_blender(self):
        with tempfile.TemporaryDirectory() as t, \
                mock.patch.object(K, 'doc_cau_hinh', return_value=K.phan_tich_cau_hinh(PS)), \
                mock.patch.object(K, 'kiem_phan_mem', return_value=FULL), \
                mock.patch.object(K, 'do_bang_blender', side_effect=AssertionError('không được mở Blender')), \
                mock.patch.object(K.subprocess, 'run', side_effect=AssertionError('không được chạy lệnh')):
            self.assertEqual(K.main(['--khong-do', '--out', t]), 0)
            md = open(os.path.join(t, 'bang-uoc-tinh-may.md'), encoding='utf-8').read()
            self.assertIn('Quadro P1000', md)
            self.assertIn('| Video Blender EEVEE | Chưa biết |', md)
            data = json.load(open(os.path.join(t, 'kiem-may.json'), encoding='utf-8'))
            self.assertIsNone(data['do'])

    def test_blender_failure_is_reported_not_hidden(self):
        with mock.patch.object(K, 'chay', return_value=(1, 'Error: GPU backend failed\n')):
            do, bao = K.do_bang_blender('blender', None, '640x360', 2, False, 60)
        self.assertIsNone(do)
        self.assertIn('GPU backend failed', bao)

    def test_blender_command_forces_opengl_and_background(self):
        seen = {}
        def fake(cmd, timeout=60):
            seen['cmd'] = cmd
            return None, 'timeout'
        with mock.patch.object(K, 'chay', side_effect=fake):
            do, bao = K.do_bang_blender('blender', None, '640x360', 2, True, 5)
        self.assertEqual(seen['cmd'][1:4], ['--gpu-backend', 'opengl', '-b'])
        self.assertIsNone(do)
        self.assertIn('đã dừng', bao)


if __name__ == '__main__':
    unittest.main()
