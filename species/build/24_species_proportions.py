# Run 5b: each species' own proportions, so species in the same category stop looking identical.
# From AVONET (measured museum birds): tail, bill length, bill depth, leg (tarsus) and wing length. Each is divided by body
# size (cube root of mass) and compared with the typical value for the birds whose photos made the category's drawing
# (or the one reference photo). 1.0 = same as the drawing; 1.6 = 60% longer. Clamped to 0.35..3.
# Writes species/out/species_shape.json: {sci: {"g": group, "t": tail, "b": bill length, "d": bill depth, "l": legs, "w": wing}}
import json
import numpy as np
import openpyxl

GR = json.load(open("species/out/shape_groups.json")); SH = json.load(open("species/out/shapes.json"))
DRAW_AS = {k: v for k, v in json.load(open("species/build/draw_as.json")).items() if not k.startswith("_")}   # thin categories drawn with a similar category's body
KEEP = {it["key"]: it for v in json.load(open("species/out/group_photos.json")).values() for it in v}
ws = openpyxl.load_workbook("species/raw/avonet.xlsx", read_only=True)["AVONET2_eBird"]; rows = ws.iter_rows(values_only=True); hd = next(rows)
col = {n: hd.index(n) for n in ("Species2", "Beak.Length_Culmen", "Beak.Depth", "Tarsus.Length", "Wing.Length", "Tail.Length", "Mass")}
num = lambda v: float(v) if isinstance(v, (int, float)) and v > 0 else None
AV = {}
for r in rows:
    m = num(r[col["Mass"]])
    if not r[col["Species2"]] or not m: continue
    size = m ** (1 / 3)
    AV[r[col["Species2"]]] = {k: (num(r[col[c]]) / size if num(r[col[c]]) else None) for k, c in
                              (("t", "Tail.Length"), ("b", "Beak.Length_Culmen"), ("d", "Beak.Depth"), ("l", "Tarsus.Length"), ("w", "Wing.Length"))}
KEYS = ("t", "b", "d", "l", "w")
GEN = {}   # species missing from AVONET (newer name splits) borrow the average of their genus
for sp, v in AV.items(): GEN.setdefault(sp.split()[0], []).append(v)
def lookup(sp):
    if sp in AV: return AV[sp], "measured"
    g = GEN.get(sp.split()[0])
    if not g: return None, None
    return {k: (float(np.mean(x)) if (x := [v[k] for v in g if v[k]]) else None) for k in KEYS}, "genus"
ref = {}
for g, r in SH.items():   # typical ratios of the photographed birds behind each drawing
    sci = {KEEP[k]["sci"] for k in r["used"] if k in KEEP}
    ref[g] = {k: (float(np.median(v)) if (v := [AV[s][k] for s in sci if s in AV and AV[s][k]]) else None) for k in KEYS}
    for k in KEYS:   # fall back to the whole category if the photographed birds lack a measure
        if ref[g][k] is None:
            v = [AV[s][k] for s, gg in GR.items() if gg == g and s in AV and AV[s][k]]; ref[g][k] = float(np.median(v)) if v else None
out, miss = {}, 0
for s, g in GR.items():
    gd = DRAW_AS.get(g, g); a, src = lookup(s); f = {"g": gd, "cat": g}
    if not a: miss += 1
    elif src == "genus": f["from"] = "genus"
    for k in KEYS:
        f[k] = round(float(np.clip(a[k] / ref[gd][k], .35, 3)), 2) if a and a[k] and ref.get(gd, {}).get(k) else 1.0
    out[s] = f
json.dump(out, open("species/out/species_shape.json", "w"))
print(len(out), "species;", sum(1 for o in out.values() if o.get("from") == "genus"), "from their genus;", miss, "with no measures (drawn as their category)")
for k in KEYS:
    v = np.array([o[k] for o in out.values()]); print(f"  {k}: 10%..90% = {np.percentile(v, 10):.2f}..{np.percentile(v, 90):.2f}")
