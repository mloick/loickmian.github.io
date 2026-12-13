"""Wrap each page fragment in src/ into a full HTML file for GitHub Pages.

Every CSS and JS file gets a content hash (?v=...) so browsers fetch the new
version right after a deploy instead of keeping a cached copy. Modules imported
from main.js are versioned through the import map.
"""
import hashlib
import json
import re
from pathlib import Path

root = Path(__file__).parent
PAGES = {"page.html": "index.html"}


def ver(rel):
    return hashlib.sha1((root / rel).read_bytes()).hexdigest()[:8]


for src, dst in PAGES.items():
    head, body = (root / "src" / src).read_text().split("<!--/head-->", 1)
    html = head + "<!--/head-->" + body
    html = html.replace('href="css/style.css"', f'href="css/style.css?v={ver("css/style.css")}"')
    html = html.replace('src="js/main.js"', f'src="js/main.js?v={ver("js/main.js")}"')

    def add_modules(m):
        imap = json.loads(m.group(1))
        for js in sorted((root / "js").glob("*.js")):
            rel = f"./js/{js.name}"
            imap["imports"][rel] = f"{rel}?v={ver('js/' + js.name)}"
        return '<script type="importmap">' + json.dumps(imap, separators=(",", ":")) + "</script>"

    html = re.sub(r'<script type="importmap">(.*?)</script>', add_modules, html, count=1, flags=re.S)
    head, body = html.split("<!--/head-->", 1)
    out = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{head.strip()}
</head>
<body>
{body.strip()}
</body>
</html>
"""
    (root / dst).write_text(out)
    print(dst, "written,", len(out), "bytes")
