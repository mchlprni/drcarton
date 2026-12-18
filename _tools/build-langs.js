// Builds the language versions of the home page from index.html (the German source).
//   node _tools/build-langs.js
// Writes: index.html (de, in place), en/index.html, fr/index.html, it/index.html, rm/index.html.
// Each page gets its own <title>, description, canonical, hreflang cluster, Open Graph and JSON-LD
// (Organization, WebSite, WebPage, Service, FAQPage and the current stock as Products with Offers,
// priceSpecification, shippingDetails and additionalProperty), all filled between <!-- seo:start -->
// and <!-- seo:end -->. Body text comes from the page's own translation tables (applyLang), rendered
// in Chromium, so edit copy in index.html and re-run this.
// Needs Playwright (preinstalled in Claude's cloud environment; otherwise `npx playwright`).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const SITE = 'https://drcarton.ch';
const TODAY_DATE = new Date();
const TODAY = TODAY_DATE.toISOString().slice(0, 10);
const PRICE_VALID_UNTIL = new Date(TODAY_DATE.getTime() + 90 * 86400000).toISOString().slice(0, 10);

const LANGS = {
  de: {
    path: '/', hreflang: 'de-CH', locale: 'de_CH', inLanguage: 'de-CH',
    title: 'Gebrauchte Kartons Zürich – kaufen & verkaufen | Dr Carton',
    desc: 'Gebrauchte und surplus Kartons in Zürich palettenweise kaufen oder verkaufen: bis 50% günstiger als neu, ab CHF 0.66/Stk., Direktlieferung Schweiz.',
    ogAlt: 'Dr Carton – gebrauchte Kartons und Versandkarton-Restposten in Zürich',
    carton: 'Karton', category: 'Wellpappe-Kartons / Versandkartons', unitText: 'Stück',
    service: 'Vermittlung gebrauchter und surplus Kartons, palettenweise',
    stockName: 'Aktueller Bestand gebrauchter und surplus Kartons',
    propVol: 'Volumen', propWall: 'Wellpappe', wallDouble: 'Doppelwelle', wallReq: 'auf Anfrage',
    descTpl: (l) => `${l.qtyText} neue${l.isDouble ? ' Doppelwelle-' : ' '}Restposten-Kartons ${l.size} in ${l.place}. Preis CHF ${l.price}/${l.unitText} exkl. MwSt., Direktlieferung Schweiz.`,
  },
  en: {
    path: '/en/', hreflang: 'en', locale: 'en_GB', inLanguage: 'en',
    title: 'Used Cardboard Boxes Zurich – Buy & Sell Pallets | Dr Carton',
    desc: 'Buy or sell used and surplus cardboard boxes by the pallet in Zurich & Switzerland: up to 50% cheaper than new, from CHF 0.66/box, direct delivery.',
    ogAlt: 'Dr Carton – used and surplus cardboard boxes in Zurich',
    carton: 'Carton', category: 'Cardboard boxes / shipping cartons', unitText: 'piece',
    service: 'Brokering used and surplus cardboard boxes by the pallet',
    stockName: 'Current stock of used and surplus cartons',
    propVol: 'Volume', propWall: 'Wall type', wallDouble: 'Double-wall', wallReq: 'On request',
    descTpl: (l) => `${l.qtyText} new${l.isDouble ? ' double-wall' : ''} surplus cartons ${l.size} in ${l.place}. CHF ${l.price}/${l.unitText} excl. VAT, direct delivery across Switzerland.`,
  },
  fr: {
    path: '/fr/', hreflang: 'fr-CH', locale: 'fr_CH', inLanguage: 'fr-CH',
    title: 'Cartons usagés Zurich – achat & vente palette | Dr Carton',
    desc: "Achetez ou vendez des cartons usagés et surplus par palette à Zurich et en Suisse : jusqu'à 50% moins cher, dès CHF 0.66/pièce, livraison directe.",
    ogAlt: 'Dr Carton – cartons usagés et surplus à Zurich',
    carton: 'Carton', category: 'Cartons ondulés / cartons d’expédition', unitText: 'pièce',
    service: 'Courtage de cartons usagés et surplus par palette',
    stockName: 'Stock actuel de cartons usagés et surplus',
    propVol: 'Volume', propWall: 'Cannelure', wallDouble: 'Double cannelure', wallReq: 'Sur demande',
    descTpl: (l) => `${l.qtyText} cartons surplus neufs${l.isDouble ? ' double cannelure' : ''} ${l.size} à ${l.place}. CHF ${l.price}/${l.unitText} hors TVA, livraison directe en Suisse.`,
  },
  it: {
    path: '/it/', hreflang: 'it-CH', locale: 'it_CH', inLanguage: 'it-CH',
    title: 'Scatole usate Zurigo – compra & vendi a pallet | Dr Carton',
    desc: 'Compra o vendi scatole usate e surplus a pallet a Zurigo e in Svizzera: fino al 50% in meno del nuovo, da CHF 0.66/pezzo, consegna diretta.',
    ogAlt: 'Dr Carton – scatole di cartone usate e surplus a Zurigo',
    carton: 'Scatola di cartone', category: 'Scatole in cartone ondulato / spedizione', unitText: 'pezzo',
    service: 'Intermediazione di scatole di cartone usate e surplus a pallet',
    stockName: 'Disponibilità attuale di scatole usate e surplus',
    propVol: 'Volume', propWall: 'Onda', wallDouble: 'Doppia onda', wallReq: 'Su richiesta',
    descTpl: (l) => `${l.qtyText} scatole surplus nuove${l.isDouble ? ' doppia onda' : ''} ${l.size} a ${l.place}. CHF ${l.price}/${l.unitText} IVA esclusa, consegna diretta in Svizzera.`,
  },
  rm: {
    path: '/rm/', hreflang: 'rm-CH', locale: 'rm_CH', inLanguage: 'rm-CH',
    title: 'Cartuns duvrads Turitg – cumprar & vender | Dr Carton',
    desc: 'Cumprai u vendai cartuns duvrads e surplus per paletta a Turitg ed en Svizra: fin 50% pli bun, da CHF 0.66 il toc, furniziun directa senza magazin.',
    ogAlt: 'Dr Carton – cartuns duvrads e surplus a Turitg',
    carton: 'Cartun', category: 'Cartuns da spediziun', unitText: 'toc',
    service: 'Intermediaziun da cartuns duvrads e surplus per paletta',
    stockName: 'Stock actual da cartuns duvrads e surplus',
    propVol: 'Volumen', propWall: 'Unda', wallDouble: 'Dubla unda', wallReq: 'Sin dumonda',
    descTpl: (l) => `${l.qtyText} cartuns surplus novs${l.isDouble ? ' dubla unda' : ''} ${l.size} a ${l.place}. CHF ${l.price}/${l.unitText} excl. TPV, furniziun directa en Svizra.`,
  },
};

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const MIME = { '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.html': 'text/html' };

function seoBlock(code, data) {
  const L = LANGS[code];
  const url = SITE + L.path;
  const org = SITE + '/#organization';
  const alternates = Object.values(LANGS)
    .map((x) => `    <link rel="alternate" hreflang="${x.hreflang}" href="${SITE}${x.path}" />`)
    .concat([`    <link rel="alternate" hreflang="x-default" href="${SITE}/" />`]).join('\n');
  const ogAlt = Object.values(LANGS).filter((x) => x !== L)
    .map((x) => `    <meta property="og:locale:alternate" content="${x.locale}" />`).join('\n');
  const products = data.lots.map((l) => {
    const dims = (l.size.match(/\d+/g) || []).map(Number);
    const vol = dims.length === 3 ? ((dims[0] * dims[1] * dims[2]) / 1e6).toFixed(1) : null;
    const isDouble = /doppel|double|2-wellig|doppia|dubla/i.test(l.wall || l.alt || '');
    const desc = L.descTpl({ qtyText: l.qtyNum ? String(l.qtyNum) : l.qty, isDouble, size: l.size, place: l.place, price: l.price, unitText: L.unitText });
    const additionalProperty = [];
    if (vol) additionalProperty.push({ '@type': 'PropertyValue', name: L.propVol, value: `${vol} L` });
    additionalProperty.push({ '@type': 'PropertyValue', name: L.propWall, value: isDouble ? L.wallDouble : L.wallReq });
    return {
      '@type': 'Product',
      '@id': `${url}#lot-${l.n}`,
      name: `${L.carton} ${l.size} – ${l.place}`,
      description: desc,
      image: SITE + l.img,
      sku: `DC-LOT-${l.n}`,
      brand: { '@id': org },
      category: L.category,
      itemCondition: 'https://schema.org/NewCondition',
      url: l.page ? SITE + l.page : `${url}#lot-${l.n}`,
      additionalProperty,
      offers: {
        '@type': 'Offer',
        url: l.page ? SITE + l.page : `${url}#lot-${l.n}`,
        price: l.price,
        priceCurrency: 'CHF',
        priceValidUntil: PRICE_VALID_UNTIL,
        valueAddedTaxIncluded: false,
        availability: 'https://schema.org/InStock',
        itemCondition: 'https://schema.org/NewCondition',
        priceSpecification: {
          '@type': 'UnitPriceSpecification',
          price: l.price,
          priceCurrency: 'CHF',
          valueAddedTaxIncluded: false,
          unitCode: 'H87',
          unitText: L.unitText,
        },
        shippingDetails: {
          '@type': 'OfferShippingDetails',
          shippingDestination: { '@type': 'DefinedRegion', addressCountry: 'CH' },
          deliveryTime: {
            '@type': 'ShippingDeliveryTime',
            transitTime: { '@type': 'QuantitativeValue', minValue: 5, maxValue: 10, unitCode: 'DAY' },
          },
        },
        inventoryLevel: { '@type': 'QuantitativeValue', value: l.qtyNum },
        areaServed: 'CH',
        seller: { '@id': org },
      },
    };
  });
  const graph = {
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': 'Organization', '@id': org, name: 'Dr Carton', alternateName: ['DrCarton', 'Dr. Carton'], url: SITE + '/',
        logo: { '@type': 'ImageObject', url: SITE + '/img/icon-512.png', width: 512, height: 512 },
        image: SITE + '/og-image.png',
        email: 'info@drcarton.ch', telephone: '+41783463637',
        slogan: 'Wiederverwendung vor Recycling',
        description: 'Dr Carton matches unused, used and surplus cartons with companies that need them, by the pallet, with direct delivery in the Zurich area and across Switzerland.',
        address: { '@type': 'PostalAddress', addressLocality: 'Zürich', addressRegion: 'ZH', addressCountry: 'CH' },
        areaServed: [{ '@type': 'City', name: 'Zürich' }, { '@type': 'Country', name: 'Switzerland' }],
        knowsAbout: ['used cartons', 'surplus cartons', 'gebrauchte Kartons', 'Versandkartons', 'Karton Restposten', 'Umzugskartons', 'Doppelwelle Karton', 'circular economy', 'reuse before recycling'],
        parentOrganization: { '@type': 'Organization', name: 'Peroni.ch', url: 'https://peroni.ch/' },
        contactPoint: { '@type': 'ContactPoint', contactType: 'sales', email: 'info@drcarton.ch', telephone: '+41783463637', availableLanguage: ['de', 'en', 'fr', 'it', 'rm'], areaServed: 'CH' },
      },
      { '@type': 'WebSite', '@id': SITE + '/#website', url: SITE + '/', name: 'Dr Carton', publisher: { '@id': org }, inLanguage: Object.values(LANGS).map((x) => x.inLanguage) },
      {
        '@type': 'WebPage', '@id': url + '#webpage', url, name: L.title, description: L.desc, inLanguage: L.inLanguage,
        isPartOf: { '@id': SITE + '/#website' }, about: { '@id': org }, dateModified: TODAY,
        primaryImageOfPage: { '@type': 'ImageObject', url: SITE + '/img/hero.webp' },
        mainEntity: { '@id': url + '#stock' },
        speakable: { '@type': 'SpeakableSpecification', cssSelector: ['#hero-title', '#faq'] },
      },
      { '@type': 'Service', '@id': url + '#service', name: L.service, serviceType: L.service, provider: { '@id': org }, areaServed: [{ '@type': 'City', name: 'Zürich' }, { '@type': 'Country', name: 'Switzerland' }] },
      { '@type': 'ItemList', '@id': url + '#stock', name: L.stockName, numberOfItems: products.length, itemListElement: products.map((p, i) => ({ '@type': 'ListItem', position: i + 1, item: p })) },
      { '@type': 'FAQPage', '@id': url + '#faq', inLanguage: L.inLanguage, mainEntity: data.faq.map((f) => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })) },
    ],
  };
  return `    <!-- seo:start -->
    <title>${esc(L.title)}</title>
    <meta name="description" content="${esc(L.desc)}" />
    <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
    <meta name="author" content="Dr Carton" />
    <meta name="theme-color" content="#2e7d32" />
    <meta name="geo.region" content="CH-ZH" />
    <meta name="geo.placename" content="Zürich" />
    <link rel="canonical" href="${url}" />
${alternates}
    <link rel="icon" href="/img/logo.svg" type="image/svg+xml" />
    <link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png" />
    <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
    <link rel="manifest" href="/site.webmanifest" />
    <link rel="alternate" type="application/json" href="/stock.json" title="Dr Carton stock feed" />
    <link rel="alternate" type="text/plain" href="/llms.txt" title="Dr Carton AI index" />
    <link rel="alternate" type="text/plain" href="/llms-full.txt" title="Dr Carton full AI knowledge base" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="Dr Carton" />
    <meta property="og:title" content="${esc(L.title)}" />
    <meta property="og:description" content="${esc(L.desc)}" />
    <meta property="og:url" content="${url}" />
    <meta property="og:image" content="${SITE}/og-image.png" />
    <meta property="og:image:width" content="1200" />
    <meta property="og:image:height" content="630" />
    <meta property="og:image:alt" content="${esc(L.ogAlt)}" />
    <meta property="og:locale" content="${L.locale}" />
${ogAlt}
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="${esc(L.title)}" />
    <meta name="twitter:description" content="${esc(L.desc)}" />
    <meta name="twitter:image" content="${SITE}/og-image.png" />
    <script type="application/ld+json">${JSON.stringify(graph).replace(/</g, '\\u003c')}</script>
    <!-- seo:end -->`;
}

(async () => {
  const source = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  if (!source.includes('<!-- seo:start -->')) throw new Error('index.html has no <!-- seo:start --> marker');
  const browser = await chromium.launch();
  for (const code of Object.keys(LANGS)) {
    const L = LANGS[code];
    const html = source.replace(/<html lang="[^"]*" data-lang="[a-z]+">/, `<html lang="${L.hreflang}" data-lang="${code}">`);
    const page = await browser.newPage({ userAgent: 'drcarton-build-bot' });
    await page.route('**/*', async (route) => {
      const u = new URL(route.request().url());
      if (u.hostname !== 'build.local') return route.abort();
      if (u.pathname === '/__page/') return route.fulfill({ status: 200, contentType: 'text/html', body: html });
      const f = path.join(ROOT, decodeURIComponent(u.pathname));
      if (!f.startsWith(ROOT) || !fs.existsSync(f)) return route.fulfill({ status: 404, body: '' });
      return route.fulfill({ status: 200, contentType: MIME[path.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) });
    });
    await page.goto('http://build.local/__page/');
    const data = await page.evaluate(() => {
      const t = (id) => (document.getElementById(id) || {}).textContent || '';
      const faq = [];
      for (let i = 1; document.getElementById('faq' + i + '-q'); i++) faq.push({ q: t('faq' + i + '-q').trim(), a: t('faq' + i + '-a').trim() });
      const lotPages = [...document.querySelectorAll('footer a[href^="/bestand/karton-"]')].map((a) => a.getAttribute('href'));
      const lots = [];
      for (let n = 1; document.getElementById('lot-' + n); n++) {
        const card = document.getElementById('lot-' + n);
        const img = card.querySelector('img.lot-photo');
        lots.push({
          n,
          page: lotPages[n - 1] || '',
          img: img ? new URL(img.src).pathname : '',
          alt: img ? img.alt : '',
          wall: t('lot' + n + '-type').trim(),
          qty: t('lot' + n + '-qty').trim(),
          price: t('lot' + n + '-price-per').replace(/[^0-9.]/g, ''),
          qtyNum: parseInt(t('lot' + n + '-qty').replace(/[^0-9 ]/g, '').trim().split(/\s+/)[0].replace(/\D/g, ''), 10) || undefined,
          size: t('lot' + n + '-size').replace(/\s+/g, ' ').trim(),
          place: t('lot' + n + '-place').trim(),
        });
      }
      document.getElementById('brand').setAttribute('href', { de: '/', en: '/en/', fr: '/fr/', it: '/it/', rm: '/rm/' }[document.documentElement.getAttribute('data-lang')]);
      return { faq, lots, html: '<!doctype html>\n' + document.documentElement.outerHTML + '\n' };
    });
    let out = data.html.replace(/\s*<\/body>\s*<\/html>\s*$/, '\n  </body>\n</html>\n');
    out = out.replace(/ {4}<!-- seo:start -->[\s\S]*?<!-- seo:end -->/, seoBlock(code, data));
    const dest = path.join(ROOT, L.path, 'index.html');
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.writeFileSync(dest, out);
    console.log(code, '->', path.relative(ROOT, dest), out.length, 'bytes,', data.lots.length, 'lots,', data.faq.length, 'faq');
    await page.close();
  }
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
