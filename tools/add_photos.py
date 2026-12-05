#!/usr/bin/env python3
"""Přidá fotky z Worldee do JSONu cesty. Řádek: Název místa=YYYY-MM-DD/soubor.jpg|L,...
Stejný název víckrát = postupně další výskyty místa."""
import json, sys
src, photos, trip_id = sys.argv[1], sys.argv[2], sys.argv[3]
ACC = "https://wrld-wa-ec1-prod.b-cdn.net/accounts/2d6d4320c82a53280ea74c33b279b937/trips/{}/" + trip_id + "/{}"
d = json.load(open(src, encoding="utf-8"))
ph = {}
for line in open(photos, encoding="utf-8"):
    if "=" not in line or line.startswith("#"): continue
    k, v = line.rstrip("\n").split("=", 1)
    ph.setdefault(k.strip(), []).append([{"u": ACC.format(*x.split("|")[0].split("/", 1)), "o": x.split("|")[1]} for x in v.split(",")])
n = 0
for day in d["days"]:
    for p in day["places"]:
        p["name"] = p["name"].strip()
        if ph.get(p["name"]):
            p["photos"] = ph[p["name"]].pop(0); n += 1
json.dump(d, open(src, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("fotky u", n, "míst; nepřiřazené:", [k for k, v in ph.items() if v])
