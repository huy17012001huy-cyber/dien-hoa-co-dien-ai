"""Unit tests for the editor's pure helpers (no browser, no model, no ffmpeg needed).

    python -m unittest discover -s scripts/tests
"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np  # noqa: E402
from render_page import parse_size, split_frames  # noqa: E402
from music_bed import parse_chord, make, SR  # noqa: E402
from voice import cache_path  # noqa: E402
import voice  # noqa: E402
from check_video import problems, mixed_cues, cues_to_measure  # noqa: E402
import finish_video  # noqa: E402
import check_machine  # noqa: E402
import git_bash  # noqa: E402


class RenderPage(unittest.TestCase):
    def test_size(self):
        self.assertEqual(parse_size('1080x1920'), (1080, 1920))

    def test_split_covers_every_frame_once(self):
        parts = split_frames(30, 1800, 3)
        self.assertEqual(parts[0][0], 30)
        self.assertEqual(parts[-1][1], 1800)
        self.assertTrue(all(a[1] == b[0] for a, b in zip(parts, parts[1:])))

    def test_more_workers_than_frames(self):
        self.assertEqual(split_frames(0, 2, 8), [(0, 1), (1, 2)])


class MusicBed(unittest.TestCase):
    def test_chords(self):
        self.assertEqual(parse_chord('Fmaj7'), (5, (0, 4, 7, 11)))
        self.assertEqual(parse_chord('Bbm'), (10, (0, 3, 7)))
        with self.assertRaises(ValueError):
            parse_chord('H7')

    def test_length_and_headroom(self):
        out = make(3, 92, ['C', 'Am'], 'drive', 1)
        self.assertEqual(out.shape, (3 * SR, 2))
        self.assertLessEqual(float(np.abs(out).max()), 0.36)


class Voice(unittest.TestCase):
    def test_cache_key_depends_on_voice_and_text(self):
        a = cache_path('c', 'Hải Đăng', 'xin chào')
        self.assertNotEqual(a, cache_path('c', 'Ngọc Huyền', 'xin chào'))
        self.assertEqual(a, cache_path('c', 'Hải Đăng', 'xin chào'))


class Finish(unittest.TestCase):
    def test_ass_time(self):
        self.assertEqual(finish_video.ass_time(75.5), '0:01:15.50')

    def test_loudnorm_block(self):
        text = 'junk\n{\n "input_i" : "-20.1", "input_tp" : "-3.0", "input_lra" : "5.0", "input_thresh" : "-30.2", "target_offset" : "0.1"\n}\n'
        self.assertEqual(finish_video.loudnorm_stats(text)['input_i'], '-20.1')


class SoundEffects(unittest.TestCase):
    def test_missing_sound_files_are_left_out(self):
        with tempfile.TemporaryDirectory() as kho:
            open(os.path.join(kho, 'hien-chu_pop.mp3'), 'wb').close()
            cues = [{'file': 'hien-chu_pop.mp3', 't': 1, 'vol': 0.4}, {'file': 'chuyen-canh_whoosh-nhanh.mp3', 't': 2, 'vol': 0.5}]
            with mock.patch('builtins.print') as said:
                found = finish_video.available_sfx(cues, kho)
            self.assertEqual([c['file'] for c, _ in found], ['hien-chu_pop.mp3'])
            self.assertIn('chuyen-canh_whoosh-nhanh.mp3', said.call_args[0][0])
            self.assertEqual(finish_video.available_sfx([], kho), [])


class MixedSoundCues(unittest.TestCase):
    """check_video measures only the cues finish_video really mixed in: a sound left out of the film (no library) must
    not fail the check, or the AI raises its volume and finishes again for ever."""

    def test_finish_records_the_cues_it_mixed(self):
        with tempfile.TemporaryDirectory() as d:
            video = os.path.join(d, 'final', 'x.mp4')
            os.makedirs(os.path.join(d, 'final', 'x.work'))
            self.assertIsNone(mixed_cues(video))   # no record: a video finished some other way
            json.dump({'voice': [], 'sfx': [7.75]}, open(os.path.join(d, 'final', 'x.work', 'timing.json'), 'w'))
            self.assertEqual(mixed_cues(video), [7.75])
            json.dump({'voice': []}, open(os.path.join(d, 'final', 'x.work', 'timing.json'), 'w'))
            self.assertIsNone(mixed_cues(video))   # written before the list was kept

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg not installed')
    def test_a_film_with_a_missing_sound_records_only_the_one_mixed(self):
        with tempfile.TemporaryDirectory() as d:
            kho = os.path.join(d, 'kho')
            os.makedirs(kho)
            run = lambda *a: subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)
            run('-f', 'lavfi', '-i', 'color=c=black:s=64x64:d=2:r=30', '-pix_fmt', 'yuv420p', os.path.join(d, 'silent.mp4'))
            run('-f', 'lavfi', '-i', 'sine=frequency=880:duration=0.3', os.path.join(kho, 'hien-chu_pop.wav'))
            spec = {'video': 'silent.mp4', 'size': [64, 64], 'duration': 2, 'out': 'final/x.mp4',
                    'sfx': [{'file': 'hien-chu_pop.wav', 't': 0.5, 'vol': 0.6}, {'file': 'khong-co.mp3', 't': 1.2, 'vol': 0.5}]}
            os.makedirs(os.path.join(d, 'final'))
            json.dump(spec, open(os.path.join(d, 'x.spec.json'), 'w'))
            with mock.patch.object(finish_video, 'SFX_DIR', kho), mock.patch('builtins.print'):
                finish_video.main(os.path.join(d, 'x.spec.json'))
            mixed = mixed_cues(os.path.join(d, 'final', 'x.mp4'))
            self.assertEqual(mixed, [0.5])
            self.assertEqual(cues_to_measure('0.5,1.2', mixed), ([0.5], [1.2]))

    def test_only_mixed_cues_are_measured(self):
        self.assertEqual(cues_to_measure('mixed', [7.75]), ([7.75], []))
        self.assertEqual(cues_to_measure('mixed', []), ([], []))   # no library: nothing to measure, nothing fails
        self.assertEqual(cues_to_measure('7.75,55.1', [7.75]), ([7.75], [55.1]))   # 55.1 was left out
        self.assertEqual(cues_to_measure('7.75,55.1', []), ([], [7.75, 55.1]))
        self.assertEqual(cues_to_measure('7.75', None), ([7.75], []))   # no record: as asked
        self.assertEqual(cues_to_measure(None, [7.75]), ([], []))
        with self.assertRaises(ValueError):
            cues_to_measure('7.75,abc', None)


class Check(unittest.TestCase):
    def test_passes(self):
        info = {'audio': True, 'width': 1920, 'height': 1080, 'duration': 60.0, 'fps': 30.0, 'frames': 1800}
        self.assertEqual(problems(info, -14.0, -1.4, (1920, 1080), 60), [])

    def test_flags_peak_and_loudness(self):
        info = {'audio': True, 'width': 1920, 'height': 1080, 'duration': 60.0, 'fps': 30.0, 'frames': 1800}
        found = problems(info, -16.2, -0.4)
        self.assertEqual(len(found), 2)


class CheckMachine(unittest.TestCase):
    def test_every_package_is_pinned(self):
        reqs = check_machine.requirements()
        self.assertTrue(reqs)
        self.assertTrue(all('==' in r for r in reqs), reqs)

    def test_dependencies_and_the_voice_are_pinned(self):
        self.assertTrue(all('==' in r for r in check_machine.DEPENDENCY_PINS))
        self.assertTrue(all(r.count('==') == 1 for r in check_machine.VIENEU_LOCK), check_machine.VIENEU_LOCK)
        self.assertIn(f'vieneu=={check_machine.VIENEU_VERSION}', check_machine.VIENEU_LOCK)

    def test_packages_count_only_in_the_skills_environment(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.object(check_machine, 'VENV_DIR', os.path.join(home, 'venv')), \
                mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('VMEP_PY', None)
            self.assertEqual(check_machine.missing_packages(), list(check_machine.PACKAGES))
            self.assertTrue(check_machine.skills_python().startswith(os.path.join(home, 'venv')))

    @unittest.skipUnless(os.name == 'nt', 'Git Bash is looked for on Windows only')
    def test_the_bash_of_wsl_is_not_git_bash(self):
        wsl = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'bash.exe')
        which = lambda n: wsl if n == 'bash' else None
        with tempfile.TemporaryDirectory() as pf, mock.patch.object(git_bash.shutil, 'which', which), \
                mock.patch.dict(os.environ, self.no_git(pf)):
            os.environ.pop('VMEP_BASH', None)
            self.assertIsNone(check_machine.git_bash())
            bash = os.path.join(pf, 'Git', 'bin', 'bash.exe')
            os.makedirs(os.path.dirname(bash))
            open(bash, 'wb').close()
            self.assertEqual(check_machine.git_bash(), bash)

    @staticmethod
    def no_git(pf):
        """Every place Git is looked for, pointed at an empty folder."""
        return {k: pf for k in ('ProgramFiles', 'ProgramW6432', 'LOCALAPPDATA', 'ProgramData', 'USERPROFILE', 'HOME',
                                'SCOOP', 'SCOOP_GLOBAL')}

    @unittest.skipUnless(os.name == 'nt', 'Git Bash is looked for on Windows only')
    def test_git_installed_with_scoop_is_found(self):
        with tempfile.TemporaryDirectory() as pf, mock.patch.dict(os.environ, self.no_git(pf)):
            os.environ.pop('VMEP_BASH', None)
            shim = os.path.join(pf, 'scoop', 'shims', 'git.exe')   # `which git` gives scoop's shim
            bash = os.path.join(pf, 'scoop', 'apps', 'git', 'current', 'bin', 'bash.exe')
            os.makedirs(os.path.dirname(bash))
            open(bash, 'wb').close()
            with mock.patch.object(git_bash.shutil, 'which', lambda n: shim if n == 'git' else None):
                self.assertEqual(check_machine.git_bash(), bash)
            with mock.patch.object(git_bash.shutil, 'which', lambda n: None):   # not on PATH: $SCOOP
                os.environ['SCOOP'] = os.path.join(pf, 'scoop')
                self.assertEqual(check_machine.git_bash(), bash)

    def test_model_pinned_needs_the_pinned_revision(self):
        with tempfile.TemporaryDirectory() as cache:
            self.assertFalse(check_machine.model_pinned(cache))
            for repo, sha, _ in check_machine.VIENEU_MODELS:
                folder = os.path.join(cache, 'models--' + repo.replace('/', '--'))
                os.makedirs(os.path.join(folder, 'snapshots', sha))
                os.makedirs(os.path.join(folder, 'refs'))
                with open(os.path.join(folder, 'refs', 'main'), 'w') as f:
                    f.write(sha)
            self.assertTrue(check_machine.model_pinned(cache))
            with open(os.path.join(folder, 'refs', 'main'), 'w') as f:
                f.write('0' * 40)   # a newer upload became main
            self.assertFalse(check_machine.model_pinned(cache))


class VoiceIsInstalledByTheUser(unittest.TestCase):
    def test_install_vieneu_installs_and_downloads_nothing(self):
        import contextlib, io
        calls, out = [], io.StringIO()

        def fake_run(cmd, **kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 1, '', '')
        with mock.patch.object(check_machine.subprocess, 'run', fake_run), \
                mock.patch.object(check_machine, 'vieneu_python', lambda: None), \
                mock.patch.object(sys, 'argv', ['check_machine.py', '--install', 'vieneu']), contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit):
                check_machine.main()
        self.assertFalse([c for c in calls if 'install' in c or any('vieneu' in str(x) for x in c)], calls)
        self.assertIn(check_machine.VIENEU_GITHUB, out.getvalue())
        self.assertNotIn('Installing', out.getvalue())
        self.assertNotIn('vieneu', check_machine.SIZE)

    def test_voice_without_vieneu_stops_and_points_at_github(self):
        with mock.patch.object(check_machine, 'vieneu_python', lambda: None):
            with self.assertRaises(SystemExit) as stop:
                voice.vieneu_python()
        self.assertIn(check_machine.VIENEU_GITHUB, str(stop.exception))
        self.assertIn('nothing was downloaded', str(stop.exception))


class VoiceNeverDownloads(unittest.TestCase):
    def test_a_missing_model_stops_without_going_online(self):
        calls = []

        def fake_run(cmd, **kw):
            calls.append(kw['env']['HF_HUB_OFFLINE'])
            return subprocess.CompletedProcess(cmd, 1, '', 'OfflineModeIsEnabled: HF_HUB_OFFLINE is set')
        with mock.patch.object(voice.subprocess, 'run', fake_run), mock.patch.object(voice, 'vieneu_python', lambda: 'py'), \
                mock.patch.object(check_machine, 'model_pinned', lambda cache=None: False), \
                mock.patch.dict(os.environ, {'HF_HUB_OFFLINE': '0'}):   # not even when the user's shell says online
            with self.assertRaises(SystemExit) as stop:
                voice.run_worker([{'text': 'a', 'voice': 'Hải Đăng', 'out': 'a.wav'}])
        self.assertEqual(calls, ['1'])
        self.assertIn('https://github.com/pnnbao97/VieNeu-TTS', str(stop.exception))
        self.assertIn('Nothing was downloaded', str(stop.exception))


# the scripts print ✓, ✗ and Vietnamese: they must not die when the AI reads them through a pipe on a cp1252 console
CP1252 = ('import io, os, runpy, sys; sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="cp1252"); '
          'sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="cp1252"); sys.argv = sys.argv[1:]; '
          'sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0]))); runpy.run_path(sys.argv[0], run_name="__main__")')
SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Cp1252Console(unittest.TestCase):
    def run_cp1252(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONIOENCODING', 'PYTHONUTF8')}
        r = subprocess.run([sys.executable, '-X', 'utf8=0', '-c', CP1252, *args], capture_output=True, env=env, timeout=300)
        return r.returncode, r.stdout.decode('utf-8'), r.stderr.decode('utf-8', 'replace')

    def test_check_machine_prints_its_marks(self):
        code, out, err = self.run_cp1252(os.path.join(SCRIPTS, 'check_machine.py'), '--blender')
        self.assertIn(code, (0, 1), err)
        self.assertNotIn('Traceback', err)
        self.assertIn('✓ Python 3.10+', out)
        self.assertIn('Python for the skills:', out)

    def test_help_of_every_command(self):   # the help texts carry Vietnamese (voice names, examples)
        for name in ('voice.py', 'render_page.py', 'check_video.py', 'music_bed.py'):
            code, out, err = self.run_cp1252(os.path.join(SCRIPTS, name), '--help')
            self.assertEqual(code, 0, f'{name}: {err}')
        self.assertIn('Hải Đăng', self.run_cp1252(os.path.join(SCRIPTS, 'voice.py'), '--help')[1])


if __name__ == '__main__':
    unittest.main()
