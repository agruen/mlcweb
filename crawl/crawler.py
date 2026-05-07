#!/usr/bin/env python3
"""
Crawl mlcommons.org exhaustively. Save HTML pages and assets, build a URL graph.
"""
import os
import re
import sys
import time
import json
import hashlib
import urllib.parse as up
from collections import deque
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent
RAW = ROOT / "raw"
ASSETS = ROOT / "assets"
RAW.mkdir(exist_ok=True)
ASSETS.mkdir(exist_ok=True)

UA = "Mozilla/5.0 (compatible; MLCommonsMirror/1.0; Jekyll conversion)"
DOMAIN = "mlcommons.org"
ALLOWED_HOSTS = {"mlcommons.org", "www.mlcommons.org"}
DELAY = 1.2

session = requests.Session()
session.headers.update({"User-Agent": UA, "Accept-Encoding": "gzip, deflate"})

ASSET_EXTS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico",
    ".pdf", ".css", ".js", ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".mp4", ".webm", ".mp3", ".wav", ".zip", ".tar", ".gz",
}


def url_to_html_path(url: str) -> Path:
    p = up.urlparse(url)
    path = p.path
    if not path or path == "/":
        return RAW / "index.html"
    path = path.strip("/")
    if path.endswith("/"):
        path = path[:-1]
    return RAW / path / "index.html"


def url_to_asset_path(url: str) -> Path:
    p = up.urlparse(url)
    path = p.path.lstrip("/")
    if not path:
        return None
    out = ASSETS / p.netloc / path
    return out


def is_internal_html(url: str) -> bool:
    p = up.urlparse(url)
    if p.scheme not in ("http", "https"):
        return False
    if p.netloc not in ALLOWED_HOSTS:
        return False
    ext = os.path.splitext(p.path)[1].lower()
    if ext in ASSET_EXTS:
        return False
    if p.path.startswith("/wp-json") or p.path.startswith("/wp-admin") or p.path.startswith("/wp-login") or p.path.startswith("/feed") or p.path.endswith("/feed/"):
        return False
    if p.path.startswith("/wp-content/uploads/"):
        return False
    return True


def normalize_url(url: str, base: str = None) -> str:
    if base:
        url = up.urljoin(base, url)
    p = up.urlparse(url)
    netloc = p.netloc.lower()
    if netloc == "www.mlcommons.org":
        netloc = "mlcommons.org"
    # Strip fragments and query (we can preserve query selectively if needed)
    return up.urlunparse((p.scheme, netloc, p.path, "", p.query, ""))


def fetch(url: str, retries: int = 3) -> requests.Response:
    last = None
    for i in range(retries):
        try:
            r = session.get(url, timeout=30, allow_redirects=True)
            return r
        except Exception as e:
            last = e
            time.sleep(2 * (i + 1))
    raise last


def main():
    # Seed from sitemap
    seeds = []
    with open(ROOT / "all_urls.txt") as fh:
        for line in fh:
            u = line.strip()
            if u:
                seeds.append(normalize_url(u))

    # Add common roots / discovery seeds
    extra_seeds = [
        "https://mlcommons.org/",
        "https://mlcommons.org/about-us/",
        "https://mlcommons.org/benchmarks/",
        "https://mlcommons.org/working-groups/",
        "https://mlcommons.org/datasets/",
        "https://mlcommons.org/news/",
        "https://mlcommons.org/our-members/",
        "https://mlcommons.org/policies/",
        "https://mlcommons.org/contact/",
        "https://mlcommons.org/get-involved/",
        "https://mlcommons.org/research/",
        "https://mlcommons.org/ai-risk-and-reliability/",
        "https://mlcommons.org/ailuminate/",
        "https://mlcommons.org/blog/",
        "https://mlcommons.org/team/",
        "https://mlcommons.org/leadership/",
    ]
    for u in extra_seeds:
        seeds.append(normalize_url(u))

    visited = set()
    to_visit = deque()
    found_assets = set()
    edges = {}  # url -> [outgoing internal links]

    for s in seeds:
        if s not in visited:
            to_visit.append(s)

    n = 0
    skipped = 0
    err_log = open(ROOT / "errors.log", "w")

    while to_visit:
        url = to_visit.popleft()
        if url in visited:
            continue
        visited.add(url)
        n += 1

        try:
            r = fetch(url)
        except Exception as e:
            err_log.write(f"FETCH ERROR {url}: {e}\n")
            err_log.flush()
            continue

        ctype = r.headers.get("content-type", "").lower()
        if r.status_code >= 400:
            err_log.write(f"HTTP {r.status_code} {url}\n")
            err_log.flush()
            continue

        # Track final URL after redirects
        final = normalize_url(r.url)
        if final != url:
            visited.add(final)

        if "html" not in ctype:
            # Save asset
            ap = url_to_asset_path(final)
            if ap:
                ap.parent.mkdir(parents=True, exist_ok=True)
                if not ap.exists():
                    with open(ap, "wb") as fh:
                        fh.write(r.content)
            print(f"[asset] {final}", flush=True)
            time.sleep(DELAY)
            continue

        # HTML page
        path = url_to_html_path(final)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(r.content)

        soup = BeautifulSoup(r.content, "lxml")
        out_links = []
        # Anchors
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("mailto:") or href.startswith("tel:") or href.startswith("javascript:") or href.startswith("#"):
                continue
            absu = normalize_url(href, final)
            out_links.append(absu)
            if is_internal_html(absu) and absu not in visited:
                to_visit.append(absu)

        # Assets: images, CSS, JS, video, links of asset extensions
        for tag, attr in [("img", "src"), ("link", "href"), ("script", "src"), ("source", "src"), ("video", "src"), ("audio", "src"), ("iframe", "src")]:
            for el in soup.find_all(tag):
                v = el.get(attr)
                if not v:
                    continue
                absu = normalize_url(v, final)
                p = up.urlparse(absu)
                if p.scheme not in ("http", "https"):
                    continue
                # Always download from main host; also from common CDNs
                ext = os.path.splitext(p.path)[1].lower()
                if p.netloc in ALLOWED_HOSTS or ext in ASSET_EXTS:
                    found_assets.add(absu)
        # srcset
        for img in soup.find_all(["img", "source"]):
            ss = img.get("srcset")
            if not ss:
                continue
            for part in ss.split(","):
                u = part.strip().split(" ")[0]
                if u:
                    absu = normalize_url(u, final)
                    p = up.urlparse(absu)
                    ext = os.path.splitext(p.path)[1].lower()
                    if p.netloc in ALLOWED_HOSTS or ext in ASSET_EXTS:
                        found_assets.add(absu)
        # data-* lazy load attributes
        for img in soup.find_all("img"):
            for k in ("data-src", "data-lazy-src", "data-original"):
                v = img.get(k)
                if v:
                    absu = normalize_url(v, final)
                    found_assets.add(absu)

        # Style URL imports inline
        for style in soup.find_all("style"):
            if style.string:
                for m in re.finditer(r"url\(([^)]+)\)", style.string):
                    u = m.group(1).strip("'\" ")
                    absu = normalize_url(u, final)
                    p = up.urlparse(absu)
                    if p.netloc in ALLOWED_HOSTS:
                        found_assets.add(absu)

        edges[final] = out_links
        print(f"[{n}] {final} ({len(out_links)} links)", flush=True)
        time.sleep(DELAY)

        # Periodic checkpoint
        if n % 25 == 0:
            with open(ROOT / "edges.json", "w") as fh:
                json.dump({k: v for k, v in edges.items()}, fh)
            with open(ROOT / "found_assets.txt", "w") as fh:
                fh.write("\n".join(sorted(found_assets)))
            with open(ROOT / "visited.txt", "w") as fh:
                fh.write("\n".join(sorted(visited)))

    # Final save
    with open(ROOT / "edges.json", "w") as fh:
        json.dump(edges, fh, indent=2)
    with open(ROOT / "found_assets.txt", "w") as fh:
        fh.write("\n".join(sorted(found_assets)))
    with open(ROOT / "visited.txt", "w") as fh:
        fh.write("\n".join(sorted(visited)))

    print(f"\nDone. Pages: {n}, assets-to-fetch: {len(found_assets)}", flush=True)
    err_log.close()


if __name__ == "__main__":
    main()
