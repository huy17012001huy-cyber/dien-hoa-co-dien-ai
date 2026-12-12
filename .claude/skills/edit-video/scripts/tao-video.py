"""Create an offline preview or MP4 from a local JSON storyboard. No installer."""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STYLES = ('co-che-may', 'bang-trang', 'robot-giai-thich', 'bai-giang-so-do',
          'gioi-thieu-thiet-bi', 'so-sanh', 'tien-do', 'chu-theo-nhip')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(x, lo, hi):
    return type(x) in (int, float) and math.isfinite(x) and lo <= x <= hi


def label(x, length):
    return isinstance(x, str) and 0 < len(x.strip()) <= length


def validate(data):
    require(isinstance(data, dict) and data.get('style') in STYLES, 'Kiểu video không hợp lệ')
    require(label(data.get('title'), 46), 'Tên phim cần 1 đến 46 ký tự')
    require(data.get('ratio','16:9') in ('16:9','9:16'), 'Chọn 16:9 hoặc 9:16')
    require(number(data.get('bpm', 96), 60, 160), 'Nhịp cần từ 60 đến 160')
    scenes = data.get('scenes')
    require(isinstance(scenes, list) and scenes, 'Thiếu cảnh')
    for i, s in enumerate(scenes, 1):
        at = f'Cảnh {i}: '
        require(isinstance(s, dict) and number(s.get('seconds'), 1, 90), at+'thời lượng từ 1 đến 90 giây')
        require(label(s.get('heading'), 48) and label(s.get('text'), 124), at+'kiểm lại tiêu đề và lời')
        require('tag' not in s or label(s['tag'], 26), at+'nhãn quá dài')
        style = s.get('style',data['style'])
        require(style in STYLES, at+'kiểu chưa hỗ trợ')
        for key,(low,high,limit) in {'labels':(2,2,20),'nodes':(2,4,18),'values':(2,2,40)}.items():
            needed = (style == 'so-sanh' and key != 'nodes') or (key == 'nodes' and style == 'bai-giang-so-do')
            if key in s or needed:
                v = s.get(key)
                require(isinstance(v,list) and low <= len(v) <= high and all(label(x,limit) for x in v), at+key)
        if style == 'tien-do':
            require(number(s.get('total'), 0.000001, 99999999) and number(s.get('done'), 0, s['total'])
                    and label(s.get('unit'), 10), at+'kiểm khối lượng, tổng và đơn vị')
        if style == 'robot-giai-thich':
            require(label(s.get('answer'), 44), at+'thiếu câu trả lời ngắn')
        if style == 'chu-theo-nhip':
            require(len(s['heading'].split()) <= 8 and (len(s['heading'].split())-1)*60/data.get('bpm',96)<s['seconds'], at+'cần thêm thời gian để hiện hết chữ')
        if style == 'co-che-may':
            require(s.get('model') in ('elbow','fan','valve'), at+'chọn elbow, fan hoặc valve')
        if style == 'gioi-thieu-thiet-bi':
            require(s.get('image') or s.get('model')=='fan', at+'cần ảnh hoặc model fan')
        if style == 'bang-trang':
            paths = s.get('paths')
            require(isinstance(paths,list) and paths and all(isinstance(line,list) and len(line)>1 and
                    all(isinstance(pt,list) and len(pt)==2 and number(pt[0],0,660) and number(pt[1],0,360)
                        for pt in line) for line in paths), at+'nét vẽ nằm trong khung 660 × 360')
    require(sum(s['seconds'] for s in scenes)<=1800, 'Chia phim dài hơn 30 phút thành nhiều phần')


def embed_images(data, folder):
    for s in data['scenes']:
        s.pop('img', None)
        if 'image' not in s:
            continue
        require(isinstance(s['image'],str), 'Tên ảnh không hợp lệ')
        path = Path(s['image'])
        require(not path.anchor and ':' not in s['image'] and '..' not in path.parts, 'Chỉ dùng ảnh trong thư mục phim')
        f = (folder/path).resolve()
        require(f.is_relative_to(folder) and f.is_file() and f.stat().st_size <= 16000000,
                'Đặt ảnh PNG/JPEG dưới 16 MB cạnh kịch bản hoặc trong thư mục con')
        raw = f.read_bytes()
        kind = 'png' if raw.startswith(b'\x89PNG\r\n\x1a\n') else 'jpeg' if raw.startswith(b'\xff\xd8\xff') else None
        require(kind, 'Ảnh phải là PNG hoặc JPEG')
        s['image'] = 'data:image/'+kind+';base64,'+base64.b64encode(raw).decode()


def run(tool,*args):
    subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/tool),*map(str,args)],check=True)


def create(args):
    src = args.story.resolve()
    data = json.loads(src.read_text(encoding='utf-8-sig'))
    validate(data)
    out = args.out.resolve()
    require(not out.exists(), 'Chọn thư mục mới để giữ bản cũ')
    voice = args.voice
    if voice:
        import check_machine
        ready, _ = check_machine.voice_status()
        if not ready:
            sys.exit('Chưa có giọng. Tự cài theo https://github.com/pnnbao97/VieNeu-TTS hoặc chạy lại không dùng --voice.')
        os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    portrait = data.get('ratio')=='9:16'
    size = [1280,720] if args.hd else [1920,1080]
    if portrait:
        size.reverse()
    data['size']=size
    embed_images(data,src.parent)
    out.mkdir(parents=True)
    if voice:
        import voice as speech
        from finish_video import duration
        cache=str(out/'voice/cache')
        speech.prepare_voices(cache,voice,[s['text'] for s in data['scenes']])
        for s in data['scenes']:
            seconds=duration(speech.voice_file(cache,voice,s['text']))
            s['seconds']=max(s['seconds'],math.ceil((seconds+.6)*30)/30)
    frames=0
    elapsed=0.0
    lines=[]
    for s in data['scenes']:
        s['start']=frames/30
        lines.append(dict(t=round(s['start']+.22,3),text=s['text']))
        elapsed+=s['seconds']
        n=math.floor(elapsed*30+.5)-frames
        s['seconds']=n/30
        frames+=n
    data['duration']=frames/30
    def stamp(seconds):
        m,ms=divmod(round(seconds*1000),1000)
        mm,ss=divmod(m,60)
        hh,mm=divmod(mm,60)
        return f'{hh:02}:{mm:02}:{ss:02},{ms:03}'
    cues=[f"{i}\n{stamp(s['start'])} --> {stamp(s['start']+s['seconds'])}\n{s['text']}\n"
          for i,s in enumerate(data['scenes'],1)]
    (out/'phu-de.srt').write_text('\n'.join(cues), encoding='utf-8-sig')
    source=(HERE/'canh-video.html').read_text(encoding='utf8')
    page=out/'xem.html'
    page.write_text(source.replace('/*STORY*/',json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')),encoding='utf8')
    (out/'kiem-tra.txt').write_text('BẢN THỬ – Đối chiếu hình, lời và quyền dùng tư liệu trước khi đăng.\n'+
        '\n'.join(f"[ ] {s['start']:.2f}s   {s['heading']} – {s['text']}" for s in data['scenes']),encoding='utf8')
    print(page,flush=True)
    if not args.mp4:
        return
    dim='x'.join(map(str,size))
    run('render_page.py',page,'--size',dim,'--workers',1,'--fps',30,
        '--duration',data['duration']+.000001,'--out',out/'hinh.mp4')
    run('music_bed.py','--duration',data['duration'],'--tempo',data.get('bpm',96),
        '--out',out/'nhac.wav','--style','drive' if data['style']=='chu-theo-nhip' else 'calm')
    spec=dict(video='hinh.mp4',out='phim.mp4',size=size,duration=data['duration'],bed=dict(file='nhac.wav',vol=.18))
    if voice:
        spec['voice']=dict(name=voice,lines=lines)
    specfile=out/'ghep.json'
    specfile.write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf8')
    run('finish_video.py',specfile)
    run('check_video.py',out/'phim.mp4','--size',dim,'--duration',data['duration'])
    print(out/'phim.mp4')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('story',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--mp4',action='store_true')
    p.add_argument('--voice',help='Tên giọng đã cài trên máy')
    p.add_argument('--hd',action='store_true',help='720p thay vì 1080p')
    try:
        create(p.parse_args())
    except (ValueError,OSError,subprocess.CalledProcessError) as error:
        sys.exit(str(error))
