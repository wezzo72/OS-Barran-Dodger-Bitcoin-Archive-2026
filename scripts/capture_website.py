#!/usr/bin/env python3
"""Non-destructive snapshot of publicly reachable pages and linked assets on one site."""
import csv
import hashlib
import html.parser
import json
import pathlib
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

BASE = "https://gods-witness-remains.grok.me/"
HOST = urllib.parse.urlparse(BASE).hostname
ROOT = pathlib.Path("website")
PAGES = ROOT / "snapshots"
ASSETS = ROOT / "assets"
PAGES.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)
MAX_PAGES = 2500
MAX_BYTES = 50 * 1024 * 1024
HEADERS = {"User-Agent": "TheWitnessRemainsPreservation/1.0 (+public archival snapshot)"}

class Links(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ("href", "src", "data-src"):
            value = attrs.get(key)
            if value:
                self.links.append(value.strip())

def normalise(url):
    p = urllib.parse.urlsplit(urllib.parse.urldefrag(url)[0])
    if p.scheme not in ("http", "https") or p.hostname != HOST:
        return None
    path = p.path or "/"
    return urllib.parse.urlunsplit((p.scheme, p.netloc, path, p.query, ""))

def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=45) as response:
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("response exceeds 50 MiB capture limit")
        final_url = response.geturl()
        content_type = response.headers.get("Content-Type", "")
        return data, final_url, content_type

def main():
    started = datetime.now(timezone.utc).isoformat()
    queue = [BASE]
    seen = set()
    rows = []
    errors = []
    asset_seen = set()
    while queue and len(seen) < MAX_PAGES:
        url = normalise(queue.pop(0))
        if not url or url in seen:
            continue
        seen.add(url)
        try:
            data, final_url, content_type = fetch(url)
            final = normalise(final_url)
            if not final:
                raise ValueError("redirected outside the original website host")
            digest = hashlib.sha256(data).hexdigest()
            is_html = "text/html" in content_type.lower() or data.lstrip().lower().startswith((b"<!doctype html", b"<html"))
            ext = ".html" if is_html else (pathlib.Path(urllib.parse.urlparse(final).path).suffix or ".bin")
            folder = PAGES if is_html else ASSETS
            name = digest + ext
            target = folder / name
            if not target.exists():
                target.write_bytes(data)
            title = ""
            discovered = []
            if is_html:
                parser = Links()
                text = data.decode("utf-8", errors="replace")
                parser.feed(text)
                discovered = parser.links
                import re
                m = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
                if m:
                    title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip()
                for link in discovered:
                    absolute = urllib.parse.urljoin(final, link)
                    clean = normalise(absolute)
                    if clean and clean not in seen:
                        queue.append(clean)
                    elif absolute.lower().split("?", 1)[0].endswith((".pdf", ".epub", ".txt", ".md", ".doc", ".docx", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".css", ".js")):
                        # Linked assets are captured once, separately from the page queue.
                        asset_url = normalise(absolute)
                        if asset_url and asset_url not in asset_seen:
                            asset_seen.add(asset_url)
                            try:
                                adata, afinal, act = fetch(asset_url)
                                ahash = hashlib.sha256(adata).hexdigest()
                                suffix = pathlib.Path(urllib.parse.urlparse(afinal).path).suffix or ".bin"
                                apath = ASSETS / (ahash + suffix)
                                if not apath.exists():
                                    apath.write_bytes(adata)
                                rows.append({"record_type":"asset","url":asset_url,"final_url":afinal,"title":"","content_type":act,"size_bytes":len(adata),"sha256":ahash,"snapshot_path":str(apath),"captured_utc":datetime.now(timezone.utc).isoformat(),"status":"captured"})
                            except Exception as asset_exc:
                                errors.append({"url":asset_url,"error":f"asset: {type(asset_exc).__name__}: {asset_exc}"})
            rows.append({"record_type":"page" if is_html else "resource","url":url,"final_url":final,"title":title,"content_type":content_type,"size_bytes":len(data),"sha256":digest,"snapshot_path":str(target),"captured_utc":datetime.now(timezone.utc).isoformat(),"status":"captured"})
            time.sleep(0.15)
        except Exception as exc:
            errors.append({"url":url,"error":f"{type(exc).__name__}: {exc}"})

    # Read sitemap and robots declarations as discovery hints; do not claim they are exhaustive.
    for special in (urllib.parse.urljoin(BASE, "robots.txt"), urllib.parse.urljoin(BASE, "sitemap.xml")):
        try:
            data, final, ctype = fetch(special)
            (ROOT / ( "robots.txt" if special.endswith("robots.txt") else "sitemap.xml")).write_bytes(data)
            if special.endswith("sitemap.xml"):
                import re
                for loc in re.findall(rb"<loc>(.*?)</loc>", data, re.I | re.S):
                    candidate = normalise(loc.decode("utf-8", errors="ignore").strip())
                    if candidate and candidate not in seen:
                        queue.append(candidate)
        except Exception as exc:
            errors.append({"url":special,"error":f"discovery hint unavailable: {type(exc).__name__}: {exc}"})

    # Process sitemap-discovered pages within the same hard cap.
    while queue and len(seen) < MAX_PAGES:
        url = normalise(queue.pop(0))
        if not url or url in seen:
            continue
        seen.add(url)
        try:
            data, final_url, content_type = fetch(url)
            final = normalise(final_url)
            if not final:
                raise ValueError("redirected outside the original website host")
            digest = hashlib.sha256(data).hexdigest()
            is_html = "text/html" in content_type.lower() or data.lstrip().lower().startswith((b"<!doctype html", b"<html"))
            ext = ".html" if is_html else (pathlib.Path(urllib.parse.urlparse(final).path).suffix or ".bin")
            target = (PAGES if is_html else ASSETS) / (digest + ext)
            if not target.exists():
                target.write_bytes(data)
            title = ""
            if is_html:
                text = data.decode("utf-8", errors="replace")
                import re
                m = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
                if m:
                    title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip()
                parser = Links()
                parser.feed(text)
                for link in parser.links:
                    candidate = normalise(urllib.parse.urljoin(final, link))
                    if candidate and candidate not in seen:
                        queue.append(candidate)
            rows.append({"record_type":"page" if is_html else "resource","url":url,"final_url":final,"title":title,"content_type":content_type,"size_bytes":len(data),"sha256":digest,"snapshot_path":str(target),"captured_utc":datetime.now(timezone.utc).isoformat(),"status":"captured"})
        except Exception as exc:
            errors.append({"url":url,"error":f"{type(exc).__name__}: {exc}"})

    register = ROOT / "WEBSITE_PRESERVATION_REGISTER.jsonl"
    register.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows),encoding="utf-8")
    fields = ["record_type","url","final_url","title","content_type","size_bytes","sha256","snapshot_path","captured_utc","status"]
    with (ROOT / "WEBSITE_PRESERVATION_REGISTER.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    (ROOT / "CAPTURE_ERRORS.json").write_text(json.dumps({"started_utc":started,"finished_utc":datetime.now(timezone.utc).isoformat(),"pages_or_resources_recorded":len(rows),"unique_urls_attempted":len(seen),"errors":errors,"page_limit":MAX_PAGES,"per_resource_limit_bytes":MAX_BYTES},indent=2),encoding="utf-8")
    print(f"Website capture: {len(rows)} records; {len(seen)} URLs attempted; {len(errors)} exceptions. Snapshots are content-addressed by SHA-256.")
if __name__ == "__main__":
    main()
