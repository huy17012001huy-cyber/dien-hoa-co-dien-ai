"""Serve a 3D model page folder on this computer (and, with --dien-thoai, to phones on the same Wi-Fi):

    python mo_trang.py "<02 SAN PHAM/TRANG 3D>/<ten trang>" [--cong 8765] [--dien-thoai]

Python's own server, with the content types a module page needs set explicitly (some Windows machines map .js to
text/plain, which stops the page). Nothing leaves the local network. Ctrl+C stops it.
"""
import argparse, functools, http.server, os, socket, sys

TYPES = {'.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary',
         '.svg': 'image/svg+xml', '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.png': 'image/png'}


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **TYPES}

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def log_message(self, *a):
        pass


def lan_addresses():
    """IPv4 addresses of this computer on the local network (for the phone)."""
    out = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))   # no packet is sent: only picks the outgoing interface
        out.add(s.getsockname()[0]); s.close()
    except OSError:
        pass
    try:
        out.update(a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    except OSError:
        pass
    return sorted(a for a in out if not a.startswith('127.'))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('thu_muc')
    ap.add_argument('--cong', type=int, default=8765)
    ap.add_argument('--dien-thoai', action='store_true', help='mở cho điện thoại cùng mạng Wi-Fi')
    a = ap.parse_args(argv)
    root = os.path.abspath(a.thu_muc)
    if not os.path.isfile(os.path.join(root, 'index.html')):
        sys.exit(f'không thấy index.html trong {root}: chạy chuan_bi.py trước')
    host = '0.0.0.0' if a.dien_thoai else '127.0.0.1'
    try:
        srv = http.server.ThreadingHTTPServer((host, a.cong), functools.partial(Handler, directory=root))
    except OSError as e:
        sys.exit(f'cổng {a.cong} đang bận ({e}): đóng cửa sổ đang mở trang cũ, hoặc chọn --cong khác')
    print(f'Mở trên máy này: http://127.0.0.1:{a.cong}/', flush=True)
    if a.dien_thoai:
        for ip in lan_addresses():
            print(f'Mở trên điện thoại (cùng Wi-Fi): http://{ip}:{a.cong}/', flush=True)
        print('Windows hỏi tường lửa thì chọn cho phép trong mạng riêng (Private).', flush=True)
    print('Dừng: Ctrl+C', flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
