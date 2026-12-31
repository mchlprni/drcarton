# drcarton.ch

Static site on GitHub Pages (`CNAME` + `https_enforced: true`). Merging to `main` = live in ~1 min.

## Single Source of Truth (`data/lots.json` + `python3 _tools/build-pages.py`)
- Edit inventory, prices, dimensions, quantities, or locations in **`data/lots.json`**.
- Run **`python3 _tools/build-pages.py`** (zero external dependencies, Python 3 stdlib only — Playwright/Chromium is **no longer required**!).
- It writes in one linear pass:
  - Homepages `/`, `/en/`, `/fr/`, `/it/`, `/rm/` (via `_tools/home.py`): lot cards between `<!--lots:start-->`/`<!--lots:end-->`, the `ItemList` in the JSON-LD, the inquiry-cart lot list, the lowest price in the meta descriptions. Never hand-edit those parts.
  - `bestand/` (hub with `OfferCatalog` + `AggregateOffer` + `DataFeed`) and one page per lot (`bestand/karton-LxBxH-place/`)
  - `karton-preise-schweiz/`, `kartons-pro-palette/`, `kartons-lieferung-schweiz/`, `ueber-uns/`
  - `kartonschachteln-kaufen/` and the photo grids between `<!--lots-grid-->` markers on the "used boxes" landing pages
  - Stock tables (`<tbody>`) on all 9 landing pages that list live inventory
  - `stock.json` (v2.0 feed), `sitemap.xml` (hreflang clusters + `<image:image>`), `llms.txt`, `llms-full.txt`
  - Footer lot links on every page. The rest of the footer (WhatsApp, mail, Instagram @drcarton.ch buttons) is in `footer_html()` for generated pages and hand-stamped in the homepages and landing pages: change both.
- Lot fields: `qty`/`total` are for the whole lot; `pallets` = lot split over N pallets; `pallets_available` = qty/total are **per pallet** and N pallets exist; `img_pos` = CSS object-position for the card photo; `alt_de/en/fr/it/rm` = alt text per language. Save lot photos under `img/` (CI refuses hotlinked images).
- Homepage wording per language (card labels, quantity phrasing, WhatsApp text, JSON-LD names) lives in `data/i18n/<lang>.json`.
- If a lot is removed from `data/lots.json`, delete the stale folder it prints and re-run `build-pages.py`.

## Homepages (`index.html`, `/en/`, `/fr/`, `/it/`, `/rm/`)
- Each language URL is pre-rendered static HTML with its own full JSON-LD graph (`Organization`, `WebSite`, `WebPage` with `speakable`, `Service`, `ItemList`/`Product`/`Offer` with `priceValidUntil` + `priceSpecification` + `shippingDetails`, `FAQPage`).
- Shared `<symbol>` / `<pattern>` SVG sprite (`data/watermark.svg` + repeated icons) uses `width="0" height="0" style="position:absolute;overflow:hidden"` (never `hidden`!) so patterns render reliably across Safari, Chrome, and Firefox.
- Interactive JS is slimmed to **~4 KB per page** (lots shown on request, keyboard-accessible language switcher). Zero 5-language dictionaries shipped to browsers.
- HTTPS is enforced at the GitHub Pages edge (`https_enforced: true`) — no inline HTTP→HTTPS `<script>` redirects needed.

## Which page is for which search (31 Dec 2026, one page per search, so they don't compete)
- "gebrauchte kartons (kaufen) zürich" → `gebrauchte-kartons-kaufen-zuerich/`, the first query that brought clicks. Keep its title, H1 and URL; EN/FR/IT versions are its hreflang twins.
- "gebrauchte kartons kaufen (schweiz)", "versandkartons gebraucht" → `versandkartons-gebraucht-schweiz/` · "kartonschachteln kaufen" → `kartonschachteln-kaufen/` · "umzugskartons gebraucht", "zügelkartons" → `umzugskartons-zuerich/` · "gebrauchte kartons verkaufen / abgeben" → `kartons-verkaufen-restposten/` · "karton restposten" → `bestand/`.
- No copies of a page per city. Say plainly that listed lots are new surplus and used boxes come on request.
- On hand-written landing pages the `FAQPage` JSON-LD must repeat the visible questions word for word.

## CI & IndexNow
- `.github/workflows/ci-validate.yml` runs on every PR/push: rebuilds via `build-pages.py`, validates JSON-LD/links/hreflang/`llms.txt`/`llms-full.txt`, checks that all 5 homepages (cards, JSON-LD, cart) list exactly the lots of `data/lots.json`, and pings IndexNow automatically on `main`.
- `_config.yml` excludes `CLAUDE.md`, `README.md`, `_tools`, and `data` from public GitHub Pages output (`stock.json` is the public JSON feed).
- `surplus-20/` has its own generator and `sitemap.xml` (see below); the main validator skips it, but CI rebuilds it and fails if the committed pages differ from the data.

## Design system (30 Dec 2026)
One stylesheet for every page and all mini sites: **`assets/site.css`**. No `<style>` blocks in pages. The two build scripts stamp its `?v=` hash, so run both after editing it.
Use the tokens in `:root`; never type a raw spacing, font size, radius or colour in a rule.
- **Spacing** 4 8 12 16 24 32 48. **Radius** 8 buttons and controls, 12 pictures and cards, 16 the contact panel and speech bubbles.
- **Type** display 64/48/40 (computer/tablet/phone), title 40/32, heading 24, lead 20/16, body 16, small 14. Bricolage Grotesque 800 for headings and prices, Archivo 400 text and 600 labels and buttons.
- **Buttons** `.btn` outline, `.btn-solid` ink (have/need), `.btn-wa` green, only for WhatsApp; 44px high. **Icons** 24 grid, 20px, 1.75 stroke.
- **Decoration** the yellow marker in the hero headline is the only one. No tilts, dot patterns, underlined headings, hover lifts or shadows (only the language menu and the cart float).
- **No borders around lots** (Michele, 19 and 30 Dec), on lot cards or picture grids like "Weitere Posten".
- **Talking comes first (Michele, 30 Dec)** Companies talk to Dr Carton on WhatsApp. Never call him an AI on the site: he is a service that places surplus boxes and goods, and we *aim* to reply quickly, no minutes promised (Michele, 30 Dec); he also finds what is not listed. The homepages must not look like a shop. Hero: the "Ihre ungenutzten Kartons sind kein Abfall" headline (Michele wants to keep it), two buttons that open WhatsApp, a drawn arrow, and nothing else but conversations in free speech bubbles that write themselves in a loop. They follow how Pera (who is Dr Carton) really handles cases, asked on 30 Dec; never promise what he does not: no guaranteed find or date, no price before stock and transport are confirmed, no names of the parties. Bubbles only: no imitation of the WhatsApp screen (Michele found it fake). Texts in `data/i18n/<lang>.json` under `talk` (`< ` company, `> ` Dr Carton, `- ` time passed, `[pallets]` photo of a real lot), markup `talk_html()` in `_tools/home.py`, behaviour `assets/talk.js`. Dr Carton's picture with the three medals is in "Warum uns wählen?" (`.why`), one reason per medal. Then a few lots (3, tablet 4; "Alle Posten zeigen" opens the rest) and "Nicht dabei, was Sie brauchen?".
- **Cart (Michele, 30 Dec)** a lot card has one button, "Danach fragen" / "✓ Ausgewählt", never WhatsApp. Chosen lots go into the floating cart (max 480px wide, centred, 16px from the edges on phones); only there people pick WhatsApp or e-mail. One-line button texts. Behaviour `assets/cart.js`, words `data/cart.json`, markup `cart_html()`/`add_button()` in `_tools/home.py`, shared with surplus-20.
- **Dark mode** follows the device, through the tokens only: `--on-cta` is the text on green. Brand themes set their light colours in light mode only.
- **Pictures are 3D (Michele, 30 Dec)**: Dr Pera is the upright yellow-green pear with oval eyes and a white cross on the cheek, no mouth or coat; no more 2D drawings. In scenes he acts: rubber arms and legs, white gloves, green shoes, eyes and brows that change. Every picture gets its own action, tilt and expression, never the same pear pasted in (Michele, 30 Dec): out of a phone, on calls on the globe, driving the truck, tossing coins, under a leaf, lifting, juggling. The logo and icons keep the plain pear. He is number one, but not alone: the people (worried warehouse worker, seller, buyer) stay, as small glossy toy figures with the same eyes. `img/help.webp` 1000x560 is the "Nicht dabei" card. All pictures are Blender renders with a transparent background, the tile colour is `--panel` in CSS, so they follow dark mode and the brand themes. `img/step*`, `adv*`, `type*` 800x667, `hero` 900x900, `medal*` 240x304, `logo.webp` (header, footer; the Instagram-style picture), `mark.webp` (photo watermark), `favicon-48.png`, `icon-*`, `apple-touch-icon.png`, `og-image.jpg`. When an icon changes, raise its `?v=`.
- **Lot card** size, price, total, then quantity, condition, place. What is the same for every lot (delivery) is said once, under the heading. Unknown facts are left out.
- Phones: illustrations sit beside their text; stock tables drop condition and place so prices stay visible.

## Mini sites (`surplus-20/`): one engine, never hand-edit the HTML
- Run **`python3 _tools/build-surplus.py`** after any change, commit the output. It writes the hub and all 20 brands (DE + EN), `assets/`, `sitemap.xml`, `llms.txt`.
- **`data/surplus.json`**: brands (copy, `theme` colours, `illustrations`, `lots`). **`data/surplus-text.json`**: wording shared by all brands.
- CSS is `/assets/site.css`, shared with Dr Carton; the icon sprite comes from `index.html` at build time. A brand theme changes colours only. Footer and language switcher follow Dr Carton.
- Add a brand: new entry in `data/surplus.json`; optional icon at `surplus-20/<slug>/icon.svg` (used in header, footer, favicon, photo mark). Lot photos go in `surplus-20/<slug>/img/`, as files, never base64.
- **Photo mark (Michele, 22 Dec 2026): exactly one.** Upload photos WITHOUT any name printed on them; the build adds the brand icon, or the brand name if there is no icon. `"photo_marked": true` = the name is already printed in the file, so nothing is added; remove the flag when a clean photo replaces it.
- **All 20 brands stay visible and share one format (Michele, 22 Dec 2026):** same sections in the same order as Dr Carton, hero photo cropped to 4:3. A brand may differ only in copy, colours, icon and pictures; do not add per-brand layout options.
- No "Aktuelles Lot" pill. `"example": true` keeps the "Beispiel-Lot" label: use it for every lot that is not real.
