# drcarton.ch

Static site on GitHub Pages (`CNAME` + `https_enforced: true`). Merging to `main` = live in ~1 min.

## Single Source of Truth (`data/lots.json` + `python3 _tools/build-pages.py`)
- Edit inventory, prices, dimensions, quantities, or locations in **`data/lots.json`**.
- Run **`python3 _tools/build-pages.py`** (zero external dependencies, Python 3 stdlib only — Playwright/Chromium is **no longer required**!).
- It writes in one linear pass:
  - Homepages `/`, `/en/`, `/fr/`, `/it/`, `/rm/` (via `_tools/home.py`): lot cards between `<!--lots:start-->`/`<!--lots:end-->`, the `ItemList` in the JSON-LD, the inquiry-cart lot list, the lowest price in the meta descriptions. Never hand-edit those parts.
  - `bestand/` (hub with `OfferCatalog` + `AggregateOffer` + `DataFeed`) and one page per lot (`bestand/karton-LxBxH-place/`)
  - `karton-preise-schweiz/`, `kartons-pro-palette/`, `kartons-lieferung-schweiz/`, `ueber-uns/`
  - Stock tables (`<tbody>`) on all 9 landing pages that list live inventory
  - `stock.json` (v2.0 feed), `sitemap.xml` (hreflang clusters + `<image:image>`), `llms.txt`, `llms-full.txt`
  - Footer lot links on every page. The rest of the footer (WhatsApp, mail, Instagram @drcarton.ch buttons) is in `footer_html()` for generated pages and hand-stamped in the homepages and landing pages: change both.
- Lot fields: `qty`/`total` are for the whole lot; `pallets` = lot split over N pallets; `pallets_available` = qty/total are **per pallet** and N pallets exist; `img_pos` = CSS object-position for the card photo; `alt_de/en/fr/it/rm` = alt text per language. Save lot photos under `img/` (CI refuses hotlinked images).
- Homepage wording per language (card labels, quantity phrasing, WhatsApp text, JSON-LD names) lives in `data/i18n/<lang>.json`.
- If a lot is removed from `data/lots.json`, delete the stale folder it prints and re-run `build-pages.py`.

## Homepages (`index.html`, `/en/`, `/fr/`, `/it/`, `/rm/`)
- Each language URL is pre-rendered static HTML with its own full JSON-LD graph (`Organization`, `WebSite`, `WebPage` with `speakable`, `Service`, `ItemList`/`Product`/`Offer` with `priceValidUntil` + `priceSpecification` + `shippingDetails`, `FAQPage`).
- Shared `<symbol>` / `<pattern>` SVG sprite (`data/watermark.svg` + repeated icons) uses `width="0" height="0" style="position:absolute;overflow:hidden"` (never `hidden`!) so patterns render reliably across Safari, Chrome, and Firefox.
- Interactive JS is slimmed to **~4 KB per page** (multi-lot inquiry cart, have/need WhatsApp+email pre-fill, keyboard-accessible language switcher). Zero 5-language dictionaries shipped to browsers.
- HTTPS is enforced at the GitHub Pages edge (`https_enforced: true`) — no inline HTTP→HTTPS `<script>` redirects needed.

## CI & IndexNow
- `.github/workflows/ci-validate.yml` runs on every PR/push: rebuilds via `build-pages.py`, validates JSON-LD/links/hreflang/`llms.txt`/`llms-full.txt`, checks that all 5 homepages (cards, JSON-LD, cart) list exactly the lots of `data/lots.json`, and pings IndexNow automatically on `main`.
- `_config.yml` excludes `CLAUDE.md`, `README.md`, `_tools`, and `data` from public GitHub Pages output (`stock.json` is the public JSON feed).
- `surplus-20/` has its own generator and `sitemap.xml` (see below); the main validator skips it, but CI rebuilds it and fails if the committed pages differ from the data.

## Mini sites (`surplus-20/`): one engine, never hand-edit the HTML
- Run **`python3 _tools/build-surplus.py`** after any change, commit the output. It writes the hub and all 20 brands (DE + EN), `assets/`, `sitemap.xml`, `llms.txt`.
- **`data/surplus.json`**: brands (copy, `theme` colours, `illustrations`, `lots`). **`data/surplus-text.json`**: wording shared by all brands.
- CSS and icon sprite come from the Dr Carton homepage (`index.html`) at build time, so a style change there reaches every mini site on the next build. Footer and language switcher follow Dr Carton.
- Add a brand: new entry in `data/surplus.json`; optional icon at `surplus-20/<slug>/icon.svg` (used in header, footer, favicon, photo mark). Lot photos go in `surplus-20/<slug>/img/`, as files, never base64.
- **Photo mark (Michele, 22 Dec 2026): exactly one.** Upload photos WITHOUT any name printed on them; the build adds the brand icon, or the brand name if there is no icon. `"photo_marked": true` = the name is already printed in the file, so nothing is added; remove the flag when a clean photo replaces it.
- **All 20 brands stay visible and share one format (Michele, 22 Dec 2026):** same sections in the same order as Dr Carton, hero photo cropped to 4:3. A brand may differ only in copy, colours, icon and pictures; do not add per-brand layout options.
- No "Aktuelles Lot" pill. `"example": true` keeps the "Beispiel-Lot" label: use it for every lot that is not real.
