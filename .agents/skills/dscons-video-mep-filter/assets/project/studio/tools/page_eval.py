"""Load a video page in headless Edge/Chrome (as render_page.py does) and print the JSON value of a JavaScript expression.

    python page_eval.py tl11-wide.html "window.PLAN_REPORT"
    python page_eval.py tl11-wide.html "window.AUDIT([10, 20, 30])"
    python page_eval.py tl11-wide.html "window.FX_CALLOUTS"

The expression runs after the page set window.READY; `await` works. Exit code 0 when it ran.
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# render_page.py comes with the editor skill when the project keeps no copy of its own beside this script
from skills_dir import edit_video  # noqa: E402
sys.path.append(edit_video())
import render_page as rp  # noqa: E402


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    page_file, expr = sys.argv[1], sys.argv[2]
    folder = os.path.dirname(os.path.abspath(page_file)) if os.path.dirname(page_file) else os.getcwd()
    httpd, port = rp.serve(folder)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        t0 = time.time()
        browser, page = rp.open_page(pw, f'http://127.0.0.1:{port}/{os.path.basename(page_file)}?render=1', (1920, 1080))
        print(f'page ready in {time.time() - t0:.1f}s', file=sys.stderr)
        t0 = time.time()
        value = page.evaluate(f'async () => ({expr})')
        print(f'expression took {time.time() - t0:.1f}s', file=sys.stderr)
        print(json.dumps(value, ensure_ascii=False, indent=1))
        browser.close()
    httpd.shutdown()


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr):   # ✓, ✗, Vietnamese and paths on any console code page, piped or not
        getattr(_s, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')
    main()
