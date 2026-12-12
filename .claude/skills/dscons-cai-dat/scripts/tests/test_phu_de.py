"""Exercise the command without a package install, network access or model load."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "phu-de.py"


class SubtitleCommand(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", "-X", "utf8", TOOL, *args],
                              capture_output=True, encoding="utf8", timeout=20)

    def test_status_only(self):
        status = self.invoke()
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertIn("Whisper:", status.stdout)
        self.assertIn("FFmpeg:", status.stdout)

    def test_download_needs_recording(self):
        self.assertEqual(self.invoke("--tai-mau").returncode, 2)

    def test_existing_directory_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.invoke(TOOL, "--out", directory)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_install_is_separate(self):
        self.assertEqual(self.invoke("--cai", "--tai-mau").returncode, 2)


if __name__ == "__main__":
    unittest.main()
