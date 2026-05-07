#!/usr/bin/env python3
"""
Extract the site-wide HTML 'chrome' (head, header, navigation drawer, footer,
cookie modal, trailing scripts) from a representative page, turn absolute
mlcommons.org URLs into relative paths, and save as Jekyll _includes plus
a default layout.
"""
import re
from pathlib import Path
from bs4 import BeautifulSoup, Comment

ROOT = Path("/home/user/mlcweb")
RAW = ROOT / "crawl" / "raw"
INCLUDES = ROOT / "_includes"
LAYOUTS = ROOT / "_layouts"
INCLUDES.mkdir(exist_ok=True)
LAYOUTS.mkdir(exist_ok=True)

SOURCE = RAW / "2024/06/2024-mlc-rising-stars/index.html"


def absolutize_to_relative(s: str) -> str:
    s = re.sub(r"https?://(?:www\.)?mlcommons\.org(/[^\s\"')]*)", r"\1", s)
    s = re.sub(r"https?://(?:www\.)?mlcommons\.org\b", "", s)
    return s


def main():
    html = SOURCE.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html, "lxml")
    head = soup.find("head")

    # Walk the head and emit static parts; replace dynamic parts with Liquid.
    head_html = []
    skipped_charset = False
    for el in head.find_all(recursive=False):
        if isinstance(el, Comment):
            head_html.append(f"<!--{el}-->")
            continue
        if el.name == "meta":
            charset = (el.get("charset") or "").lower()
            if charset:  # we emit this manually in the layout
                continue
            name = (el.get("name") or "").lower()
            prop = (el.get("property") or "").lower()
            if name == "description" or prop == "og:description":
                continue
            if prop in ("og:title","og:url","og:image","og:image:width","og:image:height","og:image:type","og:type","og:site_name","og:locale","article:modified_time","article:published_time"):
                continue
            if name in ("twitter:card","twitter:label1","twitter:data1","twitter:label2","twitter:data2"):
                continue
            if name == "robots":
                continue
            if name == "msapplication-tileimage":
                # keep but rewrite URL
                pass
        if el.name == "title":
            continue  # handled in head-meta
        if el.name == "link":
            rel_attr = el.get("rel")
            rel = ""
            if isinstance(rel_attr, list):
                rel = (rel_attr[0] if rel_attr else "").lower()
            elif isinstance(rel_attr, str):
                rel = rel_attr.lower()
            if rel == "canonical":
                continue
            if rel == "alternate":
                # WP-specific feeds; skip in static, we emit a generic feed link in head-meta
                continue
            if rel == "shortlink":
                continue
            href = el.get("href") or ""
            if "wp-json" in href or "xmlrpc.php" in href:
                continue
        if el.name == "script":
            src = el.get("src") or ""
            if "googletagmanager.com" in src:
                continue
            if el.string and "G-71TH5F4E1Z" in el.string:
                continue
        if el.name == "script" and el.get("class") and "yoast-schema-graph" in (el.get("class") or []):
            continue
        head_html.append(absolutize_to_relative(str(el)))

    head_static = "\n".join(head_html)

    head_meta = """{%- assign page_title = page.title | default: site.title -%}
{%- assign page_desc = page.description | default: site.description -%}
{%- assign page_url = page.url | absolute_url -%}
{%- assign page_image = page.image | default: site.default_image -%}
<title>{{ page_title }}{% if page.url != "/" and page_title != site.title %} - {{ site.title }}{% endif %}</title>
<meta name="description" content="{{ page_desc | strip_html | strip_newlines }}" />
<link rel="canonical" href="{{ page_url }}" />
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
<meta property="og:locale" content="en_US" />
<meta property="og:type" content="{{ page.og_type | default: 'website' }}" />
<meta property="og:title" content="{{ page_title }}" />
<meta property="og:description" content="{{ page_desc | strip_html | strip_newlines }}" />
<meta property="og:url" content="{{ page_url }}" />
<meta property="og:site_name" content="{{ site.title }}" />
{%- if page.modified %}<meta property="article:modified_time" content="{{ page.modified | date_to_xmlschema }}" />{% endif -%}
{%- if page.date %}<meta property="article:published_time" content="{{ page.date | date_to_xmlschema }}" />{% endif -%}
{%- if page_image %}
<meta property="og:image" content="{{ page_image | absolute_url }}" />
{%- if page.image_width %}<meta property="og:image:width" content="{{ page.image_width }}" />{% endif -%}
{%- if page.image_height %}<meta property="og:image:height" content="{{ page.image_height }}" />{% endif -%}
{%- endif %}
<meta name="twitter:card" content="summary_large_image" />
<link rel="alternate" type="application/rss+xml" title="{{ site.title }}" href="{{ '/feed.xml' | relative_url }}" />
"""

    (INCLUDES / "head.html").write_text(head_static, encoding="utf-8")
    (INCLUDES / "head-meta.html").write_text(head_meta, encoding="utf-8")

    # Walk div#page direct children to extract chrome pieces and trailing scripts
    page = soup.find("div", id="page")
    header = None
    drawer = None
    search_overlay = []
    footer = None
    info_bar = None
    cookie_modal = None
    trailing = []

    for el in page.find_all(recursive=False):
        if el.name == "a" and "skip-link" in (el.get("class") or []):
            continue
        if el.name == "header" and el.get("id") == "site-header":
            header = el
            continue
        if el.name == "nav" and "navigation-drawer" in (el.get("class") or []):
            drawer = el
            continue
        if el.name == "div" and ("site-search-desktop" in (el.get("class") or []) or "site-search-desktop__screen" in (el.get("class") or [])):
            search_overlay.append(el)
            continue
        if el.name == "main" and el.get("id") == "content":
            continue
        if el.name == "footer" and "site-footer" in (el.get("class") or []):
            footer = el
            continue
        if el.name == "aside" and el.get("id") == "moove_gdpr_cookie_info_bar":
            info_bar = el
            continue
        if el.name == "dialog" and el.get("id") == "moove_gdpr_cookie_modal":
            cookie_modal = el
            continue
        # Anything else is a trailing script/style
        # Drop google tag scripts
        if el.name == "script":
            src = el.get("src") or ""
            if "googletagmanager.com" in src:
                continue
            if el.string and "G-71TH5F4E1Z" in el.string:
                continue
        trailing.append(el)

    if header:
        (INCLUDES / "site-header.html").write_text(absolutize_to_relative(str(header)), encoding="utf-8")
    if drawer:
        (INCLUDES / "navigation-drawer.html").write_text(absolutize_to_relative(str(drawer)), encoding="utf-8")
    if search_overlay:
        (INCLUDES / "site-search.html").write_text("\n".join(absolutize_to_relative(str(e)) for e in search_overlay), encoding="utf-8")
    if footer:
        (INCLUDES / "site-footer.html").write_text(absolutize_to_relative(str(footer)), encoding="utf-8")
    parts = []
    if info_bar:
        parts.append(absolutize_to_relative(str(info_bar)))
    if cookie_modal:
        parts.append(absolutize_to_relative(str(cookie_modal)))
    if parts:
        (INCLUDES / "gdpr-cookie.html").write_text("\n".join(parts), encoding="utf-8")

    if trailing:
        (INCLUDES / "trailing-scripts.html").write_text("\n".join(absolutize_to_relative(str(e)) for e in trailing), encoding="utf-8")
    else:
        (INCLUDES / "trailing-scripts.html").write_text("", encoding="utf-8")

    body_classes_default = "wp-singular wp-embed-responsive wp-theme-mlcommons no-sidebar"
    default_layout = (
        "<!doctype html>\n"
        '<html lang="en-US">\n'
        "<head>\n"
        '<meta charset="UTF-8">\n'
        "{% include head-meta.html %}\n"
        + head_static + "\n"
        "</head>\n"
        '<body class="{{ page.body_class | default: \'' + body_classes_default + '\' }}">\n'
        '<div id="page" class="site">\n'
        '\t<a class="skip-link screen-reader-text" href="#primary">Skip to content</a>\n'
        "\t{% include site-header.html %}\n"
        "\t{% include navigation-drawer.html %}\n"
        "\t{% include site-search.html %}\n"
        '\t<main id="content">\n'
        "\t{{ content }}\n"
        "\t</main>\n"
        "\t{% include site-footer.html %}\n"
        "{% include gdpr-cookie.html %}\n"
        "{% include trailing-scripts.html %}\n"
        "</div>\n"
        "</body>\n"
        "</html>\n"
    )
    (LAYOUTS / "default.html").write_text(default_layout, encoding="utf-8")
    print("Wrote chrome includes and default layout.")


if __name__ == "__main__":
    main()
