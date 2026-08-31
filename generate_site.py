#!/usr/bin/env python3
"""Generate SEO/AEO-optimised static HTML for the Claude skills library."""

from __future__ import annotations

import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
SCRAPED = ROOT / "scraped-pages"
OUTPUT = ROOT / "site"
SITE_URL = os.environ.get("SITE_URL", "https://priyanshu14077.github.io/claude-skills").rstrip("/")
SITE_NAME = "Claude Skills Library"
SITE_DESC = (
    "Browse 187 free, open-source Claude skills for coding, sales, marketing, "
    "design, and everyday workflows. Copy any skill or install the full library."
)


def slug_to_title(slug: str) -> str:
    return " ".join(word.capitalize() for word in slug.split("-"))


def extract_page_meta(page_html: str, slug: str) -> dict[str, str]:
    title_match = re.search(r"<title>([^<]+)</title>", page_html)
    desc_match = re.search(r'<meta name="description" content="([^"]*)"', page_html)
    h1_match = re.search(r"<h1[^>]*>([^<]+)</h1>", page_html)
    lead_match = re.search(r'<p class="mt-6 text-lg[^"]*"[^>]*>([^<]+)', page_html)
    cat_match = re.search(r'text-\[#c2a87e\][^>]*>([^<]+)<', page_html)

    name = h1_match.group(1).strip() if h1_match else slug_to_title(slug)
    description = ""
    if desc_match:
        description = html.unescape(desc_match.group(1)).strip()
    elif lead_match:
        description = html.unescape(lead_match.group(1)).strip()
    description = re.sub(r"\s+", " ", description)[:300]

    title = title_match.group(1).strip() if title_match else f"{name} — Free Claude Skill"
    if title.endswith("| OneWave AI"):
        title = title.replace("| OneWave AI", f"| {SITE_NAME}").strip()

    return {
        "slug": slug,
        "name": name,
        "title": title,
        "description": description,
        "category": cat_match.group(1).strip() if cat_match else "Claude Skills",
    }


def markdown_to_html(markdown: str) -> str:
    lines = markdown.splitlines()
    out: list[str] = []
    in_code = False
    in_ul = False
    in_ol = False
    code_lang = ""

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    for raw in lines:
        line = raw.rstrip()
        if line.startswith("```"):
            close_lists()
            if not in_code:
                in_code = True
                code_lang = line[3:].strip()
                out.append(f'<pre><code class="language-{html.escape(code_lang)}">')
            else:
                in_code = False
                out.append("</code></pre>")
            continue

        if in_code:
            out.append(html.escape(line))
            continue

        if not line.strip():
            close_lists()
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            close_lists()
            level = len(heading.group(1))
            out.append(f"<h{level + 1}>{inline_md(heading.group(2))}</h{level + 1}>")
            continue

        if re.match(r"^[-*]\s+", line):
            if not in_ul:
                close_lists()
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline_md(re.sub(r'^[-*]\s+', '', line))}</li>")
            continue

        if re.match(r"^\d+\.\s+", line):
            if not in_ol:
                close_lists()
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{inline_md(re.sub(r'^\d+\.\s+', '', line))}</li>")
            continue

        close_lists()
        out.append(f"<p>{inline_md(line)}</p>")

    close_lists()
    if in_code:
        out.append("</code></pre>")
    return "\n".join(out)


def inline_md(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2">\1</a>',
        escaped,
    )
    return escaped


def json_ld(data: dict) -> str:
    return (
        '<script type="application/ld+json">'
        + json.dumps(data, ensure_ascii=False)
        + "</script>"
    )


def head_block(
    *,
    page_title: str,
    description: str,
    canonical: str,
    og_type: str = "website",
    extra_json_ld: list[dict] | None = None,
) -> str:
    desc = html.escape(description[:300])
    title = html.escape(page_title)
    url = html.escape(canonical)
    blocks = extra_json_ld or []
    ld_html = "".join(json_ld(block) for block in blocks)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta name="author" content="{html.escape(SITE_NAME)}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <meta property="og:site_name" content="{html.escape(SITE_NAME)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:description" content="{desc}">
  <link rel="stylesheet" href="{asset_href(canonical, 'assets/styles.css')}">
  {ld_html}
</head>"""


def asset_href(canonical: str, asset: str) -> str:
    if "/skills/" in canonical:
        return f"../../{asset}"
    if canonical.endswith("/skills") or canonical.rstrip("/").endswith("/skills"):
        return f"../{asset}"
    return asset


def render_skill_page(meta: dict[str, str], skill_html: str) -> str:
    slug = meta["slug"]
    name = meta["name"]
    description = meta["description"]
    category = meta["category"]
    canonical = f"{SITE_URL}/skills/{slug}/"
    install_cmd = (
        f"mkdir -p ~/.claude/skills/{slug}\n"
        f"curl -sL https://raw.githubusercontent.com/OneWave-AI/claude-skills/main/{slug}/SKILL.md "
        f"-o ~/.claude/skills/{slug}/SKILL.md"
    )

    json_blocks = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": name,
            "description": description,
            "url": canonical,
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"},
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": "Skills", "item": SITE_URL + "/#skills"},
                {"@type": "ListItem", "position": 3, "name": name, "item": canonical},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "SoftwareSourceCode",
            "name": name,
            "description": description,
            "codeRepository": f"https://github.com/OneWave-AI/claude-skills/tree/main/{slug}",
            "programmingLanguage": "Markdown",
            "license": "https://opensource.org/licenses/MIT",
            "isAccessibleForFree": True,
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f"What is the {name} Claude skill?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": description,
                    },
                },
                {
                    "@type": "Question",
                    "name": f"How do I install {name}?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": (
                            f"Create ~/.claude/skills/{slug}/SKILL.md and paste the skill content, "
                            "or clone the OneWave-AI/claude-skills repository. Claude Code loads "
                            "skills automatically with no restart."
                        ),
                    },
                },
                {
                    "@type": "Question",
                    "name": f"When should I use {name}?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": (
                            f"Use {name} when your task matches the skill description: "
                            f"{description}"
                        ),
                    },
                },
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "HowTo",
            "name": f"Install the {name} Claude skill",
            "description": f"Add {name} to Claude Code in under a minute.",
            "step": [
                {
                    "@type": "HowToStep",
                    "position": 1,
                    "name": "Create the skill folder",
                    "text": f"mkdir -p ~/.claude/skills/{slug}",
                },
                {
                    "@type": "HowToStep",
                    "position": 2,
                    "name": "Download SKILL.md",
                    "text": f"Save the skill file to ~/.claude/skills/{slug}/SKILL.md",
                },
                {
                    "@type": "HowToStep",
                    "position": 3,
                    "name": "Start using the skill",
                    "text": "Claude Code picks up the skill immediately — describe your task or invoke it by name.",
                },
            ],
        },
    ]

    return f"""{head_block(page_title=meta["title"], description=description, canonical=canonical, og_type="article", extra_json_ld=json_blocks)}
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="../../index.html">{SITE_NAME}</a>
      <nav aria-label="Primary">
        <a href="../../index.html">All skills</a>
        <a href="https://github.com/OneWave-AI/claude-skills/tree/main/{slug}" rel="noopener">GitHub</a>
      </nav>
    </div>
  </header>
  <main id="main" class="container">
    <nav aria-label="Breadcrumb" class="breadcrumb">
      <a href="../../index.html">Home</a> / <a href="../../index.html#skills">Skills</a> / <span>{html.escape(name)}</span>
    </nav>
    <article itemscope itemtype="https://schema.org/SoftwareSourceCode">
      <p class="eyebrow">{html.escape(category)}</p>
      <h1 itemprop="name">{html.escape(name)}</h1>
      <p class="lead" itemprop="description">{html.escape(description)}</p>
      <section aria-labelledby="what-is">
        <h2 id="what-is">What is {html.escape(name)}?</h2>
        <p>{html.escape(description)} This free Claude skill teaches Claude how to handle a specific workflow with structured steps and best practices.</p>
      </section>
      <section aria-labelledby="skill-content" class="skill-content">
        <h2 id="skill-content">Skill instructions</h2>
        {skill_html}
      </section>
      <section aria-labelledby="install" class="install">
        <h2 id="install">Install in Claude Code</h2>
        <pre><code>{html.escape(install_cmd)}</code></pre>
      </section>
      <section aria-labelledby="faq" class="faq">
        <h2 id="faq">Frequently asked questions</h2>
        <dl>
          <dt>What is the {html.escape(name)} Claude skill?</dt>
          <dd>{html.escape(description)}</dd>
          <dt>Is {html.escape(name)} free to use?</dt>
          <dd>Yes. Skills from the OneWave library are MIT licensed and free for personal and commercial use.</dd>
          <dt>Where does the skill file go?</dt>
          <dd>Personal skills live in <code>~/.claude/skills/{html.escape(slug)}/SKILL.md</code>. Project-specific skills go in <code>.claude/skills/</code> inside your repo.</dd>
        </dl>
      </section>
    </article>
  </main>
  <footer class="site-footer">
    <div class="container">
      <p>Mirrored from <a href="https://www.onewave-ai.com/resources/claude-skills/{html.escape(slug)}" rel="noopener">OneWave AI</a>. Source: <a href="https://github.com/OneWave-AI/claude-skills" rel="noopener">OneWave-AI/claude-skills</a>.</p>
    </div>
  </footer>
</body>
</html>
"""


def render_index(skills: list[dict[str, str]]) -> str:
    canonical = f"{SITE_URL}/"
    by_category: dict[str, list[dict[str, str]]] = {}
    for skill in skills:
        by_category.setdefault(skill["category"], []).append(skill)

    cards: list[str] = []
    for category in sorted(by_category):
        items = sorted(by_category[category], key=lambda s: s["name"])
        cards.append(f'<section class="category-block"><h2 id="{html.escape(category.lower().replace(" ", "-"))}">{html.escape(category)}</h2><ul class="skill-grid">')
        for skill in items:
            cards.append(
                f'<li><a href="skills/{html.escape(skill["slug"])}/index.html">'
                f'<strong>{html.escape(skill["name"])}</strong>'
                f'<span>{html.escape(skill["description"][:140])}</span></a></li>'
            )
        cards.append("</ul></section>")

    item_list = [
        {
            "@type": "ListItem",
            "position": i + 1,
            "name": skill["name"],
            "url": f"{SITE_URL}/skills/{skill['slug']}/",
        }
        for i, skill in enumerate(sorted(skills, key=lambda s: s["name"]))
    ]

    json_blocks = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": SITE_NAME,
            "url": canonical,
            "description": SITE_DESC,
            "potentialAction": {
                "@type": "SearchAction",
                "target": f"{canonical}?q={{search_term_string}}",
                "query-input": "required name=search_term_string",
            },
        },
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": SITE_NAME,
            "description": SITE_DESC,
            "url": canonical,
            "numberOfItems": len(skills),
        },
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "Claude Skills",
            "numberOfItems": len(skills),
            "itemListElement": item_list[:50],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": "What is a Claude skill?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "A Claude skill is a folder with a SKILL.md file that teaches Claude how to perform a specific job — the instructions, steps, and reference files it needs.",
                    },
                },
                {
                    "@type": "Question",
                    "name": "How many skills are in this library?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": f"This library indexes {len(skills)} Claude skills linked from the OneWave AI skills directory.",
                    },
                },
            ],
        },
    ]

    return f"""{head_block(page_title=f"{SITE_NAME} — 187 Free Claude Skills", description=SITE_DESC, canonical=canonical, extra_json_ld=json_blocks)}
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header hero">
    <div class="container header-inner">
      <a class="brand" href="index.html">{SITE_NAME}</a>
      <nav aria-label="Primary">
        <a href="#skills">Browse skills</a>
        <a href="https://github.com/priyanshu14077/claude-skills" rel="noopener">GitHub</a>
      </nav>
    </div>
    <div class="container hero-copy">
      <p class="eyebrow">Open source · MIT licensed</p>
      <h1>187 free Claude skills</h1>
      <p class="lead">{html.escape(SITE_DESC)}</p>
      <p class="hero-meta">{len(skills)} skills · coding, business, design, and everyday life</p>
    </div>
  </header>
  <main id="main" class="container">
    <section id="skills" aria-labelledby="skills-heading">
      <h2 id="skills-heading">Browse all skills</h2>
      <p>Each page includes the full skill instructions, install steps, and structured metadata for search and AI answer engines.</p>
      {''.join(cards)}
    </section>
    <section id="faq" class="faq" aria-labelledby="faq-heading">
      <h2 id="faq-heading">FAQ</h2>
      <dl>
        <dt>What is a Claude skill?</dt>
        <dd>A folder with a <code>SKILL.md</code> file that teaches Claude how to do a specific job. Claude loads it when a task matches its description.</dd>
        <dt>Where do skills go?</dt>
        <dd>Personal skills: <code>~/.claude/skills/&lt;name&gt;/SKILL.md</code>. Project skills: <code>.claude/skills/</code> in your repo root.</dd>
        <dt>Are these free?</dt>
        <dd>Yes. The upstream library is MIT licensed.</dd>
      </dl>
    </section>
  </main>
  <footer class="site-footer">
    <div class="container">
      <p>Data sourced from <a href="https://www.onewave-ai.com/resources/claude-skills" rel="noopener">OneWave AI</a>. Upstream repo: <a href="https://github.com/OneWave-AI/claude-skills" rel="noopener">OneWave-AI/claude-skills</a>.</p>
    </div>
  </footer>
</body>
</html>
"""


def write_styles() -> None:
    assets_dir = OUTPUT / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    css = """:root {
  color-scheme: light dark;
  --bg: #0b1220;
  --surface: #121a2b;
  --text: #e5eefb;
  --muted: #9fb0c9;
  --accent: #7cb6ff;
  --border: #24324a;
  --max: 920px;
  font-family: Inter, system-ui, sans-serif;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  line-height: 1.65;
}
a { color: var(--accent); }
.container { width: min(100% - 2rem, var(--max)); margin: 0 auto; }
.site-header {
  border-bottom: 1px solid var(--border);
  background: rgba(11, 18, 32, 0.95);
}
.site-header.hero { padding-bottom: 2rem; }
.header-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 1rem 0;
}
.brand { color: var(--text); text-decoration: none; font-weight: 700; }
nav a { margin-left: 1rem; text-decoration: none; }
.hero-copy { padding: 1rem 0 2rem; }
.eyebrow {
  text-transform: uppercase;
  letter-spacing: 0.12em;
  font-size: 0.78rem;
  color: var(--muted);
}
.lead { font-size: 1.125rem; color: #d7e4f7; }
.hero-meta { color: var(--muted); }
.breadcrumb { color: var(--muted); font-size: 0.95rem; margin: 1.5rem 0; }
h1, h2, h3 { line-height: 1.2; }
.skill-content pre,
.install pre {
  overflow: auto;
  padding: 1rem;
  border-radius: 12px;
  background: var(--surface);
  border: 1px solid var(--border);
}
.skill-content code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.category-block { margin: 2rem 0 2.5rem; }
.skill-grid {
  list-style: none;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 1rem;
}
.skill-grid a {
  display: block;
  padding: 1rem;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--surface);
  text-decoration: none;
  color: inherit;
  min-height: 100%;
}
.skill-grid strong { display: block; margin-bottom: 0.35rem; }
.skill-grid span { color: var(--muted); font-size: 0.92rem; }
.faq dt { font-weight: 700; margin-top: 1rem; }
.faq dd { margin: 0.25rem 0 0; color: #d7e4f7; }
.site-footer {
  margin-top: 3rem;
  padding: 1.5rem 0 2rem;
  border-top: 1px solid var(--border);
  color: var(--muted);
  font-size: 0.95rem;
}
.skip-link {
  position: absolute;
  left: -9999px;
}
.skip-link:focus {
  left: 1rem;
  top: 1rem;
  background: #fff;
  color: #000;
  padding: 0.5rem 1rem;
  z-index: 1000;
}
"""
    (OUTPUT / "assets" / "styles.css").write_text(css, encoding="utf-8")


def write_sitemap(skills: list[dict[str, str]]) -> None:
    today = datetime.now(timezone.utc).date().isoformat()
    urls = [f"  <url><loc>{SITE_URL}/</loc><lastmod>{today}</lastmod></url>"]
    for skill in skills:
        urls.append(
            f"  <url><loc>{SITE_URL}/skills/{skill['slug']}/</loc><lastmod>{today}</lastmod></url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (OUTPUT / "sitemap.xml").write_text(xml, encoding="utf-8")
    (OUTPUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")


def load_skills() -> list[dict[str, str]]:
    manifest = json.loads((SCRAPED / "manifest.json").read_text(encoding="utf-8"))
    skills: list[dict[str, str]] = []
    for entry in manifest["pages"]:
        slug = entry["slug"]
        page_html = (SCRAPED / slug / "page.html").read_text(encoding="utf-8")
        meta = extract_page_meta(page_html, slug)
        skills.append(meta)
    return skills


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_styles()
    skills = load_skills()

    (OUTPUT / "index.html").write_text(render_index(skills), encoding="utf-8")

    for skill in skills:
        slug = skill["slug"]
        md_path = SCRAPED / slug / "SKILL.md"
        skill_html = markdown_to_html(md_path.read_text(encoding="utf-8"))
        out_dir = OUTPUT / "skills" / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(render_skill_page(skill, skill_html), encoding="utf-8")

    write_sitemap(skills)
    print(f"Generated {len(skills) + 1} HTML pages in {OUTPUT}")


if __name__ == "__main__":
    main()
