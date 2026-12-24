#!/usr/bin/env python3
"""Sestaví článek blogu ze specifikace (Python soubor se slovníkem ART).
Bloky: ("p",text) ("h2",text) ("hand",text) ("facts",[(popis,hodnota),...]) ("ph",slug,místo,[indexy]) ("tip",text) ("hr",) ("num",číslo,nadpis) ("quote",text)"""
import json, html, re, os, sys, runpy
E = lambda s: html.escape(str(s), quote=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cache = {}
def place(slug, name):
    if slug not in _cache:
        _cache[slug] = json.load(open(os.path.join(ROOT, "tools/data", slug + ".json"), encoding="utf-8"))
    for day in _cache[slug]["days"]:
        for p in day["places"]:
            if p["name"] == name: return p
    raise KeyError(f"{slug}: {name}")
def photos(slug, name, idx=None):
    phs = place(slug, name).get("photos", [])
    return [phs[i] for i in (idx if idx is not None else range(len(phs))) if i < len(phs)]
def gal(phs, alt):
    phs = phs[:4]
    return f'<div class="ph-g n{len(phs)}">' + "".join(
        f'<button type="button" class="ph-i {x["o"]}" data-full="{E(x["u"])}?width=1600" aria-label="Fotka: {E(alt)}"><img src="{E(x["u"])}?width=700" alt="{E(alt)}" loading="lazy"></button>' for x in phs) + "</div>"
def build(spec_path):
    A = runpy.run_path(spec_path)["ART"]
    out = []
    for b in A["blocks"]:
        t = b[0]
        if t == "p": out.append(f"<p>{b[1]}</p>")
        elif t == "h2": out.append(f"<h2>{E(b[1])}</h2>")
        elif t == "hand": out.append(f'<span class="hand">{E(b[1])}</span>')
        elif t == "facts": out.append('<div class="facts">' + "".join(f"<div><span>{E(k)}</span><b>{E(v)}</b></div>" for k, v in b[1]) + "</div>")
        elif t == "ph": out.append(gal(photos(b[1], b[2], b[3] if len(b) > 3 else None), b[2]))
        elif t == "tip": out.append(f'<p class="tip-box">{b[1]}</p>')
        elif t == "hr": out.append("<hr>")
        elif t == "num": out.append(f'<h2 class="num"><span>{E(b[1])}</span>{E(b[2])}</h2>')
        elif t == "quote": out.append(f'<p class="quote">{b[1]}</p>')
    src = open(os.path.join(ROOT, "clanky/thajsko-mily-denicku/index.html"), encoding="utf-8").read()
    head, foot = src[:src.index("<main>")], src[src.index("</main>"):]
    head = re.sub(r"<title>.*?</title>", f"<title>{E(A['title'])} | S batůžkem po světě</title>", head)
    head = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{E(A["desc"])}">', head)
    head = head.replace('href="/#pin"', 'href="#pin"').replace('href="/#plane"', 'href="#plane"')
    foot = foot.replace('href="/#pin"', 'href="#pin"').replace('href="/#plane"', 'href="#plane"')
    hero = photos(*A["hero"])[0]["u"]
    links = "".join(f'<a class="btn back" href="{u}">{E(l)}</a> ' for l, u in A.get("links", []))
    main = f'''<main class="itin">
<section class="band art-hero has-photo" style="--hero:url({E(hero)}?width=1800)">
 <div class="wrap"><span class="k">{E(A["kicker"])}</span><h1>{E(A["title"])}</h1><p>{E(A["lead"])}</p></div>
</section>
<section class="band"><article class="art">
{chr(10).join(out)}
<div class="art-links">{links}<a class="btn ghost back" href="/#blog">Zpět na všechny články</a></div>
</article></section>
<dialog id="lb" aria-label="Fotka"><button type="button" class="lb-x" aria-label="Zavřít">×</button><img alt=""></dialog>
<script>{{const lb=document.getElementById('lb'),im=lb.querySelector('img');document.addEventListener('click',e=>{{const b=e.target.closest('.ph-i');if(b){{im.src=b.dataset.full;lb.showModal();}}}});lb.addEventListener('click',e=>{{if(e.target!==im)lb.close();}});}}</script>
'''
    d = os.path.join(ROOT, "clanky", A["slug"]); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(head + main + foot)
    print("OK", A["slug"], "| hero:", hero.split('/')[-1])
    return hero
if __name__ == "__main__":
    for s in sys.argv[1:]: build(s)
