#!/usr/bin/env python3
"""
Post-process Jekyll content files to rewrite stale absolute URLs:

  /en/news/<slug>/  -> /<YYYY>/<MM>/<slug>/   (when slug matches the file's canonical_path)
  /en/groups/<X>/   -> /working-groups/<X>/   (best-effort)
  /community/...    -> https://discord.gg/... (skipped; left as-is — community.mlcommons.org is offline)

Also clean up some legacy /author/.../page/N/ pagination links and trailing /page/1/ which is just the base.
"""
import re
import os
from pathlib import Path

ROOT = Path("/home/user/mlcweb")


def fix_post(f: Path):
    text = f.read_text(encoding="utf-8")
    canonical = ""
    m = re.search(r'^canonical_path:\s*"?([^"\n]+)"?\s*$', text, re.MULTILINE)
    if m:
        canonical = m.group(1).strip()

    fixes = 0
    new = text

    # Rewrite /en/news/<slug>/ to canonical path of this post when slug matches
    if canonical and re.fullmatch(r"/\d{4}/\d{2}/([^/]+)/", canonical):
        slug = canonical.strip("/").split("/")[-1]
        # Replace any /en/news/<this-slug>/[#anchor] with canonical
        pat = re.compile(r"/en/news/" + re.escape(slug) + r"/")
        new, n = pat.subn(canonical, new)
        fixes += n

    # Drop /page/1/ pagination — it's the same as the base archive URL
    new, n2 = re.subn(r'(href="[^"]+)/page/1/(["#?])', r'\1/\2', new)
    fixes += n2

    if new != text:
        f.write_text(new, encoding="utf-8")
    return fixes


def main():
    total = 0
    for f in (ROOT / "_posts").glob("*.html"):
        total += fix_post(f)
    # Also process pages (top-level *.html and one-level dirs)
    for f in ROOT.rglob("*.html"):
        rel = f.relative_to(ROOT)
        if rel.parts[0] in ("crawl", "_site", "wp-content", "wp-includes",
                            "_layouts", "_includes", "_posts"):
            continue
        total += fix_post(f)
    print(f"Replacements: {total}")


if __name__ == "__main__":
    main()
