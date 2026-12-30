"""Stock parts of the five language homepages (/, /en/, /fr/, /it/, /rm/), generated from data/.

Called by build-pages.py. The homepages stay hand-designed static HTML; only the parts that
depend on the stock are rewritten, so a lot is added, changed or retired in data/lots.json alone:

  - the lot cards between <!--lots:start--> and <!--lots:end--> in #stock
  - the ItemList (Product + Offer per lot) in the page's JSON-LD graph, plus WebPage.dateModified
  - the inquiry-cart lot list (C.lots) in the inline script
  - the lowest price ("ab CHF 0.66") in the meta / og / twitter descriptions

Per-language wording lives in data/i18n/<lang>.json (card labels, quantity phrasing, WhatsApp
text, JSON-LD names). Alt texts per language live on each lot in data/lots.json (alt_de ... alt_rm).
"""
import hashlib
import html
import json
import os
import re
from urllib.parse import quote

LANGS = ["de", "en", "fr", "it", "rm"]
WA = "41783463637"
# "ab / from / dès / da CHF 0.66": the lowest price quoted in page descriptions
MIN_PRICE_RE = re.compile(r"(\b(?:ab|from|dès|da) CHF )\d+\.\d\d")


def _esc(s):
    """Escape for attribute values."""
    return html.escape(str(s), quote=True)


def _txt(s):
    """Escape for text nodes (keeps the Swiss thousands apostrophe readable)."""
    return html.escape(str(s), quote=False)


def _num(x):
    return f"{x:,}".replace(",", "'")


def _chf0(x):
    return f"CHF {x:,.0f}".replace(",", "'")


def _wa(text):
    # like JS encodeURIComponent, but ' is encoded too so the URL survives HTML attributes as-is
    return f"https://wa.me/{WA}?text=" + quote(text, safe="-_.!~*()")


def short_place(r):
    p, c = r["place"], r["canton"]
    return p[: -len(c) - 1] if p.endswith(" " + c) else p


def size_text(r, card):
    a, b, h = card["dims"]
    d = r["dims"]
    return f"{card['approx_size'] if r.get('approx') else ''}{a}{d[0]} × {b}{d[1]} × {h}{d[2]} mm"


def qty_text(r, card):
    q = (card["approx_qty"] if r.get("approx") else "") + _num(r["qty"])
    if r.get("pallets_available"):
        return card["qty_per_pallet"].format(q=q, p=r["pallets_available"])
    if r.get("pallets"):
        return card["qty_pallets"].format(q=q, p=r["pallets"], pp=_num(round(r["qty"] / r["pallets"])))
    return card["qty"].format(q=q)


def cart_line(r, card):
    """One lot as it appears in the WhatsApp/e-mail text (single lot and multi-lot cart)."""
    parts = [qty_text(r, card), size_text(r, card), card["condition_new"]]
    if r.get("double"):
        parts.append(card["wall_double"])
    parts.append(short_place(r))
    return f"{', '.join(parts)} — {_chf0(r['total'])} / {r['per']:.2f} {card['wa_unit']}"


CART = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "cart.json"), encoding="utf-8"))
ICON_ADD = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path class="i-plus" d="M12 5v14M5 12h14"/>'
            '<path class="i-check" d="m5 13 4 4L19 7"/></svg>')


def add_button(lang, size_id, ask, btn_id="", lot=""):
    """The one button of a lot card. ask = full message if this is the only lot chosen, lot = its line in a list."""
    return (f'<button type="button" class="btn btn-add"{f" id={chr(34)}{btn_id}{chr(34)}" if btn_id else ""} aria-pressed="false" '
            f'aria-describedby="{size_id}"{f" data-lot={chr(34)}{_esc(lot)}{chr(34)}" if lot else ""} data-ask="{_esc(ask)}">'
            f'{ICON_ADD}<span>{_txt(CART[lang]["add"])}</span></button>')


def cart_html(lang, intro, subject, wa, mail):
    """Floating cart of the homepages and surplus-20; behaviour in assets/cart.js, words in data/cart.json."""
    c = CART[lang]
    data = {"one": c["one"], "many": c["many"], "add": c["add"], "added": c["added"], "inquire": c["inquire"], "close": c["close"],
            "remove": c["remove"], "intro": intro, "ask-many": c["ask_many"], "subject": subject, "wa": wa, "mail": mail}
    attrs = " ".join(f'data-{k}="{_esc(v)}"' for k, v in data.items())
    v = hashlib.md5(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "cart.js"), "rb").read()).hexdigest()[:8]
    return (f'<section class="cart" id="inquiry-bar" aria-label="{_esc(c["label"])}" {attrs} hidden>'
            f'<div class="cart-head"><span class="count" id="inquiry-count" role="status"></span>'
            f'<button type="button" class="btn btn-solid cart-toggle" aria-expanded="false" aria-controls="cart-panel">{_txt(c["inquire"])}</button></div>'
            f'<div class="cart-panel" id="cart-panel" hidden><ul class="cart-list"></ul><div class="cart-send">'
            f'<a class="btn btn-wa" id="inquire-together" href="https://wa.me/{wa}" target="_blank" rel="noopener"><svg class="wa-icon" aria-hidden="true"><use href="#s10"/></svg>WhatsApp</a>'
            f'<a class="btn" id="inquire-together-email" href="mailto:{mail}"><svg aria-hidden="true"><use href="#s16"/></svg>{_txt(c["email"])}</a>'
            f'</div></div></section><script src="/assets/cart.js?v={v}" defer></script>')


def chat_html(r, t):
    """The hero chat: Dr Carton's picture, example conversations and a field that continues on WhatsApp. r = the real lot quoted in the examples."""
    c = t["chat"]
    facts = {"dims": " × ".join(str(x) for x in r["dims"]).replace(" ", "\u00a0") + "\u00a0mm", "qty": qty_text(r, t["card"]),
             "place": short_place(r), "per": f"{r['per']:.2f}"}
    demo = [[m.format(**facts) for m in talk] for talk in c["demo"]]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    v = hashlib.md5(open(os.path.join(root, "assets", "chat.js"), "rb").read()).hexdigest()[:8]
    data = json.dumps({"wa": "41783463637", "greet": c["greet"], "next": c["next"], "demo": demo}, ensure_ascii=False, separators=(",", ":"))
    first = "".join(f'<p class="msg{" me" if i == 0 else ""}">{_txt(m)}</p>' for i, m in enumerate(demo[0]))
    return (f'<div class="chat" id="chat" data-chat="{_esc(data)}">'
            f'<div class="chat-pic"><img id="img-hero" fetchpriority="high" decoding="async" src="/img/hero.webp" alt="{_esc(t["chat"]["alt"])}" width="1000" height="1000"></div>'
            f'<div class="chat-head"><strong>{_txt(c["who"])}</strong><span>{_txt(c["reply"])}</span></div>'
            f'<div class="chat-log" role="img" aria-label="{_esc(c["ex"] + ": " + " ".join(demo[0]))}">{first}</div>'
            f'<form class="chat-form" action="https://wa.me/41783463637" target="_blank"><label class="sr" for="chat-text">{_txt(c["lab"])}</label>'
            f'<textarea id="chat-text" name="text" rows="2" placeholder="{_esc(c["ph"])}"></textarea>'
            f'<button type="submit" class="btn btn-wa" aria-label="{_esc(c["send"])}" title="{_esc(c["send"])}"><svg class="wa-icon" aria-hidden="true"><use href="#s10"/></svg></button></form>'
            f'</div><script src="/assets/chat.js?v={v}" defer></script>')


def card_html(r, t):
    c = t["card"]
    n = r["n"]
    L = c["labels"]
    alt = r.get("alt_" + t["lang"]) or r["alt_en"]
    pos = f' style="object-position: {r["img_pos"]}"' if r.get("img_pos") else ""
    wa_text = "\n".join([c["wa_intro"], "• " + cart_line(r, c), "", c["wa_ask"]])
    condition = c["condition_new"] + (f", {c['wall_double'][0].lower()}{c['wall_double'][1:]}" if r.get("double") else "")

    def row(icon, key, field, val):
        return (
            f'                <div class="lot-row"><svg aria-hidden="true"><use href="#{icon}"/></svg>'
            f'<span><span class="sr">{_txt(L[key])}: </span><span id="lot{n}-{field}">{_txt(val)}</span></span></div>\n'
        )

    return (
        f'          <article class="lot" id="lot-{n}">\n'
        f'            <figure class="lot-img">\n'
        f'              <img class="lot-photo" src="{r["img"]}" alt="{_esc(alt)}" width="{r["w"]}" height="{r["h"]}" loading="lazy"{pos}>\n'
        f'              <svg class="lot-watermark" aria-hidden="true"><rect width="100%" height="100%" fill="url(#wm-shared)"/></svg>\n'
        f'            </figure>\n'
        f'            <div class="lot-body">\n'
        f'              <div>\n'
        f'                <h3 class="lot-size" id="lot{n}-size">{_txt(size_text(r, c))}</h3>\n'
        f'                <div class="lot-price"><span>{_txt(c["from"])}</span> <strong id="lot{n}-price-per">CHF {r["per"]:.2f}</strong> <span>{_txt(c["unit"])}</span></div>\n'
        f'                <p class="lot-total"><span id="lot{n}-price-total">{_chf0(r["total"])}</span> {_txt(c["total_label"])} {_txt(c["vat"])}</p>\n'
        f'              </div>\n'
        f'              <div class="lot-rows">\n'
        + row("s5", "quantity", "qty", qty_text(r, c))
        + row("s7", "condition", "condition", condition)
        + row("s8", "location", "place", short_place(r))
        + f'              </div>\n'
        f'              <div class="lot-actions">\n'
        f'                {add_button(t["lang"], f"lot{n}-size", wa_text, f"add-{n}")}\n'
        f'              </div>\n'
        f'            </div>\n'
        f'          </article>\n'
    )


def ask_card_html(t, n_lots):
    """Last cell of the grid: Dr Carton also finds what is not listed. data-more is the "show all" text (see the inline script)."""
    c = t["card"]
    return (
        f'          <div class="lot-ask" data-more="{_esc(c["show_all"].format(n=n_lots))}"><img src="/img/step1.webp" alt="" width="720" height="720" loading="lazy"><h3>{_txt(c["other_size"])}</h3>'
        f'<a class="btn btn-wa" href="{_wa(c["ask_text"])}" target="_blank" rel="noopener"><svg class="wa-icon" aria-hidden="true"><use href="#s10"/></svg>{_txt(c["ask"])}</a></div>\n'
    )


def product_node(r, t, site, slug_url, offer_extra):
    c, ld = t["card"], t["ld"]
    size = size_text(r, c)
    place = short_place(r)
    price = f"CHF {r['per']:.2f}"
    desc = (ld["desc_double"] if r.get("double") else ld["desc"]).format(
        q=r["qty"], size=size, place=place, price=price
    )
    stock_units = r["qty"] * (r.get("pallets_available") or 1)
    if r.get("pallets_available"):
        desc += " " + ld["pallets_note"].format(q=_num(r["qty"]), p=r["pallets_available"])
    vol = round(r["dims"][0] * r["dims"][1] * r["dims"][2] / 1e6, 1)
    offer = {
        "@type": "Offer",
        "url": slug_url,
        "price": f"{r['per']:.2f}",
        "priceCurrency": "CHF",
        "priceValidUntil": offer_extra["priceValidUntil"],
        "valueAddedTaxIncluded": False,
        "availability": "https://schema.org/InStock",
        "itemCondition": "https://schema.org/NewCondition",
        "priceSpecification": {
            "@type": "UnitPriceSpecification",
            "price": f"{r['per']:.2f}",
            "priceCurrency": "CHF",
            "valueAddedTaxIncluded": False,
            "unitCode": "H87",
            "unitText": ld["unit_text"],
        },
        "shippingDetails": offer_extra["shippingDetails"],
        "inventoryLevel": {"@type": "QuantitativeValue", "value": stock_units},
        "areaServed": "CH",
        "seller": {"@id": site + "/#organization"},
        "validFrom": offer_extra["validFrom"],
        "hasMerchantReturnPolicy": offer_extra["hasMerchantReturnPolicy"],
    }
    return {
        "@type": "Product",
        "@id": f"{site}{t['path']}#lot-{r['n']}",
        "name": ld["name"].format(size=size, place=place),
        "description": desc,
        "image": r["img"] if r["img"].startswith("http") else site + r["img"],
        "sku": f"DC-LOT-{r['n']}",
        "brand": {"@type": "Brand", "name": "Dr Carton"},
        "category": ld["category"],
        "itemCondition": "https://schema.org/NewCondition",
        "url": slug_url,
        "additionalProperty": [
            {"@type": "PropertyValue", "name": ld["prop_volume"], "value": f"{vol:.1f} L"},
            {"@type": "PropertyValue", "name": ld["prop_wall"], "value": ld["wall_double"] if r.get("double") else ld["wall_unknown"]},
        ],
        "offers": offer,
    }


def build_homepages(root, raw_lots, slug_urls, site, today, valid_until, shipping_ld, return_ld):
    """Rewrite the stock parts of the 5 homepages in place. Returns the list of files changed."""
    changed = []
    min_per = min(r["per"] for r in raw_lots)
    offer_extra = {
        "priceValidUntil": valid_until,
        "validFrom": today,
        "shippingDetails": shipping_ld,
        "hasMerchantReturnPolicy": return_ld,
    }
    for lg in LANGS:
        t = json.load(open(os.path.join(root, "data", "i18n", lg + ".json"), encoding="utf-8"))
        path = os.path.join(root, "index.html" if lg == "de" else f"{lg}/index.html")
        s = open(path, encoding="utf-8").read()
        orig = s

        # 1. lot cards
        cards = "".join(card_html(r, t) for r in raw_lots) + ask_card_html(t, len(raw_lots))
        if "<!--lots:start-->" not in s:
            # first run: wrap the existing hand-written cards in markers
            s = re.sub(
                r'(<div class="stock-grid">\n)(.*?)(        </div>\n      </section>)',
                lambda m: m.group(1) + "<!--lots:start-->\n" + m.group(2) + "<!--lots:end-->\n" + m.group(3),
                s, count=1, flags=re.S,
            )
        s, k = re.subn(r"<!--lots:start-->\n.*?<!--lots:end-->", lambda m: "<!--lots:start-->\n" + cards + "<!--lots:end-->", s, count=1, flags=re.S)
        assert k == 1, f"{path}: lots markers not found"

        # 2. JSON-LD ItemList + WebPage.dateModified
        m = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', s, re.S)
        data = json.loads(m.group(2))
        for node in data["@graph"]:
            if node.get("@type") == "ItemList" and node.get("@id", "").endswith("#stock"):
                node["name"] = t["ld"]["list_name"]
                node["numberOfItems"] = len(raw_lots)
                node["itemListElement"] = [
                    {"@type": "ListItem", "position": i + 1, "item": product_node(r, t, site, slug_urls[r["n"]], offer_extra)}
                    for i, r in enumerate(raw_lots)
                ]
            if node.get("@type") == "WebPage":
                node["dateModified"] = today
                if "description" in node:
                    node["description"] = MIN_PRICE_RE.sub(lambda k: k.group(1) + f"{min_per:.2f}", node["description"])
        ld = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        s = s[: m.start(2)] + ld + s[m.end(2):]

        # 3. inquiry cart lot list in the inline script
        cart = json.dumps([{"n": r["n"], "s": cart_line(r, t["card"])} for r in raw_lots], ensure_ascii=False, separators=(",", ":"))
        s, k = re.subn(r'("lots":)\[.*?\](,"lp":)', lambda m: m.group(1) + cart + m.group(2), s, count=1, flags=re.S)
        assert k == 1, f"{path}: cart lot list not found"

        cart_bar = cart_html(lg, t["card"]["wa_intro_many"], t["card"]["mail_subject"], "41783463637", "info@drcarton.ch")
        s, k = re.subn(r"<!--cart:start-->.*?<!--cart:end-->", lambda m: "<!--cart:start-->" + cart_bar + "<!--cart:end-->", s, count=1, flags=re.S)
        assert k == 1, f"{path}: cart markers not found"

        s, k = re.subn(r"<!--chat:start-->.*?<!--chat:end-->", lambda m: "<!--chat:start-->" + chat_html(raw_lots[0], t) + "<!--chat:end-->", s, count=1, flags=re.S)
        assert k == 1, f"{path}: chat markers not found"

        # 4. lowest price ("ab CHF 0.66") in meta descriptions and WebPage.description
        s = re.sub(r"<meta [^>]*>", lambda m: MIN_PRICE_RE.sub(lambda k: k.group(1) + f"{min_per:.2f}", m.group(0)), s)

        if s != orig:
            open(path, "w", encoding="utf-8").write(s)
            changed.append(path)
    return changed
