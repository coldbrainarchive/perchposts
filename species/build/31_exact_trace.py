# Exact trace (user, 2026-11-29: "I want the shape of every bird to look exact"): the outline of ONE plate's bird, kept as
# drawn. Unlike 23_draw_groups.py (built to tidy an AVERAGE of ~20 photos: hulls, belly/back smoothing, tail cut and redrawn)
# this only removes what isn't bird and lightly smooths the edge:
#   - branches, rocks and legs: only the cut-out inside the bird's own points (bill tip, crown, back, tail tip, wing tip, belly,
#     breast, throat...) grown a little is kept; thin strands just below the belly (leg stubs) are opened away
#   - the bill is cut off (drawn as its own coloured piece); the tail STAYS in the outline exactly as drawn ("exact": true
#     tells the renderer not to add a tail piece and to paint the tail colour inside the outline instead)
# Run in a folder where 19 (one picture per group = the aligned cut-out) and 20 (the points) have run. Writes
# species/out/group_drawings.json there.
import json, os
NOHULL = set(filter(None, os.environ.get("NOHULL", "").split("|")))
import numpy as np
from PIL import Image, ImageFilter
SRC = open("species/build/23_draw_groups.py").read()
exec(SRC[:SRC.index("\ndef side_group")])   # helpers: morph, joined, soften, trace, resample, thickness, poly_mask, hull_pts, r1 ...

def exact_side(g, prob, P):
    m = prob >= .5; gy, gx = np.mgrid[0:H, 0:W]
    eye = A(P["eye"]); bt, bb = A(P["beak_tip"]), A(P["beak_base"]); belly = A(P["belly"])
    body_pts = [A(P[k]) for k in ["beak_tip", "beak_base", "crown", "nape", "back", "tail_tip", "wing_tip", "belly", "breast", "throat"] if k in P]
    if "crown" in P and "eye" in P:   # room above the head for ear tufts and crests (the crown point is the top of the head, not the tuft tip)
        cr, ey_ = A(P["crown"]), A(P["eye"]); up_ = cr - ey_; body_pts += [cr + up_ * 1.6, cr + up_ * 1.2 + (cr - A(P["nape"])) * .6 if "nape" in P else cr + up_ * 1.2]
    size = np.linalg.norm(bt - A(P["tail_tip"])) if "tail_tip" in P else 150
    hull = poly_mask(hull_pts(np.array(body_pts)))
    grow = int(max(5, size * .06)) | 1
    hull = np.asarray(Image.fromarray(hull.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(grow))) > 127
    if g not in NOHULL: m &= hull   # clean white-background references with long plumes (peafowl train) keep the whole cut-out
    m = np.where(gy > belly[1] + 2, morph(m, 7, "open"), m)   # leg stubs just under the belly
    if "tail_tip" in P:   # below the belly only the tail can be bird (a branch crossing under it is not): keep a corridor out to the tail tip
        tt = A(P["tail_tip"]); ys, xs = np.nonzero(m); c0 = np.array([xs.mean(), ys.mean()]); v = tt - c0; L2 = max(1e-6, v @ v)
        t = np.clip(((gx - c0[0]) * v[0] + (gy - c0[1]) * v[1]) / L2, 0, 1); dist = np.hypot(gx - (c0[0] + v[0] * t), gy - (c0[1] + v[1] * t))
        m &= ~((gy > belly[1] + 2) & (dist > max(10, size * .1)))
    # bill: cut off, measured a third of the way along (the head is in the way at the base)
    bdir = (bt - bb) / max(1e-6, np.linalg.norm(bt - bb)); bn = np.array([-bdir[1], bdir[0]]); blen = np.linalg.norm(bt - bb)
    up, dn_ = thickness(m, bb + bdir * blen * .3, bn, 30)
    headh = np.linalg.norm(A(P["crown"]) - A(P["throat"])) if "crown" in P and "throat" in P else 30
    depth = float(np.clip((up + dn_) / .75, 3, headh * .6))
    rel = np.stack([gx - bb[0], gy - bb[1]], -1); along = rel @ bdir; across = np.abs(rel @ bn)
    hk = [A(P[k]) for k in ("crown", "nape", "throat", "eye") if k in P]; hc = np.mean(hk, 0); hr = max(np.linalg.norm(q - hc) for q in hk) * 1.08   # the head: never cut into it
    if blen > hr * .6:   # a bill pointing at the viewer (owls) is too short to cut: the face stays whole
        m &= ~((along > 1.5) & (across < min((up + dn_) * .75 + 2, hr * .42)) & (along < blen + 25) & (np.hypot(gx - hc[0], gy - hc[1]) > hr))
    m = joined(m, eye)
    outline = resample(trace(soften(m, 1.0)), 4, smooth=2)
    # legs (drawn as strokes), tail (for its colour only), wing (as in 23)
    legs = None
    if "leg_top" in P and "foot" in P and P["foot"].get("y", 0) > belly[1]:
        legs = [r1(A(P["leg_top"])), r1(A(P["foot"]))]
    ys, xs = np.nonzero(m); cen = np.array([xs.mean(), ys.mean()]); tail = None
    if "tail_tip" in P:
        tt = A(P["tail_tip"]); tdir = (tt - cen) / max(1e-6, np.linalg.norm(tt - cen)); tn = np.array([-tdir[1], tdir[0]])
        wt = A(P["wing_tip"]) if "wing_tip" in P else None
        base = cen + tdir * (np.linalg.norm(tt - cen) * .45)   # where the tail colour starts: a bit under half way from the body centre to the tip
        a_, b_ = thickness(m, base, tn, 60); tail = {"base": r1(base), "tip": r1(tt), "bw": round(float(max(6, a_ + b_)), 1), "ew": round(float(max(4, (a_ + b_) * .6)), 1)}
    wing = None
    if "wing_tip" in P and "back" in P and "breast" in P:
        back, breast, wt = A(P["back"]), A(P["breast"]), A(P["wing_tip"])
        sh = back + (breast - back) * .42 + np.array([0, (belly[1] - back[1]) * .12]); ax = wt - sh; L = np.linalg.norm(ax)
        if L > 8:
            d = ax / L; nrm = np.array([-d[1], d[0]])
            if nrm[1] < 0: nrm = -nrm
            half = float(np.clip(abs(belly[1] - back[1]) * .36, 6, 40)); top, bot = [], []
            for t in np.linspace(0, 1, 14):
                prof = np.sin(np.pi * t ** .6) ** .8; c = sh + ax * t; top.append(c - nrm * half * prof * .45); bot.append(c + nrm * half * prof)
            wing = [r1(q) for q in top + bot[::-1]]
    return {"view": "side", "exact": True, "outline": [r1(q) for q in outline], "eye": r1(eye),
            "eye_r": round(float(np.clip(headh * .1, 2.2, 6)), 1), "beak": {"base": r1(bb), "tip": r1(bt), "depth": round(depth, 1)},
            "wing": wing, "legs": legs, "tail": tail, "back": r1(A(P["back"])) if "back" in P else None, "pts": {k: r1(A(v)) for k, v in P.items()}}

out = {}
for g in SH:
    P = PT.get(g) or {}
    if any(k not in P for k in ["eye", "beak_tip", "beak_base"]): print("skip (missing points):", g); continue
    prob = np.asarray(Image.open(f"species/out/shapes/{slug(g)}.png")).astype(np.float32) / 255
    if "belly" not in P: ys, xs = np.nonzero(prob >= .5); i = np.argmax(ys); P = {**P, "belly": {"x": float(xs[i]), "y": float(ys[i])}}
    out[g] = exact_side(g, prob, P)
json.dump(out, open("species/out/group_drawings.json", "w")); print(len(out), "traced exactly")
