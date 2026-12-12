"""Write the eight small render pages of the long video set: each genre (video/l1.js .. l4.js, with its l*.css) in 16:9
and 9:16. The page only names the frame; everything else lives in the module.

    python long_pages.py
"""
import os

VIDEO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'video')
TITLES = {'l1': 'Phim dựng hình', 'l2': 'Teaser nhịp', 'l3': 'Chữ động', 'l4': 'Tiến độ 9 ngày'}
PAGE = """<!doctype html>
<html lang="vi" data-format="{fmt}"{extra}>
<head>
<meta charset="utf-8">
<title>{title}</title>
<link rel="stylesheet" href="long-base.css">
<link rel="stylesheet" href="{name}.css">
<script>window.READY = false;</script>
</head>
<body>
<script type="module" src="{name}.js"></script>
</body>
</html>
"""
# the 60 s showcase is 16:9 only: three.js as before, three.js realistic, and its texts alone for Blender frames
PAGES = [(n, f, f, '') for n in TITLES for f in ('wide', 'tall')] + [
    ('l5', 'wide', 'wide', ''), ('l5', 'real', 'wide', ' data-look="real"'), ('l5', 'overlay', 'wide', ' data-layer="overlay"'), ('l5', 'lines', 'wide', ' data-layer="lines"'),
    ('fxdemo', 'wide', 'wide', ''), ('fxdemo', 'real', 'wide', ' data-look="real"'), ('fxdemo', 'lines', 'wide', ' data-layer="lines"')]
TITLES['l5'] = 'Phim trình diễn'
TITLES['fxdemo'] = 'Thư viện hiệu ứng'

for name, page, fmt, extra in PAGES:
    with open(os.path.join(VIDEO, f'{name}-{page}.html'), 'w', encoding='utf-8') as f:
        f.write(PAGE.format(fmt=fmt, name=name, title=TITLES[name], extra=extra))
