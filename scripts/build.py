#!/usr/bin/env python3
"""Zero-dependency static site builder for yuyangw.github.io.

Reads data/profile.json and data/publications.json and generates:
  - index.html
  - 404.html
  - sitemap.xml
  - robots.txt
"""

from __future__ import annotations

import datetime
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

ICONS = {
    "email": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect x="2" y="4" width="20" height="16" rx="2"/>'
        '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>'
    ),
    "scholar": (
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M12 3 1 9l4 2.18v6L12 21l7-3.82v-6l2-1.09V17h2V9L12 3Zm6.82 6L12 12.72 '
        '5.18 9 12 5.28 18.82 9ZM17 15.99l-5 2.73-5-2.73v-3.72L12 15l5-2.73v3.72Z"/></svg>'
    ),
    "github": (
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 '
        '0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466'
        '-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092'
        '-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103'
        '-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0 1 12 6.844a9.59 9.59 0 0 1 '
        '2.504.337c1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 '
        '1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 '
        '2.747 0 .268.18.58.688.482A10.02 10.02 0 0 0 22 12.017C22 6.484 17.522 2 12 2Z"/></svg>'
    ),
    "x": (
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73'
        '-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>'
    ),
}

APPLE_LOGO = (
    '<svg class="apple-logo" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
    '<path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82'
    '-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 '
    '3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 '
    '2.68 4.04-.03.07-.42 1.44-1.38 2.83M15.96 6.32c.67-.81 1.12-1.94 1-3.07-.96.04-2.13.64-2.82 1.45'
    '-.61.71-1.15 1.86-1.01 2.96 1.08.08 2.16-.54 2.83-1.34z"/></svg>'
)

LINK_LABELS = [
    ("paper", "Paper"),
    ("arxiv", "arXiv"),
    ("apple", "Apple blog"),
    ("code", "GitHub"),
    ("models", "Hugging Face"),
    ("project", "Project"),
    ("press", "Press"),
]


def render_inline_md(text: str) -> str:
    """Convert [label](url) links inside plain text while escaping HTML."""
    parts: list[str] = []
    last = 0
    for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", text):
        parts.append(html.escape(text[last : m.start()]))
        label_raw = m.group(1)
        label = html.escape(label_raw)
        url = html.escape(m.group(2), quote=True)
        if label_raw.startswith("Apple "):
            parts.append(f'<a href="{url}" target="_blank" rel="noopener noreferrer">{APPLE_LOGO}{label}</a>')
        else:
            parts.append(f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>')
        last = m.end()
    parts.append(html.escape(text[last:]))
    return "".join(parts)


def render_authors(authors: list[str]) -> str:
    rendered = []
    for raw in authors:
        star = raw.endswith("*")
        name = raw[:-1] if star else raw
        sup = "<sup>*</sup>" if star else ""
        escaped = html.escape(name)
        if name == "Yuyang Wang":
            rendered.append(f'<span class="me">{escaped}</span>{sup}')
        else:
            rendered.append(f"{escaped}{sup}")
    return ", ".join(rendered)


def build_bibtex(pub: dict) -> str:
    first_author = pub["authors"][0].rstrip("*")
    surname = re.sub(r"[^a-z]", "", first_author.split()[-1].lower())
    slug = re.sub(r"[^a-z0-9]", "", pub["id"].lower())[:14]
    key = f"{surname}{pub['year']}{slug}"

    bib_authors = []
    for raw in pub["authors"]:
        clean = raw.rstrip("*")
        parts = clean.split()
        if len(parts) >= 2:
            bib_authors.append(f"{parts[-1]}, {' '.join(parts[:-1])}")
        else:
            bib_authors.append(clean)
    author_str = " and ".join(bib_authors)

    bib_type = pub.get("bib_type", "article")
    venue_full = pub.get("venue_full", pub["venue"])
    venue_field = "booktitle" if bib_type in ("inproceedings", "incollection") else "journal"

    lines = [
        f"@{bib_type}{{{key},",
        f"  title={{{pub['title']}}},",
        f"  author={{{author_str}}},",
        f"  {venue_field}={{{venue_full}}},",
        f"  year={{{pub['year']}}}",
        "}",
    ]
    return "\n".join(lines)


def format_stars(count: int) -> str:
    if count >= 1000:
        return f"{count / 1000:.1f}k"
    return str(count)


STAR_ICON = (
    '<svg class="star-icon" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">'
    '<path d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192'
    'a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 '
    '.416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z"/></svg>'
)


def primary_url(pub: dict) -> str | None:
    links = pub.get("links", {})
    for k in ("paper", "arxiv", "project", "code"):
        if k in links:
            return links[k]
    return None


def render_pub_body(pub: dict, include_tldr: bool, id_prefix: str = "") -> str:
    url = primary_url(pub)
    title_escaped = html.escape(pub["title"])
    if url:
        title_html = f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{title_escaped}</a>'
    else:
        title_html = title_escaped

    venue_cls = "pub-venue pub-venue--preprint" if pub["venue"] == "arXiv" else "pub-venue"
    venue_text = f"{html.escape(pub['venue'])} {pub['year']}"
    honor_html = (
        f'<span class="pub-honor">{html.escape(pub["honor"])}</span>'
        if pub.get("honor")
        else ""
    )

    tldr_html = (
        f'<p class="pub-tldr">{html.escape(pub["tldr"])}</p>'
        if include_tldr and pub.get("tldr")
        else ""
    )

    links = pub.get("links", {})
    action_parts = []
    for k, label in LINK_LABELS:
        if k in links:
            href = html.escape(links[k], quote=True)
            if k == "code" and pub.get("github_stars") is not None:
                repo_attr = html.escape(pub.get("github_repo", ""), quote=True)
                stars_num = int(pub["github_stars"])
                stars_str = format_stars(stars_num)
                gh_icon = ICONS["github"].replace("<svg ", '<svg class="gh-icon" ')
                action_parts.append(
                    f'<a class="pub-link pub-link--stars" href="{href}" target="_blank" rel="noopener noreferrer">'
                    f'{gh_icon}<span>{label}</span>'
                    f'<span class="star-badge" data-gh-stars="{repo_attr}" title="GitHub stars">'
                    f'{STAR_ICON}<span class="star-count">{stars_str}</span></span></a>'
                )
            else:
                action_parts.append(
                    f'<a class="pub-link" href="{href}" target="_blank" rel="noopener noreferrer">{label}</a>'
                )

    uid = f"{id_prefix}{pub['id']}"
    bib_panel_id = f"bib-{uid}"
    bib_code_id = f"bib-code-{uid}"
    action_parts.append(
        f'<button type="button" class="pub-link" data-bib-toggle="{bib_panel_id}" '
        f'aria-expanded="false" aria-controls="{bib_panel_id}">BibTeX</button>'
    )

    bibtex = html.escape(build_bibtex(pub))

    return f"""
        <div class="pub-body">
          <h3 class="pub-title">{title_html}</h3>
          <p class="pub-authors">{render_authors(pub["authors"])}</p>
          <div class="pub-venue-row">
            <span class="{venue_cls}">{venue_text}</span>
            {honor_html}
          </div>
          {tldr_html}
          <div class="pub-actions">
            {"".join(action_parts)}
          </div>
          <div class="bib-panel" id="{bib_panel_id}" hidden>
            <div class="bib-toolbar">
              <span>BibTeX</span>
              <button type="button" class="bib-copy" data-bib-copy="{bib_code_id}">Copy</button>
            </div>
            <pre class="bib-code" id="{bib_code_id}">{bibtex}</pre>
          </div>
        </div>"""


CATEGORIES = [
    ("biomolecular", "Biomolecular Generative Modeling"),
    ("ml_methods", "Machine Learning Methods"),
    ("molecular_rep", "Molecular Representation Learning"),
]


def render_selected(pubs: list[dict]) -> str:
    cards = []
    for pub in pubs:
        thumb = html.escape(pub["thumb"], quote=True)
        title_attr = html.escape(pub["title"], quote=True)
        cards.append(
            f"""      <article class="pub-card" id="sel-{html.escape(pub['id'])}">
        <button type="button" class="pub-thumb-btn" data-zoom-src="{thumb}" data-zoom-title="{title_attr}" aria-label="View figure for {title_attr}">
          <img src="{thumb}" alt="Overview figure for {title_attr}" loading="lazy" decoding="async" />
        </button>{render_pub_body(pub, include_tldr=True, id_prefix="sel-")}
      </article>"""
        )
    return "\n".join(cards)


def render_all_by_category(pubs: list[dict]) -> str:
    groups = []
    for cat_key, cat_title in CATEGORIES:
        cat_pubs = [p for p in pubs if p.get("category") == cat_key]
        cat_pubs.sort(key=lambda p: (-p["year"], -p.get("month", 0)))
        items = []
        for pub in cat_pubs:
            items.append(
                f"""          <article class="pub-compact" id="{html.escape(pub['id'])}" data-category="{cat_key}">{render_pub_body(pub, include_tldr=False, id_prefix="all-")}
          </article>"""
            )
        groups.append(
            f"""      <div class="pub-category-group" data-category-group="{cat_key}" id="cat-{cat_key}">
        <div class="pub-category-header">
          <h3 class="pub-category-title">{html.escape(cat_title)}</h3>
          <span class="pub-category-count">{len(cat_pubs)}</span>
        </div>
        <div class="compact-list">
{chr(10).join(items)}
        </div>
      </div>"""
        )
    return "\n".join(groups)


def build_index(profile: dict, pubs: list[dict]) -> str:
    selected = [p for p in pubs if p.get("selected")]

    bio_html = "\n          ".join(f"<p>{render_inline_md(p)}</p>" for p in profile["bio"])

    social_chips = []
    for item in profile["links"]:
        icon = ICONS.get(item.get("icon", ""), "")
        href = html.escape(item["href"], quote=True)
        label = html.escape(item["label"])
        ext = "" if item["href"].startswith("mailto:") else ' target="_blank" rel="noopener noreferrer"'
        social_chips.append(
            f'<a class="social-chip" href="{href}"{ext}>{icon}<span>{label}</span></a>'
        )

    scholar_href = next(
        (l["href"] for l in profile["links"] if l["label"] == "Google Scholar"),
        "https://scholar.google.com/citations?user=6eWGKEsAAAAJ&hl=en",
    )

    now = datetime.date.today()
    updated_str = now.strftime("%B %Y")
    year_now = now.year

    name = html.escape(profile["name"])
    role_raw = html.escape(profile["role"])
    role = role_raw.replace("Apple ", f"{APPLE_LOGO}Apple ", 1)
    desc = html.escape(profile["description"], quote=True)
    site_url = html.escape(profile["site_url"], quote=True)
    og_img = html.escape(f"{profile['site_url'].rstrip('/')}/{profile['og_image']}", quote=True)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name}</title>
  <meta name="description" content="{desc}" />
  <meta name="author" content="{name}" />
  <link rel="canonical" href="{site_url}/" />
  <link rel="icon" type="image/svg+xml" href="assets/img/favicon.svg" />

  <!-- Open Graph / Social Card -->
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{name}" />
  <meta property="og:description" content="{desc}" />
  <meta property="og:url" content="{site_url}/" />
  <meta property="og:image" content="{og_img}" />
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content="{name}" />
  <meta name="twitter:description" content="{desc}" />
  <meta name="twitter:image" content="{og_img}" />

  <!-- Fonts with graceful system fallback -->
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link
    href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@600;700&display=swap"
    rel="stylesheet"
  />

  <link rel="stylesheet" href="assets/css/style.css" />
  <script>
    (() => {{
      const saved = localStorage.getItem('theme');
      if (saved === 'dark' || saved === 'light') {{
        document.documentElement.setAttribute('data-theme', saved);
      }} else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {{
        document.documentElement.setAttribute('data-theme', 'dark');
      }}
    }})();
  </script>
</head>
<body>
  <div class="top-accent" aria-hidden="true"></div>

  <nav class="site-nav" id="site-nav" aria-label="Primary navigation">
    <div class="nav-inner">
      <a class="nav-brand" href="#about">
        <span class="nav-brand-dot" aria-hidden="true"></span>
        <span>{name}</span>
      </a>
      <div class="nav-right">
        <div class="nav-links">
          <a href="#about" data-hide-xs>About</a>
          <a href="#selected">Selected</a>
          <a href="#publications">Publications</a>
        </div>
        <button type="button" class="theme-toggle" id="theme-toggle" aria-label="Toggle color theme" title="Toggle light/dark mode">
          <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>
          </svg>
          <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="12" cy="12" r="4"/>
            <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>
          </svg>
        </button>
      </div>
    </div>
  </nav>

  <main class="page">
    <header class="hero" id="about">
      <div class="hero-content">
        <h1 class="hero-name">{name}</h1>
        <p class="hero-role">{role}</p>
        <div class="hero-bio">
          {bio_html}
        </div>
        <div class="social-row" aria-label="Contact and social profiles">
          {"".join(social_chips)}
        </div>
      </div>
      <div class="hero-portrait-wrap">
        <picture>
          <source srcset="{html.escape(profile['portrait'], quote=True)}" type="image/webp" />
          <img
            class="hero-portrait"
            src="{html.escape(profile['portrait_fallback'], quote=True)}"
            alt="Portrait of {name}"
            width="236"
            height="236"
            fetchpriority="high"
          />
        </picture>
      </div>
    </header>

    <section class="section" id="selected" aria-labelledby="selected-heading">
      <div class="section-header">
        <h2 class="section-title" id="selected-heading">Selected Publications</h2>
      </div>
      <div class="selected-list">
{render_selected(selected)}
      </div>
    </section>

    <section class="section" id="publications" aria-labelledby="publications-heading">
      <div class="section-header section-header--stack">
        <h2 class="section-title" id="publications-heading">All Publications</h2>
        <div class="filter-bar" role="group" aria-label="Filter publications by research area">
          <button type="button" class="filter-btn is-active" data-filter="all" aria-pressed="true">All ({len(pubs)})</button>
          <button type="button" class="filter-btn" data-filter="biomolecular" aria-pressed="false">Biomolecular Generative Modeling</button>
          <button type="button" class="filter-btn" data-filter="ml_methods" aria-pressed="false">Machine Learning Methods</button>
          <button type="button" class="filter-btn" data-filter="molecular_rep" aria-pressed="false">Molecular Representation Learning</button>
        </div>
      </div>
      <div class="pub-category-groups">
{render_all_by_category(pubs)}
      </div>
      <p class="pub-footnote">
        <sup>*</sup> denotes equal contribution. Full citation metrics are available on
        <a href="{html.escape(scholar_href, quote=True)}" target="_blank" rel="noopener noreferrer">Google Scholar</a>.
      </p>
    </section>

    <footer class="site-footer">
      <span>&copy; {year_now} {name}</span>
      <span>Updated {updated_str} &middot; <a href="#about">Back to top</a></span>
    </footer>
  </main>

  <div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="Enlarged publication figure" hidden>
    <div class="lightbox-frame">
      <img id="lightbox-img" src="" alt="" />
      <p class="lightbox-caption" id="lightbox-caption"></p>
    </div>
  </div>

  <script src="assets/js/main.js" defer></script>
</body>
</html>
"""


def build_404(profile: dict) -> str:
    name = html.escape(profile["name"])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Page Not Found · {name}</title>
  <link rel="icon" type="image/svg+xml" href="/assets/img/favicon.svg" />
  <link rel="stylesheet" href="/assets/css/style.css" />
</head>
<body>
  <div class="top-accent" aria-hidden="true"></div>
  <main class="page" style="padding-top: 6rem; text-align: center;">
    <h1 class="hero-name">404</h1>
    <p class="hero-bio" style="margin-top: 1rem;">This page does not exist.</p>
    <p style="margin-top: 1.5rem;"><a class="social-chip" href="/">Back to {name}</a></p>
  </main>
</body>
</html>
"""


def main() -> None:
    profile = json.loads((DATA_DIR / "profile.json").read_text(encoding="utf-8"))
    pubs = json.loads((DATA_DIR / "publications.json").read_text(encoding="utf-8"))

    (ROOT / "index.html").write_text(build_index(profile, pubs), encoding="utf-8")
    (ROOT / "404.html").write_text(build_404(profile), encoding="utf-8")

    today = datetime.date.today().isoformat()
    site_url = profile["site_url"].rstrip("/")
    (ROOT / "sitemap.xml").write_text(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{site_url}/</loc>
    <lastmod>{today}</lastmod>
  </url>
</urlset>
""",
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {site_url}/sitemap.xml\n",
        encoding="utf-8",
    )
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")

    selected_cnt = sum(1 for p in pubs if p.get("selected"))
    print(f"Built index.html with {len(pubs)} publications ({selected_cnt} selected, {len(pubs) - selected_cnt} other).")


if __name__ == "__main__":
    main()
