"""Tests for studio/tools/run_sh.py (runs the project's .sh scripts with Git Bash from PowerShell).

    python -m unittest discover -s scripts/tests
"""
import os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'project', 'studio', 'tools')
sys.path.insert(0, TOOLS)
import run_sh  # noqa: E402


class SplitArgs(unittest.TestCase):
    def test_variables_before_the_script(self):
        self.assertEqual(run_sh.split_args(['WORKERS=1', 'A=x=y', 'tools/a.sh', 'p:s', 'B=2']),
                         ({'WORKERS': '1', 'A': 'x=y'}, 'tools/a.sh', ['p:s', 'B=2']))

    def test_no_script(self):
        self.assertIsNone(run_sh.split_args(['WORKERS=1'])[1])
        self.assertIsNone(run_sh.split_args(['tools/a.py'])[1])

    def test_git_bash_is_the_editors_own_file(self):
        # one Git Bash lookup: the copy beside run_sh.py is the edit-video skill's file, byte for byte
        editor = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'edit-video', 'scripts', 'git_bash.py')
        if not os.path.isfile(editor):
            self.skipTest('edit-video is not installed beside this skill')
        self.assertEqual(open(os.path.join(TOOLS, 'git_bash.py'), 'rb').read(), open(editor, 'rb').read())

    def test_refuses_without_a_script(self):
        with self.assertRaises(SystemExit):
            run_sh.main(['WORKERS=1'])
        with self.assertRaises(SystemExit):
            run_sh.main(['missing-file.sh'])


@unittest.skipUnless(run_sh.git_bash(), 'Git Bash not installed')
class RunsWithGitBash(unittest.TestCase):
    def test_variables_and_this_python_reach_the_script(self):
        with tempfile.TemporaryDirectory() as d:
            sh = os.path.join(d, 'probe.sh')
            with open(sh, 'w', encoding='utf-8', newline='\n') as f:
                f.write('echo "W=$WORKERS"\npython -c "import sys; print(sys.executable)"\n')
            out = subprocess.run([sys.executable, os.path.join(TOOLS, 'run_sh.py'), 'WORKERS=1', sh],
                                 capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(out.returncode, 0, out.stderr)
            lines = out.stdout.splitlines()
            self.assertEqual(lines[0], 'W=1')
            self.assertEqual(os.path.dirname(os.path.normcase(lines[1])),
                             os.path.dirname(os.path.normcase(os.path.abspath(sys.executable))))


if __name__ == '__main__':
    unittest.main()
