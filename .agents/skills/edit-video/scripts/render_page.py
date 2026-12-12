"""Render an HTML/JS scene page to a video, a transparent layer, stills or a data file, with headless Edge or Chrome
(Playwright) and ffmpeg. No account, no network: the page's own folder is served on localhost.

    python render_page.py <page.html> --out video.mp4 [--from s] [--to s] [--fps 30] [--workers 1-8] [--crf 15] [--speed 1.12]
    --speed k plays the page k times faster: output frame j shows the page at the source frame round(j*k), the one another
    renderer (Blender) draws for the same j, so a layer rendered with --speed lines up with frames chosen the same way.
    python render_page.py <page.html> --out layer.mov --transparent            (ProRes 4444 with alpha)
    python render_page.py <page.html> --stills 3,11.5,40 --out-dir stills      (one JPEG per time)
    python render_page.py <page.html> --data TRACK --out track.json            (a window value as JSON)

Page contract (the same one scene-color.js follows): the page sets window.READY = true once loaded, window.DURATION
(seconds), window.SIZE ('1920x1080') and window.renderFrame(t), which draws time t synchronously. window.LAYOUT, when
set, lists text boxes off the safe area or overlapping (printed as a warning). The page is opened with ?render=1.
"""
import argparse, functools, http.server, json, math, os, shutil, socket, subprocess, sys, tempfile, threading
from concurrent.futures import ProcessPoolExecutor


def parse_size(s):
    w, h = str(s).lower().split('x')
    return int(w), int(h)


def split_frames(first, last, parts):
    """Contiguous [a, b) frame ranges, one per worker, as even as possible."""
    n = last - first
    parts = max(1, min(parts, n))
    edges = [first + round(n * i / parts) for i in range(parts + 1)]
    return [(a, b) for a, b in zip(edges, edges[1:]) if b > a]


def serve(folder):
    """Serve `folder` on a free localhost port in a daemon thread; ES modules and fetch() need http, not file://."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=folder)
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def open_page(pw, url, size):
    """Edge first (installed on every Windows), then Chrome, then Playwright's own Chromium. GPU flags keep WebGL fast."""
    args = ['--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-angle=default', '--hide-scrollbars']
    last = None
    for channel in ('msedge', 'chrome', None):
        try:
            browser = pw.chromium.launch(channel=channel, headless=True, args=args) if channel else pw.chromium.launch(headless=True, args=args)
            break
        except Exception as e:   # this channel is not installed here
            last = e
    else:
        sys.exit(f'no browser for Playwright: {last}\nInstall Edge or Chrome, or run: python -m playwright install chromium')
    page = browser.new_page(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=1)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    try:
        page.wait_for_function('window.READY === true', timeout=300_000)
    except Exception:
        sys.exit('page never set window.READY' + (f'; page errors:\n' + '\n'.join(errors[:5]) if errors else
                 ' (no page error: with several workers a small graphics card can run out of memory loading the model; try --workers 1)'))
    return browser, page


def frame_png(page, t, transparent):
    page.evaluate('async (t) => { window.renderFrame(t); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); }', t)
    return page.screenshot(type='png', omit_background=transparent, full_page=False)


def encoder(transparent, crf):
    if transparent:
        return ['-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-alpha_bits', '16']
    return ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p']


def render_range(url, size, fps, a, b, out, transparent, crf, speed=1.0):
    """One worker: frames [a, b) piped as PNG into ffmpeg."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = open_page(pw, url, size)
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(fps), '-c:v', 'png', '-i', '-',
                               *encoder(transparent, crf), '-r', str(fps), out], stdin=subprocess.PIPE)
        for i in range(a, b):
            ff.stdin.write(frame_png(page, round(i * speed) / fps, transparent))
        ff.stdin.close()
        ff.wait()
        browser.close()
    if ff.returncode:
        raise RuntimeError(f'ffmpeg failed on frames {a}-{b}')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('page')
    ap.add_argument('--out')
    ap.add_argument('--size')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--from', dest='t0', type=float, default=0)
    ap.add_argument('--to', dest='t1', type=float)
    ap.add_argument('--duration', type=float)
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--crf', type=int, default=15)
    ap.add_argument('--transparent', action='store_true')
    ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--stills')
    ap.add_argument('--out-dir', default='stills')
    ap.add_argument('--data')
    a = ap.parse_args()

    page_path = os.path.abspath(a.page)
    httpd, port = serve(os.path.dirname(page_path))
    url = f'http://127.0.0.1:{port}/{os.path.basename(page_path)}?render=1'
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = open_page(pw, url, parse_size(a.size or '1920x1080'))
        info = page.evaluate('({ size: window.SIZE, duration: window.DURATION, layout: window.LAYOUT || [] })')
        size = parse_size(a.size or info['size'] or '1920x1080')
        if size != (page.viewport_size['width'], page.viewport_size['height']):
            page.set_viewport_size({'width': size[0], 'height': size[1]})
        if info['layout']:
            print(f'! layout: {len(info["layout"])} text box(es) off the safe area or overlapping, e.g. {info["layout"][:3]}')
        if a.data:
            value = page.evaluate(f'window[{json.dumps(a.data)}]')
            if value is None:
                sys.exit(f'window.{a.data} is not set on this page')
            json.dump(value, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False)
            print(f'✓ {a.out} · window.{a.data}')
            return
        if a.stills:
            os.makedirs(a.out_dir, exist_ok=True)
            for t in (float(x) for x in a.stills.split(',')):
                png = frame_png(page, t, False)
                out = os.path.join(a.out_dir, f'still-{t:07.2f}s.jpg')
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'png_pipe', '-i', '-', '-q:v', '2', out], input=png, check=True)
                print(f'  {t:6.2f}s  {out}')
            return
        browser.close()

    duration = a.duration or info['duration']
    if not duration:
        sys.exit('no duration: the page sets no window.DURATION and --duration was not given')
    t1 = min(a.t1 if a.t1 is not None else duration, duration)
    first, last = round(a.t0 * a.fps / a.speed), int(t1 * a.fps / a.speed)
    out = a.out or os.path.splitext(page_path)[0] + ('.mov' if a.transparent else '.mp4')
    work = tempfile.mkdtemp(prefix='render-')
    ext = '.mov' if a.transparent else '.mp4'
    jobs = [(url, size, a.fps, x, y, os.path.join(work, f'part{k:02d}{ext}'), a.transparent, a.crf, a.speed)
            for k, (x, y) in enumerate(split_frames(first, last, a.workers))]
    with ProcessPoolExecutor(len(jobs)) as pool:
        parts = list(pool.map(render_range, *zip(*jobs)))
    lst = os.path.join(work, 'parts.txt')
    open(lst, 'w', encoding='utf-8').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)
    shutil.rmtree(work, ignore_errors=True)
    httpd.shutdown()
    frames = last - first
    print(f'✓ {out} · {size[0]}x{size[1]} · {a.fps} fps · {frames} frames ({frames / a.fps:.1f} s)' + (' · alpha (ProRes 4444)' if a.transparent else ''))


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
