# drcarton.ch

Static site on GitHub Pages (`CNAME` + `https_enforced: true`). Merging to `main` = live in ~1 min.

## Single Source of Truth (`data/lots.json` + `python3 _tools/build-pages.py`)
- Edit inventory, prices, dimensions, quantities, or locations in **`data/lots.json`**.
- Run **`python3 _tools/build-pages.py`** (zero external dependencies, Python 3 stdlib only — Playwright/Chromium is **no longer required**!).
- It writes in one linear pass:
  - `bestand/` (hub with `OfferCatalog` + `AggregateOffer` + `DataFeed`) and one page per lot (`bestand/karton-LxBxH-place/`)
  - `karton-preise-schweiz/`, `kartons-pro-palette/`, `kartons-lieferung-schweiz/`, `ueber-uns/`
  - Stock tables (`<tbody>`) on all 9 landing pages that list live inventory
  - `stock.json` (v2.0 feed), `sitemap.xml` (hreflang clusters + `<image:image>`), `llms.txt`, `llms-full.txt`
  - Footer links on every page
- If a lot is removed from `data/lots.json`, delete the stale folder it prints and re-run `build-pages.py`.

## Homepages (`index.html`, `/en/`, `/fr/`, `/it/`, `/rm/`)
- Each language URL is pre-rendered static HTML with its own full JSON-LD graph (`Organization`, `WebSite`, `WebPage` with `speakable`, `Service`, `ItemList`/`Product`/`Offer` with `priceValidUntil` + `priceSpecification` + `shippingDetails`, `FAQPage`).
- Shared `<symbol>` / `<pattern>` SVG sprite (`data/watermark.svg` + repeated icons) uses `width="0" height="0" style="position:absolute;overflow:hidden"` (never `hidden`!) so patterns render reliably across Safari, Chrome, and Firefox.
- Interactive JS is slimmed to **~4 KB per page** (multi-lot inquiry cart, have/need WhatsApp+email pre-fill, keyboard-accessible language switcher). Zero 5-language dictionaries shipped to browsers.
- HTTPS is enforced at the GitHub Pages edge (`https_enforced: true`) — no inline HTTP→HTTPS `<script>` redirects needed.

## CI & IndexNow
- `.github/workflows/ci-validate.yml` runs on every PR/push: rebuilds via `build-pages.py`, validates JSON-LD/links/hreflang/`llms.txt`/`llms-full.txt`, and pings IndexNow automatically on `main`.
- `_config.yml` excludes `CLAUDE.md`, `README.md`, `_tools`, and `data` from public GitHub Pages output (`stock.json` is the public JSON feed).
