#!/usr/bin/env python3
"""
Convert crawled mlcommons.org pages into Jekyll content files.

Mapping:
  /                                   -> /index.html (layout: home)
  /YYYY/MM/slug/                      -> _posts/YYYY-MM-DD-slug.html
  /benchmarks/X/                      -> _benchmarks/X.html
  /working-groups/X/Y/                -> _working_groups/X__Y.html (or path)
  /datasets/X/                        -> _datasets/X.html
  /tag/X/, /category/X/, /author/X/   -> archive pages (just snapshots)
  Everything else                     -> /path/index.html (layout: page)
"""
import os
import re
import json
import html
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString, Comment

ROOT = Path("/home/user/mlcweb")
RAW = ROOT / "crawl" / "raw"

# ---- helpers ----

def absolutize_to_relative(s: str) -> str:
    s = re.sub(r"https?://(?:www\.)?mlcommons\.org(/[^\s\"')]*)", r"\1", s)
    return s


def html_yaml_safe(s: str) -> str:
    """Make a string safe for inclusion in YAML front matter as a quoted value."""
    if s is None:
        return ""
    s = s.replace("\\", "\\\\").replace('"', '\\"')
    s = re.sub(r"\s+", " ", s).strip()
    return s


def extract_meta(soup: BeautifulSoup) -> dict:
    out = {}
    title_tag = soup.find("title")
    if title_tag:
        t = title_tag.text.strip()
        # Strip " - MLCommons" suffix for cleaner display
        if t.endswith(" - MLCommons"):
            t = t[:-len(" - MLCommons")]
        out["title"] = t
    desc = soup.find("meta", attrs={"name": "description"})
    if desc:
        out["description"] = desc.get("content", "").strip()
    og_img = soup.find("meta", attrs={"property": "og:image"})
    if og_img:
        url = og_img.get("content", "").strip()
        url = re.sub(r"^https?://(?:www\.)?mlcommons\.org", "", url)
        out["image"] = url
    og_w = soup.find("meta", attrs={"property": "og:image:width"})
    if og_w:
        try:
            out["image_width"] = int(og_w.get("content", "").strip())
        except ValueError:
            pass
    og_h = soup.find("meta", attrs={"property": "og:image:height"})
    if og_h:
        try:
            out["image_height"] = int(og_h.get("content", "").strip())
        except ValueError:
            pass
    body = soup.find("body")
    if body and body.get("class"):
        out["body_class"] = " ".join(body.get("class"))

    # Try extracting datePublished and dateModified from ld+json
    ld = soup.find("script", class_="yoast-schema-graph")
    if ld and ld.string:
        try:
            data = json.loads(ld.string)
            graph = data.get("@graph", []) if isinstance(data, dict) else []
            for node in graph:
                if isinstance(node, dict) and node.get("@type") == "WebPage":
                    pub = node.get("datePublished")
                    mod = node.get("dateModified")
                    if pub:
                        out["date"] = pub
                    if mod:
                        out["modified"] = mod
        except Exception:
            pass
    return out


def page_path_from_raw(html_file: Path) -> str:
    rel = html_file.relative_to(RAW)
    if rel == Path("index.html"):
        return "/"
    # rel is like 2024/06/slug/index.html
    return "/" + str(rel.parent) + "/"


def extract_content(soup: BeautifulSoup) -> str:
    main = soup.find("main", id="content")
    if not main:
        # Some pages may render directly without a main wrapper
        return ""
    gb = main.find("div", class_="gutenberg-blocks")
    target = gb if gb else main
    # Strip inline styles that should be in the chrome (they're per-page-but-static-ish)
    inner = "".join(absolutize_to_relative(str(c)) for c in target.children)
    # If we used main directly (no gutenberg-blocks wrapper), drop the main wrapper
    return inner


def derive_jekyll_path(page_url: str) -> tuple:
    """
    Given a page URL like '/2024/06/slug/' or '/about-us/',
    return (output_kind, output_relpath, layout_hint).

    Posts (under /YYYY/MM/) go to _posts/ with day-prefix; everything else
    is a plain page at <url-path>/index.html so the URL exactly mirrors
    the original.
    """
    p = page_url.strip("/").strip()
    if not p:
        return ("home", "index.html", "home")

    parts = p.split("/")

    # /YYYY/MM/slug/
    if len(parts) >= 3 and re.fullmatch(r"\d{4}", parts[0]) and re.fullmatch(r"\d{2}", parts[1]):
        slug = parts[-1]
        return ("post", f"_posts/{parts[0]}-{parts[1]}-01-{slug}.html", "post")

    # /YYYY/ archive
    if len(parts) == 1 and re.fullmatch(r"\d{4}", parts[0]):
        return ("archive", f"{parts[0]}/index.html", "archive")

    # /tag/, /category/, /author/, /YYYY/MM/, page/N pagination — archives
    if parts[0] in ("tag", "category", "author"):
        return ("archive", f"{p}/index.html", "archive")
    if len(parts) >= 2 and re.fullmatch(r"\d{4}", parts[0]) and re.fullmatch(r"\d{2}", parts[1]):
        return ("archive", f"{p}/index.html", "archive")
    if "page" in parts and any(re.fullmatch(r"\d+", x) for x in parts):
        return ("archive", f"{p}/index.html", "archive")

    # Layout hint by URL prefix (kept for future per-type styling but uses page layout)
    layout = "page"
    if parts[0] == "benchmarks" and len(parts) >= 2:
        layout = "benchmark"
    elif parts[0] == "working-groups" and len(parts) >= 2:
        layout = "working-group"
    elif parts[0] == "datasets" and len(parts) >= 2:
        layout = "dataset"

    return ("page", f"{p}/index.html", layout)


def main():
    out_summary = {"posts": 0, "pages": 0, "benchmarks": 0, "working_groups": 0, "datasets": 0, "archives": 0, "home": 0}
    skipped = []
    for html_file in sorted(RAW.rglob("index.html")):
        page_url = page_path_from_raw(html_file)

        # Derive output destination
        kind, rel_out, layout_hint = derive_jekyll_path(page_url)

        try:
            html_text = html_file.read_text(encoding="utf-8", errors="ignore")
            soup = BeautifulSoup(html_text, "lxml")
        except Exception as e:
            skipped.append((html_file, str(e)))
            continue

        meta = extract_meta(soup)
        content = extract_content(soup)
        if not content.strip():
            skipped.append((html_file, "no main#content"))
            continue

        # Adjust date for posts: yyyy-mm-dd from path; refine from ld+json if possible
        if kind == "post":
            m = re.search(r"_posts/(\d{4})-(\d{2})-01-([^/]+)\.html", rel_out)
            if m and meta.get("date"):
                # Replace the day with the actual one
                d = meta["date"][:10]  # YYYY-MM-DD
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
                    rel_out = f"_posts/{d}-{m.group(3)}.html"

        # Frontmatter
        fm = ["---"]
        if kind == "home":
            fm.append("layout: home")
            fm.append("permalink: /")
        elif kind == "archive":
            fm.append("layout: archive")
        elif kind == "page":
            fm.append(f"layout: {layout_hint}")
        elif kind == "post":
            fm.append("layout: post")
            # Force the URL to match the original WP path (e.g. preserve underscores).
            fm.append(f'permalink: "{page_url}"')
        # Title and description
        if meta.get("title"):
            fm.append(f'title: "{html_yaml_safe(meta["title"])}"')
        if meta.get("description"):
            fm.append(f'description: "{html_yaml_safe(meta["description"])}"')
        if meta.get("image"):
            fm.append(f'image: "{meta["image"]}"')
        if meta.get("image_width"):
            fm.append(f'image_width: {meta["image_width"]}')
        if meta.get("image_height"):
            fm.append(f'image_height: {meta["image_height"]}')
        if meta.get("body_class"):
            fm.append(f'body_class: "{html_yaml_safe(meta["body_class"])}"')
        if meta.get("date") and kind != "post":
            # For non-posts (Jekyll posts have date built-in)
            fm.append(f'date: {meta["date"]}')
        if meta.get("modified"):
            fm.append(f'modified: {meta["modified"]}')
        # Preserve original URL as canonical
        fm.append(f'canonical_path: "{page_url}"')
        fm.append("---")
        fm_text = "\n".join(fm) + "\n"

        out_path = ROOT / rel_out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(fm_text + content + "\n", encoding="utf-8")

        if kind == "post":
            out_summary["posts"] += 1
        elif kind == "benchmark":
            out_summary["benchmarks"] += 1
        elif kind == "working_group":
            out_summary["working_groups"] += 1
        elif kind == "dataset":
            out_summary["datasets"] += 1
        elif kind == "archive":
            out_summary["archives"] += 1
        elif kind == "home":
            out_summary["home"] += 1
        else:
            out_summary["pages"] += 1

    print("Conversion summary:")
    for k, v in out_summary.items():
        print(f"  {k}: {v}")
    print(f"Skipped: {len(skipped)}")
    for f, why in skipped[:20]:
        print(f"  - {f}: {why}")


if __name__ == "__main__":
    main()
