"""Kiểm máy cho khóa Diễn họa Cơ Điện: đọc cấu hình, xem phần mềm có chưa, dựng thử vài khung đo giờ, ghi bảng ước tính.

    python kiem_may.py                       # đủ ba việc, ghi bảng vào "02 SAN PHAM" của dự án khóa
    python kiem_may.py --khong-do            # chỉ đọc cấu hình và phần mềm, không mở Blender
    python kiem_may.py --glb <model-color.glb> --out <thư mục> [--res 1920x1080] [--khung 4] [--khong-cycles]

- Cấu hình đọc bằng lệnh có sẵn của Windows (PowerShell Get-CimInstance; nvidia-smi nếu có, vì Windows báo bộ nhớ card
  tối đa 4 GB).
- Phần mềm (Blender, Node.js, FFmpeg, Python, Git, giọng VieNeu) dò bằng check_machine.py của skill edit-video nằm cạnh
  skill này: dùng lại cách dò của nó, không gọi phần cài của nó. Skill này không cài, không tải gì.
- Đo: một lần Blender, chạy ngầm, luôn `--gpu-backend opengl` (card cũ dễ treo với cách vẽ mặc định), dựng vài khung
  EEVEE và một khung Cycles nhỏ; quá --timeout giây thì dừng Blender. Không chạy khi đang có Blender khác chạy.
- Cảnh đo: model-color.glb mới nhất trong dự án (hoặc --glb), không có thì cảnh tối thiểu của skill.
- Ghi bang-uoc-tinh-may.md và kiem-may.json vào --out (mặc định thư mục "02 SAN PHAM" của dự án, không có thì thư mục
  đang đứng). Mọi số là ước tính từ số đo, không phải lời hứa.
"""
import argparse, datetime, glob, importlib.util, json, os, shutil, statistics, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
POSTER = (2480, 3508)        # A4 dọc 300 dpi
POSTER_SAMPLES = 128
THREEJS_NGUOI_DAY = 'khoảng 7 phút cho một phút phim trên máy người dạy (Quadro P1000), đo 07/12/2026'


def utf8_out():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass


def nap_check_machine(here=HERE):
    """Nạp check_machine.py của skill edit-video nằm cạnh (cùng thư mục skills). None khi không thấy."""
    fp = os.path.normpath(os.path.join(here, '..', '..', 'edit-video', 'scripts', 'check_machine.py'))
    if not os.path.isfile(fp):
        return None
    spec = importlib.util.spec_from_file_location('check_machine_edit_video', fp)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(fp))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(os.path.dirname(fp))
    return mod


def chay(cmd, timeout=60):
    """(mã thoát, chữ ra) của một lệnh; lệnh không chạy được thì (None, lỗi)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        return r.returncode, (r.stdout or '') + (r.stderr or '')
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)


PS_CAU_HINH = (
    "$ErrorActionPreference='SilentlyContinue';"
    "$g=@(Get-CimInstance Win32_VideoController|Select-Object Name,AdapterRAM,DriverVersion);"
    "$c=@(Get-CimInstance Win32_Processor|Select-Object Name,NumberOfCores,NumberOfLogicalProcessors);"
    "$m=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory;"
    "$d=@(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3'|Select-Object DeviceID,Size,FreeSpace);"
    "@{gpu=$g;cpu=$c;ram=$m;disk=$d}|ConvertTo-Json -Depth 4 -Compress")


def gb(x):
    try:
        return round(float(x) / 1024 ** 3, 1)
    except (TypeError, ValueError):
        return None


def phan_tich_cau_hinh(raw, nvidia=''):
    """Dữ liệu PowerShell (JSON) và dòng nvidia-smi ('tên, MiB' mỗi dòng) thành cấu hình gọn."""
    d = json.loads(raw) if raw and raw.strip() else {}
    as_list = lambda v: v if isinstance(v, list) else ([v] if v else [])
    vram = {}
    for line in (nvidia or '').splitlines():
        parts = [p.strip() for p in line.split(',')]
        if len(parts) >= 2 and parts[1].replace('.', '', 1).isdigit():
            vram[parts[0]] = round(float(parts[1]) / 1024, 1)
    gpus = []
    for g in as_list(d.get('gpu')):
        ten = (g.get('Name') or '').strip()
        if not ten:
            continue
        v = vram.get(ten) or next((x for k, x in vram.items() if k in ten or ten in k), None)
        gpus.append({'ten': ten, 'vram_gb': v if v is not None else gb(g.get('AdapterRAM')),
                     'vram_tu': 'nvidia-smi' if v is not None else 'Windows (tối đa 4 GB)',
                     'driver': g.get('DriverVersion') or ''})
    cpus = [{'ten': (c.get('Name') or '').strip(), 'nhan': c.get('NumberOfCores'), 'luong': c.get('NumberOfLogicalProcessors')}
            for c in as_list(d.get('cpu'))]
    o_dia = [{'o': x.get('DeviceID'), 'trong_gb': gb(x.get('FreeSpace')), 'tong_gb': gb(x.get('Size'))}
             for x in as_list(d.get('disk'))]
    return {'gpu': gpus, 'cpu': cpus, 'ram_gb': gb(d.get('ram')), 'o_dia': o_dia}


def doc_cau_hinh():
    if os.name != 'nt':
        return {'gpu': [], 'cpu': [], 'ram_gb': None, 'o_dia': [], 'ghi_chu': 'chỉ đọc được cấu hình trên Windows'}
    ps = shutil.which('powershell') or shutil.which('pwsh')
    ma, raw = chay([ps, '-NoProfile', '-NonInteractive', '-Command', PS_CAU_HINH], timeout=90) if ps else (None, '')
    nv = ''
    if shutil.which('nvidia-smi'):
        m2, out = chay(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'], timeout=30)
        nv = out if m2 == 0 else ''
    try:
        return phan_tich_cau_hinh(raw if ma == 0 else '', nv)
    except ValueError:
        return {'gpu': [], 'cpu': [], 'ram_gb': None, 'o_dia': [], 'ghi_chu': 'không đọc được cấu hình: ' + raw[:200]}


def phien_ban(cmd):
    ma, out = chay(cmd, timeout=60)
    return out.strip().splitlines()[0][:80] if ma == 0 and out.strip() else ''


def kiem_phan_mem(cm):
    """[(tên, có chưa, chi tiết)]. Chỉ xem, không cài. cm là check_machine của edit-video (None thì dò đơn giản)."""
    which = (lambda *n: cm.which(*n)) if cm else (lambda *n: next((shutil.which(x) for x in n if shutil.which(x)), None))
    bl = cm.blender() if cm else (os.environ.get('BLENDER') or shutil.which('blender'))
    out = [('Blender', bool(bl), (phien_ban([bl, '--version']) or bl) if bl else 'chưa có')]
    node = which('node')
    out.append(('Node.js', bool(node), phien_ban([node, '--version']) if node else 'chưa có'))
    ff = which('ffmpeg')
    out.append(('FFmpeg', bool(ff), phien_ban([ff, '-version']) if ff else 'chưa có'))
    out.append(('Python', sys.version_info >= (3, 10), 'Python ' + sys.version.split()[0]))
    git = which('git')
    gb_ = cm.git_bash() if (cm and os.name == 'nt') else None
    out.append(('Git', bool(git), (phien_ban([git, '--version']) + (f'; Git Bash: {gb_}' if gb_ else '')) if git else 'chưa có'))
    if cm:
        try:
            ok, info = cm.voice_status()
        except Exception as e:   # dò giọng không được thì báo, không làm hỏng cả lần kiểm
            ok, info = False, f'không dò được ({e})'
        out.append(('Giọng VieNeu', ok, 'đã có' if ok else 'chưa có: anh chị tự cài theo ' + cm.VIENEU_GITHUB))
        br = cm.browser()
        out.append(('Trình duyệt Edge hoặc Chrome', bool(br), br or 'chưa có'))
    else:
        out.append(('Giọng VieNeu', False, 'không dò được: thiếu skill edit-video cạnh skill này'))
    return out


def tim_goc(start):
    """Thư mục gốc dự án khóa: thư mục đầu tiên đi lên từ start có "02 SAN PHAM". None nếu không có."""
    d = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(d, '02 SAN PHAM')):
            return d
        cha = os.path.dirname(d)
        if cha == d:
            return None
        d = cha


def tim_glb(goc):
    """model-color.glb mới nhất trong 02 SAN PHAM hoặc 01 CHUAN BI của dự án."""
    if not goc:
        return None
    thay = []
    for con in ('02 SAN PHAM', '01 CHUAN BI'):
        thay += glob.glob(os.path.join(goc, con, '**', 'model-color.glb'), recursive=True)
    return max(thay, key=os.path.getmtime) if thay else None


def blender_dang_chay():
    if os.name != 'nt':
        ma, out = chay(['pgrep', '-x', 'blender'])
        return ma == 0
    ma, out = chay(['tasklist', '/FI', 'IMAGENAME eq blender.exe', '/NH'], timeout=30)
    return ma == 0 and 'blender.exe' in out.lower()


def do_bang_blender(bl, glb, res, khung, cycles, timeout):
    """Chạy do_blender.py một lần. Trả (kết quả dict hoặc None, lời báo)."""
    fd, tam = tempfile.mkstemp(suffix='.json', prefix='kiem-may-')
    os.close(fd)
    cmd = [bl, '--gpu-backend', 'opengl', '-b', '--factory-startup', '--python-exit-code', '1',
           '-P', os.path.join(HERE, 'do_blender.py'), '--', '--out', tam, '--res', res, '--khung', str(khung)]
    if glb:
        cmd += ['--glb', glb]
    if not cycles:
        cmd.append('--khong-cycles')
    print('  $ ' + ' '.join(f'"{c}"' if ' ' in c else c for c in cmd), flush=True)
    try:
        ma, out = chay(cmd, timeout=timeout)
        if ma is None:
            return None, f'Blender không chạy xong trong {timeout} giây hoặc không mở được ({out[:200]}); đã dừng.'
        if ma != 0:
            dong = [l for l in out.splitlines() if l.strip()][-6:]
            return None, 'Blender báo lỗi:\n    ' + '\n    '.join(dong)
        with open(tam, encoding='utf-8') as f:
            return json.load(f), ''
    except (OSError, ValueError) as e:
        return None, f'không đọc được kết quả đo: {e}'
    finally:
        try:
            os.unlink(tam)
        except OSError:
            pass


def uoc_tinh(do):
    """Từ số đo ra giờ ước: EEVEE một phút phim, Cycles một ảnh Full HD và một poster A4."""
    if not do:
        return {}
    out = {}
    khung = (do.get('eevee') or {}).get('giay_moi_khung') or []
    if khung:
        dung = khung[1:] if len(khung) > 1 else khung    # khung đầu còn dịch shader, không dùng để nhân
        g = statistics.median(dung)
        w, h = do['eevee']['res']
        out['eevee'] = {'giay_moi_khung': round(g, 2), 'khung_dau': khung[0], 'res': [w, h],
                        'phut_phim_giay': round(g * FPS * 60)}
    c = do.get('cycles')
    if c and c.get('giay'):
        px = c['res'][0] * c['res'][1]
        mau = POSTER_SAMPLES / c['samples']
        out['cycles'] = {'giay_do': c['giay'], 'res': c['res'], 'samples': c['samples'], 'thiet_bi': c.get('thiet_bi'),
                         'anh_full_hd_giay': round(c['giay'] * (1920 * 1080) / px * mau),
                         'poster_giay': round(c['giay'] * (POSTER[0] * POSTER[1]) / px * mau)}
    return out


def gio(giay):
    if giay is None:
        return 'chưa đo'
    giay = int(round(giay))
    if giay < 90:
        return f'khoảng {giay} giây'
    if giay < 3600:
        return f'khoảng {round(giay / 60)} phút'
    h, m = divmod(round(giay / 60), 60)
    return f'khoảng {h} giờ {m:02d} phút'


def ket_luan(ch, pm, ut):
    """[(dạng việc, mức, lý do)]: mức là 'Hợp', 'Được' (chạy lâu, để qua đêm), 'Nặng' hoặc 'Chưa biết'."""
    co = {ten: ok for ten, ok, _ in pm}
    rows = []
    trinh_duyet = co.get('Trình duyệt Edge hoặc Chrome', True)
    if co.get('FFmpeg') and trinh_duyet:
        rows.append(('Video nhanh (three.js)', 'Hợp', 'Có trình duyệt và FFmpeg. Chưa đo trên máy này; số tham khảo: '
                     + THREEJS_NGUOI_DAY + '.'))
    else:
        rows.append(('Video nhanh (three.js)', 'Chưa biết', 'Còn thiếu FFmpeg hoặc trình duyệt.'))
    e = ut.get('eevee')
    if e:
        h = e['phut_phim_giay'] / 3600
        muc = 'Hợp' if h <= 3 else ('Được' if h <= 10 else 'Nặng')
        ly = {'Hợp': 'làm được trong ngày', 'Được': 'để máy chạy qua đêm, phim ngắn thôi',
              'Nặng': 'nên chọn video nhanh, hoặc phim thật ngắn'}[muc]
        rows.append(('Video Blender EEVEE', muc, f'{gio(e["phut_phim_giay"])} cho một phút phim ({e["giay_moi_khung"]} giây '
                     f'mỗi khung {e["res"][0]}x{e["res"][1]}, {FPS} khung mỗi giây): {ly}.'))
    else:
        rows.append(('Video Blender EEVEE', 'Chưa biết', 'Chưa đo (chưa có Blender hoặc chưa chạy phần đo).'))
    c = ut.get('cycles')
    if c:
        m = c['poster_giay'] / 60
        muc = 'Hợp' if m <= 30 else ('Được' if m <= 240 else 'Nặng')
        ly = {'Hợp': 'làm poster được', 'Được': 'để máy chạy lâu, thử bản nhỏ trước',
              'Nặng': 'poster nên dựng bằng EEVEE'}[muc]
        rows.append(('Ảnh poster Cycles', muc, f'Ước thô {gio(c["poster_giay"])} cho poster A4 dọc {POSTER[0]}x{POSTER[1]}, '
                     f'{POSTER_SAMPLES} mẫu (đo một khung {c["res"][0]}x{c["res"][1]}, {c["samples"]} mẫu, '
                     f'{c["thiet_bi"]}: {c["giay_do"]} giây); {ly}.'))
    else:
        rows.append(('Ảnh poster Cycles', 'Chưa biết', 'Chưa đo Cycles.'))
    ram = ch.get('ram_gb')
    if trinh_duyet:
        rows.append(('Trang xem 3D', 'Hợp' if (ram or 16) >= 8 else 'Được',
                     'Có trình duyệt; trang chạy trên máy người xem, máy này chỉ cần mở thử.'
                     + ('' if (ram or 16) >= 8 else ' RAM ít, mô hình nên làm nhẹ.')))
    else:
        rows.append(('Trang xem 3D', 'Chưa biết', 'Chưa thấy trình duyệt Edge hoặc Chrome.'))
    return rows


def luu_y(ch, pm, goc):
    out = []
    ram = ch.get('ram_gb')
    if ram is not None and ram < 16:
        out.append(f'RAM {ram} GB, dưới 16 GB: mỗi lúc chỉ chạy một việc nặng, dùng mô hình nhỏ.')
    for g in ch.get('gpu', []):
        if g.get('vram_gb') is not None and g['vram_gb'] < 4 and g.get('vram_tu') == 'nvidia-smi':
            out.append(f'Card {g["ten"]} có {g["vram_gb"]} GB bộ nhớ: dựng cỡ nhỏ trước, cảnh lớn dễ hết bộ nhớ card.')
    o = os.path.splitdrive(goc or os.getcwd())[0].upper()
    for d in ch.get('o_dia', []):
        if (d.get('o') or '').upper() == o and d.get('trong_gb') is not None and d['trong_gb'] < 30:
            out.append(f'Ổ {o} chỉ còn {d["trong_gb"]} GB trống: video và khung ảnh chiếm nhiều chỗ.')
    thieu = [ten for ten, ok, _ in pm if not ok and ten != 'Giọng VieNeu']
    if thieu:
        out.append('Còn thiếu: ' + ', '.join(thieu) + '. Nhờ AI cài bằng dscons-cai-dat (hoặc tệp "00 CAI DAT\\HUONG DAN CAI TAY.txt"). '
                   'Skill kiểm máy không tự cài.')
    if not next((ok for ten, ok, _ in pm if ten == 'Giọng VieNeu'), False):
        out.append('Chưa có giọng VieNeu: chỉ cần khi làm giọng đọc (tùy chọn), anh chị tự cài theo trang GitHub của VieNeu.')
    out.append('Khi dựng: lưu việc đang mở, mỗi lúc một việc nặng, Blender chạy với --gpu-backend opengl, thử một khung trước.')
    return out


def bang_md(ngay, ch, pm, do, ut, kl, ly, thong_bao):
    L = [f'# Bảng ước tính của máy này ({ngay})', '',
         'Kết quả skill dscons-kiem-may. Số giờ là ước tính từ số đo trên máy này, không phải lời hứa: mô hình lớn hơn, '
         'cảnh nhiều hiệu ứng hơn thì lâu hơn. Đổi máy, đổi bản phần mềm thì kiểm lại.', '', '## Cấu hình', '']
    for g in ch.get('gpu', []):
        v = f'{g["vram_gb"]} GB ({g["vram_tu"]})' if g.get('vram_gb') is not None else 'chưa rõ bộ nhớ'
        L.append(f'- Card đồ họa: {g["ten"]}, {v}')
    for c in ch.get('cpu', []):
        L.append(f'- CPU: {c["ten"]}, {c.get("nhan")} nhân, {c.get("luong")} luồng')
    L.append(f'- RAM: {ch.get("ram_gb") if ch.get("ram_gb") is not None else "chưa đọc được"} GB')
    for d in ch.get('o_dia', []):
        L.append(f'- Ổ {d["o"]} còn trống {d["trong_gb"]} GB trên {d["tong_gb"]} GB')
    if ch.get('ghi_chu'):
        L.append(f'- {ch["ghi_chu"]}')
    L += ['', '## Phần mềm', '', '| Phần mềm | Có chưa | Ghi chú |', '|---|---|---|']
    L += [f'| {t} | {"Có" if ok else "Chưa"} | {info} |' for t, ok, info in pm]
    L += ['', '## Số đo', '']
    if do:
        L.append(f'- Blender {do.get("blender", "")}, cảnh đo: {do.get("nguon_canh")} ({do.get("so_doi_tuong")} đối tượng)')
        e = ut.get('eevee')
        if e:
            L.append(f'- EEVEE {e["res"][0]}x{e["res"][1]}: khung đầu {e["khung_dau"]} giây (còn chuẩn bị, không tính), '
                     f'các khung sau {e["giay_moi_khung"]} giây mỗi khung')
        c = ut.get('cycles')
        if c:
            L.append(f'- Cycles {c["res"][0]}x{c["res"][1]}, {c["samples"]} mẫu, {c["thiet_bi"]}: {c["giay_do"]} giây')
    else:
        L.append(f'- Chưa đo. {thong_bao}'.rstrip())
    L += ['', '## Máy hợp dạng nào', '', '| Dạng việc | Mức | Vì sao |', '|---|---|---|']
    L += [f'| {d} | {m} | {l} |' for d, m, l in kl]
    L += ['', '## Bảng ước tính', '', '| Việc | Số đã đo trên máy | Nhân với | Thời gian ước |', '|---|---|---|---|']
    e, c = ut.get('eevee'), ut.get('cycles')
    L.append('| Video three.js, một phút | chưa đo | số đoạn 10 giây | chưa đo |')
    L.append(f'| Video EEVEE, một phút | {e["giay_moi_khung"]} giây mỗi khung | {FPS * 60} khung | {gio(e["phut_phim_giay"])} |'
             if e else '| Video EEVEE, một phút | chưa đo | 1800 khung | chưa đo |')
    L.append(f'| Một ảnh Cycles Full HD, {POSTER_SAMPLES} mẫu | {c["giay_do"]} giây (khung nhỏ) | theo số điểm ảnh và số mẫu | '
             f'{gio(c["anh_full_hd_giay"])} (ước thô) |' if c else '| Một ảnh Cycles | chưa đo | số ảnh | chưa đo |')
    L.append('| Sửa theo góp ý | thời gian lần sửa trước | số lần sửa dự kiến | anh chị điền |')
    L += ['', '## Lưu ý', ''] + [f'- {x}' for x in ly] + ['']
    return '\n'.join(L)


def main(argv=None):
    utf8_out()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--khong-do', action='store_true', help='không mở Blender, chỉ đọc cấu hình và phần mềm')
    ap.add_argument('--glb', help='model-color.glb để đo (mặc định: tệp mới nhất trong dự án, không có thì cảnh tối thiểu)')
    ap.add_argument('--out', help='thư mục ghi bảng (mặc định: "02 SAN PHAM" của dự án)')
    ap.add_argument('--res', default='1920x1080')
    ap.add_argument('--khung', type=int, default=4)
    ap.add_argument('--khong-cycles', action='store_true')
    ap.add_argument('--timeout', type=int, default=1800, help='giây tối đa cho Blender (mặc định 1800)')
    a = ap.parse_args(argv)
    if a.glb and not os.path.isfile(a.glb):
        ap.error(f'không thấy tệp {a.glb}')
    if a.khung < 2 or a.khung > 12:
        ap.error('--khung từ 2 đến 12')

    goc = tim_goc(os.getcwd())
    out_dir = a.out or (os.path.join(goc, '02 SAN PHAM') if goc else os.getcwd())
    cm = nap_check_machine()
    if not cm:
        print('! Không thấy skill edit-video cạnh skill này: phần mềm dò đơn giản, không dò được giọng VieNeu.')
    print('1/3 Đọc cấu hình máy...', flush=True)
    ch = doc_cau_hinh()
    print('2/3 Xem phần mềm (chỉ xem, không cài)...', flush=True)
    pm = kiem_phan_mem(cm)
    for t, ok, info in pm:
        print(f'  {"✓" if ok else "✗"} {t}: {info}')
    do, thong_bao = None, ''
    bl = cm.blender() if cm else (os.environ.get('BLENDER') or shutil.which('blender'))
    if a.khong_do:
        thong_bao = 'Đã bỏ qua phần đo (--khong-do).'
    elif not bl:
        thong_bao = 'Chưa có Blender nên chưa đo được.'
    elif blender_dang_chay():
        thong_bao = 'Đang có Blender khác chạy: mỗi lúc một việc nặng, chờ nó xong rồi kiểm lại.'
    else:
        glb = a.glb or tim_glb(goc)
        print(f'3/3 Dựng thử để đo ({"mô hình " + glb if glb else "cảnh tối thiểu"}), mỗi lúc một việc nặng...', flush=True)
        do, thong_bao = do_bang_blender(bl, glb, a.res, a.khung, not a.khong_cycles, a.timeout)
    if thong_bao:
        print('  ' + thong_bao)
    ut = uoc_tinh(do)
    kl = ket_luan(ch, pm, ut)
    ly = luu_y(ch, pm, goc)
    ngay = datetime.datetime.now().strftime('%d/%m/%Y %H:%M')
    os.makedirs(out_dir, exist_ok=True)
    md = os.path.join(out_dir, 'bang-uoc-tinh-may.md')
    with open(md, 'w', encoding='utf-8', newline='\n') as f:
        f.write(bang_md(ngay, ch, pm, do, ut, kl, ly, thong_bao))
    with open(os.path.join(out_dir, 'kiem-may.json'), 'w', encoding='utf-8') as f:
        json.dump({'ngay': ngay, 'cau_hinh': ch, 'phan_mem': [list(x) for x in pm], 'do': do, 'uoc_tinh': ut,
                   'ket_luan': [list(x) for x in kl], 'luu_y': ly}, f, ensure_ascii=False, indent=2)
    print('\nMáy hợp dạng nào:')
    for d, m, l in kl:
        print(f'  {m:9} {d}: {l}')
    print(f'\n✓ Đã ghi {md}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
