# Claude Skills Library

Local mirror of the [OneWave AI Claude Skills library](https://www.onewave-ai.com/resources/claude-skills) with scraped sources, upstream files, and SEO/AEO static pages.

## What's included

| Path | Description |
|------|-------------|
| `scraped-pages/` | Raw HTML + extracted `SKILL.md` for all **187** landing-page links |
| `claude-skills/` | Full upstream GitHub mirror (**205** skills, includes reference files) |
| `site/` | SEO/AEO optimised static HTML (**188** pages: index + 187 skills) |
| `scrape_pages.py` | Scraper for OneWave skill pages |
| `generate_site.py` | Builds the static HTML site from scraped data |

## Commands

```bash
# Re-scrape linked pages from OneWave
python3 scrape_pages.py

# Regenerate SEO HTML site
python3 generate_site.py

# Preview locally
python3 -m http.server 8080 --directory site
```

## Deploy (GitHub Pages)

Publish the `site/` folder via GitHub Pages. Default canonical URL in generated pages:

`https://priyanshu14077.github.io/claude-skills`

Override when regenerating:

```bash
SITE_URL=https://your-domain.com python3 generate_site.py
```

## Install a skill into Claude Code

```bash
mkdir -p ~/.claude/skills/agent-army
cp claude-skills/agent-army/SKILL.md ~/.claude/skills/agent-army/
```

Or clone upstream directly:

```bash
git clone https://github.com/OneWave-AI/claude-skills.git ~/.claude/skills
```

## Source attribution

- Website: [onewave-ai.com/resources/claude-skills](https://www.onewave-ai.com/resources/claude-skills)
- Upstream repo: [OneWave-AI/claude-skills](https://github.com/OneWave-AI/claude-skills) (MIT)
