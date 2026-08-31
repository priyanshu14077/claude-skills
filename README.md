# OneWave Claude Skills — Scraped Pages

Source landing page: [https://www.onewave-ai.com/resources/claude-skills](https://www.onewave-ai.com/resources/claude-skills)

This project saves the **source of every skill page linked from that landing page** (187 pages).

## Output

```
scraped-pages/
├── _landing/
│   └── page.html          # landing page HTML source
├── agent-army/
│   ├── page.html          # full HTML source of the skill page
│   ├── SKILL.md           # skill content from the "What it does" section
│   └── meta.json          # url, slug, byte size
├── code-review-pro/
│   └── ...
└── manifest.json          # index of all scraped pages
```

## Re-scrape

```bash
python3 scrape_pages.py
```

## Notes

- `page.html` is the raw HTML returned by each linked URL.
- `SKILL.md` is extracted from the rendered skill content on each detail page.
- The separate `claude-skills/` folder is a GitHub clone of the upstream repo (205 skills, includes extra reference files). Use `scraped-pages/` if you specifically want what is linked from the landing page.
