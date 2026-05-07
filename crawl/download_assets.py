#!/usr/bin/env python3
"""
Walk all crawled HTML pages, extract every asset URL we still need,
download missing ones into the Jekyll site at /home/user/mlcweb/.
Mirrors the original URL path structure (e.g. /wp-content/uploads/.../foo.jpg).
"""
import os
import re
import sys
import time
import urllib.parse as up
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent
SITE = ROOT.parent  # /home/user/mlcweb
RAW = ROOT / "raw"

UA = "Mozilla/5.0 (compatible; MLCommonsMirror/1.0; Jekyll conversion)"
ALLOWED_HOSTS = {"mlcommons.org", "www.mlcommons.org"}

session = requests.Session()
session.headers.update({"User-Agent": UA, "Accept-Encoding": "gzip, deflate"})


def normalize_url(url: str, base: str = None) -> str:
    if base:
        url = up.urljoin(base, url)
    p = up.urlparse(url)
    netloc = p.netloc.lower()
    if netloc == "www.mlcommons.org":
        netloc = "mlcommons.org"
    return up.urlunparse((p.scheme, netloc, p.path, "", p.query, ""))


def is_asset_url(url: str) -> bool:
    p = up.urlparse(url)
    if p.scheme not in ("http", "https"):
        return False
    if p.netloc not in ALLOWED_HOSTS:
        return False
    if not p.path or p.path == "/":
        return False
    # Skip pages
    if any(p.path.startswith(pre) for pre in ("/wp-json", "/wp-admin", "/wp-login", "/feed", "/xmlrpc.php", "/wp-content/blogs.dir/")):
        return False
    # We want anything under wp-content/uploads, wp-content/themes, wp-content/plugins, wp-includes
    if any(p.path.startswith(pre) for pre in ("/wp-content/", "/wp-includes/")):
        return True
    # Other static-looking paths
    ext = os.path.splitext(p.path)[1].lower()
    if ext in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico", ".pdf", ".css", ".js", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".mp4", ".webm", ".mp3"}:
        return True
    return False


def url_to_local(url: str) -> Path:
    p = up.urlparse(url)
    path = p.path.lstrip("/")
    return SITE / path


def collect_assets() -> set:
    assets = set()
    for html_file in RAW.rglob("index.html"):
        try:
            with open(html_file, "rb") as fh:
                soup = BeautifulSoup(fh.read(), "lxml")
        except Exception as e:
            print(f"!! parse failed for {html_file}: {e}", file=sys.stderr)
            continue
        base = "https://mlcommons.org/"
        # Standard tags
        for tag, attr in [("img", "src"), ("link", "href"), ("script", "src"),
                          ("source", "src"), ("video", "src"), ("audio", "src"),
                          ("a", "href")]:
            for el in soup.find_all(tag):
                v = el.get(attr)
                if not v:
                    continue
                absu = normalize_url(v, base)
                if is_asset_url(absu):
                    assets.add(absu)
        # srcset
        for el in soup.find_all(["img", "source"]):
            ss = el.get("srcset")
            if ss:
                for part in ss.split(","):
                    u = part.strip().split(" ")[0]
                    if u:
                        absu = normalize_url(u, base)
                        if is_asset_url(absu):
                            assets.add(absu)
        # data-* attrs
        for el in soup.find_all(True):
            for k, v in list(el.attrs.items()):
                if k in ("data-src", "data-lazy-src", "data-original",
                         "data-poster", "data-bg", "data-background"):
                    absu = normalize_url(v, base)
                    if is_asset_url(absu):
                        assets.add(absu)
        # style="background-image: url(...)"
        for el in soup.find_all(style=True):
            for m in re.finditer(r"url\(['\"]?([^)'\"]+)['\"]?\)", el["style"]):
                absu = normalize_url(m.group(1), base)
                if is_asset_url(absu):
                    assets.add(absu)
        # Inline <style> blocks
        for st in soup.find_all("style"):
            if st.string:
                for m in re.finditer(r"url\(['\"]?([^)'\"]+)['\"]?\)", st.string):
                    absu = normalize_url(m.group(1), base)
                    if is_asset_url(absu):
                        assets.add(absu)
    return assets


def fetch_one(url: str) -> str:
    local = url_to_local(url)
    if local.exists() and local.stat().st_size > 0:
        return f"skip {url}"
    local.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = session.get(url, timeout=30, allow_redirects=True)
        if r.status_code >= 400:
            return f"HTTP {r.status_code} {url}"
        with open(local, "wb") as fh:
            fh.write(r.content)
        return f"ok {url} ({len(r.content)} bytes)"
    except Exception as e:
        return f"ERR {url}: {e}"


def parse_css_for_more(initial: set) -> set:
    """After downloading CSS, parse it for url(...) refs and add those."""
    found = set()
    for url in list(initial):
        if not url.endswith(".css"):
            continue
        local = url_to_local(url)
        if not local.exists():
            continue
        try:
            css = local.read_text(errors="ignore")
        except Exception:
            continue
        for m in re.finditer(r"url\(['\"]?([^)'\"]+)['\"]?\)", css):
            ref = m.group(1).strip()
            if ref.startswith("data:") or ref.startswith("#"):
                continue
            absu = normalize_url(ref, url)
            if is_asset_url(absu):
                found.add(absu)
    return found


def main():
    print("Collecting asset URLs from crawled pages...", flush=True)
    assets = collect_assets()
    print(f"Found {len(assets)} unique asset URLs", flush=True)

    # Save list
    with open(ROOT / "all_assets.txt", "w") as fh:
        fh.write("\n".join(sorted(assets)))

    # Download with thread pool
    print("Downloading assets...", flush=True)
    n = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(fetch_one, u): u for u in assets}
        for f in as_completed(futures):
            n += 1
            res = f.result()
            if n % 50 == 0 or "ERR" in res or "HTTP" in res and "skip" not in res:
                print(f"[{n}/{len(assets)}] {res[:120]}", flush=True)

    # Parse CSS for additional asset URLs (fonts, sub-images)
    extra = parse_css_for_more(assets)
    extra -= assets
    if extra:
        print(f"Found {len(extra)} additional CSS-referenced assets", flush=True)
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(fetch_one, u): u for u in extra}
            for f in as_completed(futures):
                pass
        with open(ROOT / "all_assets.txt", "a") as fh:
            fh.write("\n" + "\n".join(sorted(extra)))

    print("Done.", flush=True)


if __name__ == "__main__":
    main()
