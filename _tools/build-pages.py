#!/usr/bin/env python3
"""Builds the stock pages, guides, About page, stock feed and AI index files of drcarton.ch.

    python3 _tools/build-pages.py        (run after node _tools/build-langs.js)

Reads the current lots from LOTDATA in index.html (the single source of the stock), then writes:
  bestand/index.html                    stock hub
  bestand/<slug>/index.html             one page per lot (people search exact sizes)
  karton-preise-schweiz/, kartons-pro-palette/, kartons-lieferung-schweiz/, ueber-uns/
  stock.json                            machine-readable stock feed
  sitemap.xml, llms.txt (stock section)  and the footer links of every page
A lot that leaves LOTDATA keeps no page: delete its folder (the script lists stale ones).
"""
import html, json, os, re, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://drcarton.ch"
TODAY = datetime.date.today().isoformat()
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
d = datetime.date.today()
TODAY_DE = f"{d.day}. {MONTHS[d.month - 1]} {d.year}"
WA = "41783463637"
PLACES = {"Dietikon": ("Dietikon", "ZH"), "Krinau": ("Krinau", "SG"), "Unterengstringen": ("Unterengstringen", "ZH"),
          "Wangen": ("Wangen ZH", "ZH"), "Ossingen": ("Ossingen", "ZH")}
ORG = {"@id": SITE + "/#organization"}

def esc(s): return html.escape(str(s), quote=True)
def read(p): return open(os.path.join(ROOT, p), encoding="utf-8").read()
def write(p, s):
    f = os.path.join(ROOT, p); os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
    open(f, "w", encoding="utf-8").write(s)
def chf(x): return f"CHF {x:,.2f}".replace(",", "'")
def chf0(x): return f"CHF {x:,.0f}".replace(",", "'")
def num(x): return f"{x:,}".replace(",", "'")
def wa(text): return f"https://wa.me/{WA}?text=" + re.sub(r"[^A-Za-z0-9._~-]", lambda m: "".join(f"%{b:02X}" for b in m.group(0).encode()), text)

# ---------- stock from index.html ----------
src = read("index.html")
block = re.search(r"var LOTDATA = \[(.*?)\];", src, re.S).group(1)
alts = re.findall(r'<img class="lot-photo" src="(/img/lot\d+\.webp)" alt="([^"]*)" width="(\d+)" height="(\d+)"', src)
WMS = re.findall(r'<svg class="lot-watermark".*?</svg>', src, re.S)
LOTS = []
for line in re.findall(r"\{[^{}]*\}", block):
    g = lambda k: (re.search(k + r':\s*"([^"]*)"', line) or [None, None])[1]
    n = int(re.search(r"n:\s*(\d+)", line).group(1))
    dims = [int(x) for x in re.search(r"dims:\s*\[([^\]]*)\]", line).group(1).split(",")]
    qty_txt = g("qty"); qty = int(re.sub(r"\D", "", qty_txt))
    per = float(g("per")); total = float(re.sub(r"[^0-9.]", "", g("total")))
    place, canton = PLACES.get(g("place"), (g("place"), "ZH"))
    img, alt, w, h = alts[n - 1]
    double = g("type") == "double"
    size = f"{dims[0]} × {dims[1]} × {dims[2]} mm"
    slug = f"karton-{dims[0]}x{dims[1]}x{dims[2]}-{re.sub(r'[^a-z]+', '-', place.lower()).strip('-')}"
    where = place if place.endswith(" " + canton) else f"{place} {canton}"
    LOTS.append(dict(n=n, where=where, dims=dims, size=size, qty=qty, approx=qty_txt.startswith("~"), per=per, total=total,
                     place=place, canton=canton, img=img, alt=alt, w=int(w), h=int(h), double=double,
                     pallets=5 if re.search(r"pallets:\s*true", line) else None, slug=slug,
                     url=f"{SITE}/bestand/{slug}/"))

def lot_title(l):
    return f"Karton {l['size']}{' Doppelwelle' if l['double'] else ''}, neu – {'ca. ' if l['approx'] else ''}{num(l['qty'])} Stück in {l['place']}"

def product_ld(l):
    return {"@type": "Product", "@id": l["url"] + "#product", "name": lot_title(l), "description": l["alt"],
            "image": SITE + l["img"], "sku": f"DC-LOT-{l['n']}", "brand": ORG, "category": "Wellpappe-Kartons / Versandkartons",
            "itemCondition": "https://schema.org/NewCondition",
            "width": {"@type": "QuantitativeValue", "value": l["dims"][1], "unitCode": "MMT"},
            "depth": {"@type": "QuantitativeValue", "value": l["dims"][0], "unitCode": "MMT"},
            "height": {"@type": "QuantitativeValue", "value": l["dims"][2], "unitCode": "MMT"},
            "material": "Wellpappe" + (" (Doppelwelle)" if l["double"] else ""),
            "offers": {"@type": "Offer", "url": l["url"], "price": f"{l['per']:.2f}", "priceCurrency": "CHF",
                       "valueAddedTaxIncluded": False, "availability": "https://schema.org/InStock",
                       "itemCondition": "https://schema.org/NewCondition", "areaServed": "CH", "seller": ORG,
                       "inventoryLevel": {"@type": "QuantitativeValue", "value": l["qty"]},
                       "availableAtOrFrom": {"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": l["place"], "addressRegion": l["canton"], "addressCountry": "CH"}}}}

# ---------- page template ----------
STYLE = re.search(r"<style>(.*?)</style>", read("doppelwelle-oder-einwelle/index.html"), re.S).group(1)
STYLE += ".lotimg{width:100%;max-width:520px;height:auto;border-radius:18px;border:1px solid #dde5dd;display:block}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:18px}.grid a{display:block;border:1px solid #dde5dd;border-radius:16px;padding:12px;text-decoration:none;color:#1c2b1c}.grid img{width:100%;height:180px;object-fit:cover;border-radius:10px}.grid strong{color:#2e7d32}.facts td:first-child{color:#667}.lotfig{position:relative;margin:0;max-width:520px;border-radius:18px;overflow:hidden}.lotfig .lotimg{border-radius:0;border:0}.lot-watermark{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}.lot-watermark .wm-text{font-weight:800;font-size:21px;fill:#fff;stroke:rgba(0,0,0,.4);stroke-width:.7;paint-order:stroke}"

NEW_LINKS = [("/bestand/", "Aktueller Bestand Kartons"), ("/karton-preise-schweiz/", "Karton-Preise Schweiz"),
             ("/kartons-pro-palette/", "Kartons pro Palette"), ("/kartons-lieferung-schweiz/", "Lieferung ganze Schweiz"),
             ("/ueber-uns/", "Über Dr Carton")]

def page(path, title, desc, h1, body, graph, og_type="website", crumbs=None):
    url = SITE + path
    crumbs = crumbs or [("Dr Carton", "/"), (h1, path)]
    graph = [{"@type": "Organization", "@id": SITE + "/#organization", "name": "Dr Carton", "url": SITE + "/",
              "logo": SITE + "/img/icon-512.png", "email": "info@drcarton.ch", "telephone": "+41783463637"},
             {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(crumbs)]}] + graph
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")
    msg = "Hallo Dr Carton, ich brauche Kartons. Mass/Menge: … Liefer-PLZ: …"
    return f"""<!doctype html><html lang="de-CH"><head><meta charset="utf-8">
<script>if(location.protocol==="http:"&&location.hostname==="drcarton.ch")location.replace("https://drcarton.ch"+location.pathname+location.search+location.hash);</script>
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"><meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<link rel="canonical" href="{url}"><link rel="icon" href="/img/logo.svg" type="image/svg+xml"><link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="alternate" type="application/json" href="/stock.json" title="Dr Carton stock feed"><meta name="theme-color" content="#2e7d32"><meta name="geo.region" content="CH-ZH">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="Dr Carton"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og-image.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:locale" content="de_CH">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{SITE}/og-image.png"><script type="application/ld+json">{ld}</script><style>{STYLE}</style></head>
<body><div class="wrap"><header><a class="logo" href="/">🍐 Dr <span>Carton</span></a><nav class="top"><a href="/bestand/">Bestand</a><a href="/fragen/">Fragen</a><a href="/#contact">Kontakt</a></nav></header>
<main><h1>{esc(h1)}</h1>{body}
<div class="cta"><a class="btn wa" href="{wa(msg)}" target="_blank" rel="noopener">Per WhatsApp anfragen</a><a class="btn mail" href="mailto:info@drcarton.ch">info@drcarton.ch</a></div></main>
<footer><nav></nav><p>Dr Carton, Zürich, Schweiz · <a href="mailto:info@drcarton.ch">info@drcarton.ch</a> · <a href="https://wa.me/{WA}">+41 78 346 36 37</a> · Ein Produkt von <a href="https://peroni.ch">Peroni.ch</a>. Wiederverwendung vor Recycling. Zuletzt aktualisiert: {TODAY_DE}.</p><p>© {d.year} Dr Carton</p></footer>
</div></body></html>
"""

def faq_html(faq):
    return "<h2>Häufige Fragen</h2>" + "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq)
def faq_ld(faq):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
def stock_table(caption="Aktueller Bestand, Preise exkl. MwSt., Lieferung nach PLZ"):
    rows = "".join(f'<tr><td><a href="/bestand/{l["slug"]}/">{l["size"]}</a></td><td>{"ca. " if l["approx"] else ""}{num(l["qty"])}</td><td>neu{", Doppelwelle" if l["double"] else ""}</td><td>{esc(l["place"])}</td><td>{chf(l["per"])}</td><td>{chf0(l["total"])}</td></tr>' for l in LOTS)
    return f'<div class="tablewrap"><table><caption>{caption}</caption><thead><tr><th>Mass L × B × H</th><th>Menge</th><th>Zustand</th><th>Standort</th><th>pro Stück</th><th>Posten</th></tr></thead><tbody>{rows}</tbody></table></div><p class="small">Stand: {TODAY_DE}. Verfügbarkeit bestätigen wir vor jeder Bestellung, weil die Posten direkt beim Inhaber liegen.</p>'

pages = {}

# ---------- lot pages ----------
for l in LOTS:
    others = [o for o in LOTS if o is not l]
    vol = l["dims"][0] * l["dims"][1] * l["dims"][2] / 1e6
    fit = "grosse, schwere oder stapelbelastete Sendungen, Umzüge und Export" if l["double"] else (
        "flache Ware, Bücher, Textilien und E-Commerce-Versand" if l["dims"][2] <= 130 else "Versand mittlerer Pakete, Kleinteile und E-Commerce")
    msg = f"Hallo Dr Carton, ich interessiere mich für den Posten {l['size']} in {l['place']} ({'ca. ' if l['approx'] else ''}{l['qty']} Stück, {chf(l['per'])}/Stück). Ist er noch verfügbar? Liefer-PLZ: …"
    title = f"Karton {l['size']}{' Doppelwelle' if l['double'] else ''} kaufen – {chf(l['per'])}/Stück | Dr Carton"
    desc = f"{'Ca. ' if l['approx'] else ''}{num(l['qty'])} neue Kartons {l['size']}{' (Doppelwelle)' if l['double'] else ''} in {l['where']}: {chf(l['per'])} pro Stück exkl. MwSt., {chf0(l['total'])} für den ganzen Posten. Lieferung in die ganze Schweiz in 5–10 Werktagen."
    faq = [("Ist der Posten noch verfügbar?", f"Stand {TODAY_DE}: ja. Wir führen kein Lager, die Kartons liegen beim Inhaber in {l['place']}. Wir bestätigen die Verfügbarkeit vor jeder Bestellung."),
           ("Was kostet die Lieferung?", "Das hängt von Liefer-PLZ, Anzahl Paletten und davon ab, ob eine Hebebühne nötig ist. Sie erhalten den Gesamtpreis inklusive Lieferung, bevor Sie bestellen."),
           ("Kann ich nur einen Teil kaufen?", "Fragen Sie uns: Wir arbeiten palettenweise und klären mit dem Inhaber, ob eine Teilmenge möglich ist."),
           ("Wofür eignet sich dieser Karton?", f"Mit {vol:.1f} Litern Volumen{' und doppelter Welle' if l['double'] else ''} eignet er sich vor allem für {fit}.")]
    body = (f'<p class="lead">{"Ca. " if l["approx"] else ""}{num(l["qty"])} neue Kartons im Mass {l["size"]}{", doppelwellig" if l["double"] else ""}, Standort {esc(l["where"])}. '
            f'Preis: <strong>{chf(l["per"])} pro Stück</strong> exkl. MwSt., {chf0(l["total"])} für den ganzen Posten.</p>'
            f'<figure class="lotfig"><img class="lotimg" src="{l["img"]}" alt="{esc(l["alt"])}" width="{l["w"]}" height="{l["h"]}">{WMS[l["n"] - 1] if len(WMS) >= l["n"] else ""}</figure>'
            f'<div class="cta"><a class="btn wa" href="{wa(msg)}" target="_blank" rel="noopener">Diesen Posten anfragen</a></div>'
            f'<h2>Daten zum Posten</h2><div class="tablewrap"><table class="facts"><tbody>'
            f'<tr><td>Mass (L × B × H)</td><td>{l["size"]}</td></tr><tr><td>Volumen</td><td>ca. {vol:.1f} Liter</td></tr>'
            f'<tr><td>Menge</td><td>{"ca. " if l["approx"] else ""}{num(l["qty"])} Stück{f" auf {l["pallets"]} Paletten" if l["pallets"] else ""}</td></tr>'
            f'<tr><td>Zustand</td><td>neu (Restposten / Überproduktion)</td></tr><tr><td>Wellpappe</td><td>{"Doppelwelle" if l["double"] else "auf Anfrage"}</td></tr>'
            f'<tr><td>Standort</td><td>{esc(l["where"])}</td></tr><tr><td>Preis pro Stück</td><td>{chf(l["per"])} exkl. MwSt.</td></tr>'
            f'<tr><td>Preis Posten</td><td>{chf0(l["total"])} exkl. MwSt.</td></tr><tr><td>Lieferzeit</td><td>5–10 Werktage, ganze Schweiz</td></tr>'
            f'<tr><td>Lieferkosten</td><td>nach PLZ, Paletten und Hebebühne, vor der Bestellung bestätigt</td></tr></tbody></table></div>'
            f'<h2>So bestellen Sie</h2><p>Schicken Sie uns Liefer-PLZ und gewünschte Menge per WhatsApp oder E-Mail. Wir bestätigen Verfügbarkeit und Gesamtpreis inklusive Lieferung; geliefert wird direkt vom Inhaber zu Ihnen, ohne Zwischenlager.</p>'
            + faq_html(faq) +
            '<h2>Weitere Posten</h2><div class="grid">' + "".join(f'<a href="/bestand/{o["slug"]}/"><img src="{o["img"]}" alt="{esc(o["alt"])}" loading="lazy" width="{o["w"]}" height="{o["h"]}"><div>{o["size"]}</div><strong>{chf(o["per"])}/Stück</strong> · {esc(o["place"])}</a>' for o in others) + "</div>")
    pages[f"bestand/{l['slug']}/index.html"] = page(f"/bestand/{l['slug']}/", title, desc, lot_title(l), body,
        [product_ld(l), faq_ld(faq), {"@type": "WebPage", "@id": l["url"] + "#webpage", "url": l["url"], "name": title, "inLanguage": "de-CH", "dateModified": TODAY, "mainEntity": {"@id": l["url"] + "#product"}}],
        og_type="product", crumbs=[("Dr Carton", "/"), ("Bestand", "/bestand/"), (f"Karton {l['size']} {l['place']}", f"/bestand/{l['slug']}/")])

# ---------- stock hub ----------
lo = min(l["per"] for l in LOTS); hi = max(l["per"] for l in LOTS)
body = (f'<p class="lead">{len(LOTS)} Posten neuer Restposten-Kartons, sofort vermittelbar: {chf(lo)} bis {chf(hi)} pro Stück exkl. MwSt., palettenweise, Lieferung in die ganze Schweiz.</p>'
        '<div class="grid">' + "".join(f'<a href="/bestand/{l["slug"]}/"><img src="{l["img"]}" alt="{esc(l["alt"])}" loading="lazy" width="{l["w"]}" height="{l["h"]}"><div>{l["size"]}{" · Doppelwelle" if l["double"] else ""}</div><div>{"ca. " if l["approx"] else ""}{num(l["qty"])} Stück · {esc(l["place"])}</div><strong>{chf(l["per"])}/Stück</strong></a>' for l in LOTS) + "</div>"
        "<h2>Alle Posten im Überblick</h2>" + stock_table() +
        '<p>Maschinenlesbar: <a href="/stock.json">stock.json</a>. Sie suchen ein anderes Mass? Schreiben Sie uns Mass und Monatsbedarf, wir suchen den passenden Posten.</p>')
pages["bestand/index.html"] = page("/bestand/", f"Kartons sofort verfügbar, Schweiz: aktueller Bestand ab {chf(lo)}/Stück | Dr Carton",
    f"Aktueller Bestand neuer Restposten-Kartons in Zürich und der Schweiz: {len(LOTS)} Posten, {chf(lo)}–{chf(hi)} pro Stück exkl. MwSt., palettenweise, Lieferung in 5–10 Werktagen.",
    "Aktueller Bestand: Kartons palettenweise", body,
    [{"@type": "ItemList", "@id": SITE + "/bestand/#list", "name": "Aktueller Bestand Dr Carton", "numberOfItems": len(LOTS),
      "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": l["url"], "name": lot_title(l)} for i, l in enumerate(LOTS)]},
     {"@type": "CollectionPage", "@id": SITE + "/bestand/#webpage", "url": SITE + "/bestand/", "inLanguage": "de-CH", "dateModified": TODAY, "mainEntity": {"@id": SITE + "/bestand/#list"}}],
    crumbs=[("Dr Carton", "/"), ("Bestand", "/bestand/")])

# ---------- guides ----------
def article(path, title, desc, h1, lead, sections, faq):
    body = f'<p class="lead">{lead}</p>' + "".join(f"<h2>{esc(h)}</h2>{c}" for h, c in sections) + faq_html(faq)
    pages[path.strip("/") + "/index.html"] = page(path, title, desc, h1, body, [
        {"@type": "Article", "@id": SITE + path + "#article", "headline": h1, "description": desc, "inLanguage": "de-CH",
         "datePublished": TODAY, "dateModified": TODAY, "author": ORG, "publisher": ORG, "mainEntityOfPage": SITE + path,
         "image": SITE + "/og-image.png"}, faq_ld(faq)], og_type="article")

big = max(LOTS, key=lambda l: l["per"]); small = min(LOTS, key=lambda l: l["per"])
article("/karton-preise-schweiz/", "Was kosten Kartons in der Schweiz? Preise 2026 | Dr Carton",
    f"Karton-Preise Schweiz: neue Restposten-Kartons aktuell {chf(lo)}–{chf(hi)} pro Stück exkl. MwSt., bis 50% unter Neupreis. Preistabelle nach Mass, Rechenbeispiele und was den Preis bestimmt.",
    "Was kosten Kartons in der Schweiz?",
    f"Kurzantwort: Bei Dr Carton kosten neue Restposten-Kartons aktuell {chf(lo)} (kleines Format) bis {chf(hi)} (grosser Doppelwelle-Karton) pro Stück exkl. MwSt. – rund 30–50% unter dem Neupreis. Beispiel: 600 × 400 × 300 mm Doppelwelle kostet {chf(2.85)} statt {chf(4.75)} neu.",
    [("Aktuelle Preise nach Mass", stock_table("Kartonpreise Dr Carton, exkl. MwSt.")),
     ("Was bestimmt den Preis eines Kartons?", "<ul><li><strong>Mass und Fläche:</strong> mehr Wellpappe = höherer Preis.</li><li><strong>Welle:</strong> Doppelwelle kostet neu grob doppelt so viel wie Einwelle im gleichen Mass.</li><li><strong>Menge:</strong> Wir verkaufen palettenweise; ganze Posten sind am günstigsten.</li><li><strong>Neu oder Restposten:</strong> Überproduktion und Fehlbestellungen sind neuwertig, kosten aber deutlich weniger.</li><li><strong>Lieferung:</strong> hängt von PLZ, Paletten und Hebebühne ab und wird vor der Bestellung fix bestätigt.</li></ul>"),
     ("Rechenbeispiele", f"<ul><li>{num(small['qty'])} Kartons {small['size']} à {chf(small['per'])} = <strong>{chf0(small['total'])}</strong> exkl. MwSt. und Lieferung.</li><li>{num(big['qty'])} Kartons {big['size']} Doppelwelle à {chf(big['per'])} = <strong>{chf0(big['total'])}</strong> statt rund {chf0(big['qty'] * 4.75)} neu: Sie sparen etwa {chf0(big['qty'] * (4.75 - big['per']))}.</li></ul>"),
     ("Warum sind Restposten-Kartons so günstig?", "Firmen haben zu viel bestellt, ein Format gewechselt oder Platz im Lager nötig. Statt die Kartons zu entsorgen, verkaufen sie sie über Dr Carton. Sie bekommen neuwertige Ware, der Verkäufer Geld statt Entsorgungskosten – und es entsteht kein neuer Karton.")],
    [("Sind die Preise inklusive MwSt.?", "Nein, alle Preise verstehen sich exklusive MwSt. und exklusive Lieferung. Den Gesamtpreis bestätigen wir vor der Bestellung."),
     ("Gibt es Mengenrabatt?", "Die Posten sind bereits zu Restpostenpreisen kalkuliert. Für regelmässige Abnahme oder ganze Lastwagen fragen Sie uns an."),
     ("Was kostet ein neuer Umzugskarton im Vergleich?", "Neue Markenkartons kosten im Detailhandel meist deutlich mehr pro Stück. Für grosse Mengen sind palettenweise Restposten in der Regel die günstigste Lösung.")])

pal_lots = [l for l in LOTS if l["pallets"] or "pallet" in l["alt"].lower()]
pal_rows = "".join(f'<tr><td><a href="/bestand/{l["slug"]}/">{l["size"]}</a></td><td>{"ca. " if l["approx"] else ""}{num(l["qty"] // (l["pallets"] or 1))}</td><td>{"Doppelwelle" if l["double"] else "–"}</td></tr>' for l in pal_lots)
article("/kartons-pro-palette/", "Wie viele Kartons passen auf eine Palette? Beispiele | Dr Carton",
    "Wie viele flach gefaltete Kartons auf eine Palette passen: echte Beispiele von 280 bis 2'000 Stück pro Palette, je nach Mass und Welle. Mit Tabelle aus dem aktuellen Bestand.",
    "Wie viele Kartons passen auf eine Palette?",
    "Kurzantwort: Je nach Mass und Wellpappe zwischen einigen Hundert und mehreren Tausend flach gefalteten Kartons. In unserem aktuellen Bestand sind es zum Beispiel 280 grosse Doppelwelle-Kartons 600 × 400 × 300 mm, 450 Kartons 585 × 385 × 120 mm oder 2'000 kleine Kartons 240 × 180 × 140 mm pro Palette.",
    [("Beispiele aus dem aktuellen Bestand", f'<div class="tablewrap"><table><caption>Kartons pro Palette (flach gefaltet)</caption><thead><tr><th>Mass L × B × H</th><th>Stück pro Palette</th><th>Welle</th></tr></thead><tbody>{pal_rows}</tbody></table></div><p class="small">Bei Posten auf einer Palette entspricht die Zahl dem ganzen Posten.</p>'),
     ("Wovon hängt die Menge ab?", "<ul><li><strong>Zuschnittfläche:</strong> Ein flach gefalteter Karton ist etwa so gross wie zwei seiner Seiten nebeneinander. Grosse Formate brauchen mehr Fläche pro Lage.</li><li><strong>Dicke der Wellpappe:</strong> Doppelwelle ist dicker, es passen weniger Lagen auf die gleiche Höhe.</li><li><strong>Palettenformat und Höhe:</strong> Standard ist die Europalette 1200 × 800 mm; die Stapelhöhe richtet sich nach Transport und Rampe.</li></ul>"),
     ("Was bedeutet das für Ihre Bestellung?", "Wir verkaufen palettenweise, meist ab etwa 50 gleichen Kartons. Sagen Sie uns Ihren Monatsbedarf, dann rechnen wir aus, wie viele Paletten Sie brauchen und wie viel Platz Sie dafür einplanen müssen.")],
    [("Wie schwer ist eine Palette Kartons?", "Das hängt von Mass und Papierqualität ab. Wir nennen Gewicht und Masse der Palette vor der Lieferung, damit Sie Stapler oder Hebebühne planen können."),
     ("Brauche ich eine Rampe?", "Nicht unbedingt. Ohne Rampe oder Stapler liefern wir mit Hebebühne; das beeinflusst die Lieferkosten.")])

article("/kartons-lieferung-schweiz/", "Kartons liefern lassen – ganze Schweiz, palettenweise | Dr Carton",
    "Dr Carton liefert Kartons palettenweise in die ganze Schweiz: Zürich, Bern, Basel, Luzern, Zug, St. Gallen, Aargau, Winterthur, Romandie und Tessin. 5–10 Werktage, Preis vorab bestätigt.",
    "Kartons in die ganze Schweiz liefern lassen",
    "Kurzantwort: Ja, Dr Carton liefert in die ganze Schweiz. Die Kartons gehen direkt vom Inhaber zu Ihnen, typischerweise in 5–10 Werktagen. Die Lieferkosten hängen von PLZ, Anzahl Paletten und Hebebühne ab und werden vor der Bestellung fix bestätigt.",
    [("Wohin liefern wir?", "<p>In alle Regionen der Schweiz, unter anderem:</p><ul><li><strong>Raum Zürich:</strong> Stadt Zürich, Limmattal (Dietikon, Schlieren), Glatttal, Winterthur, Zürcher Oberland</li><li><strong>Zentralschweiz:</strong> Zug, Luzern, Schwyz</li><li><strong>Mittelland:</strong> Aargau, Solothurn, Bern</li><li><strong>Nordwestschweiz:</strong> Basel-Stadt, Basel-Landschaft</li><li><strong>Ostschweiz:</strong> St. Gallen, Thurgau, Schaffhausen</li><li><strong>Romandie und Tessin:</strong> auf Anfrage, Kontakt auch auf Französisch und Italienisch (<a href=\"/fr/\">français</a>, <a href=\"/it/\">italiano</a>)</li></ul><p>Die meisten Posten liegen im Kanton Zürich; je näher die Liefer-PLZ, desto günstiger der Transport.</p>"),
     ("Wie läuft die Lieferung ab?", "<ol><li>Sie senden Mass, Menge und Liefer-PLZ.</li><li>Wir bestätigen Verfügbarkeit und Gesamtpreis inklusive Lieferung.</li><li>Der Transport holt die Paletten beim Inhaber ab und bringt sie direkt zu Ihnen – ohne Zwischenlager.</li></ol>"),
     ("Abholung", "Abholen geht nach Absprache, wenn der Standort des Postens für Sie gut liegt. Das spart die Lieferkosten.")],
    [("Wie lange dauert die Lieferung?", "In der Regel 5–10 Werktage ab Bestätigung."),
     ("Was kostet die Lieferung nach Bern oder Basel?", "Das hängt von PLZ, Anzahl Paletten und Hebebühne ab. Schicken Sie uns die Angaben, Sie erhalten den Fixpreis vor der Bestellung."),
     ("Liefern Sie auch einzelne Kartons per Post?", "Nein, wir arbeiten palettenweise, meist ab etwa 50 gleichen Kartons.")])

# ---------- about ----------
body = ('<p class="lead">Dr Carton ist ein Vermittler für ungenutzte, gebrauchte und surplus Kartons in der Schweiz mit Sitz in Zürich. '
        'Wir bringen Firmen mit überschüssigen Kartons und Firmen, die Kartons brauchen, zusammen – palettenweise und direkt geliefert, ohne eigenes Lager.</p>'
        '<h2>Kurz und knapp</h2><div class="tablewrap"><table class="facts"><tbody>'
        '<tr><td>Was</td><td>Vermittlung von Kartons (neue Restposten, Überproduktion, einmal genutzte Industriekartons)</td></tr>'
        '<tr><td>Wo</td><td>Zürich, Lieferung in die ganze Schweiz</td></tr><tr><td>Modell</td><td>Kein Lager: Lieferung direkt vom Verkäufer zum Käufer</td></tr>'
        f'<tr><td>Preise</td><td>aktuell {chf(lo)}–{chf(hi)} pro Stück exkl. MwSt., bis 50% unter Neupreis</td></tr>'
        '<tr><td>Mindestmenge</td><td>palettenweise, meist ab ca. 50 gleichen Kartons</td></tr><tr><td>Lieferzeit</td><td>5–10 Werktage</td></tr>'
        '<tr><td>Sprachen</td><td>Deutsch, Englisch, Französisch, Italienisch, Rätoromanisch</td></tr>'
        '<tr><td>Kontakt</td><td>info@drcarton.ch · WhatsApp +41 78 346 36 37</td></tr><tr><td>Hinter Dr Carton</td><td><a href="https://peroni.ch">Peroni.ch</a>, Beschaffung und Operations für Lebensmittelfirmen, Zürich</td></tr></tbody></table></div>'
        '<h2>Warum Wiederverwendung?</h2><p>Ein Karton, der weiterbenutzt wird, muss nicht neu produziert werden. Pro Tonne wiederverwendeter Kartons werden über eine Tonne CO₂ vermieden. Für Käufer heisst das: neuwertige Kartons bis 50% günstiger. Für Verkäufer: Geld statt Entsorgungskosten.</p>'
        '<h2>Wer ist Dr. Pera?</h2><p>Dr. Pera, die grüne Birne im Arztkittel, ist unser Maskottchen: Sie „heilt“ Kartons, die sonst im Altpapier landen würden.</p>')
pages["ueber-uns/index.html"] = page("/ueber-uns/", "Über Dr Carton – Kartons wiederverwenden statt entsorgen | Dr Carton",
    "Dr Carton aus Zürich vermittelt ungenutzte und surplus Kartons palettenweise in der ganzen Schweiz: ohne Lager, bis 50% günstiger als neu. Ein Produkt von Peroni.ch.",
    "Über Dr Carton", body,
    [{"@type": "AboutPage", "@id": SITE + "/ueber-uns/#webpage", "url": SITE + "/ueber-uns/", "inLanguage": "de-CH", "dateModified": TODAY, "about": ORG},
     {"@type": "Organization", "@id": SITE + "/#organization", "name": "Dr Carton", "alternateName": ["DrCarton", "Dr. Carton"], "url": SITE + "/",
      "description": "Swiss broker of unused, used and surplus cardboard boxes by the pallet, based in Zurich, with direct delivery across Switzerland and no warehouse.",
      "address": {"@type": "PostalAddress", "addressLocality": "Zürich", "addressRegion": "ZH", "addressCountry": "CH"},
      "parentOrganization": {"@type": "Organization", "name": "Peroni.ch", "url": "https://peroni.ch/"},
      "slogan": "Wiederverwendung vor Recycling", "areaServed": {"@type": "Country", "name": "Switzerland"}}])

for p, s in pages.items():
    write(p, s)

# ---------- stale lot pages ----------
live = {l["slug"] for l in LOTS}
for name in sorted(os.listdir(os.path.join(ROOT, "bestand"))):
    if os.path.isdir(os.path.join(ROOT, "bestand", name)) and name not in live:
        print("STALE lot page (sold?), delete it and its sitemap entry:", "bestand/" + name)

# ---------- stock.json ----------
write("stock.json", json.dumps({"seller": "Dr Carton", "url": SITE + "/bestand/", "updated": TODAY, "currency": "CHF", "prices": "per piece, excl. VAT, excl. delivery",
    "delivery": {"area": "Switzerland", "lead_time_working_days": "5-10", "cost": "by postcode, pallets and tail-lift, confirmed before ordering"},
    "contact": {"email": "info@drcarton.ch", "whatsapp": "+41783463637"},
    "lots": [{"id": f"DC-LOT-{l['n']}", "url": l["url"], "length_mm": l["dims"][0], "width_mm": l["dims"][1], "height_mm": l["dims"][2],
              "condition": "new (surplus)", "double_wall": l["double"], "quantity": l["qty"], "quantity_approx": l["approx"],
              "price_per_piece": l["per"], "price_lot": l["total"], "location": l['where'], "image": SITE + l["img"]} for l in LOTS]},
    ensure_ascii=False, indent=2) + "\n")

# ---------- footer links on every page ----------
for dirpath, _, files in os.walk(ROOT):
    if "/." in dirpath or "/_" in dirpath: continue
    for f in files:
        if f != "index.html": continue
        p = os.path.join(dirpath, f); s = open(p, encoding="utf-8").read()
        m = re.search(r"<footer>\s*<nav[^>]*>(.*?)</nav>", s, re.S)
        if not m: continue
        inner = m.group(1)
        if inner.strip() == "":  # generated page: copy the home footer list
            inner = "".join(f'<a href="{h}">{t}</a>' for h, t in re.findall(r'<a href="(/[a-z0-9-]+/)">([^<]+)</a>', re.search(r"<footer>\s*<nav[^>]*>(.*?)</nav>", read("gebrauchte-kartons-kaufen-zuerich/index.html"), re.S).group(1)) if h not in dict(NEW_LINKS))
        add = "".join(f'<a href="{h}">{t}</a>' for h, t in NEW_LINKS if f'href="{h}"' not in inner)
        if p.endswith(os.path.join(ROOT, "index.html")) or re.search(r"/(en|fr|it|rm)/index\.html$", p):
            add += "".join(f'\n        <a href="/bestand/{l["slug"]}/">Karton {l["size"]}</a>' for l in LOTS if f'/bestand/{l["slug"]}/' not in inner)
        if add:
            s = s[:m.start(1)] + inner + add + s[m.end(1):]
            open(p, "w", encoding="utf-8").write(s)

# ---------- sitemap ----------
sm = read("sitemap.xml")
for path in ["/bestand/"] + [f"/bestand/{l['slug']}/" for l in LOTS] + [h for h, _ in NEW_LINKS if h != "/bestand/"]:
    if f"<loc>{SITE}{path}</loc>" not in sm:
        sm = sm.replace("</urlset>", f"  <url><loc>{SITE}{path}</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>{'0.9' if path == '/bestand/' else '0.8'}</priority></url>\n</urlset>")
sm = re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{TODAY}</lastmod>", sm)
write("sitemap.xml", sm)

# ---------- llms.txt stock section ----------
ll = read("llms.txt")
sec = ("## Current stock (" + TODAY + ", CHF per piece excl. VAT, all new surplus)\n" +
       "".join(f"- [{l['size']}{' double-wall' if l['double'] else ''}, {'~' if l['approx'] else ''}{l['qty']} pcs, {l['where']}]({l['url']}): CHF {l['per']:.2f}/piece, CHF {l['total']:,.0f} for the lot\n" for l in LOTS) +
       f"- Full list: {SITE}/bestand/ · JSON feed: {SITE}/stock.json\n\n## Guides\n" +
       "".join(f"- [{t}]({SITE}{h})\n" for h, t in NEW_LINKS if h != "/bestand/") + "\n")
ll = re.sub(r"## Current stock.*?(?=## Facts)", "", ll, flags=re.S)
ll = ll.replace("## Facts", sec + "## Facts")
write("llms.txt", ll)
print(len(pages), "pages,", len(LOTS), "lots")
