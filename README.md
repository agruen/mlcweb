# mlcweb

A Jekyll-powered mirror of [mlcommons.org](https://mlcommons.org), converted
from the live WordPress + Gutenberg site. The goal is high-fidelity content
preservation: same URLs, same markup, same look-and-feel, but as a static
Jekyll site.

## What's here

```
.
├── _config.yml              # Jekyll configuration
├── _data/redirects.yml      # /old-path/ -> /new-path/ stubs
├── _includes/               # Site chrome (head, header, nav, footer, gdpr)
├── _layouts/                # default + per-type layouts (page, post, ...)
├── _plugins/redirects.rb    # Generates redirect stubs from _data/redirects.yml
├── _posts/                  # 140 blog posts (originally /YYYY/MM/slug/)
├── wp-content/              # All assets self-hosted: themes, plugins, uploads
├── wp-includes/             # Bundled WP libs (jQuery etc.)
├── crawl/                   # Scratch dir: original crawl, conversion scripts
└── ... (all the regular pages live at their URL paths)
```

## Building locally

```sh
bundle install
bundle exec bin/jekyll serve
```

Then open http://localhost:4000/.

## How the conversion was done

1. **Discovery.** Pulled `https://mlcommons.org/sitemap_index.xml` and all
   sub-sitemaps (377 URLs), then ran a BFS spider over the live site that
   followed every internal link found in the markup (498 URLs ultimately
   visited).
2. **Crawling.** Saved each page's raw HTML to `crawl/raw/<url-path>/index.html`
   with a polite ~1 s delay. 418 pages saved (some sitemap URLs returned 4xx).
3. **Asset mirroring.** Walked every saved page, harvested every
   `<img src>`, `<link href>`, `<script src>`, srcset entry, inline
   `style="...url(...)..."`, and CSS `url(...)` reference, then downloaded each
   one into `wp-content/` / `wp-includes/`. About 850 files / 300 MB.
4. **Chrome extraction.** Took one representative page and lifted the
   shared `<head>`, `<header>`, mobile drawer, search overlay, footer,
   and GDPR cookie modal verbatim into `_includes/`. Per-page dynamic
   bits (title, description, og:*, canonical) were templated as Liquid.
5. **Per-page conversion.** For each crawled page we extract
   `<main id="content"> <div class="gutenberg-blocks">...</div></main>`,
   rewrite absolute mlcommons.org URLs to root-relative paths, and emit
   it as a Jekyll content file with frontmatter (`title`, `description`,
   `image`, `date`, `modified`, `body_class`, `canonical_path`). Posts
   under `/YYYY/MM/slug/` go to `_posts/`; everything else lives at its
   own URL path so the URL exactly mirrors the original.
6. **Cleanup passes.**
   - Decoded all Cloudflare email-protection links
     (`<a href="/cdn-cgi/l/email-protection#...">`) back to `mailto:` and
     real share-URLs.
   - Rewrote stale `/en/news/<slug>/` self-references (WP locale
     duplicates) to the canonical post path.
   - Collapsed `/page/1/` pagination URLs to the base archive URL.
7. **Redirects.** `_data/redirects.yml` plus `_plugins/redirects.rb`
   emit meta-refresh stubs for legacy paths the live site 301s
   (`/ai-risk-reliability/`, `/working-groups/research/dynabench/`,
   `/messaging-guidelines/`, etc.) so internal links keep working.

## Caveats

- **Forms don't submit.** The Gravity Forms newsletter signup in the
  footer keeps its markup but has nowhere to POST to. Replace with a
  mailto: or a hosted form before deploying.
- **Search is non-functional.** The header search icon expects a
  WordPress search endpoint. You'd need to wire up a Lunr or Algolia
  index for it to work.
- **Some legacy URLs intentionally 404.** Pages that already 404 on
  the live site (`/ailuminate/mulyi/`, `/2025/03/mlperf-inference-v5-0-results/`,
  a handful of `/en/groups/*` translated paths, etc.) stay broken
  here too. They're listed in the broken-link audit but kept faithful
  to the source.
- **Visualizer / external React apps.** Pages like
  `https://ailuminate.mlcommons.org/` aren't part of this mirror -
  they're separate apps. Links to them go remote.
- **Tracking removed.** Google Analytics (`gtag.js`) and the
  Cloudflare email-protection script were stripped during conversion.
