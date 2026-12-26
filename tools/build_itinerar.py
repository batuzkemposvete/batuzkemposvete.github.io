#!/usr/bin/env python3
"""Z JSON záznamu cesty (export z plánovače) vyrobí statickou stránku itineráře.
Použití: python3 tools/build_itinerar.py tools/data/rim-malta-2023.json itinerare/rim-malta-2023 "Z cest · Itálie a Malta · srpen–září 2023"
"""
import json, sys, html, re, os
from collections import defaultdict, OrderedDict

src, outdir, kicker = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(src, encoding="utf-8"))
E = lambda s: html.escape(str(s or ""), quote=True)

def paras(s):
    return "".join(f"<p>{linkify(x)}</p>" for x in str(s or "").split("\n") if x.strip())

def linkify(s):
    s = E(s)
    return re.sub(r"(https?://[^\s<]+)", lambda m: f'<a href="{m.group(1)}" target="_blank" rel="noopener">{"mapa" if "maps" in m.group(1) else "odkaz"}</a>', s)

days = d["days"]
places = [(p, i) for i, day in enumerate(days) for p in day["places"]]

# ---------- rozpočet ----------
b = d["budget"]; rates = b["rates"]; people = b.get("people", 2)
cats = defaultdict(float)
for a in b["actual"]:
    v = float(a["amount"]) * rates.get(a["cur"], 1)
    name = a["name"].lower()
    cat = a["cat"]
    if "vrácení od pojišťovny" in name:  # proplacená lékárna a doktor
        cat = "Ostatní"
    cats[cat] += v
order = ["Ubytování", "Jídlo a pití", "Letenky", "Doprava", "Atrakce a vstupy", "Pojištění a doklady", "Ostatní"]
cats = OrderedDict((k, cats[k]) for k in order + [k for k in cats if k not in order] if k in cats and round(cats[k]) != 0)
total = sum(cats.values())
nights = b.get("nights"); ndays = b.get("days") or len(days)
CUR = {"EUR": "euro", "PLN": "zlotý", "GBP": "libru", "USD": "dolar"}
rate_txt = ", ".join(f'{str(v).replace(".", ",")} Kč za {CUR.get(k, k)}' for k, v in rates.items() if k != "CZK")
fmt = lambda v: f"{round(v):,}".replace(",", " ") + " Kč"
mx = max(cats.values()) if cats else 1
budget_rows = "".join(
    f'<div class="brow"><span>{E(k)}</span><i style="--w:{v/mx*100:.1f}%"></i><b>{fmt(v/people)}</b></div>' for k, v in cats.items())

# ---------- trasa (přespání) ----------
stops = []
for day in days:
    s = day.get("stay", "").strip()
    if s and (not stops or stops[-1][0] != s):
        stops.append([s, 1])
    elif s:
        stops[-1][1] += 1
route = "".join(f'<li><b>{E(s)}</b><small>{n} {"noc" if n==1 else "noci" if n<5 else "nocí"}</small></li>' for s, n in stops)

# ---------- dny ----------
CAT_ICON = {"Doprava": "✈", "Příroda": "❦", "Výhled": "◉", "Pláž": "≈", "Památka": "⌂", "Město": "▦", "Jídlo": "☕", "Muzeum": "▤"}
day_html = []
for i, day in enumerate(days):
    items = []
    for p in day["places"]:
        meta = []
        if p.get("fee"): meta.append(f'<span class="fee">Vstup: {E(p["fee"])}</span>')
        if p.get("time"): meta.append(f'<span>{E(p["time"])}</span>')
        tip = f'<p class="tip"><b>Tip:</b> {linkify(p["tip"])}</p>' if p.get("tip") else ""
        desc = paras(p.get("desc"))
        phs = p.get("photos") or []
        gal = ""
        if phs:
            gal = '<div class="ph-g n%d">' % min(len(phs),4) + "".join(
                f'<button type="button" class="ph-i {x.get("o","P")}" data-full="{E(x["u"])}?width=1600" aria-label="Fotka: {E(p["name"])}">'
                f'<img src="{E(x["u"])}?width=700" alt="{E(p["name"])}" loading="lazy" decoding="async"></button>' for x in phs[:4]) + "</div>"
        items.append(
            f'<li><div class="ph"><h4>{E(p["name"])}</h4><span class="cat">{E(p.get("cat",""))}</span></div>'
            f'{desc}{tip}{gal}{"<div class=meta>"+"".join(meta)+"</div>" if meta else ""}</li>')
    rts = ""
    if day.get("routes"):
        MODE = {"walk": "!3e2", "transit": "!3e3", "car": "!3e0"}
        links = []
        for r in day["routes"]:
            pp = [day["places"][k] for k in r["stops"]]
            path = "/".join(f'{x["lat"]},{x["lng"]}' for x in pp)
            url = f'https://www.google.com/maps/dir/{path}/'
            if r.get("mode") in MODE: url += f'data=!4m2!4m1{MODE[r["mode"]]}'
            links.append(f'<a class="groute" href="{E(url)}" target="_blank" rel="noopener">🧭 {E(r["label"])}</a>')
        rts = '<div class="groutes">' + "".join(links) + '</div>'
    stay = f'<span class="stay">Spíme: {E(day["stay"])}</span>' if day.get("stay") else ""
    day_html.append(f'''<section class="day" id="den-{i+1}">
 <div class="dh"><span class="dn">{E(day["label"])}</span><span class="dd">{E(day["date"])}</span>{stay}</div>
 <h3>{E(day["title"])}</h3>
 <div class="dintro">{paras(day.get("intro"))}</div>
 {rts}
 <button class="showmap" type="button" data-day="{i}">Ukázat den na mapě</button>
 <ol class="pl">{"".join(items)}</ol>
</section>''')

# ---------- balení ----------
pack = "".join(
    f'<div class="pg"><h4>{E(g["name"])}</h4><ul>{"".join(f"<li><label><input type=checkbox{" checked" if d.get("planned") and it.get("done") else ""}> {E(it["text"])}</label></li>" for it in g["items"])}</ul></div>'
    for g in d.get("packing", {}).get("groups", []))

pts = [[round(p["lat"], 5), round(p["lng"], 5), p["name"], i] for p, i in places if p.get("lat")]
daynames = [f'{x["label"]}: {x["title"]}' for x in days]
toc = "".join(f'<a href="#den-{i+1}"><b>{i+1}</b><span>{E(x["title"])}</span></a>' for i, x in enumerate(days))

title = d["title"]
desc_meta = f'Itinerář {title} po dnech: {len(days)} dní, mapa, skutečná útrata, praktické tipy a co sbalit.'

page = f'''<!DOCTYPE html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Itinerář {E(title)} | S batůžkem po světě</title>
<meta name="robots" content="noindex, nofollow">
<meta name="description" content="{E(desc_meta)}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 30%22%3E%3Cpath fill=%22%23B87E60%22 d=%22M12 1C6.2 1 1.8 5.4 1.8 11c0 7.4 9 16.6 9.4 17 .4.4 1.1.4 1.5 0 .4-.4 9.5-9.6 9.5-17C22.2 5.4 17.8 1 12 1zm0 14.2a4 4 0 1 1 0-8 4 4 0 0 1 0 8z%22/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Allura&family=Montserrat:wght@400;500;600&family=Playfair+Display:ital,wght@0,500;0,600;1,500&display=swap">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<link rel="stylesheet" href="/assets/style.css?v=20261226b">
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
 <defs>
  <symbol id="plane" viewBox="0 0 24 24"><path fill="currentColor" d="M21.5 11.2c.9.2.9 1.4 0 1.6l-5.8 1.1-4.6 6.6c-.3.4-.7.6-1.2.6H8.8l2.3-7-4.8.7-1.7 2.2H3.3l1-3.7-1-3.7h1.3l1.7 2.2 4.8.7-2.3-7h1.1c.5 0 .9.2 1.2.6l4.6 6.6z"/></symbol>
  <symbol id="pin" viewBox="0 0 24 30"><path fill="currentColor" d="M12 1C6.2 1 1.8 5.4 1.8 11c0 7.4 9 16.6 9.4 17 .4.4 1.1.4 1.5 0 .4-.4 9.5-9.6 9.5-17C22.2 5.4 17.8 1 12 1zm0 14.2a4 4 0 1 1 0-8 4 4 0 0 1 0 8z"/></symbol>
 </defs>
</svg>

<header>
 <div class="bar">
  <a class="logo" href="/" aria-label="S batůžkem po světě, úvod">
   <svg viewBox="0 0 312 64" role="img"><title>s batůžkem po světě.</title>
    <path d="M18 24 C 55 2, 135 4, 180 14 S 250 20, 276 8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-dasharray="3 4" opacity=".7"/>
    <use href="#pin" x="10" y="12" width="14" height="17" style="color:var(--terra)"/>
    <use href="#plane" x="272" y="0" width="20" height="20" transform="rotate(-14 282 10)"/>
    <text x="0" y="52" font-family="Playfair Display, Georgia, serif" font-size="30" font-weight="500" fill="currentColor" textLength="304" lengthAdjust="spacingAndGlyphs">s batůžkem po světě.</text>
   </svg>
  </a>
  <nav class="main" aria-label="Hlavní menu">
   <a href="/#proc">Proč plán</a><a href="/#itinerare">Itineráře</a><a href="/#blog">Blog</a><a href="/#mista">Navštívená místa</a><a href="/#o-mne">O mně</a>
   <a class="btn" href="/#itinerare">Next stop</a>
  </nav>
 </div>
</header>

<main class="itin">
<section class="band art-hero{' has-photo' if d.get('hero') else ''}"{f' style="--hero:url({E(d["hero"])}?width=1800)"' if d.get('hero') else ''}>
 <div class="wrap">
  <span class="k">{E(kicker)}</span>
  <h1><span class="ns-h">next stop.</span> {E(title)}</h1>
  <p>{E(d.get("dates"))} · {E(d.get("flights"))}</p>
  <div class="kf">
   <div><b>{ndays}</b><span>dní</span></div>
   <div><b>{nights}</b><span>nocí</span></div>
   <div><b>{len(places)}</b><span>míst</span></div>
   {f'<div><b>{fmt(total/people)}</b><span>na osobu včetně letenek</span></div>' if total else ''}
  </div>
  <div class="print-btns"><button type="button" class="btn print-btn" onclick="document.body.classList.add('print-days');window.print()">⬇ PDF jen s programem po dnech</button><button type="button" class="btn ghost print-btn" onclick="document.body.classList.remove('print-days');window.print()">⬇ PDF celé (i tipy a seznam věcí)</button></div>
  <p class="print-hint">V okně tisku zvol „Uložit jako PDF“. Mapa ani fotky se do souboru nedávají. „Jen s programem“ obsahuje jen dny a místa, podle kterých můžeš chodit.</p>
  <script>addEventListener('afterprint',()=>document.body.classList.remove('print-days'))</script>
 </div>
</section>

<section class="band">
 <div class="art">
  <span class="hand">{"Co plánujeme" if d.get("planned") else "Jak to celé bylo"}</span>
  {paras(d.get("intro"))}
  <h2>Trasa a přespání</h2>
  <ol class="route">{route}</ol>
 </div>
</section>

<section class="band mapband noprint">
 <div class="wrap">
  <div class="maphead"><h2>Mapa všech míst</h2><p>Klikni na den a mapa ukáže jen jeho místa.</p></div>
  <div class="daybtns" id="dayBtns"></div>
  <div id="map" class="itmap" role="region" aria-label="Mapa míst z itineráře"></div>
 </div>
</section>

<section class="band">
 <div class="itin-grid">
  <nav class="toc" aria-label="Dny"><span class="hand">Po dnech</span>{toc}</nav>
  <div class="days">
   {"".join(day_html)}
  </div>
 </div>
</section>

<section class="band tips">
 <div class="art">
  <span class="hand">{"Co už víme" if d.get("planned") else "Co bych chtěla vědět předem"}</span>
  <h2 style="margin-top:0">Praktické tipy</h2>
  {paras(d.get("notes"))}
  {'' if not d.get("practical") else '<div class="ptips">'+"".join(f'<div class="ptip"><b>{E(a)}</b><p>{E(t)}</p></div>' for a,t in d["practical"])+'</div>'}
  {'' if not total else f"""<h2>{"Kolik to bude stát" if d.get("planned") else "Kolik nás to stálo"}</h2>
  <p>{"Odhad na jednu osobu (jedeme dva)" if d.get("planned") else "Skutečná útrata na jednu osobu (byli jsme dva)"}, přepočteno kurzem {rate_txt}.</p>
  <div class="budget">{budget_rows}<div class="brow total"><span>Celkem na osobu</span><i></i><b>{fmt(total/people)}</b></div></div>
  {f'<p class="small">{E(d["budgetNote"])}</p>' if d.get("budgetNote") else ""}"""}
  <h2>Co sbalit a zařídit</h2>
  <div class="pack">{pack}</div>
  <a class="btn ghost back" href="/#itinerare">Zpět na všechny itineráře</a>
 </div>
</section>
</main>

<footer>
 <div class="wrap">
  <a class="logo" href="/" aria-label="S batůžkem po světě, úvod"><svg viewBox="0 0 312 64"><use href="#pin" x="10" y="12" width="14" height="17" style="color:var(--terra)"/><path d="M18 24 C 55 2, 135 4, 180 14 S 250 20, 276 8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-dasharray="3 4" opacity=".7"/><use href="#plane" x="272" y="0" width="20" height="20"/><text x="0" y="52" font-family="Playfair Display, Georgia, serif" font-size="30" fill="currentColor" textLength="304" lengthAdjust="spacingAndGlyphs">s batůžkem po světě.</text></svg></a>
  <nav aria-label="Patička"><a href="/#itinerare">Itineráře</a><a href="/#blog">Blog</a><a href="/#mista">Navštívená místa</a><a href="/#o-mne">O mně</a><a href="https://www.instagram.com/m_pankovaa/">Instagram</a></nav>
  <span>© 2026 S batůžkem po světě · Více zážitků. Méně plánování.</span>
 </div>
</footer>

<dialog id="lb" aria-label="Fotka"><button type="button" class="lb-x" aria-label="Zavřít">×</button><img alt=""></dialog>
<script>
{{const lb=document.getElementById('lb'),im=lb.querySelector('img');
document.addEventListener('click',e=>{{const b=e.target.closest('.ph-i');if(b){{im.src=b.dataset.full;im.alt=b.getAttribute('aria-label');lb.showModal();}}}});
lb.addEventListener('click',e=>{{if(e.target!==im)lb.close();}});}}
</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script>
{{
const P={json.dumps(pts, ensure_ascii=False)};
const D={json.dumps(daynames, ensure_ascii=False)};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
const btns=document.getElementById('dayBtns');
btns.innerHTML='<button type="button" data-i="-1" aria-pressed="true">Celá cesta</button>'+D.map((n,i)=>`<button type="button" data-i="${{i}}" aria-pressed="false" title="${{esc(n)}}">Den ${{i+1}}</button>`).join('');
if(window.L){{
 const map=L.map('map',{{scrollWheelZoom:false}});
 L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{maxZoom:18,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}}).addTo(map);
 const layer=L.layerGroup().addTo(map);
 const show=i=>{{layer.clearLayers();const pts=P.filter(x=>i<0||x[3]===i);
  if(i>=0&&pts.length>1)layer.addLayer(L.polyline(pts.map(x=>[x[0],x[1]]),{{color:'#B87E60',weight:2,dashArray:'4 6'}}));
  pts.forEach(([la,ln,n,d])=>layer.addLayer(L.circleMarker([la,ln],{{radius:6,color:'#3C4A39',weight:1.5,fillColor:'#B87E60',fillOpacity:.9}}).bindPopup(`<b>${{esc(n)}}</b><br>${{esc(D[d])}}`)));
  const med=k=>{{const s=pts.map(x=>x[k]).sort((a,b)=>a-b);return s[Math.floor(s.length/2)]}};
  let fit=pts;if(i<0&&pts.length>2){{const ml=med(0),mg=med(1);fit=pts.filter(x=>Math.abs(x[0]-ml)<3&&Math.abs(x[1]-mg)<4.5);if(fit.length<2)fit=pts;}}
  if(fit.length)map.fitBounds(fit.map(x=>[x[0],x[1]]),{{padding:[30,30],maxZoom:14}});
  btns.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.i===i));}};
 // celá cesta: bez letišť v Praze, ať je vidět Řím i Malta
 show(-1);
 btns.addEventListener('click',e=>{{const b=e.target.closest('button');if(b)show(+b.dataset.i);}});
 document.querySelectorAll('.showmap').forEach(b=>b.addEventListener('click',()=>{{show(+b.dataset.day);document.getElementById('map').scrollIntoView({{behavior:'smooth',block:'center'}});}}));
}}
}}
</script>
</body>
</html>
'''
os.makedirs(outdir, exist_ok=True)
open(os.path.join(outdir, "index.html"), "w", encoding="utf-8").write(page)
print("OK", outdir, fmt(total / people), len(places), "míst")
