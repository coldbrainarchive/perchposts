# Run 5d: hand-built body shapes for the few groups whose photos can't make a good side-on standing shape
# (user, 2026-11-29): loons (always photographed swimming -> a blob; drawn floating low and long like a duck) and
# swifts (never perch -> clinging/flying photos averaged into a triangle; drawn as a resting swift: slim cigar body,
# long scythe wings reaching well past a short forked tail). Shapes are simple ellipses/polygons traced into ONE
# outline with the same smoothing as Run 5, and the points are placed by hand. Run after 23_draw_groups.py.
# "wing_free": the wing is drawn whole, not clipped to the body (swift wing tips cross the tail).
import json
import numpy as np

SRC = open("species/build/23_draw_groups.py").read()
exec(SRC[:SRC.index("\nfor g in SH:")])   # helpers only: soften, trace, resample, poly_mask, ellipse_mask, r1 ...

def build(parts, P, extra):
    m = np.zeros((H, W), bool)
    for kind, *a in parts: m |= ellipse_mask(*a) if kind == "e" else poly_mask(a[0])
    out = resample(trace(soften(m, 1.3)), 5, smooth=4)
    return {"view": "side", "outline": [r1(q) for q in out], "pts": {k: list(map(float, v)) for k, v in P.items()}, "back": P["back"], **extra}

T = {}
# LOON: long low floating body (flat underside at the waterline), thick neck, head with a steep forehead, dagger bill
P = {"crown": [243, 74], "nape": [228, 88], "throat": [254, 103], "beak_base": [263, 83], "beak_tip": [300, 92], "eye": [254, 85],
     "back": [165, 113], "breast": [248, 140], "belly": [200, 160], "wing_tip": [95, 135], "tail_tip": [70, 141]}
T["Loons"] = build([("e", (165, 140), 88, 27), ("p", [[230, 82], [258, 100], [258, 142], [205, 140], [212, 118]]), ("e", (247, 89), 17, 14),
                    ("p", [[80, 140], [250, 140], [250, 161], [90, 158]])], P,
    {"eye": [254, 85], "eye_r": 3.0, "beak": {"base": [263, 83], "tip": [300, 92], "depth": 10.5}, "legs": None,
     "tail": {"base": [86, 140], "tip": [70, 141], "bw": 18.0, "ew": 9.0},
     "wing": [[222, 122], [195, 116], [155, 118], [118, 125], [95, 135], [118, 142], [165, 145], [205, 140]]})
# SWIFT: resting swift, slim slightly tilted cigar body, round head, tiny bill, long scythe wings past the forked tail
P = {"crown": [243, 89], "nape": [228, 101], "throat": [258, 115], "beak_base": [261, 99], "beak_tip": [270, 104], "eye": [251, 100],
     "back": [190, 104], "breast": [245, 128], "belly": [195, 139], "wing_tip": [55, 152], "tail_tip": [98, 141], "leg_top": [205, 137], "foot": [207, 146]}
T["Swifts"] = build([("e", (185, 121), 64, 19), ("e", (244, 106), 18, 16), ("p", [[230, 92], [258, 110], [245, 132], [215, 132], [215, 104]])], P,
    {"eye": [251, 100], "eye_r": 3.2, "beak": {"base": [261, 99], "tip": [270, 104], "depth": 6.5}, "legs": [[205, 137], [207, 146]],
     "tail": {"base": [132, 131], "tip": [98, 141], "bw": 20.0, "ew": 11.0}, "wing_free": True,
     "wing": [[228, 108], [190, 110], [145, 121], [100, 136], [55, 152], [92, 146], [140, 136], [185, 131], [222, 125]]})

D = json.load(open("species/out/group_drawings.json"))
D["Pelicans"]["neck_pinch"] = .62   # thin the neck so the head stands out (the bill rested along the neck in the photos)
for g, v in T.items(): D[g] = v; print(g, len(v["outline"]), "outline points")
# tailless ratites: the photos' rump left a thin lump where a tail would be -> open (remove thin bits) the REAR of the shape only
for g in ["Cassowaries & emu", "Ostriches & rheas", "Kiwis"]:
    d = D[g]; t = d.get("tail")
    if not t or d.get("rump_opened"): continue
    m = poly_mask(d["outline"]); mo = morph(m, 17, "open"); X = int(t["base"][0] + t["bw"] * .6)
    m2 = m.copy(); m2[:, :X] = mo[:, :X]
    d["outline"] = [r1(q) for q in resample(trace(soften(m2, 1.3)), 5, smooth=4)]; d["rump_opened"] = True; print(g, "rump opened")
json.dump(D, open("species/out/group_drawings.json", "w"))
