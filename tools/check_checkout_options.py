#!/usr/bin/env python3
"""Run before pushing: the colors and sizes the shop pages offer must be the ones the
checkout server accepts (api/create-checkout.js refuses anything else), and the outside
analytics script must carry the same fingerprint on every page. Exits non-zero on any gap."""
import glob
import re
import sys

problems = []

page = open('script.js', encoding='utf-8').read()
m = re.search(r"const colorOptions = \[(.*?)\];", page, re.S)
page_colors = re.findall(r"label: '([^']+)'", m.group(1)) if m else []
server = open('api/create-checkout.js', encoding='utf-8').read()
m = re.search(r"const COLORS = \[(.*?)\];", server, re.S)
server_colors = re.findall(r"'([^']+)'", m.group(1)) if m else []
if not page_colors or not server_colors:
    problems.append('could not read the color list from script.js or api/create-checkout.js')
elif sorted(page_colors) != sorted(server_colors):
    problems.append(f'colors differ: page only {sorted(set(page_colors) - set(server_colors))}, '
                    f'server only {sorted(set(server_colors) - set(page_colors))}')

sized = 0
for path in sorted(glob.glob('*.html')):
    html = open(path, encoding='utf-8').read()
    pills = re.findall(r'<button\b[^>]*\bdata-size-label="([^"]+)"[^>]*\bdata-price-id="([^"]+)"', html, re.S)
    if not pills:
        continue
    sized += 1
    pid = re.search(r'class="add-to-cart"[^>]*data-product-id="([^"]+)"', html)
    entry = re.search(r"'%s':\s*\{.*?sizes:\s*\{([^}]*)\}" % re.escape(pid.group(1)), server, re.S) if pid else None
    if not entry:
        problems.append(f'{path}: offers sizes but the server has no sizes for {pid.group(1) if pid else "its product"}')
        continue
    server_sizes = dict(re.findall(r"(\w+):\s*'(price_[^']+)'", entry.group(1)))
    if dict(pills) != server_sizes:
        problems.append(f'{path}: sizes differ: page {dict(pills)}, server {server_sizes}')
server_sized = len(re.findall(r"sizes:\s*\{", server))
if server_sized != sized:
    problems.append(f'server lists sizes for {server_sized} product(s), pages offer sizes on {sized}')

tags = {}
for path in sorted(glob.glob('*.html') + glob.glob('archive/*.html')):
    for tag in re.findall(r'<script[^>]*cdn\.amplitude\.com[^>]*>', open(path, encoding='utf-8').read()):
        tags.setdefault(tag, []).append(path)
        if 'integrity="sha384-' not in tag or 'crossorigin="anonymous"' not in tag:
            problems.append(f'{path}: analytics script has no fingerprint check')
if len(tags) > 1:
    problems.append(f'analytics script tag differs between pages: {len(tags)} variants')
for path in sorted(glob.glob('*.html') + glob.glob('archive/*.html')):
    # Stripe's own script is the one exception: Stripe does not allow a fingerprint on it or a copy of it.
    if re.search(r'<script[^>]+src="https?://(?!cdn\.amplitude\.com/|js\.stripe\.com/v3/")', open(path, encoding='utf-8').read()):
        problems.append(f'{path}: loads a script from another site without a fingerprint check')
    if 'cdn.jsdelivr.net' in open(path, encoding='utf-8').read():
        problems.append(f'{path}: still loads from cdn.jsdelivr.net')

if problems:
    sys.exit('\n'.join(problems))
print(f'checkout options match: {len(page_colors)} colors, {sized} page(s) with sizes; '
      f'analytics fingerprint on {sum(len(v) for v in tags.values())} pages')
