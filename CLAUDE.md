# drcarton.ch

Static site on GitHub Pages (custom domain via `CNAME`). Merging to `main` = live in ~1 min.

## Home page and languages
- `index.html` is the German home page **and the source** for the other languages.
- `/en/`, `/fr/`, `/it/`, `/rm/` are generated from it: after any change to `index.html`, run
  `node _tools/build-langs.js` (Playwright) and commit all five files.
  The script renders each language with the page's own `applyLang` tables (`T`, `ST` in the inline script),
  writes the SEO head between `<!-- seo:start -->` / `<!-- seo:end -->` (title, description, canonical,
  hreflang, Open Graph, JSON-LD with the stock lots as Products/Offers and the FAQ), and is idempotent.
  Titles/descriptions per language live in `LANGS` in the script.
- Language switcher navigates between those URLs and remembers the choice (`localStorage dc-lang`).
  Only `/` sends a visitor to their language (old `#en` links, saved choice, browser language); crawlers stay on `/`.
- Images live in `img/` as webp (no base64 in HTML). Stock lot photos: `img/lotN.webp`, max ~800px wide.

## Other pages
- Landing pages in `<slug>/index.html` (DE, plus EN/FR/IT ones that form an hreflang cluster with
  `gebrauchte-kartons-kaufen-zuerich`). Their stock tables are hand-written: update them when the stock changes.
- Add every public page to `sitemap.xml` and `llms.txt`. Share image: `og-image.png` (1200×630).
- IndexNow key file: the 32-hex `.txt` file at the root (used to ping Bing/Yandex after deploys).

## Stock pages, guides, feed (`python3 _tools/build-pages.py`)
- Run after `build-langs.js` whenever the stock (LOTDATA in `index.html`) or a guide changes; then run
  `build-langs.js` once more so the home footer/Product URLs match. Both scripts are idempotent.
- Writes `bestand/` (hub + one page per lot, slug `karton-LxBxH-place`), the guides `karton-preise-schweiz/`,
  `kartons-pro-palette/`, `kartons-lieferung-schweiz/`, `ueber-uns/`, `stock.json`, the stock section of
  `llms.txt`, sitemap entries and footer links on every page. It prints lot pages that are no longer in
  LOTDATA: delete those folders and their sitemap lines when a lot is sold.
