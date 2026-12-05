#!/usr/bin/env python3
"""Přidá fotky z Worldee do JSONu cesty. Řádek: Název místa=YYYY-MM-DD/soubor.jpg|L,..."""
import json, sys
src, photos, trip_id = sys.argv[1], sys.argv[2], sys.argv[3]
ACC = "https://wrld-wa-ec1-prod.b-cdn.net/accounts/2d6d4320c82a53280ea74c33b279b937/trips/{}/" + trip_id + "/{}"
d = json.load(open(src, encoding="utf-8"))
ph = {}
for line in open(photos, encoding="utf-8"):
    if "=" not in line: continue
    k, v = line.rstrip("\n").split("=", 1)
    ph[k] = [{"u": ACC.format(*x.split("|")[0].split("/", 1)), "o": x.split("|")[1]} for x in v.split(",")]
used = set()
for day in d["days"]:
    for p in day["places"]:
        if p["name"] in ph and p["name"] not in used:
            p["photos"] = ph[p["name"]]; used.add(p["name"])
        p["name"] = p["name"].strip()
json.dump(d, open(src, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("fotky u", len(used), "míst; nepřiřazené:", set(ph) - used)
