#!/usr/bin/env python3
"""
Decode Cloudflare email protection markup in all generated Jekyll content
files, replacing obfuscated <a class="__cf_email__"> tags with real
mailto: links.
"""
import re
from pathlib import Path

ROOT = Path("/home/user/mlcweb")


def decode_cfemail(encoded: str) -> str:
    try:
        key = int(encoded[:2], 16)
        chars = []
        for i in range(2, len(encoded), 2):
            byte = int(encoded[i:i+2], 16) ^ key
            chars.append(chr(byte))
        return "".join(chars)
    except Exception:
        return ""


# Match Cloudflare email protection anchor tags
PATTERN_A = re.compile(
    r'<a\s+(?:[^>]*?\s)?(?:class="[^"]*__cf_email__[^"]*"|href="[^"]*?/cdn-cgi/l/email-protection[^"]*")[^>]*?>.*?</a>',
    re.IGNORECASE | re.DOTALL,
)
PATTERN_CF = re.compile(r'data-cfemail="([0-9a-fA-F]+)"')
PATTERN_CF_HREF = re.compile(r'href="[^"]*?/cdn-cgi/l/email-protection#([0-9a-fA-F]+)[^"]*"')

# Standalone share links of the form href="/cdn-cgi/l/email-protection#hex"
PATTERN_SHARE = re.compile(r'href="/cdn-cgi/l/email-protection#([0-9a-fA-F]+)"')

# Also match standalone email-protection script
PATTERN_SCRIPT = re.compile(
    r'<script[^>]*src="[^"]*/cdn-cgi/scripts/[^"]*/email-decode\.min\.js[^"]*"[^>]*></script>',
    re.IGNORECASE,
)


def fix_file(path: Path) -> int:
    text = path.read_text(encoding="utf-8", errors="ignore")
    fixes = 0

    def repl_anchor(m):
        nonlocal fixes
        s = m.group(0)
        # Prefer data-cfemail if present (it's just the email)
        cf = PATTERN_CF.search(s)
        if cf:
            decoded = decode_cfemail(cf.group(1))
            if decoded and "@" in decoded:
                fixes += 1
                return f'<a href="mailto:{decoded}">{decoded}</a>'
        # Otherwise pull hex from the href fragment
        ch = PATTERN_CF_HREF.search(s)
        if ch:
            decoded = decode_cfemail(ch.group(1))
            if decoded:
                # Replace href with decoded value (could be mailto: or share URL)
                new_s = re.sub(
                    r'href="[^"]*?/cdn-cgi/l/email-protection#[0-9a-fA-F]+[^"]*"',
                    'href="' + decoded.replace('"', '&quot;') + '"',
                    s,
                )
                fixes += 1
                return new_s
        return s

    new = PATTERN_A.sub(repl_anchor, text)
    # Catch any remaining bare share links (no surrounding social-list context)
    def repl_share(m):
        nonlocal fixes
        decoded = decode_cfemail(m.group(1))
        if decoded:
            fixes += 1
            return 'href="' + decoded.replace('"', '&quot;') + '"'
        return m.group(0)
    new = PATTERN_SHARE.sub(repl_share, new)
    # Remove the email-decode.min.js script tags (now unused)
    new, n2 = PATTERN_SCRIPT.subn("", new)
    fixes += n2

    if new != text:
        path.write_text(new, encoding="utf-8")
    return fixes


def main():
    total = 0
    affected = 0
    for f in list(ROOT.rglob("*.html")):
        rel = f.relative_to(ROOT)
        if rel.parts[0] in ("crawl", "_site", "wp-content", "wp-includes", "_layouts", "_includes", "node_modules"):
            continue
        n = fix_file(f)
        if n:
            affected += 1
            total += n
    print(f"Files updated: {affected}, total replacements: {total}")


if __name__ == "__main__":
    main()
