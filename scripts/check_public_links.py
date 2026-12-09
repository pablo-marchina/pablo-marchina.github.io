#!/usr/bin/env python3
"""Bounded public-link checks. No authentication, no private services, no writes."""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urldefrag
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"github.com", "pablo-marchina.github.io", "inteliacademyclub.github.io"}
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()
    def handle_starttag(self, tag, attrs):
        for k, value in attrs:
            if k == "href" and value and urlsplit(value).scheme == "https" and urlsplit(value).hostname in ALLOWED:
                self.urls.add(urldefrag(value)[0])

parser = Links()
for file in sorted(ROOT.glob("*.html")):
    parser.feed(file.read_text(encoding="utf-8"))

def check(url):
    try:
        request = Request(url, headers={"User-Agent": "PortfolioIntegrity/1.0"}, method="HEAD")
        with urlopen(request, timeout=12) as response:
            return {"url": url, "status": response.status, "classification": "ok"}
    except HTTPError as exc:
        # 401/403/405/429 cannot establish that a link is broken.
        return {"url": url, "status": exc.code, "classification": "broken_candidate" if exc.code in (404, 410) else "inconclusive"}
    except (URLError, TimeoutError, OSError) as exc:
        return {"url": url, "classification": "inconclusive", "error": type(exc).__name__}

urls = sorted(parser.urls)
if len(urls) > 160:
    raise SystemExit("Link budget exceeded; review the allowlist.")
with ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(check, urls))
report = {"checked": len(results), "results": results}
Path("public-link-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"checked":len(results),"broken_candidates":sum(r["classification"]=="broken_candidate" for r in results),"inconclusive":sum(r["classification"]=="inconclusive" for r in results)}))
# A single HTTP response is not proof of a permanent broken link; preserve report.
