# Final step of the passport photos: merge the picks (results.json) with the colour pass (colours.json).
#  - female photo missing -> the female uses the main photo
#  - no usable main photo, or the colour pass found no clear bird / several birds even after the alternates -> species skipped
# Writes species/out/hero.json {sci: {wiki_url, main: {...}, female: {...}, female_is_main}} and
# species/out/hero_skipped.json + species/out/hero_skipped.txt (most-seen species first, so a big species stands out).
# Usage: 12_hero_final.py [results file]   (default species/raw/hero/results.json)
import json, os, sys
RES = sys.argv[1] if len(sys.argv) > 1 else "species/raw/hero/results.json"
R = json.load(open(RES)); C = json.load(open("species/raw/hero/colours.json")) if os.path.exists("species/raw/hero/colours.json") else {}
SP = {s["sci"]: s for s in json.load(open("species/out/species.json"))}
KEEP = ("file", "page", "license", "license_url", "author", "w", "h", "colours")

def final(sci, k):
    r = R.get(sci, {}).get(k)
    if not r: return None, "no photo"
    c = C.get(sci, {}).get(k)
    if c and not c.get("failed"): r = c                     # colour pass result (may be a swapped-in alternate)
    elif c and c.get("failed"): return None, "photo could not be downloaded"
    if r.get("flag"): return None, "no clear single bird in any candidate photo"
    if not r.get("colours"): return None, "not coloured yet"
    return {x: r.get(x) for x in KEEP}, None

out, skipped, waiting = {}, [], 0
for sci, s in SP.items():
    rec = R.get(sci)
    if rec is None: skipped.append((sci, "not picked yet")); continue
    main, why = final(sci, "main")
    if not main:
        if why == "not coloured yet": waiting += 1
        skipped.append((sci, why if rec.get("wiki") else "no English Wikipedia article")); continue
    fem, _ = final(sci, "female")
    out[sci] = {"wiki_url": rec.get("wiki_url"), "main": main, "female": fem or main, "female_is_main": not fem}

skipped.sort(key=lambda x: -(SP[x[0]].get("sightings") or 0))
os.makedirs("species/out", exist_ok=True)
json.dump(out, open("species/out/hero.json", "w"))
json.dump([{"sci": s, "name": SP[s]["name"], "order": SP[s]["order"], "sightings": SP[s].get("sightings") or 0, "reason": why} for s, why in skipped],
          open("species/out/hero_skipped.json", "w"), indent=1)
with open("species/out/hero_skipped.txt", "w") as f:
    f.write(f"{len(skipped)} species skipped (most-seen first)\n\n")
    for s, why in skipped: f.write(f"{SP[s].get('sightings') or 0:>9,}  {SP[s]['name']} ({s}) - {why}\n")
reasons = {}
for _, why in skipped: reasons[why] = reasons.get(why, 0) + 1
print(len(out), "species with photos |", sum(1 for v in out.values() if not v["female_is_main"]), "with their own female photo |", len(skipped), "skipped:", reasons)
