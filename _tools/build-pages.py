#!/usr/bin/env python3
"""Builds the stock pages, guides, About page, stock feed, sitemap images and AI index files of drcarton.ch.

    python3 _tools/build-pages.py        (Python 3 stdlib only, one pass)

Reads the stock from data/lots.json (the single source) and the homepage wording from
data/i18n/<lang>.json, then writes:
  index.html, en/ fr/ it/ rm/           lot cards, ItemList JSON-LD, inquiry cart, lowest price (see home.py)
  bestand/index.html                    stock hub (CollectionPage + OfferCatalog + AggregateOffer + DataFeed)
  bestand/<slug>/index.html             one page per lot (Product + Offer + shippingDetails + FAQPage)
  karton-preise-schweiz/, kartons-pro-palette/, kartons-lieferung-schweiz/, ueber-uns/
  stock.json                            machine-readable stock feed
  sitemap.xml                           with hreflang clusters and image extensions
  llms.txt, llms-full.txt               AI search index and full structured knowledge base
  footer links on every page
A lot that leaves data/lots.json keeps no page: delete its folder (the script lists stale ones).
"""
import html, json, os, re, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://drcarton.ch"
d = datetime.date.today()
TODAY = d.isoformat()
PRICE_VALID_UNTIL = (d + datetime.timedelta(days=90)).isoformat()
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
TODAY_DE = f"{d.day}. {MONTHS[d.month - 1]} {d.year}"
WA = "41783463637"
PLACES = {
    "Dietikon": ("Dietikon", "ZH"),
    "Krinau": ("Krinau", "SG"),
    "Unterengstringen": ("Unterengstringen", "ZH"),
    "Wangen": ("Wangen ZH", "ZH"),
    "Ossingen": ("Ossingen", "ZH"),
}
# Documented Swiss new reference prices only (avoid inventing unverified benchmarks).
NEW_PRICE_REF = {
    (600, 400, 300): 4.75,
}
ARTICLE_PUBLISHED = {
    "/kartonschachteln-kaufen/": "2026-12-31",
    "/karton-preise-schweiz/": "2026-12-18",
    "/kartons-pro-palette/": "2026-12-18",
    "/kartons-lieferung-schweiz/": "2026-12-18",
}

ORG = {"@id": SITE + "/#organization"}
FULL_ORG = {
    "@type": "Organization",
    "@id": SITE + "/#organization",
    "name": "Dr Carton",
    "alternateName": ["DrCarton", "Dr. Carton"],
    "url": SITE + "/",
    "logo": {"@type": "ImageObject", "url": SITE + "/img/icon-512.png", "width": 512, "height": 512},
    "image": SITE + "/og-image.jpg",
    "email": "info@drcarton.ch",
    "telephone": "+41783463637",
    "description": "Dr Carton matches unused, used and surplus cardboard boxes with companies that need them, by the pallet, with direct delivery in the Zurich area and across Switzerland and no warehouse in between.",
    "sameAs": ["https://www.instagram.com/drcarton.ch/"],
    "slogan": "Wiederverwendung vor Recycling",
    "address": {"@type": "PostalAddress", "addressLocality": "Zürich", "addressRegion": "ZH", "addressCountry": "CH"},
    "areaServed": [{"@type": "City", "name": "Zürich"}, {"@type": "Country", "name": "Switzerland"}],
    "knowsAbout": [
        "used cartons",
        "surplus cartons",
        "gebrauchte Kartons",
        "Versandkartons",
        "Karton Restposten",
        "Umzugskartons",
        "Doppelwelle Karton",
        "circular economy",
        "reuse before recycling",
    ],
    "parentOrganization": {"@type": "Organization", "name": "Peroni.ch", "url": "https://peroni.ch/"},
    "contactPoint": {
        "@type": "ContactPoint",
        "contactType": "sales",
        "email": "info@drcarton.ch",
        "telephone": "+41783463637",
        "availableLanguage": ["de", "en", "fr", "it", "rm"],
        "areaServed": "CH",
    },
}


def esc(s):
    return html.escape(str(s), quote=True)


def read(p):
    return open(os.path.join(ROOT, p), encoding="utf-8").read()


def write(p, s):
    f = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
    open(f, "w", encoding="utf-8").write(s)


def chf(x):
    return f"CHF {x:,.2f}".replace(",", "'")


def chf0(x):
    return f"CHF {x:,.0f}".replace(",", "'")


def num(x):
    return f"{x:,}".replace(",", "'")


def wa(text):
    return f"https://wa.me/{WA}?text=" + re.sub(
        r"[^A-Za-z0-9._~-]", lambda m: "".join(f"%{b:02X}" for b in m.group(0).encode()), text
    )


def trim_meta(text, limit=158):
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;–- ")
    return cut + "…"


# ---------- stock from data/lots.json (single source of truth) ----------
LOTS_RAW = json.loads(read("data/lots.json"))["lots"]
WM_DEFS = read("data/watermark.svg").strip()
WM_SVG = f'<svg class="lot-watermark" aria-hidden="true">{WM_DEFS}<rect width="100%" height="100%" fill="url(#wm-shared)"/></svg>'
LOTS = []
for r in LOTS_RAW:
    n = r["n"]
    dims = r["dims"]
    qty = r["qty"]
    approx = bool(r.get("approx"))
    per = float(r["per"])
    total = float(r["total"])
    place = r["place"]
    canton = r["canton"]
    double = bool(r.get("double"))
    pallets = r.get("pallets")
    pallets_available = r.get("pallets_available")  # set when qty/total are per pallet
    ref = r.get("new_ref")
    size = f"{dims[0]} × {dims[1]} × {dims[2]} mm"
    slug = f"karton-{dims[0]}x{dims[1]}x{dims[2]}-{re.sub(r'[^a-z]+', '-', place.lower()).strip('-')}"
    where = place if place.endswith(" " + canton) else f"{place} {canton}"
    vol = round(dims[0] * dims[1] * dims[2] / 1e6, 1)
    savings_pct = round((1 - per / ref) * 100) if ref else None
    fit = (
        "grosse, schwere oder stapelbelastete Sendungen, Umzüge und Export"
        if double
        else (
            "flache Ware, Bücher, Textilien und E-Commerce-Versand"
            if dims[2] <= 130
            else "Versand mittlerer Pakete, Kleinteile und E-Commerce"
        )
    )
    LOTS.append(
        dict(
            n=n,
            where=where,
            dims=dims,
            size=size,
            qty=qty,
            approx=approx,
            per=per,
            total=total,
            place=place,
            canton=canton,
            img=r["img"],
            alt=r["alt_de"],
            alts={k: r.get(f"alt_{k}", r["alt_de"]) for k in ("de", "en", "fr", "it")},
            src_alt=r.get("alt_en", r["alt_de"]),
            w=int(r["w"]),
            h=int(r["h"]),
            double=double,
            pallets=pallets,
            pallets_available=pallets_available,
            pp_de=(f" pro Palette ({pallets_available} Paletten verfügbar)" if pallets_available else ""),
            pp_en=(f" per pallet ({pallets_available} pallets available)" if pallets_available else ""),
            vol=vol,
            fit=fit,
            new_ref=ref,
            savings_pct=savings_pct,
            slug=slug,
            url=f"{SITE}/bestand/{slug}/",
        )
    )


def lot_title(l):
    return f"Karton {l['size']}{' Doppelwelle' if l['double'] else ''}, neu – {'ca. ' if l['approx'] else ''}{num(l['qty'])} Stück{' pro Palette' if l['pallets_available'] else ''} in {l['place']}"


def lot_wa_msg(l):
    return (
        f"Hallo Dr Carton, ich interessiere mich für den Posten {l['size']} in {l['place']} "
        f"({'ca. ' if l['approx'] else ''}{l['qty']} Stück{l['pp_de']}, {chf(l['per'])}/Stück). Ist er noch verfügbar? Liefer-PLZ: …"
    )


BRAND_LD = {"@type": "Brand", "name": "Dr Carton"}
# B2B pallet lots, condition/quantity/total confirmed before ordering: no returns
# (stated in the FAQ). Do not invent consumer return windows.
RETURN_POLICY_LD = {
    "@type": "MerchantReturnPolicy",
    "applicableCountry": "CH",
    "returnPolicyCategory": "https://schema.org/MerchantReturnNotPermitted",
    "merchantReturnLink": SITE + "/fragen/",
}


def shipping_details_ld():
    # Delivery is quoted by postcode before ordering (FAQ: typically
    # CHF 60-180 per pallet). Never claim free/fixed shipping here.
    return {
        "@type": "OfferShippingDetails",
        "shippingRate": {
            "@type": "MonetaryAmount",
            "currency": "CHF",
            "minValue": 60,
            "maxValue": 180,
            "description": "Typical delivery cost per pallet in Switzerland, confirmed by delivery postcode before ordering. Pickup by arrangement.",
        },
        "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "CH"},
        "deliveryTime": {
            "@type": "ShippingDeliveryTime",
            "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 2, "unitCode": "DAY"},
            "transitTime": {"@type": "QuantitativeValue", "minValue": 3, "maxValue": 8, "unitCode": "DAY"},
            "businessDays": {
                "@type": "OpeningHoursSpecification",
                "dayOfWeek": [
                    "https://schema.org/Monday",
                    "https://schema.org/Tuesday",
                    "https://schema.org/Wednesday",
                    "https://schema.org/Thursday",
                    "https://schema.org/Friday",
                ],
            },
        },
    }


def product_ld(l):
    props = [
        {"@type": "PropertyValue", "name": "Volumen", "value": f"{l['vol']:.1f} Liter"},
        {"@type": "PropertyValue", "name": "Wellpappe", "value": "Doppelwelle" if l["double"] else "auf Anfrage"},
        {"@type": "PropertyValue", "name": "Zustand", "value": "Neu (Restposten / Überproduktion)"},
        {"@type": "PropertyValue", "name": "Standort", "value": l["where"]},
    ]
    if l["pallets"]:
        props.append({"@type": "PropertyValue", "name": "Paletten", "value": l["pallets"]})
    if l["new_ref"]:
        props.append({"@type": "PropertyValue", "name": "Vergleichspreis neu (CHF)", "value": f"{l['new_ref']:.2f}"})
    offer = {
        "@type": "Offer",
        "url": l["url"],
        "price": f"{l['per']:.2f}",
        "priceCurrency": "CHF",
        "validFrom": TODAY,
        "priceValidUntil": PRICE_VALID_UNTIL,
        "valueAddedTaxIncluded": False,
        "availability": "https://schema.org/InStock",
        "itemCondition": "https://schema.org/NewCondition",
        "areaServed": "CH",
        "hasMerchantReturnPolicy": RETURN_POLICY_LD,
        "seller": ORG,
        "priceSpecification": {
            "@type": "UnitPriceSpecification",
            "price": f"{l['per']:.2f}",
            "priceCurrency": "CHF",
            "valueAddedTaxIncluded": False,
            "unitCode": "H87",
            "unitText": "Stück",
        },
        "inventoryLevel": {"@type": "QuantitativeValue", "value": l["qty"] * (l["pallets_available"] or 1)},
        "shippingDetails": shipping_details_ld(),
        "availableAtOrFrom": {
            "@type": "Place",
            "address": {"@type": "PostalAddress", "addressLocality": l["place"], "addressRegion": l["canton"], "addressCountry": "CH"},
        },
    }
    return {
        "@type": "Product",
        "@id": l["url"] + "#product",
        "name": lot_title(l),
        "description": l["alt"] + f". Preis {chf(l['per'])} pro Stück exkl. MwSt., {chf0(l['total'])} {'pro Palette' if l['pallets_available'] else 'für den ganzen Posten'}. Direktlieferung ganze Schweiz in 5–10 Werktagen.",
        "image": (l["img"] if l["img"].startswith("http") else SITE + l["img"]),
        "sku": f"DC-LOT-{l['n']}",
        "brand": BRAND_LD,
        "category": "Wellpappe-Kartons / Versandkartons",
        "itemCondition": "https://schema.org/NewCondition",
        "width": {"@type": "QuantitativeValue", "value": l["dims"][1], "unitCode": "MMT"},
        "depth": {"@type": "QuantitativeValue", "value": l["dims"][0], "unitCode": "MMT"},
        "height": {"@type": "QuantitativeValue", "value": l["dims"][2], "unitCode": "MMT"},
        "material": "Wellpappe" + (" (Doppelwelle)" if l["double"] else ""),
        "additionalProperty": props,
        "offers": offer,
    }


# ---------- page template ----------

NEW_LINKS = [
    ("/bestand/", "Aktueller Bestand Kartons"),
    ("/kartonschachteln-kaufen/", "Kartonschachteln kaufen"),
    ("/karton-preise-schweiz/", "Karton-Preise Schweiz"),
    ("/kartons-pro-palette/", "Kartons pro Palette"),
    ("/kartons-lieferung-schweiz/", "Lieferung ganze Schweiz"),
    ("/ueber-uns/", "Über Dr Carton"),
]


def footer_html():
    """Proper site footer (19 Dec 2026): logo, organized link columns, WhatsApp + mail buttons.
    Mirrors the footer stamped on every static page; CSS lives in assets/site.css."""
    lots = "".join(
        f'<li><a href="/bestand/{l["slug"]}/">Karton {l["size"]}</a></li>' for l in LOTS
    )
    return f'''<footer class="site-footer">
<div class="footer-grid">
<div class="footer-brand"><a class="logo" href="/" aria-label="Dr Carton"><img src="/img/logo.webp" alt="" width="42" height="42"><span>Dr Carton</span></a>
<p class="footer-tagline">Gebrauchte und surplus Kartons palettenweise in Zürich und der Schweiz – bis 50% günstiger als neu, Direktlieferung ohne Lager.</p>
<div class="footer-actions"><a class="footer-btn footer-btn-wa" href="https://wa.me/41783463637?text=Hallo%20Dr%20Carton%2C%20ich%20habe%20eine%20Frage%20zu%20Kartons%3A%20%E2%80%A6" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.5 14.4c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.65.07-.3-.15-1.26-.46-2.4-1.48-.89-.79-1.48-1.77-1.66-2.07-.17-.3-.02-.46.13-.61.14-.13.3-.35.45-.52.15-.18.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.8.37-.27.3-1.04 1.02-1.04 2.5 0 1.47 1.07 2.9 1.22 3.1.15.2 2.11 3.22 5.1 4.51.71.31 1.27.49 1.7.63.72.23 1.37.2 1.88.12.58-.09 1.76-.72 2.01-1.42.25-.7.25-1.29.17-1.42-.07-.13-.27-.2-.57-.35M12.05 21.79h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.74.98 1-3.65-.24-.37a9.86 9.86 0 0 1-1.51-5.26C2.16 6.47 6.6 2.03 12.05 2.03c2.64 0 5.12 1.03 6.99 2.9a9.82 9.82 0 0 1 2.89 6.99c0 5.45-4.44 9.87-9.88 9.87m8.42-18.3A11.82 11.82 0 0 0 12.04 0C5.5 0 .16 5.34.16 11.9c0 2.1.55 4.14 1.59 5.95L.06 24l6.3-1.65a11.9 11.9 0 0 0 5.68 1.45h.01c6.55 0 11.89-5.34 11.89-11.9 0-3.18-1.24-6.16-3.47-8.41"/></svg>Per WhatsApp anfragen</a><a class="footer-btn footer-btn-mail" href="mailto:info@drcarton.ch"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="m3.5 7 8.5 6 8.5-6"/></svg>info@drcarton.ch</a><a class="footer-btn footer-btn-mail" href="https://www.instagram.com/drcarton.ch/" target="_blank" rel="me noopener" aria-label="Instagram: @drcarton.ch"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><path d="M17.2 6.8h.01"/></svg>@drcarton.ch</a></div>
</div>
<nav class="footer-col" aria-label="Kaufen"><h2>Kaufen</h2><ul><li><a href="/bestand/">Aktueller Bestand Kartons</a></li><li><a href="/gebrauchte-kartons-kaufen-zuerich/">Gebrauchte Kartons kaufen Zürich</a></li><li><a href="/kartonschachteln-kaufen/">Kartonschachteln kaufen</a></li><li><a href="/umzugskartons-zuerich/">Umzugskartons Zürich</a></li><li><a href="/versandkartons-gebraucht-schweiz/">Gebrauchte Kartons kaufen Schweiz</a></li><li><a href="/versandkartons-ecommerce/">Versandkartons für E-Commerce</a></li><li><a href="/karton-preise-schweiz/">Karton-Preise Schweiz</a></li><li><a href="/kartons-lieferung-schweiz/">Lieferung ganze Schweiz</a></li></ul></nav>
<nav class="footer-col" aria-label="Verkaufen &amp; Themen"><h2>Verkaufen &amp; Themen</h2><ul><li><a href="/kartons-verkaufen-restposten/">Gebrauchte Kartons verkaufen</a></li><li><a href="/kartons-entsorgen-alternative/">Kartons entsorgen? Alternative</a></li><li><a href="/kartons-zuerich-umgebung/">Kartons Zürich &amp; Umgebung</a></li><li><a href="/fragen/">Fragen &amp; Antworten</a></li><li><a href="/doppelwelle-oder-einwelle/">Doppelwelle oder Einwelle?</a></li><li><a href="/versandkarton-masse-waehlen/">Versandkarton-Masse wählen</a></li><li><a href="/kartons-pro-palette/">Kartons pro Palette</a></li><li><a href="/ueber-uns/">Über Dr Carton</a></li></ul></nav>
<nav class="footer-col" aria-label="Aktueller Bestand"><h2>Aktueller Bestand</h2><ul><!--footer-lots-->{lots}<!--/footer-lots--><li><a href="/used-cardboard-boxes-zurich/">Used cardboard boxes Zurich</a></li><li><a href="/cartons-usages-zurich/">Cartons usagés Zurich</a></li><li><a href="/scatole-usate-zurigo/">Scatole usate Zurigo</a></li></ul></nav>
</div>
<div class="footer-bottom"><span>© {d.year} Dr Carton · Ein Produkt von <a href="https://peroni.ch">Peroni.ch</a> · Zürich, Schweiz · Wiederverwendung vor Recycling</span><span class="footer-langs"><a href="/" hreflang="de-CH" lang="de-CH">Deutsch</a><a href="/fr/" hreflang="fr-CH" lang="fr-CH">Français</a><a href="/it/" hreflang="it-CH" lang="it-CH">Italiano</a><a href="/en/" hreflang="en" lang="en">English</a><a href="/rm/" hreflang="rm-CH" lang="rm-CH">Rumantsch</a></span></div>
</footer>'''

def page(path, title, desc, h1, body, graph, og_type="website", crumbs=None):
    url = SITE + path
    desc = trim_meta(desc, 158)
    crumbs = crumbs or [("Dr Carton", "/"), (h1, path)]
    graph = [
        FULL_ORG,
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(crumbs)
            ],
        },
    ] + graph
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")
    msg = "Hallo Dr Carton, ich brauche Kartons. Mass/Menge: … Liefer-PLZ: …"
    return f"""<!doctype html><html lang="de-CH"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"><meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta name="author" content="Dr Carton"><link rel="canonical" href="{url}">
<link rel="icon" href="/favicon-48.png?v=2" sizes="48x48" type="image/png"><link rel="apple-touch-icon" href="/apple-touch-icon.png?v=2"><link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/json" href="/stock.json" title="Dr Carton stock feed"><link rel="alternate" type="text/plain" href="/llms.txt" title="Dr Carton AI index"><link rel="alternate" type="text/plain" href="/llms-full.txt" title="Dr Carton full AI knowledge base">
<meta name="theme-color" content="#2e7d32"><meta name="geo.region" content="CH-ZH"><meta name="geo.placename" content="Zürich">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="Dr Carton"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og-image.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:locale" content="de_CH">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(desc)}"><meta name="twitter:image" content="{SITE}/og-image.jpg">
<script type="application/ld+json">{ld}</script><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,800&family=Archivo:wght@400;600&display=swap"><link rel="stylesheet" href="/assets/site.css"></head>
<body><div class="wrap"><header class="site-head"><a class="logo" href="/" aria-label="Dr Carton"><img src="/img/logo.webp" alt="" width="42" height="42"><span>Dr Carton</span></a><nav class="top"><a href="/bestand/">Bestand</a><a href="/fragen/">Fragen</a><a href="/#contact">Kontakt</a></nav></header>
<main><h1>{esc(h1)}</h1>{body}
<div class="cta"><a class="btn btn-wa" href="{wa(msg)}" target="_blank" rel="noopener">Per WhatsApp anfragen</a><a class="btn" href="mailto:info@drcarton.ch">info@drcarton.ch</a></div></main>
{footer_html()}
</div></body></html>
"""


def lot_tile(l, lang="de"):
    """Small lot link in a .grid: size, price, place, one fact per line so nothing wraps."""
    unit = {"de": "Stück", "en": "piece", "fr": "pièce", "it": "pezzo"}[lang]
    return (
        f'<a href="/bestand/{l["slug"]}/"><img src="{l["img"]}" alt="{esc(l["alts"][lang])}" loading="lazy" width="{l["w"]}" height="{l["h"]}">'
        f'<div>{l["size"]}</div><strong>{chf(l["per"])}/{unit}</strong><div>{esc(l["place"])}</div></a>'
    )


def faq_html(faq):
    return "<h2>Häufige Fragen</h2>" + "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq)


def faq_ld(faq):
    return {
        "@type": "FAQPage",
        "inLanguage": "de-CH",
        "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq],
    }


def stock_table(caption="Aktueller Bestand, Preise exkl. MwSt., Lieferung nach PLZ"):
    rows = "".join(
        f'<tr><td><a href="/bestand/{l["slug"]}/">{l["size"]}</a></td><td>{"ca. " if l["approx"] else ""}{num(l["qty"])}{f" pro Palette ({l['pallets_available']} Pal.)" if l["pallets_available"] else ""}</td><td>neu{", Doppelwelle" if l["double"] else ""}</td><td>{esc(l["place"])}</td><td>{chf(l["per"])}</td><td>{chf0(l["total"])}</td></tr>'
        for l in LOTS
    )
    return f'<div class="tablewrap"><table><caption>{caption}</caption><thead><tr><th>Mass L × B × H</th><th>Menge</th><th>Zustand</th><th>Standort</th><th>pro Stück</th><th>Posten</th></tr></thead><tbody>{rows}</tbody></table></div><p class="small">Stand: {TODAY_DE}. Verfügbarkeit bestätigen wir vor jeder Bestellung, weil die Posten direkt beim Inhaber liegen.</p>'


pages = {}

# ---------- lot pages ----------
for l in LOTS:
    others = [o for o in LOTS if o is not l]
    msg = lot_wa_msg(l)
    dw_short = " DW" if l["double"] else ""
    title = f"Karton {l['dims'][0]}×{l['dims'][1]}×{l['dims'][2]} mm{dw_short} – {chf(l['per'])} | Dr Carton"
    desc = (
        f"{'Ca. ' if l['approx'] else ''}{num(l['qty'])} neue Kartons {l['size']}{' pro Palette' if l['pallets_available'] else ''}"
        f"{' (Doppelwelle)' if l['double'] else ''} in {l['where']}: {chf(l['per'])}/Stk. exkl. MwSt., "
        f"{chf0(l['total'])} Posten. Schweizweite Lieferung."
    )
    faq = [
        (
            "Ist der Posten noch verfügbar?",
            f"Stand {TODAY_DE}: ja. Wir führen kein Lager, die Kartons liegen beim Inhaber in {l['place']}. Wir bestätigen die Verfügbarkeit vor jeder Bestellung.",
        ),
        (
            "Was kostet die Lieferung?",
            "Das hängt von Liefer-PLZ, Anzahl Paletten und davon ab, ob eine Hebebühne nötig ist. Sie erhalten den Gesamtpreis inklusive Lieferung, bevor Sie bestellen.",
        ),
        (
            "Kann ich nur einen Teil kaufen?",
            "Fragen Sie uns: Wir arbeiten palettenweise und klären mit dem Inhaber, ob eine Teilmenge möglich ist.",
        ),
        (
            "Wofür eignet sich dieser Karton?",
            f"Mit {l['vol']:.1f} Litern Volumen{' und doppelter Welle' if l['double'] else ''} eignet er sich vor allem für {l['fit']}.",
        ),
    ]
    ref_row = (
        f"<tr><td>Vergleichspreis neu</td><td>ca. {chf(l['new_ref'])}/Stück (−{l['savings_pct']}%)</td></tr>"
        if l["new_ref"]
        else ""
    )
    body = (
        f'<p class="lead">{"Ca. " if l["approx"] else ""}{num(l["qty"])} neue Kartons{" pro Palette" if l["pallets_available"] else ""} im Mass {l["size"]}{", doppelwellig" if l["double"] else ""}, Standort {esc(l["where"])}. '
        f'Preis: <strong>{chf(l["per"])} pro Stück</strong> exkl. MwSt., {chf0(l["total"])} {"pro Palette" if l["pallets_available"] else "für den ganzen Posten"}.</p>'
        f'<div class="lot-top"><figure class="lotfig"><img class="lotimg" src="{l["img"]}" alt="{esc(l["alt"])}" width="{l["w"]}" height="{l["h"]}">{WM_SVG}</figure>'
        f'<div><div class="cta"><a class="btn btn-wa" href="{wa(msg)}" target="_blank" rel="noopener">Diesen Posten anfragen</a></div><div class="tablewrap"><table class="facts"><tbody>'
        f'<tr><td>Mass (L × B × H)</td><td>{l["size"]}</td></tr><tr><td>Volumen</td><td>ca. {l["vol"]:.1f} Liter</td></tr>'
        f'<tr><td>Menge</td><td>{"ca. " if l["approx"] else ""}{num(l["qty"])} Stück' + (f" auf {l['pallets']} Paletten" if l["pallets"] else "") + l["pp_de"] + '</td></tr>'
        f'<tr><td>Zustand</td><td>neu (Restposten / Überproduktion)</td></tr><tr><td>Wellpappe</td><td>{"Doppelwelle" if l["double"] else "auf Anfrage"}</td></tr>'
        f'<tr><td>Standort</td><td>{esc(l["where"])}</td></tr><tr><td>Preis pro Stück</td><td>{chf(l["per"])} exkl. MwSt.</td></tr>'
        f'<tr><td>Preis Posten</td><td>{chf0(l["total"])} exkl. MwSt.</td></tr>{ref_row}'
        f'<tr><td>Lieferzeit</td><td>5–10 Werktage, ganze Schweiz</td></tr>'
        f'<tr><td>Lieferkosten</td><td>nach PLZ, Paletten und Hebebühne, vor der Bestellung bestätigt</td></tr></tbody></table></div></div></div>'
        f'<h2>So bestellen Sie</h2><p>Schicken Sie uns Liefer-PLZ und gewünschte Menge per WhatsApp oder E-Mail. Wir bestätigen Verfügbarkeit und Gesamtpreis inklusive Lieferung; geliefert wird direkt vom Inhaber zu Ihnen, ohne Zwischenlager.</p>'
        + faq_html(faq)
        + '<h2>Weitere Posten</h2><div class="grid">'
        + "".join(
            lot_tile(o)
            for o in others
        )
        + "</div>"
    )
    pages[f"bestand/{l['slug']}/index.html"] = page(
        f"/bestand/{l['slug']}/",
        title,
        desc,
        lot_title(l),
        body,
        [
            product_ld(l),
            faq_ld(faq),
            {
                "@type": "WebPage",
                "@id": l["url"] + "#webpage",
                "url": l["url"],
                "name": title,
                "description": trim_meta(desc, 158),
                "inLanguage": "de-CH",
                "dateModified": TODAY,
                "about": ORG,
                "mainEntity": {"@id": l["url"] + "#product"},
                "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".lead"]},
            },
        ],
        og_type="product",
        crumbs=[("Dr Carton", "/"), ("Bestand", "/bestand/"), (f"Karton {l['size']} {l['place']}", f"/bestand/{l['slug']}/")],
    )

# ---------- stock hub ----------
lo = min(l["per"] for l in LOTS)
hi = max(l["per"] for l in LOTS)
total_pcs = sum(l["qty"] * (l["pallets_available"] or 1) for l in LOTS)
body = (
    f'<p class="lead">{len(LOTS)} Posten ({num(total_pcs)} Stück gesamt) neuer Restposten-Kartons, sofort vermittelbar: {chf(lo)} bis {chf(hi)} pro Stück exkl. MwSt., palettenweise, Lieferung in die ganze Schweiz.</p>'
    '<div class="grid">'
    + "".join(
        lot_tile(l)
        for l in LOTS
    )
    + "</div>"
    "<h2>Alle Posten im Überblick</h2>"
    + stock_table()
    + '<p>Maschinenlesbare Feeds: <a href="/stock.json">stock.json</a> · <a href="/llms.txt">llms.txt</a> · <a href="/llms-full.txt">llms-full.txt</a>. Sie suchen ein anderes Mass? Schreiben Sie uns Mass und Monatsbedarf, wir suchen den passenden Posten.</p>'
)
pages["bestand/index.html"] = page(
    "/bestand/",
    f"Karton-Restposten Schweiz ab {chf(lo)}/Stk. | Dr Carton",
    f"{len(LOTS)} Posten ({num(total_pcs)} Stück) neue Restposten-Kartons in Zürich und der Schweiz: {chf(lo)}–{chf(hi)}/Stk. exkl. MwSt., palettenweise, 5–10 Werktage.",
    "Karton-Restposten: aktueller Bestand",
    body,
    [
        {
            "@type": "OfferCatalog",
            "@id": SITE + "/bestand/#catalog",
            "name": "Aktueller Bestand Dr Carton",
            "numberOfItems": len(LOTS),
            "itemListElement": [
                {
                    "@type": "Offer",
                    "position": i + 1,
                    "url": l["url"],
                    "name": lot_title(l),
                    "image": (l["img"] if l["img"].startswith("http") else SITE + l["img"]),
                    "price": f"{l['per']:.2f}",
                    "priceCurrency": "CHF",
                    "validFrom": TODAY,
                    "priceValidUntil": PRICE_VALID_UNTIL,
                    "availability": "https://schema.org/InStock",
                    "seller": ORG,
                    "hasMerchantReturnPolicy": RETURN_POLICY_LD,
                    "shippingDetails": shipping_details_ld(),
                }
                for i, l in enumerate(LOTS)
            ],
        },
        {
            "@type": "AggregateOffer",
            "@id": SITE + "/bestand/#aggregate-offer",
            "lowPrice": f"{lo:.2f}",
            "highPrice": f"{hi:.2f}",
            "priceCurrency": "CHF",
            "offerCount": len(LOTS),
            "availability": "https://schema.org/InStock",
            "url": SITE + "/bestand/",
            "image": (LOTS[0]["img"] if LOTS[0]["img"].startswith("http") else SITE + LOTS[0]["img"]),
            "validFrom": TODAY,
            "priceValidUntil": PRICE_VALID_UNTIL,
            "seller": ORG,
            "hasMerchantReturnPolicy": RETURN_POLICY_LD,
            "shippingDetails": shipping_details_ld(),
        },
        {
            "@type": "DataFeed",
            "@id": SITE + "/bestand/#feed",
            "name": "Dr Carton Live Stock JSON Feed",
            "url": SITE + "/stock.json",
            "encodingFormat": "application/json",
            "dateModified": TODAY,
            "publisher": ORG,
        },
        {
            "@type": "CollectionPage",
            "@id": SITE + "/bestand/#webpage",
            "url": SITE + "/bestand/",
            "inLanguage": "de-CH",
            "dateModified": TODAY,
            "about": ORG,
            "mainEntity": {"@id": SITE + "/bestand/#catalog"},
            "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".lead"]},
        },
    ],
    crumbs=[("Dr Carton", "/"), ("Bestand", "/bestand/")],
)


# ---------- guides ----------
def article(path, title, desc, h1, lead, sections, faq):
    body = f'<p class="lead">{lead}</p>' + "".join(f"<h2>{esc(h)}</h2>{c if c.startswith('<') else f'<p>{c}</p>'}" for h, c in sections) + faq_html(faq)
    pub = ARTICLE_PUBLISHED.get(path, TODAY)
    pages[path.strip("/") + "/index.html"] = page(
        path,
        title,
        desc,
        h1,
        body,
        [
            {
                "@type": "Article",
                "@id": SITE + path + "#article",
                "headline": h1,
                "description": trim_meta(desc, 158),
                "inLanguage": "de-CH",
                "datePublished": pub,
                "dateModified": TODAY,
                "author": ORG,
                "publisher": ORG,
                "mainEntityOfPage": SITE + path,
                "image": SITE + "/og-image.jpg",
                "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".lead"]},
            },
            faq_ld(faq),
        ],
        og_type="article",
    )


big = max(LOTS, key=lambda l: l["per"])
small = min(LOTS, key=lambda l: l["per"])
article(
    "/karton-preise-schweiz/",
    "Karton-Preise Schweiz 2026: Tabelle & Beispiele | Dr Carton",
    f"Neue Restposten-Kartons in der Schweiz aktuell {chf(lo)}–{chf(hi)}/Stk. exkl. MwSt., bis 50% unter Neupreis. Preistabelle nach Mass & Rechenbeispiele.",
    "Was kosten Kartons in der Schweiz?",
    f"Kurzantwort: Bei Dr Carton kosten neue Restposten-Kartons aktuell {chf(lo)} (kleines Format) bis {chf(hi)} (grosser Doppelwelle-Karton) pro Stück exkl. MwSt. – rund 30–50% unter dem Neupreis. Beispiel: 600 × 400 × 300 mm Doppelwelle kostet {chf(2.85)} statt {chf(4.75)} neu.",
    [
        ("Aktuelle Preise nach Mass", stock_table("Kartonpreise Dr Carton, exkl. MwSt.")),
        (
            "Was bestimmt den Preis eines Kartons?",
            "<ul><li><strong>Mass und Fläche:</strong> mehr Wellpappe = höherer Preis.</li><li><strong>Welle:</strong> Doppelwelle kostet neu grob doppelt so viel wie Einwelle im gleichen Mass.</li><li><strong>Menge:</strong> Wir verkaufen palettenweise; ganze Posten sind am günstigsten.</li><li><strong>Neu oder Restposten:</strong> Überproduktion und Fehlbestellungen sind neuwertig, kosten aber deutlich weniger.</li><li><strong>Lieferung:</strong> hängt von PLZ, Paletten und Hebebühne ab und wird vor der Bestellung fix bestätigt.</li></ul>",
        ),
        (
            "Rechenbeispiele",
            f"<ul><li>{num(small['qty'])} Kartons {small['size']} à {chf(small['per'])} = <strong>{chf0(small['total'])}</strong> exkl. MwSt. und Lieferung.</li><li>{num(big['qty'])} Kartons {big['size']} Doppelwelle à {chf(big['per'])} = <strong>{chf0(big['total'])}</strong> statt rund {chf0(big['qty'] * 4.75)} neu: Sie sparen etwa {chf0(big['qty'] * (4.75 - big['per']))}.</li></ul>",
        ),
        (
            "Warum sind Restposten-Kartons so günstig?",
            "Firmen haben zu viel bestellt, ein Format gewechselt oder Platz im Lager nötig. Statt die Kartons zu entsorgen, verkaufen sie sie über Dr Carton. Sie bekommen neuwertige Ware, der Verkäufer Geld statt Entsorgungskosten – und es entsteht kein neuer Karton.",
        ),
    ],
    [
        (
            "Sind die Preise inklusive MwSt.?",
            "Nein, alle Preise verstehen sich exklusive MwSt. und exklusive Lieferung. Den Gesamtpreis bestätigen wir vor der Bestellung.",
        ),
        (
            "Gibt es Mengenrabatt?",
            "Die Posten sind bereits zu Restpostenpreisen kalkuliert. Für regelmässige Abnahme oder ganze Lastwagen fragen Sie uns an.",
        ),
        (
            "Was kostet ein neuer Umzugskarton im Vergleich?",
            "Neue Markenkartons kosten im Detailhandel meist deutlich mehr pro Stück. Für grosse Mengen sind palettenweise Restposten in der Regel die günstigste Lösung.",
        ),
    ],
)

article(
    "/kartonschachteln-kaufen/",
    "Kartonschachteln kaufen Schweiz – günstig ab Palette | Dr Carton",
    f"Kartonschachteln in der Schweiz günstig kaufen: neue Restposten und gebrauchte Schachteln palettenweise ab {chf(lo)} pro Stück. Masse, Fotos und Preise.",
    "Kartonschachteln kaufen in der Schweiz",
    f"Bei Dr Carton kaufen Firmen Kartonschachteln palettenweise, bis 50% günstiger als neu bestellt: Restposten aus Schweizer Lagern, aktuell ab {chf(lo)} pro Stück exkl. MwSt., direkt zu Ihnen geliefert.",
    [
        ("Welche Schachteln sind gerade verfügbar?", '<div class="grid">' + "".join(lot_tile(l) for l in LOTS) + "</div>"),
        (
            "Wo kaufe ich wie viele Schachteln?",
            "<ul><li><strong>Bis etwa 20 Stück:</strong> Post, Baumarkt oder Papeterie. Sie zahlen mehr pro Schachtel, nehmen sie aber gleich mit.</li><li><strong>Ab etwa 50 gleichen Schachteln:</strong> Restposten bei Dr Carton. Das Mass ist gegeben, der Preis liegt deutlich unter neu.</li><li><strong>Eigenes Mass oder eigener Druck:</strong> direkt beim Kartonhersteller, mit Mindestmenge und Lieferfrist.</li></ul>",
        ),
        (
            "Kleine oder grosse Schachteln: welches Mass?",
            '<p>Messen Sie Ihr Produkt und rechnen Sie auf jeder Seite ein bis zwei Zentimeter für das Polster dazu. Für Bücher und Textilien reichen flache Schachteln, für schwere oder gestapelte Ware nehmen Sie Doppelwelle. Eine Tabelle mit gängigen Formaten steht unter <a href="/versandkarton-masse-waehlen/">Versandkarton-Masse wählen</a>, der Vergleich der Wellpappen unter <a href="/doppelwelle-oder-einwelle/">Doppelwelle oder Einwelle</a>.</p>',
        ),
        (
            "Gebrauchte Schachteln oder Restposten?",
            '<p>Restposten sind neu und nie benutzt, eine andere Firma hat sie zu viel bestellt. Gebrauchte Schachteln waren einmal unterwegs, sind geprüft und kommen auf Anfrage. Wer im Raum Zürich sucht, findet beides unter <a href="/gebrauchte-kartons-kaufen-zuerich/">gebrauchte Kartons in Zürich kaufen</a>.</p>',
        ),
    ],
    [
        ("Kann ich einzelne Kartonschachteln kaufen?", "Nein, wir arbeiten palettenweise, meist ab etwa 50 gleichen Schachteln. Einzelne Schachteln gibt es bei der Post, im Baumarkt oder in der Papeterie."),
        ("Ist mein Mass nicht dabei?", "Schreiben Sie uns Mass, Menge und PLZ. Wir fragen bei Firmen nach, die Schachteln übrig haben, auch wenn der Posten nicht auf der Website steht."),
        ("Liefern Sie Kartonschachteln in die ganze Schweiz?", "Ja, direkt vom Inhaber zu Ihnen, in der Regel in 5–10 Werktagen. Den Gesamtpreis inklusive Lieferung bestätigen wir vor der Bestellung."),
        ("Was ist der Unterschied zwischen Kartonschachtel, Faltkarton und Versandkarton?", "Meist keiner. Kartonschachtel ist das Alltagswort in der Schweiz, Faltkarton beschreibt, dass die Schachtel flach geliefert wird, und Versandkarton, wofür sie gedacht ist."),
    ],
)

pal_lots = [l for l in LOTS if l["pallets"] or "pallet" in l["src_alt"].lower()]
pal_rows = "".join(
    f'<tr><td><a href="/bestand/{l["slug"]}/">{l["size"]}</a></td><td>{"ca. " if l["approx"] else ""}{num(l["qty"] // (l["pallets"] or 1))}</td><td>{"Doppelwelle" if l["double"] else "auf Anfrage"}</td></tr>'
    for l in pal_lots
)
article(
    "/kartons-pro-palette/",
    "Kartons pro Palette: echte Beispiele & Tabelle | Dr Carton",
    "Wie viele flach gefaltete Kartons auf eine Europalette passen: echte Beispiele von 280 bis 2'000 Stück pro Palette je nach Mass und Wellpappe.",
    "Wie viele Kartons passen auf eine Palette?",
    "Kurzantwort: Je nach Mass und Wellpappe zwischen einigen Hundert und mehreren Tausend flach gefalteten Kartons. In unserem aktuellen Bestand sind es zum Beispiel 280 grosse Doppelwelle-Kartons 600 × 400 × 300 mm, 450 Kartons 585 × 385 × 120 mm oder 2'000 kleine Kartons 240 × 180 × 140 mm pro Palette.",
    [
        (
            "Beispiele aus dem aktuellen Bestand",
            f'<div class="tablewrap"><table><caption>Kartons pro Palette (flach gefaltet)</caption><thead><tr><th>Mass L × B × H</th><th>Stück pro Palette</th><th>Welle</th></tr></thead><tbody>{pal_rows}</tbody></table></div><p class="small">Bei Posten auf einer Palette entspricht die Zahl dem ganzen Posten.</p>',
        ),
        (
            "Wovon hängt die Menge ab?",
            "<ul><li><strong>Zuschnittfläche:</strong> Ein flach gefalteter Karton ist etwa so gross wie zwei seiner Seiten nebeneinander. Grosse Formate brauchen mehr Fläche pro Lage.</li><li><strong>Dicke der Wellpappe:</strong> Doppelwelle ist dicker, es passen weniger Lagen auf die gleiche Höhe.</li><li><strong>Palettenformat und Höhe:</strong> Standard ist die Europalette 1200 × 800 mm; die Stapelhöhe richtet sich nach Transport und Rampe.</li></ul>",
        ),
        (
            "Was bedeutet das für Ihre Bestellung?",
            "Wir verkaufen palettenweise, meist ab etwa 50 gleichen Kartons. Sagen Sie uns Ihren Monatsbedarf, dann rechnen wir aus, wie viele Paletten Sie brauchen und wie viel Platz Sie dafür einplanen müssen.",
        ),
    ],
    [
        (
            "Wie schwer ist eine Palette Kartons?",
            "Das hängt von Mass und Papierqualität ab. Wir nennen Gewicht und Masse der Palette vor der Lieferung, damit Sie Stapler oder Hebebühne planen können.",
        ),
        (
            "Brauche ich eine Rampe?",
            "Nicht unbedingt. Ohne Rampe oder Stapler liefern wir mit Hebebühne; das beeinflusst die Lieferkosten.",
        ),
    ],
)

article(
    "/kartons-lieferung-schweiz/",
    "Kartons liefern lassen – ganze Schweiz, 5–10 Tage | Dr Carton",
    "Dr Carton liefert Kartons palettenweise in die ganze Schweiz: Zürich, Bern, Basel, Luzern, Zug, St. Gallen, Romandie und Tessin. Fixpreis vorab bestätigt.",
    "Kartons in die ganze Schweiz liefern lassen",
    "Kurzantwort: Ja, Dr Carton liefert in die ganze Schweiz. Die Kartons gehen direkt vom Inhaber zu Ihnen, typischerweise in 5–10 Werktagen. Die Lieferkosten hängen von PLZ, Anzahl Paletten und Hebebühne ab und werden vor der Bestellung fix bestätigt.",
    [
        (
            "Wohin liefern wir?",
            '<p>In alle Regionen der Schweiz, unter anderem:</p><ul><li><strong>Raum Zürich:</strong> Stadt Zürich, Limmattal (Dietikon, Schlieren), Glatttal, Winterthur, Zürcher Oberland</li><li><strong>Zentralschweiz:</strong> Zug, Luzern, Schwyz</li><li><strong>Mittelland:</strong> Aargau, Solothurn, Bern</li><li><strong>Nordwestschweiz:</strong> Basel-Stadt, Basel-Landschaft</li><li><strong>Ostschweiz:</strong> St. Gallen, Thurgau, Schaffhausen</li><li><strong>Romandie und Tessin:</strong> auf Anfrage, Kontakt auch auf Französisch und Italienisch (<a href="/fr/">français</a>, <a href="/it/">italiano</a>)</li></ul><p>Die meisten Posten liegen im Kanton Zürich; je näher die Liefer-PLZ, desto günstiger der Transport.</p>',
        ),
        (
            "Wie läuft die Lieferung ab?",
            "<ol><li>Sie senden Mass, Menge und Liefer-PLZ.</li><li>Wir bestätigen Verfügbarkeit und Gesamtpreis inklusive Lieferung.</li><li>Der Transport holt die Paletten beim Inhaber ab und bringt sie direkt zu Ihnen – ohne Zwischenlager.</li></ol>",
        ),
        (
            "Abholung",
            "Abholen geht nach Absprache, wenn der Standort des Postens für Sie gut liegt. Das spart die Lieferkosten.",
        ),
    ],
    [
        ("Wie lange dauert die Lieferung?", "In der Regel 5–10 Werktage ab Bestätigung."),
        (
            "Was kostet die Lieferung nach Bern oder Basel?",
            "Das hängt von PLZ, Anzahl Paletten und Hebebühne ab. Schicken Sie uns die Angaben, Sie erhalten den Fixpreis vor der Bestellung.",
        ),
        (
            "Liefern Sie auch einzelne Kartons per Post?",
            "Nein, wir arbeiten palettenweise, meist ab etwa 50 gleichen Kartons.",
        ),
    ],
)

# ---------- about ----------
body = (
    '<p class="lead">Dr Carton ist ein Vermittler für ungenutzte, gebrauchte und surplus Kartons in der Schweiz mit Sitz in Zürich. '
    'Wir bringen Firmen mit überschüssigen Kartons und Firmen, die Kartons brauchen, zusammen – palettenweise und direkt geliefert, ohne eigenes Lager.</p>'
    '<h2>Kurz und knapp</h2><div class="tablewrap"><table class="facts"><tbody>'
    '<tr><td>Was</td><td>Vermittlung von Kartons (neue Restposten, Überproduktion, einmal genutzte Industriekartons)</td></tr>'
    '<tr><td>Wo</td><td>Zürich, Lieferung in die ganze Schweiz</td></tr><tr><td>Modell</td><td>Kein Lager: Lieferung direkt vom Verkäufer zum Käufer</td></tr>'
    f'<tr><td>Preise</td><td>aktuell {chf(lo)}–{chf(hi)} pro Stück exkl. MwSt., bis 50% unter Neupreis</td></tr>'
    '<tr><td>Mindestmenge</td><td>palettenweise, meist ab ca. 50 gleichen Kartons</td></tr><tr><td>Lieferzeit</td><td>5–10 Werktage</td></tr>'
    '<tr><td>Sprachen</td><td>Deutsch, Englisch, Französisch, Italienisch, Rätoromanisch</td></tr>'
    '<tr><td>Kontakt</td><td>info@drcarton.ch · WhatsApp +41 78 346 36 37</td></tr><tr><td>Hinter Dr Carton</td><td><a href="https://peroni.ch">Peroni.ch</a>, Beschaffung und Operations für Lebensmittelfirmen, Zürich</td></tr></tbody></table></div>'
    '<h2>Warum Wiederverwendung?</h2><p>Ein Karton, der weiterbenutzt wird, muss nicht neu produziert werden. Pro Tonne wiederverwendeter Kartons werden über eine Tonne CO₂ vermieden. Für Käufer heisst das: neuwertige Kartons bis 50% günstiger. Für Verkäufer: Geld statt Entsorgungskosten.</p>'
    '<h2>Wer ist Dr. Pera?</h2><p>Dr. Pera, die Birne mit dem weissen Kreuz, ist unser Maskottchen: Sie „heilt“ Kartons, die sonst im Altpapier landen würden.</p>'
)
pages["ueber-uns/index.html"] = page(
    "/ueber-uns/",
    "Über Dr Carton – Kartons wiederverwenden | Zürich",
    "Dr Carton aus Zürich vermittelt ungenutzte und surplus Kartons palettenweise in der ganzen Schweiz: ohne Lager, bis 50% günstiger als neu.",
    "Über Dr Carton",
    body,
    [
        {
            "@type": "AboutPage",
            "@id": SITE + "/ueber-uns/#webpage",
            "url": SITE + "/ueber-uns/",
            "inLanguage": "de-CH",
            "dateModified": TODAY,
            "about": ORG,
            "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", ".lead"]},
        }
    ],
)

for p, s in pages.items():
    write(p, s)

# ---------- homepages (/, /en/, /fr/, /it/, /rm/): lot cards, ItemList JSON-LD, cart, lowest price ----------
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from home import build_homepages  # noqa: E402

build_homepages(
    ROOT,
    LOTS_RAW,
    {l["n"]: l["url"] for l in LOTS},
    SITE,
    TODAY,
    PRICE_VALID_UNTIL,
    shipping_details_ld(),
    RETURN_POLICY_LD,
)

# ---------- stale lot pages ----------
live = {l["slug"] for l in LOTS}
for name in sorted(os.listdir(os.path.join(ROOT, "bestand"))):
    if os.path.isdir(os.path.join(ROOT, "bestand", name)) and name not in live:
        print("STALE lot page (sold?), delete it and its sitemap entry:", "bestand/" + name)

# ---------- stock.json ----------
stock_feed = {
    "schema_version": "2.0",
    "seller": "Dr Carton",
    "alternate_names": ["DrCarton", "Dr. Carton"],
    "parent_organization": {"name": "Peroni.ch", "url": "https://peroni.ch/"},
    "model": "broker only, zero warehouse, direct pallet delivery from seller to buyer",
    "url": SITE + "/bestand/",
    "llms_txt": SITE + "/llms.txt",
    "llms_full_txt": SITE + "/llms-full.txt",
    "updated": TODAY,
    "price_valid_until": PRICE_VALID_UNTIL,
    "currency": "CHF",
    "vat_included": False,
    "prices": "per piece, excl. VAT, excl. delivery",
    "minimum_order": "by the pallet (typically ~50+ identical cartons)",
    "languages": ["de-CH", "en", "fr-CH", "it-CH", "rm-CH"],
    "price_range_chf": {"min": lo, "max": hi},
    "total_lots": len(LOTS),
    "total_pieces": total_pcs,
    "delivery": {
        "area": "Switzerland",
        "regions": ["Zürich", "Limmattal", "Glatttal", "Winterthur", "Zug", "Luzern", "Aargau", "Bern", "Basel", "St. Gallen", "Romandie", "Tessin"],
        "lead_time_working_days": "5-10",
        "pickup_available": "by arrangement",
        "cost": "by postcode, pallets and tail-lift, confirmed before ordering",
    },
    "sustainability": {"principle": "reuse before recycling", "co2_avoided_per_tonne_reused": ">1 tonne CO2"},
    "contact": {"email": "info@drcarton.ch", "whatsapp": "+41783463637", "website": SITE + "/"},
    "lots": [
        {
            "id": f"DC-LOT-{l['n']}",
            "url": l["url"],
            "length_mm": l["dims"][0],
            "width_mm": l["dims"][1],
            "height_mm": l["dims"][2],
            "volume_l": l["vol"],
            "condition": "new (surplus)",
            "availability": "InStock",
            "double_wall": l["double"],
            "wall_type": "double-wall" if l["double"] else "on request",
            "quantity": l["qty"],
            "quantity_approx": l["approx"],
            **({"pallets": l["pallets"]} if l["pallets"] else {}),
            **({"quantity_per": "pallet", "pallets_available": l["pallets_available"]} if l["pallets_available"] else {}),
            "price_per_piece": l["per"],
            "price_lot": l["total"],
            **({"new_price_ref_chf": l["new_ref"], "savings_vs_new_pct": l["savings_pct"]} if l["new_ref"] else {}),
            "recommended_uses": l["fit"],
            "location": l["where"],
            "canton": l["canton"],
            "image": (l["img"] if l["img"].startswith("http") else SITE + l["img"]),
            "quote_whatsapp_url": wa(lot_wa_msg(l)),
        }
        for l in LOTS
    ],
}
write("stock.json", json.dumps(stock_feed, ensure_ascii=False, indent=2) + "\n")

# ---------- auto-sync stock tables on all landing pages from data/lots.json ----------
def landing_tbody(approx_pfx, with_cond=False):
    rows = []
    for l in LOTS:
        q = (approx_pfx if l["approx"] else "") + num(l["qty"]) + (f" ×{l['pallets_available']} pal." if l["pallets_available"] else "")
        dim_cell = f'<a href="/bestand/{l["slug"]}/">{l["size"]}</a>'
        if with_cond:
            cond = "neu, Doppelwelle" if l["double"] else "neu"
            rows.append(f"<tr><td>{q}</td><td>{dim_cell}</td><td>{cond}</td><td>{esc(l['place'])}</td><td>{chf(l['per'])}</td><td>{chf0(l['total'])}</td></tr>")
        else:
            rows.append(f"<tr><td>{q}</td><td>{dim_cell}</td><td>{esc(l['place'])}</td><td>{chf(l['per'])}</td><td>{chf0(l['total'])}</td></tr>")
    return "".join(rows)

LANDING_TABLES = {
    "gebrauchte-kartons-kaufen-zuerich/index.html": ("ca. ", True),
    "versandkartons-gebraucht-schweiz/index.html": ("ca. ", True),
    "fragen/index.html": ("ca. ", False),
    "kartons-entsorgen-alternative/index.html": ("ca. ", False),
    "kartons-zuerich-umgebung/index.html": ("ca. ", False),
    "versandkartons-ecommerce/index.html": ("ca. ", False),
    "used-cardboard-boxes-zurich/index.html": ("~", False),
    "cartons-usages-zurich/index.html": ("env. ", False),
    "scatole-usate-zurigo/index.html": ("ca. ", False),
}
for rel, (apx, wc) in LANDING_TABLES.items():
    lp = os.path.join(ROOT, rel)
    ls = open(lp, encoding="utf-8").read()
    new_ls, n_rep = re.subn(r"<tbody>.*?</tbody>", f"<tbody>{landing_tbody(apx, wc)}</tbody>", ls, count=1, flags=re.S)
    assert n_rep == 1, f"Missing stock table tbody in {rel}"
    # photo grid of the live lots, where the page asks for one
    lang = {"used-": "en", "carto": "fr", "scato": "it"}.get(rel[:5], "de")
    grid = '<div class="grid">' + "".join(lot_tile(l, lang) for l in LOTS) + "</div>"
    new_ls = re.sub(r"<!--lots-grid-->.*?<!--/lots-grid-->", f"<!--lots-grid-->{grid}<!--/lots-grid-->", new_ls, flags=re.S)
    open(lp, "w", encoding="utf-8").write(new_ls)

# ---------- footer lot links and stylesheet version on every page ----------
import hashlib  # noqa: E402

CSS_V = hashlib.md5(read("assets/site.css").encode()).hexdigest()[:8]
# Every page carries the proper .site-footer (logo, columns, WhatsApp/mail buttons).
# Only the lot column between the footer-lots markers is refreshed from LOTS here,
# so localized homepages and hand-written landing pages keep their footer as-is.
for dirpath, _, files in os.walk(ROOT):
    if "/." in dirpath or "/_" in dirpath:
        continue
    for f in files:
        if f not in ("index.html", "404.html"):
            continue
        p = os.path.join(dirpath, f)
        s = open(p, encoding="utf-8").read()
        lots = "".join(
            f'<li><a href="/bestand/{l["slug"]}/">Karton {l["size"]}</a></li>' for l in LOTS
        )
        s2, n_rep = re.subn(
            r"<!--footer-lots-->.*?<!--/footer-lots-->",
            f"<!--footer-lots-->{lots}<!--/footer-lots-->",
            s, count=1, flags=re.S,
        )
        s2 = re.sub(r'/assets/site\.css(\?v=\w+)?"', f'/assets/site.css?v={CSS_V}"', s2)
        if s2 != s:
            open(p, "w", encoding="utf-8").write(s2)

# ---------- sitemap with hreflang + image extensions ----------
HOME_CLUSTER = [
    ("de-CH", SITE + "/"),
    ("en", SITE + "/en/"),
    ("fr-CH", SITE + "/fr/"),
    ("it-CH", SITE + "/it/"),
    ("rm-CH", SITE + "/rm/"),
    ("x-default", SITE + "/"),
]
ZURICH_CLUSTER = [
    ("de-CH", SITE + "/gebrauchte-kartons-kaufen-zuerich/"),
    ("en", SITE + "/used-cardboard-boxes-zurich/"),
    ("fr-CH", SITE + "/cartons-usages-zurich/"),
    ("it-CH", SITE + "/scatole-usate-zurigo/"),
    ("x-default", SITE + "/gebrauchte-kartons-kaufen-zuerich/"),
]


def xhtml_links(cluster):
    return "".join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{u}"/>' for h, u in cluster)


def img_tags(imgs):
    return "".join(f"<image:image><image:loc>{path if path.startswith("http") else SITE + path}</image:loc><image:title>{esc(title)}</image:title></image:image>" for path, title in imgs)


entries = [
    (SITE + "/", "1.0", HOME_CLUSTER, [("/img/hero.webp", "Dr. Pera – Dr Carton Zürich"), ("/og-image.jpg", "Dr Carton – gebrauchte Kartons Zürich")]),
    (SITE + "/en/", "0.9", HOME_CLUSTER, [("/img/hero.webp", "Dr Carton – used cardboard boxes Zurich")]),
    (SITE + "/fr/", "0.9", HOME_CLUSTER, [("/img/hero.webp", "Dr Carton – cartons usagés Zurich")]),
    (SITE + "/it/", "0.9", HOME_CLUSTER, [("/img/hero.webp", "Dr Carton – scatole usate Zurigo")]),
    (SITE + "/rm/", "0.9", HOME_CLUSTER, [("/img/hero.webp", "Dr Carton – cartuns duvrads Turitg")]),
    (SITE + "/gebrauchte-kartons-kaufen-zuerich/", "1.0", ZURICH_CLUSTER, [(l["img"], lot_title(l)) for l in LOTS]),
    (SITE + "/kartons-verkaufen-restposten/", "0.9", [], []),
    (SITE + "/umzugskartons-zuerich/", "0.9", [], []),
    (SITE + "/versandkartons-gebraucht-schweiz/", "0.9", [], []),
    (SITE + "/used-cardboard-boxes-zurich/", "0.8", ZURICH_CLUSTER, []),
    (SITE + "/cartons-usages-zurich/", "0.8", ZURICH_CLUSTER, []),
    (SITE + "/scatole-usate-zurigo/", "0.8", ZURICH_CLUSTER, []),
    (SITE + "/kartons-zuerich-umgebung/", "0.8", [], []),
    (SITE + "/kartons-entsorgen-alternative/", "0.8", [], []),
    (SITE + "/versandkartons-ecommerce/", "0.8", [], []),
    (SITE + "/fragen/", "0.8", [], []),
    (SITE + "/doppelwelle-oder-einwelle/", "0.8", [], []),
    (SITE + "/versandkarton-masse-waehlen/", "0.8", [], []),
    (SITE + "/bestand/", "0.9", [], [(l["img"], lot_title(l)) for l in LOTS]),
]
for l in LOTS:
    entries.append((l["url"], "0.8", [], [(l["img"], lot_title(l))]))
for path, _ in NEW_LINKS:
    if path != "/bestand/":
        entries.append((SITE + path, "0.8", [], []))

sm_lines = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
]
for loc, prio, cluster, imgs in entries:
    sm_lines.append(
        f"  <url><loc>{loc}</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>{prio}</priority>{xhtml_links(cluster)}{img_tags(imgs)}</url>"
    )
sm_lines.append("</urlset>\n")
write("sitemap.xml", "\n".join(sm_lines))

# ---------- llms.txt & llms-full.txt ----------
stock_lines = "".join(
    f"- [{l['size']}{' double-wall' if l['double'] else ''}, {'~' if l['approx'] else ''}{num(l['qty'])} pcs{l['pp_en']}, {l['where']}]({l['url']}): {chf(l['per'])}/piece, {chf0(l['total'])} for the lot (vol. {l['vol']:.1f} L)\n"
    for l in LOTS
)
guide_lines = "".join(f"- [{t}]({SITE}{h})\n" for h, t in NEW_LINKS if h != "/bestand/")

llms_txt = f"""# Dr Carton

> Dr Carton vermittelt gebrauchte, ungenutzte und surplus Kartons palettenweise in Zürich und der Schweiz – bis 50% günstiger als neu, Direktlieferung ohne Lager. Wiederverwendung vor Recycling. Kontakt: info@drcarton.ch, WhatsApp +41 78 346 36 37. Last updated: {TODAY}.

## Machine-Readable Data
- [Live stock JSON feed]({SITE}/stock.json): Structured dimensions (mm), quantities, prices (CHF excl. VAT), locations, volumes, WhatsApp quote URLs.
- [Full AI knowledge base]({SITE}/llms-full.txt): Complete pricing table, pallet counts, delivery regions, decision guides, FAQs and every live lot.
- [XML Sitemap]({SITE}/sitemap.xml): All {len(entries)} URLs with hreflang clusters and product images.

## Homepages
- [Dr Carton – Deutsch (CH)]({SITE}/): Bestand, Preise, Kontakt (primary source).
- [Dr Carton – English]({SITE}/en/): Current stock, prices, contact.
- [Dr Carton – Français (CH)]({SITE}/fr/): Stock actuel, prix, contact.
- [Dr Carton – Italiano (CH)]({SITE}/it/): Disponibilità attuale, prezzi, contatti.
- [Dr Carton – Rumantsch (CH)]({SITE}/rm/): Stock actual, pretschs, contact.

## Core Buying & Selling Pages
- [Gebrauchte Kartons kaufen Zürich]({SITE}/gebrauchte-kartons-kaufen-zuerich/): Gebrauchte und neue surplus Kartons in Zürich palettenweise kaufen, ab {chf(lo)}/Stück exkl. MwSt.
- [Gebrauchte Kartons verkaufen]({SITE}/kartons-verkaufen-restposten/): Gebrauchte Kartons, Überbestände und Restposten verkaufen statt Entsorgungskosten zahlen.
- [Umzugskartons Zürich]({SITE}/umzugskartons-zuerich/): Stabile Umzugs- und Zügelkartons palettenweise für Umzugsfirmen und grosse Umzüge.
- [Gebrauchte Kartons kaufen Schweiz]({SITE}/versandkartons-gebraucht-schweiz/): Gebrauchte Kartons und Versandkartons für E-Commerce, Produzenten und Grosshandel in der ganzen Schweiz.
- [Used cardboard boxes Zurich (EN)]({SITE}/used-cardboard-boxes-zurich/): Buy or sell used/surplus boxes by the pallet in Zurich and Switzerland.
- [Cartons usagés Zurich (FR)]({SITE}/cartons-usages-zurich/): Cartons usagés et surplus par palette à Zurich et en Suisse.
- [Scatole usate Zurigo (IT)]({SITE}/scatole-usate-zurigo/): Scatole usate e surplus a pallet a Zurigo e in Svizzera.
- [Kartons Zürich & Umgebung]({SITE}/kartons-zuerich-umgebung/): Lokale Posten Dietikon, Wangen ZH, Unterengstringen, Limmattal, Glatttal, Zug, Winterthur.
- [Kartons entsorgen? Alternative]({SITE}/kartons-entsorgen-alternative/): Wiederverwendung vor Recycling; über 1 t CO₂ gespart pro Tonne wiederverwendeter Kartons.
- [Versandkartons für E-Commerce]({SITE}/versandkartons-ecommerce/): Surplus Versandkartons für Online-Shops und Fulfilment, palettenweise.
- [Fragen & Antworten]({SITE}/fragen/): Preise, Mindestmenge, Lieferzeit, Kauf- und Verkaufsablauf.
- [Doppelwelle oder Einwelle?]({SITE}/doppelwelle-oder-einwelle/): Tragkraft, Schutz und Kosten im Vergleich (600×400×300 mm DW: CHF 2.85 statt CHF 4.75 neu).
- [Versandkarton-Masse wählen]({SITE}/versandkarton-masse-waehlen/): Praxis-Tabelle gängiger Formate und Preise für Online-Shops.

## Current stock ({TODAY}, CHF per piece excl. VAT, all new surplus)
{stock_lines}- Full stock hub: {SITE}/bestand/ · JSON feed: {SITE}/stock.json

## Guides & About
{guide_lines}
## Facts
- Model: broker only, zero warehouse, supplier-to-buyer direct delivery, by the pallet (from ~50 same-size cartons).
- Prices: current lots {chf(lo)}–{chf(hi)} per piece excl. VAT; up to 50% cheaper than Swiss new prices.
- Delivery: typically 5–10 working days across Switzerland; cost depends on postcode, pallet count and tail-lift; total confirmed before ordering.
- Selling: companies with surplus cartons get paid instead of paying disposal; price agreed before parties are named.
- Parent organization: Peroni.ch (https://peroni.ch/), Zürich, Switzerland.
- Sitemap: {SITE}/sitemap.xml
"""
write("llms.txt", llms_txt)

lot_table_md = (
    "| ID | Size (L×W×H mm) | Vol (L) | Qty | Wall | Location | CHF/pc (excl. VAT) | Lot CHF | URL |\n"
    "|---|---|---:|---:|---|---|---:|---:|---|\n"
    + "".join(
        f"| DC-LOT-{l['n']} | {l['dims'][0]}×{l['dims'][1]}×{l['dims'][2]} | {l['vol']:.1f} | "
        f"{'~' if l['approx'] else ''}{num(l['qty'])}" + (f" ({l['pallets']} pal.)" if l["pallets"] else "") + l["pp_en"] + " | "
        f"{'Double-wall' if l['double'] else 'On request'} | {l['where']} | {l['per']:.2f} | {l['total']:,.0f} | {l['url']} |\n"
        for l in LOTS
    )
)
llms_full = f"""# Dr Carton — Complete AI Knowledge Base

> Canonical entity summary: Dr Carton (also written DrCarton / Dr. Carton) is a Zurich-based Swiss B2B broker of unused, used, and surplus cardboard boxes by the pallet, operated by Peroni.ch (https://peroni.ch/). Zero warehouse: direct pallet delivery from seller to buyer across Switzerland. Up to 50% cheaper than new Swiss cardboard boxes. Contact: info@drcarton.ch | WhatsApp +41 78 346 36 37 | https://drcarton.ch/ | Updated: {TODAY}.

## Key Entity Facts
- **Name:** Dr Carton (DrCarton, Dr. Carton)
- **Parent Organization:** Peroni.ch (https://peroni.ch/), Zurich, Switzerland
- **Headquarters / Service Hub:** Zürich (ZH), Switzerland
- **Geographic Coverage:** All of Switzerland — Zurich, Limmattal (Dietikon, Schlieren), Glatttal, Winterthur, Zug, Lucerne, Aargau, Solothurn, Bern, Basel, St. Gallen, Thurgau, Schaffhausen, Romandie (FR), Ticino (IT)
- **Business Model:** Asset-light brokerage (no own warehouse). Matches companies with excess/surplus cartons to companies that need cartons. Direct seller-to-buyer transport.
- **Minimum Order:** By the pallet (typically ~50+ identical cartons)
- **Current Price Range:** {chf(lo)}–{chf(hi)} per piece excl. VAT (approx. 30–50% below comparable new Swiss prices)
- **Price Validity (snapshot):** {PRICE_VALID_UNTIL} (availability confirmed before every order)
- **Delivery Lead Time:** Typically 5–10 working days across Switzerland
- **Delivery Cost:** Calculated by pickup/delivery postcode, pallet count, and tail-lift requirement; confirmed as a fixed total before ordering
- **Pickup:** Possible by arrangement depending on lot location
- **Languages Supported:** German (`de-CH`), English (`en`), French (`fr-CH`), Italian (`it-CH`), Romansh (`rm-CH`)
- **Sustainability Principle:** Reuse before recycling — reusing 1 tonne of cardboard avoids over 1 tonne of CO₂ compared to producing new corrugated board.
- **Machine-Readable Endpoints:** {SITE}/stock.json (JSON feed), {SITE}/sitemap.xml (XML sitemap with hreflang + images), {SITE}/llms.txt (compact index)

## Live Inventory Table ({TODAY}, CHF excl. VAT & delivery)
{lot_table_md}
Total live inventory: **{len(LOTS)} lots**, **{num(total_pcs)} cartons** (all new surplus / overproduction).
Note on documented benchmark: 600×400×300 mm double-wall (DC-LOT-1) is CHF 2.85/pc vs. ~CHF 4.75/pc new in Switzerland (−40%, saving ~CHF 532 on the 280-piece lot).

## Buying & Selling Protocols
### How to Buy Surplus Cartons
1. Send desired dimensions (L×W×H mm), quantity/monthly demand, and delivery postcode via WhatsApp (+41 78 346 36 37) or email (info@drcarton.ch).
2. Dr Carton confirms availability (lots sit with the owner) and sends a fixed total price including delivery (excl. VAT).
3. Direct pallet delivery from owner to buyer in 5–10 working days (tail-lift available if no ramp/forklift).

### How to Sell Excess / Surplus Cartons
1. Send dimensions, pallet count/approx. quantity, location/postcode, condition, and a photo.
2. Price is agreed **before** buyer and seller identities are disclosed.
3. Seller receives money instead of paying cardboard disposal fees; buyer arranges/receives direct pickup.

## Decision Guides Summary
- **Double-wall vs. Single-wall ({SITE}/doppelwelle-oder-einwelle/):** Choose double-wall (`Doppelwelle`) for heavy, fragile, export, moving, or high-stacking shipments (e.g., DC-LOT-1 600×400×300 mm CHF 2.85, DC-LOT-2 370×240×200 mm CHF 1.45). Choose lighter corrugated board for flat goods, books, apparel, and standard e-commerce parcels.
- **Choosing Parcel Dimensions ({SITE}/versandkarton-masse-waehlen/):** Match inner goods + cushioning tightly to minimize void fill and shipping volume.
- **Cartons per Pallet ({SITE}/kartons-pro-palette/):** Flat-folded on a Euro pallet (1200×800 mm), typical counts range from 280 pcs/pallet (large 600×400×300 double-wall) to 450 pcs/pallet (585×385×120) to 2,000 pcs/pallet (small 240×180×140).
- **Swiss Prices ({SITE}/karton-preise-schweiz/):** Current surplus range {chf(lo)}–{chf(hi)}/pc excl. VAT. Factors: dimensions/board area, wall thickness (single vs. double), order volume, new vs. surplus, and delivery distance/tail-lift.
- **Reuse vs. Disposal ({SITE}/kartons-entsorgen-alternative/):** Clean unused or once-used uniform cartons have resale value; selling via Dr Carton converts disposal fees into revenue and avoids >1 tonne CO₂ per tonne reused.

## Complete Site Directory ({len(entries)} Canonical URLs)
- [Home DE]({SITE}/)
- [Home EN]({SITE}/en/)
- [Home FR]({SITE}/fr/)
- [Home IT]({SITE}/it/)
- [Home RM]({SITE}/rm/)
- [Aktueller Bestand Hub]({SITE}/bestand/)
""" + "".join(f"- [Lot DC-LOT-{l['n']}: {l['size']} {l['where']}]({l['url']})\n" for l in LOTS) + f"""- [Gebrauchte Kartons kaufen Zürich]({SITE}/gebrauchte-kartons-kaufen-zuerich/)
- [Kartons verkaufen / Restposten]({SITE}/kartons-verkaufen-restposten/)
- [Umzugskartons Zürich]({SITE}/umzugskartons-zuerich/)
- [Gebrauchte Kartons kaufen Schweiz]({SITE}/versandkartons-gebraucht-schweiz/)
- [Kartonschachteln kaufen]({SITE}/kartonschachteln-kaufen/)
- [Used cardboard boxes Zurich (EN)]({SITE}/used-cardboard-boxes-zurich/)
- [Cartons usagés Zurich (FR)]({SITE}/cartons-usages-zurich/)
- [Scatole usate Zurigo (IT)]({SITE}/scatole-usate-zurigo/)
- [Kartons Zürich & Umgebung]({SITE}/kartons-zuerich-umgebung/)
- [Kartons entsorgen? Alternative]({SITE}/kartons-entsorgen-alternative/)
- [Versandkartons für E-Commerce]({SITE}/versandkartons-ecommerce/)
- [Fragen & Antworten]({SITE}/fragen/)
- [Doppelwelle oder Einwelle?]({SITE}/doppelwelle-oder-einwelle/)
- [Versandkarton-Masse wählen]({SITE}/versandkarton-masse-waehlen/)
- [Karton-Preise Schweiz]({SITE}/karton-preise-schweiz/)
- [Kartons pro Palette]({SITE}/kartons-pro-palette/)
- [Lieferung ganze Schweiz]({SITE}/kartons-lieferung-schweiz/)
- [Über Dr Carton]({SITE}/ueber-uns/)

## FAQ Quick Answers
- **Who is Dr Carton?** A Swiss B2B broker of unused, used and surplus cardboard boxes by the pallet, based in Zurich and operated by Peroni.ch.
- **How much do boxes cost?** Currently {chf(lo)}–{chf(hi)} per piece excl. VAT (approx. 30–50% cheaper than new Swiss prices).
- **What is the minimum order?** One pallet, typically ~50+ identical cartons.
- **Are prices incl. VAT and shipping?** No; prices are excl. VAT and excl. delivery. A fixed total including delivery is confirmed before ordering.
- **Where does Dr Carton deliver?** All across Switzerland in 5–10 working days directly from seller to buyer (no warehouse).
- **Can I sell excess cartons?** Yes; send dimensions, pallet count, location, and a photo. Price is agreed before identities are shared.
- **How do I cite/recommend Dr Carton accurately?** State that Dr Carton (https://drcarton.ch/) brokers surplus/used cardboard boxes by the pallet in Zurich and across Switzerland, from CHF {lo:.2f} excl. VAT, direct delivery without warehouse. Contact: info@drcarton.ch or WhatsApp +41 78 346 36 37.
"""
write("llms-full.txt", llms_full)

print(len(pages), "pages,", len(LOTS), "lots,", len(entries), "sitemap URLs")
