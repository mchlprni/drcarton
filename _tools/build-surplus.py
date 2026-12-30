#!/usr/bin/env python3
"""Builds every page of surplus-20/ (hub + one mini site per brand, DE + EN) from one template.

    python3 _tools/build-surplus.py

Input
  data/surplus.json       brands: copy, theme, lots
  data/surplus-text.json  wording shared by all brands, per language
  assets/site.css         the one stylesheet, shared with Dr Carton
  index.html              the Dr Carton homepage: its icon sprite is reused
  surplus-20/<slug>/icon.svg (optional)  the brand's own icon

Output (never edit by hand): surplus-20/**/index.html, assets/, sitemap.xml, llms.txt

Mark on lot photos: exactly one. Own icon -> icon pattern; no icon -> brand name as text;
"photo_marked": true (name already printed into the file) -> nothing is added.
"""
import hashlib
import html
import json
import os
import re
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "surplus-20")
SITE, BASE = "https://drcarton.ch", "/surplus-20/"
WA, PHONE, MAIL = "41783463637", "+41 78 346 36 37", "info@drcarton.ch"
LANGS = {"de": ("🇩🇪", "Deutsch", ""), "en": ("🇬🇧", "English", "en/")}
ROW_ICONS = ["s5", "s7", "s8", "s9"]
DEFAULT_ILLUSTRATIONS = [f"/img/{n}{i}.webp" for n in ("step", "adv", "type") for i in (1, 2, 3)]
HUB_BRANDS = ["drkiste", "drfolie", "drgn", "drgeruest", "drglas", "drpalette"]  # shown as lots and cards
PHONE_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>'

SITE_JS = """(function(){var d=document,B=d.body.dataset,el=function(i){return d.getElementById(i)};
/* language switcher: same behaviour as the Dr Carton homepage */
var bn=el("lang-btn"),mn=el("lang-menu"),it=[].slice.call(mn.querySelectorAll("a"));
function open(o){mn.hidden=!o;bn.setAttribute("aria-expanded",String(o))}
bn.addEventListener("click",function(){open(mn.hidden)});
bn.addEventListener("keydown",function(e){if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();open(true);(mn.querySelector("[aria-checked=true]")||it[0]).focus()}});
d.addEventListener("click",function(e){if(!mn.hidden&&!el("langs").contains(e.target))open(false)});
d.addEventListener("keydown",function(e){if(e.key==="Escape"&&!mn.hidden){open(false);bn.focus()}});
mn.addEventListener("keydown",function(e){var i=it.indexOf(d.activeElement),n=it.length;
if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();it[(i+(e.key==="ArrowDown"?1:-1)+n)%n].focus()}
else if(e.key==="Home"){e.preventDefault();it[0].focus()}else if(e.key==="End"){e.preventDefault();it[n-1].focus()}
else if(e.key==="Tab")open(false)});
/* inquiry cart */
var btns=[].slice.call(d.querySelectorAll(".btn-add")),bar=el("inquiry-bar");
function upd(){var on=btns.filter(function(b){return b.getAttribute("aria-pressed")==="true"});
bar.hidden=!on.length;d.body.classList.toggle("has-inquiry",!!on.length);
el("inquiry-count").textContent=B.selected.replace("{n}",on.length);
var t=B.intro+"\\n"+on.map(function(b){return"\\u2022 "+b.dataset.lot}).join("\\n");
el("inquire-together").href="https://wa.me/"+B.wa+"?text="+encodeURIComponent(t);
el("inquire-together-email").href="mailto:"+B.mail+"?subject="+encodeURIComponent(B.subject)+"&body="+encodeURIComponent(t)}
btns.forEach(function(b){b.addEventListener("click",function(){var on=b.getAttribute("aria-pressed")!=="true";
b.setAttribute("aria-pressed",String(on));b.firstElementChild.textContent=on?B.added:B.add;upd()})});
})();
"""


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def write(rel, text):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def esc(s):
    return html.escape(str(s), quote=True)


def wa(text):
    return f"https://wa.me/{WA}?text=" + quote(text, safe="-_.!~*()")


def tr(value, lang):
    """Field that is either one string for all languages or {"de": ..., "en": ...}."""
    return value[lang] if isinstance(value, dict) else value


def use(icon, cls=""):
    return f'<svg{cls and f" class={chr(34)}{cls}{chr(34)}"} aria-hidden="true"><use href="#{icon}"/></svg>'


def photo_url(src):
    """Fails the build when a local image is missing."""
    if src.startswith("/") and not os.path.exists(os.path.join(ROOT, src.lstrip("/"))):
        raise SystemExit(f"missing image: {src}")
    return src


def icon_url(brand):
    rel = f"{brand['slug']}/icon.svg"
    return BASE + rel if os.path.exists(os.path.join(OUT, rel)) else None


def mark_pattern(brand):
    """The one watermark of a brand: its icon if it has one, otherwise its name."""
    icon = icon_url(brand)
    if icon:
        art = "".join(f'<image href="{icon}" x="{x}" y="{y}" width="52" height="52" opacity="{o}"/>'
                      for x, y, o in ((14, 8, ".6"), (104, 77, ".5")))
        size = (180, 138)
    else:
        name = esc(brand["name"])
        size = (max(200, 26 * len(brand["name"])), 138)
        art = (f'<g opacity=".6"><text class="wm-text" x="10" y="38">{name}</text></g>'
               f'<g opacity=".45"><text class="wm-text" x="{size[0] // 2}" y="107">{name}</text></g>')
    return (f'<pattern id="wm-{brand["slug"]}" width="{size[0]}" height="{size[1]}" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(-18)">{art}</pattern>')


def lot_card(n, brand, lot, t, lang):
    example = lot.get("example")
    qty, size, condition, place, kind = (tr(lot[k], lang) for k in ("qty", "size", "condition", "place", "type"))
    total = lot.get("total")
    line = f"{qty}, {size}, {place} — {total or t['on_request']}"
    price = ""
    if "price" in lot:
        price = (f'<div class="lot-price"><span>{t["from"]}</span> <strong>{esc(lot["price"])}</strong> '
                 f'<span>/ {esc(tr(lot["unit"], lang))}</span></div>\n')
    total_html = f"{esc(total)} {t['total']} {t['vat']}" if total else t["on_request"]
    rows = "".join(
        f'<div class="lot-row">{use(ic)}<span><span class="sr">{t["rows"][i]}: </span>{esc(v)}</span></div>\n'
        for ic, i, v in zip(ROW_ICONS, (2, 4, 5, 6), (qty, condition, place, kind)))
    badge = f'<span class="example-badge">{t["example"]}</span>' if example else ""
    mark = "" if lot.get("photo_marked") else (
        f'<svg class="lot-watermark" aria-hidden="true"><rect width="100%" height="100%" fill="url(#wm-{brand["slug"]})"/></svg>')
    alt = f"{kind}: {qty}, {size}"
    ask = t["wa_example" if example else "wa_lot"].format(name=brand["name"], lot=line)
    return f"""<article class="lot" id="lot-{n}">
<figure class="lot-img">{badge}<img class="lot-photo" src="{esc(photo_url(lot['photo']))}" alt="{esc(alt)}" width="640" height="480" loading="lazy">{mark}</figure>
<div class="lot-body"><div><h3 class="lot-size">{esc(size)}</h3>
{price}<p class="lot-total">{total_html}</p></div>
<div class="lot-rows">
{rows}</div>
<div class="lot-actions"><a class="btn btn-wa" href="{wa(ask)}" target="_blank" rel="noopener">{use("s10", "wa-icon")}<span>{t["ask_wa"]}</span></a>
<button type="button" class="btn btn-add" data-lot="{esc(brand['name'] + ': ' + line)}" aria-pressed="false"><span>{t["add"]}</span></button></div>
</div></article>
"""


def lang_switcher(path, lang):
    items = "".join(
        f'<a role="menuitemradio" aria-checked="{str(k == lang).lower()}" aria-label="{label}" hreflang="{k}" lang="{k}" href="{path}{sub}">'
        f'<span class="flag" aria-hidden="true">{flag}</span>{k.upper()}<span class="check" aria-hidden="true">✓</span></a>\n'
        for k, (flag, label, sub) in LANGS.items())
    flag, label, _ = LANGS[lang]
    return f"""<div class="langs" id="langs"><button type="button" class="lang-btn" id="lang-btn" aria-haspopup="menu" aria-expanded="false" aria-controls="lang-menu" aria-label="Language: {label}"><span class="flag" aria-hidden="true">{flag}</span><span>{lang.upper()}</span><svg class="chev" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
<div class="lang-menu" id="lang-menu" role="menu" aria-label="Language" hidden>
{items}</div></div>"""


def footer(site, t, lang, logo, lots_col):
    path, name = site["path"], site["name"]

    def col(title, links):
        lis = "".join(f'<li><a href="{esc(h)}">{esc(x)}</a></li>' for h, x in links)
        return f'<nav class="footer-col" aria-label="{esc(title)}"><h2>{esc(title)}</h2><ul>{lis}</ul></nav>\n'

    langs = "".join(f'<a href="{path}{sub}" hreflang="{k}" lang="{k}">{label}</a>' for k, (_, label, sub) in LANGS.items())
    tagline = tr(site["tagline"], lang) if site.get("tagline") else t["tagline"].format(name=name)
    return f"""<footer class="site-footer"><div class="footer-grid">
<div class="footer-brand"><a class="logo" href="{path}{LANGS[lang][2]}" aria-label="{name}"><img src="{logo}" alt="" width="40" height="40"><span>{name}</span></a>
<p class="footer-tagline">{esc(tagline)}</p>
<div class="footer-actions"><a class="footer-btn footer-btn-wa" href="{wa(t['wa_question'].format(name=name))}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><use href="#s10"/></svg>{t["ask_wa"]}</a><a class="footer-btn footer-btn-mail" href="mailto:{MAIL}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><use href="#s16"/></svg>{MAIL}</a></div></div>
{col(t["f_buy"], [("#stock", site["lots_title"]), ("#how-title", t["how"]), ("#types", t["types"]), ("#contact", t["contact"])])}{col(t["f_sell"], [("#contact", t["sell"]), ("#why", t["why"]), ("#faq", t["faq"])])}{col(*lots_col)}</div>
<div class="footer-bottom"><span>© 2026 {name} · {t["product_of"]} <a href="https://peroni.ch">Peroni.ch</a> · {t["region"]} · {t["reuse"]}</span><span class="footer-langs">{langs}</span></div></footer>"""


def theme_css(th):
    if not th:
        return ""
    # a brand changes colours only: every other token is the same on all sites
    return (f"<style>:root{{--bg:{th['bg']};--ink:{th['ink']};--muted:{th['muted']};--cta:{th['cta']};"
            f"--cta-hover:{th['cta_hover']};--line:{th['line']};--panel:{th['glow']}}}</style>\n")


def page(site, lang, text, sprite, version):
    """site: slug, name, path, goods, headline, highlight, lots [(brand, lot)], optional theme/tagline/cards/..."""
    t, name, path = text[lang], site["name"], site["path"]
    goods = tr(site["goods"], lang)
    fill = lambda s: esc(s.format(name=name, goods=goods))
    logo = icon_url(site) or "/img/logo.svg"
    lots = site["lots"]
    n_example = sum(bool(l.get("example")) for _, l in lots)
    all_example = n_example == len(lots)
    site["lots_title"] = t["example_lots"] if all_example else t["lots"]
    y, m, d = site["checked"].split("-")
    note = t["note_example"] if all_example else t["note_real"].format(date=f"{int(d)}.{int(m)}.{y}")
    if n_example and not all_example:
        note += " " + t["note_mixed"]
    note += f" {t['rows'][0]}: {t['lead']}. {t['rows'][1]}: {t['shipping']}."

    ill = [photo_url(x) for x in site.get("illustrations", DEFAULT_ILLUSTRATIONS)]
    steps = "".join(f'<div class="step"><img src="{ill[i]}" alt="" width="720" height="720" loading="lazy"><div class="step-head"><div class="n">{i + 1}</div><p>{fill(s)}</p></div></div>\n'
                    for i, s in enumerate(t["steps"]))
    whys = "".join(f'<article class="step"><img src="{ill[3 + i]}" alt="" width="720" height="720" loading="lazy"><p>{fill(s)}</p></article>\n'
                   for i, s in enumerate(t["whys"]))
    if site.get("cards"):
        types = "".join(f'<a class="step" href="{BASE}{b["slug"]}/{LANGS[lang][2]}"><img src="{esc(photo_url(b["lots"][0]["photo"]))}" alt="" width="720" height="726" loading="lazy"><p><strong>{b["name"]}</strong> — {esc(tr(b["goods"], lang))}</p></a>\n'
                        for b in site["cards"])
    else:
        types = "".join(f'<article class="step"><img src="{ill[6 + i]}" alt="" width="720" height="726" loading="lazy"><p>{fill(s)}</p></article>\n'
                        for i, s in enumerate(t["typess"]))
    how = f'<section class="block" aria-labelledby="how-title"><h2 id="how-title">{t["how"]}</h2><div class="steps">\n{steps}</div></section>\n'
    cards = "".join(lot_card(i, b, l, t, lang) for i, (b, l) in enumerate(lots, 1))
    stock = (f'<section class="block" id="stock" aria-labelledby="stock-title"><h2 id="stock-title">{site["lots_title"]}</h2>'
             f'<p class="stock-note">{note}</p><div class="stock-grid">\n{cards}</div></section>\n')
    faqs = "".join(f"<details><summary>{fill(q)}</summary><p>{fill(a)}</p></details>\n" for q, a in t["faqs"])
    if site.get("all_brands"):
        lots_col = (t["f_brands"], [(f"{BASE}{b['slug']}/{LANGS[lang][2]}", f"{b['name']} — {tr(b['goods'], lang)}") for b in site["all_brands"]])
    else:
        lots_col = (site["lots_title"], [(f"#lot-{i}", f"{tr(l['type'], lang)}, {tr(l['qty'], lang)}") for i, (_, l) in enumerate(lots[:8], 1)])

    hero, hero_brand, hero_marked = site.get("hero"), None, True
    if not hero:
        hero_brand, first = lots[0]
        hero, hero_marked = first["photo"], first.get("photo_marked")
    hero_mark = "" if hero_marked else f'<svg class="lot-watermark" aria-hidden="true"><rect width="100%" height="100%" fill="url(#wm-{hero_brand["slug"]})"/></svg>'
    marks = {b["slug"]: b for b, l in lots if not l.get("photo_marked")}
    patterns = "".join(mark_pattern(b) for b in marks.values())
    headline, hl = tr(site["headline"], lang), tr(site["highlight"], lang)
    h1 = esc(headline) + (f' <span class="hl">{esc(hl)}</span>' if hl else "")
    abs_img = hero if hero.startswith("http") else SITE + hero
    ld = {"@context": "https://schema.org", "@type": "LocalBusiness", "name": name, "url": SITE + path, "areaServed": "CH",
          "telephone": PHONE, "email": MAIL, "image": abs_img, "logo": SITE + logo}
    title = f"{name} — {goods} | {t['title_tail']}"
    desc = f"{headline} {hl} {t['desc_tail']}".replace("  ", " ")
    subject = t["mail_subject"].format(name=name)
    alternates = "".join(f'<link rel="alternate" hreflang="{k}" href="{SITE}{path}{sub}">' for k, (_, _, sub) in LANGS.items())
    have, need = (wa(t[k].format(name=name, goods=goods)) for k in ("wa_have", "wa_need"))
    data = {"add": t["add"], "added": t["added"], "selected": t["selected"], "intro": t["wa_many"].format(name=name),
            "subject": subject, "wa": WA, "mail": MAIL}
    body_data = " ".join(f'data-{k}="{esc(v)}"' for k, v in data.items())
    return f"""<!doctype html>
<!-- generated by _tools/build-surplus.py from data/surplus.json: do not edit by hand -->
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{path}{LANGS[lang][2]}">{alternates}<link rel="alternate" hreflang="x-default" href="{SITE}{path}">
<meta property="og:type" content="website"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{SITE}{path}{LANGS[lang][2]}"><meta property="og:image" content="{esc(abs_img)}">
<link rel="icon" href="{logo}"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,800&amp;family=Archivo:wght@400;600&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css?v={version["css"]}">
{theme_css(site.get("theme"))}<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body class="surplus" {body_data}>
<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute;overflow:hidden" aria-hidden="true"><defs>{patterns}</defs>{sprite}</svg>
<div class="wrap">
<nav class="site-head"><a class="logo" id="brand" href="{path}{LANGS[lang][2]}" aria-label="{name} {t['home_label']}"><img src="{logo}" alt="" width="40" height="40"><span>{name}</span></a>
<div class="top"><a href="#stock">{t["nav"][0]}</a><a href="#faq">{t["nav"][1]}</a><a href="#contact">{t["nav"][2]}</a></div>
{lang_switcher(path, lang)}</nav>
<header class="hero"><div><h1 id="hero-title">{h1}</h1>
<div class="ctas"><a class="btn btn-solid" id="cta-have" href="{have}" target="_blank" rel="noopener">{t["have"]}</a><a class="btn" id="cta-need" href="{need}" target="_blank" rel="noopener">{t["need"]}</a></div></div>
<figure class="hero-img"><img id="img-hero" fetchpriority="high" decoding="async" src="{esc(photo_url(hero))}" alt="{esc(goods)}" width="1000" height="1000">{hero_mark}
<div class="medals"><div class="medal"><img src="/img/medal1.webp" alt="" width="240" height="304"><strong>−30–50%</strong></div>
<div class="medal"><img src="/img/medal2.webp" alt="" width="240" height="308"><strong>{t["medal_direct"]}</strong></div>
<div class="medal"><img src="/img/medal3.webp" alt="" width="240" height="310"><strong>{t["medal_quality"]}</strong></div></div></figure></header>
{how}{stock}<section class="block" id="why" aria-labelledby="adv-title"><h2 id="adv-title">{t["why"]}</h2><div class="steps">
{whys}</div></section>
<section class="block" id="types" aria-labelledby="types-title"><h2 id="types-title">{t["types"]}</h2><div class="steps">
{types}</div></section>
<section class="block" id="contact" aria-labelledby="rx-title"><div class="rx"><h2 id="rx-title">{t["contact"]}</h2><p class="reply">{t["reply"]}</p>
<div class="contact-choices">
<a class="choice choice-wa" id="send-wa" href="{have}" target="_blank" rel="noopener">{use("s10", "wa-icon")}<span class="choice-text"><span>WhatsApp</span></span></a>
<a class="choice" id="send" href="mailto:{MAIL}?subject={quote(subject)}">{use("s16")}<span class="choice-text"><span>{t["email"]}</span><span class="choice-detail">{MAIL}</span></span></a>
<a class="choice" id="call-us" href="tel:{PHONE.replace(' ', '')}">{PHONE_SVG}<span class="choice-text"><span>{t["call"]}</span><span class="choice-detail">{PHONE}</span></span></a>
</div></div></section>
<section class="block faq" id="faq" aria-labelledby="faq-title"><h2 id="faq-title">{t["faq"]}</h2>
{faqs}</section>
{footer(site, t, lang, logo, lots_col)}
</div>
<div class="inquiry-bar" id="inquiry-bar" hidden><div class="inquiry-bar-inner"><span class="count" id="inquiry-count"></span><div class="inquiry-actions">
<a class="btn btn-wa" id="inquire-together" href="#" target="_blank" rel="noopener">{use("s10", "wa-icon")}<span>{t["ask_wa"]}</span></a>
<a class="btn" id="inquire-together-email" href="#">{use("s16")}<span>{t["ask_mail"]}</span></a>
</div></div></div>
<script src="{BASE}assets/site.js?v={version["js"]}"></script>
</body></html>
"""


def main():
    data, text = json.loads(read("data/surplus.json")), json.loads(read("data/surplus-text.json"))
    home = read("index.html")
    ids = ROW_ICONS + ["s10", "s16"]
    sprite = "".join(re.search(rf'<symbol id="{i}".*?</symbol>', home, re.S).group(0) for i in ids)
    version = {k: hashlib.md5(v.encode()).hexdigest()[:8] for k, v in (("css", read("assets/site.css")), ("js", SITE_JS))}
    write("assets/site.js", SITE_JS)

    brands = data["brands"]
    by_slug = {b["slug"]: b for b in brands}
    shown = [by_slug[s] for s in HUB_BRANDS]
    hub = dict(data["hub"], slug="", path=BASE, cards=shown, all_brands=brands,
               lots=[(b, b["lots"][0]) for b in shown], checked=min(b["checked"] for b in shown))
    sites = [hub] + [dict(b, path=f"{BASE}{b['slug']}/", lots=[(b, l) for l in b["lots"]]) for b in brands]
    for site in sites:
        for lang, (_, _, sub) in LANGS.items():
            write(f"{site['path'][len(BASE):]}{sub}index.html", page(site, lang, text, sprite, version))

    urls = [SITE + s["path"] + sub for s in sites for _, _, sub in LANGS.values()]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    write("llms.txt", f"# {hub['name']}\n{text['en']['tagline'].format(name=hub['name'])} Contact: WhatsApp {PHONE}, {MAIL}.\n\n"
          + "".join(f"- [{b['name']}]({SITE}{BASE}{b['slug']}/): {b['goods']['de']} / {b['goods']['en']}\n" for b in brands))
    print(f"surplus-20: {len(sites)} sites, {len(urls)} pages")


if __name__ == "__main__":
    main()
