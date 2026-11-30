# Where each species could hatch, by season (sign-up "Could hatch this season in", and the hatch spot) from
# species/raw/gbif_regions.json: sightings per state/province divided by how much birdwatching happens there that season (all-bird
# sightings, smoothed), so busy birding places don't win by default. Keeps the regions that make up 85% of the chances (at most 6,
# each at least 2%). Migratory species get Dec-Feb / Mar-May / Jun-Aug / Sep-Nov; the rest one all-year list.
# Writes species/out/hatch_regions.json {sci: {season: [[gid, share], ...]}} and region names in species/out/region_names.json.
import json
R = json.load(open("species/raw/gbif_regions.json")); N = json.load(open("species/raw/gadm_names.json")); EFF = R.pop("_effort")
K = 20000
out = {}
for sci, seasons in R.items():
    o = {}
    for sk, d in seasons.items():
        eff = EFF.get(sk, {})
        w = {g: c / (eff.get(g, 0) + K) ** .5 for g, c in d["r"].items() if c >= 3 and g in N}
        tot = sum(w.values())
        if tot: o[sk] = [[g, round(v / tot, 4)] for g, v in sorted(w.items(), key=lambda x: -x[1])[:40]]
    if o: out[sci] = o
json.dump(out, open("species/out/hatch_regions.json", "w"))
used = {g for o in out.values() for l in o.values() for g, _ in l}
json.dump({g: N[g] for g in used}, open("species/out/region_names.json", "w"))
print(len(out), "species with regions,", len(used), "regions used")
