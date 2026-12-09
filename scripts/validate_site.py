#!/usr/bin/env python3
"""Validate static portfolio pages and internal links; no third-party dependencies."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import sys
ROOT = Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.errors = set(), [], []
        self.h1 = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1": self.h1 += 1
        if "id" in a:
            if a["id"] in self.ids: self.errors.append("duplicate id " + a["id"])
            self.ids.add(a["id"])
        for attr in ("href", "src"):
            if attr in a: self.links.append(a[attr])
pages = {}
for path in sorted(ROOT.glob("*.html")):
    p = Page()
    p.feed(path.read_text(encoding="utf-8"))
    p.close()
    pages[path.resolve()] = p
errors = []
for path, page in pages.items():
    errors.extend(f"{path.name}: {e}" for e in page.errors)
    if page.h1 != 1: errors.append(f"{path.name}: expected one h1")
    for link in page.links:
        u = urlsplit(link)
        if u.scheme or u.netloc:
            if u.scheme != "https": errors.append(f"{path.name}: non-HTTPS external URL")
            continue
        target = (path.parent / unquote(u.path)).resolve() if u.path else path
        if not target.is_relative_to(ROOT) or not target.is_file():
            errors.append(f"{path.name}: missing local file {link}")
        elif u.fragment and target in pages and unquote(u.fragment) not in pages[target].ids:
            errors.append(f"{path.name}: missing anchor {link}")
if not pages: errors.append("No HTML pages")
for err in errors: print(err, file=sys.stderr)
print(f"Static validation: {len(pages)} pages, {sum(len(p.links) for p in pages.values())} links/assets, {len(errors)} errors")
sys.exit(bool(errors))
