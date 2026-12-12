"""Optional, local transcription. No installation or download on a status check."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

HOME = Path.home()
ENV = HOME / '.video-mep' / 'whisper'
LOCAL = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
CACHE = Path(os.environ.get('XDG_CACHE_HOME', HOME / '.cache')) / 'whisper'


def installed():
    for py in dict.fromkeys([sys.executable, str(LOCAL)]):
        if Path(py).is_file() and subprocess.run([py, '-I', '-B', '-c',
                "from importlib.metadata import version;version('openai-whisper')"],
                stderr=subprocess.DEVNULL).returncode == 0:
            return py


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('media', nargs='?', type=Path)
    p.add_argument('--out', type=Path)
    p.add_argument('--cai', action='store_true')
    p.add_argument('--tai-mau', action='store_true')
    p.add_argument('--language', default='vi')
    a = p.parse_args()
    if a.cai and (a.media or a.out or a.tai_mau):
        p.error('Cài riêng trước khi dùng.')
    if bool(a.media) != bool(a.out) or (a.tai_mau and not a.media):
        p.error('Cần tệp đầu vào và --out khi nhận lời.')
    py = installed()
    if a.cai and not py:
        if not LOCAL.exists():
            subprocess.run([sys.executable, '-I', '-m', 'venv', str(ENV)], check=True)
        subprocess.run([str(LOCAL), '-I', '-m', 'pip', 'install', 'openai-whisper'], check=True)
        py = installed()
        if not py:
            sys.exit('Chưa nhận được Whisper sau khi cài.')
    model = next((CACHE / (name+'.pt') for name in ('base', 'small', 'tiny', 'medium', 'large-v3', 'large-v3-turbo')
                  if (CACHE / (name+'.pt')).is_file()), None)
    print('Whisper:', py or 'chưa có', ' | FFmpeg:', shutil.which('ffmpeg') or 'chưa có',
          ' | Mẫu:', model or 'chưa có', flush=True)
    if not a.media:
        return
    if not a.media.is_file() or a.out.exists():
        p.error('Chọn tệp có sẵn và thư mục kết quả mới.')
    if not py or not shutil.which('ffmpeg'):
        sys.exit('Cần Whisper và FFmpeg. Chưa cài gì.')
    if not model and not a.tai_mau:
        sys.exit('Chưa có mẫu nhận giọng. Chỉ thêm --tai-mau sau khi được đồng ý.')
    a.out.mkdir(parents=True)
    subprocess.run([py, '-I', '-B', '-m', 'whisper', str(a.media.resolve()),
                    '--model', str(model or 'base'), '--model_dir', str(CACHE),
                    '--language', a.language, '--task', 'transcribe', '--output_format', 'srt',
                    '--output_dir', str(a.out.resolve()), '--device', 'cpu', '--fp16', 'False',
                    '--threads', '2', '--verbose', 'False'], check=True)
    result = a.out / (a.media.stem + '.srt')
    if not result.is_file() or '-->' not in result.read_text(encoding='utf8'):
        sys.exit('Không nhận được lời. Kiểm tra âm thanh của tệp gốc.')
    print(result)


if __name__ == '__main__':
    main()
