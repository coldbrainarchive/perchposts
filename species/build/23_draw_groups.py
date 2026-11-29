# Run 5 of the avatar rebuild: turn each group's average shape (Run 3) and body points (Run 4) into drawing parts
# for the one-piece style. Everything comes from the photos; nothing from the old mock-up shapes.
#   body  = the outline where half the photos agree, with the beak and legs cut off (they're drawn as their own parts)
#           and a tail added that reaches the median tail tip, all traced as ONE outline (no gaps at the neck or tail)
#   beak  = base -> tip, with its depth measured from the average
#   wing  = folded wing from the shoulder to the median wing tip (drawn clipped inside the outline)
#   legs  = top of the leg -> foot;  eye = the median eye point
# Face-on groups (owls): symmetric outline, two eyes in a facial disc, a small beak, wings down each side, two feet.
# Writes species/out/group_drawings.json (canvas coords, 360 x 300, same as Runs 3 and 4).
import json, re
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SH = json.load(open("species/out/shapes.json")); PT = json.load(open("species/out/shape_points.json"))
BYK = {it["key"]: it for v in json.load(open("species/out/group_photos.json")).values() for it in v}
FRONT = {"Owls"}; W, H = 360, 300
NO_BILL_CUT = {"Pelicans"}   # the bill lies against the front of the neck: cutting it out ate the neck (the pouch is drawn on top anyway)   # the bill lies along the front of the neck: cutting it off ate the neck
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
A = lambda p: np.array([p["x"], p["y"]], float)

def morph(m, size, op):   # op: "open" removes thin bits, "close" fills small gaps
    im = Image.fromarray(m.astype(np.uint8) * 255)
    f1, f2 = (ImageFilter.MinFilter, ImageFilter.MaxFilter) if op == "open" else (ImageFilter.MaxFilter, ImageFilter.MinFilter)
    return np.asarray(im.filter(f1(size)).filter(f2(size))) > 127

def component(m, seed):   # the connected piece of the mask containing (or nearest to) the seed point
    ys, xs = np.nonzero(m)
    if not len(xs): return m
    i = np.argmin((xs - seed[0]) ** 2 + (ys - seed[1]) ** 2); out = np.zeros_like(m); q = deque([(ys[i], xs[i])]); out[ys[i], xs[i]] = True
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            Y, X = y + dy, x + dx
            if 0 <= Y < m.shape[0] and 0 <= X < m.shape[1] and m[Y, X] and not out[Y, X]: out[Y, X] = True; q.append((Y, X))
    return out

def joined(m, eye):   # the body piece plus the head piece; if they came apart (thin necks blur away), join them with a neck
    ys, xs = np.nonzero(m); seen = np.zeros_like(m); comps = []
    for y, x in zip(ys, xs):
        if seen[y, x]: continue
        c = component(m, (x, y)); seen |= c; comps.append(c)
    if not comps: return m
    body = max(comps, key=lambda c: c.sum()); head = component(m, eye)
    if (body & head).any(): return body
    hy, hx = np.nonzero(head); by, bx = np.nonzero(body)
    hs = np.stack([hx, hy], 1)[::7]; bs = np.stack([bx, by], 1)[::7]
    d = ((hs[:, None, :] - bs[None, :, :]) ** 2).sum(-1); i, j = np.unravel_index(d.argmin(), d.shape)
    im = Image.new("L", (W, H), 0); ImageDraw.Draw(im).line([tuple(map(float, hs[i])), tuple(map(float, bs[j]))], fill=255, width=9)
    return body | head | (np.asarray(im) > 127)

def smooth_belly(m, breast, belly=None):
    # the underside from the breast back to the rear is one smooth outward curve: fill any dent up to the curve that
    # hugs the lowest points (the smallest bulging-down curve over the bottom edge, column by column)
    ys, xs = np.nonzero(m)
    if not len(xs): return m
    end = breast[0] if belly is None or breast[0] <= belly[0] else belly[0] + (breast[0] - belly[0]) * .8   # tail to the front of the belly (long necks hang further forward)
    cols = range(int(xs.min()), int(min(end, xs.max())) + 1); pts = []
    for x in cols:
        c = np.nonzero(m[:, x])[0]
        if len(c): pts.append((x, c.max()))
    if len(pts) < 3: return m
    hull = []   # upper hull in image coords (largest y) = the curve that bulges down over every bottom point
    for q in pts:
        while len(hull) >= 2 and (hull[-1][0] - hull[-2][0]) * (q[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (q[0] - hull[-2][0]) >= 0: hull.pop()
        hull.append(q)
    hx = np.array([q[0] for q in hull], float); hy = np.array([q[1] for q in hull], float); out = m.copy()
    for x, yb in pts:
        y = int(np.interp(x, hx, hy))
        out[yb:y + 1, x] = True   # fill only BELOW the body's own lower edge (never gaps inside a column, e.g. a flamingo's S-neck)
    return out

def soften(m, r=2.5):   # smooth the whole outline (no wobbly backs): blur the shape a little and cut at half
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(r))) > 127

def hull_pts(pts):   # convex hull (monotone chain)
    pts = sorted(set(map(tuple, pts)))
    if len(pts) < 3: return pts
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for q in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0: lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], q) <= 0: up.pop()
        up.append(q)
    return lo[:-1] + up[:-1]

def torso_hull(m, back, breast, gx, gy):
    # the TORSO (everything behind the line from the top of the back to the front of the breast) has no dents at all:
    # it's filled out to its convex hull — straight lines and gentle curves. Head, neck and throat (in front of the line)
    # keep their real shape, so a flamingo's S-neck or a heron's neck stay as they are.
    d = breast - back; nrm = np.array([d[1], -d[0]])   # points to the tail side of the line
    mid = (back + breast) / 2; cen = np.argwhere(m)[:, ::-1].mean(0)
    if (cen - mid) @ nrm < 0: nrm = -nrm
    behind = ((np.stack([gx, gy], -1) - back) @ nrm) > 0
    ys, xs = np.nonzero(m & behind)
    if len(xs) < 50: return m
    edge = m & behind & ~np.asarray(Image.fromarray((m & behind).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))).astype(bool)
    ey, ex = np.nonzero(edge); hp = hull_pts(np.stack([ex, ey], 1).tolist())
    filled = poly_mask(hp) & behind
    return m | filled

DIRS = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]   # N NE E SE S SW W NW (clockwise)
def trace(m):   # Moore-neighbour boundary trace -> ordered outline pixels
    m = np.pad(m, 1); ys, xs = np.nonzero(m); s = (int(ys[0]), int(xs[0])); out = [s]; cur, b = s, (s[0], s[1] - 1)   # b = last background pixel
    for _ in range(40000):
        i0 = DIRS.index((b[0] - cur[0], b[1] - cur[1])); prev = b; nxt = None
        for i in range(1, 9):
            dy, dx = DIRS[(i0 + i) % 8]; q = (cur[0] + dy, cur[1] + dx)
            if m[q]: nxt = q; break
            prev = q
        if nxt is None: break
        b, cur = prev, nxt
        if cur == s: break
        out.append(cur)
    return np.array([(x - 1, y - 1) for y, x in out], float)

def resample(c, step=5.0, smooth=2):   # even spacing along the outline, lightly smoothed
    c = np.vstack([c, c[:1]]); seg = np.hypot(*np.diff(c, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)]); n = max(24, int(t[-1] / step))
    u = np.linspace(0, t[-1], n, endpoint=False); p = np.stack([np.interp(u, t, c[:, 0]), np.interp(u, t, c[:, 1])], 1)
    for _ in range(smooth): p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
    return p

def thickness(m, p, n, reach=60):   # how far the mask extends both ways from p along direction n
    def run(sg):
        for r in range(reach):
            q = p + n * r * sg; x, y = int(round(q[0])), int(round(q[1]))
            if not (0 <= x < W and 0 <= y < H) or not m[y, x]: return r
        return reach
    return run(1), run(-1)

def poly_mask(pts):
    im = Image.new("L", (W, H), 0); ImageDraw.Draw(im).polygon([tuple(map(float, q)) for q in pts], fill=255); return np.asarray(im) > 127
def ellipse_mask(c, rx, ry):
    im = Image.new("L", (W, H), 0); ImageDraw.Draw(im).ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=255); return np.asarray(im) > 127
r1 = lambda a: [round(float(v), 1) for v in a]

def side_group(g, prob, P):
    core = prob >= .5
    eye = A(P["eye"]); bt, bb = A(P["beak_tip"]), A(P["beak_base"])
    # cut the beak off (drawn separately): everything in front of the beak base, near the bill's line
    bdir = (bt - bb) / max(1e-6, np.linalg.norm(bt - bb)); bn = np.array([-bdir[1], bdir[0]]); blen = np.linalg.norm(bt - bb)
    up, dn_ = thickness(prob >= .4, bb + bdir * blen * .3, bn, 30)   # a third of the way along (at the base the head is in the way)
    headh = np.linalg.norm(A(P["crown"]) - A(P["throat"])) if "crown" in P and "throat" in P else 30
    depth = float(np.clip((up + dn_) / .75, 3, headh * .45))
    gy, gx = np.mgrid[0:H, 0:W]; rel = np.stack([gx - bb[0], gy - bb[1]], -1); along = rel @ bdir; across = np.abs(rel @ bn)
    if g not in NO_BILL_CUT: core &= ~((along > 1.5) & (across < depth * .6 + 3) & (along < blen + 25))
    # cut the legs off: below the belly, near the leg line
    belly = A(P["belly"]); legs = None
    swim = sum(1 for k in SH[g]["used"] if BYK.get(k, {}).get("pose") == "swimming") >= len(SH[g]["used"]) / 2   # mostly photographed on the water: no legs
    if "leg_top" in P and "foot" not in P and not swim:
        lt = A(P["leg_top"]); band = (prob >= .5) & (np.abs(gx - lt[0]) < 14) & (gy > lt[1])
        if band.any(): yy = np.nonzero(band)[0].max(); xx = np.nonzero(band[yy])[0].mean(); P = {**P, "foot": {"x": float(xx), "y": float(yy)}}
    if "leg_top" in P and "foot" in P and not swim:
        lt, ft = A(P["leg_top"]), A(P["foot"]); L_ = np.linalg.norm(ft - lt); ft = np.array([lt[0] + np.clip(ft[0] - lt[0], -.15 * L_, .15 * L_), lt[1] + np.sqrt(max(1, L_ ** 2 - np.clip(ft[0] - lt[0], -.15 * L_, .15 * L_) ** 2))])   # standing legs: nearly straight down (a walking photo shouldn't give a slanted leg)
        legs = [r1(lt), r1(ft)]
    # clean off leg and perch stragglers BELOW the belly only (cleaning everything would cut thin necks: storks, cranes, flamingos)
    # (only thin strands go — a box cut here bit notches out of low-slung bellies)
    low = gy > belly[1] + 2; core = np.where(low, morph(core, 9, "open"), core)
    if legs: core &= ~(gy > max(legs[0][1], legs[1][1]) - 1)   # below the feet is perch (posts, branches), never bird
    elif not swim: core &= ~(gy > belly[1] + 3)   # feet hidden: nothing below the lowest point of the belly is bird either
    core = joined(core, eye)
    core = smooth_belly(core, A(P["breast"]) if "breast" in P else eye, belly)
    if "back" in P: core = smooth_belly(core[::-1], A(P["back"]) * [1, -1] + [0, H - 1])[::-1]   # same for the back, tail -> highest point of the back (upside down)
    if "back" in P and "breast" in P: core = torso_hull(core, A(P["back"]), A(P["breast"]), gx, gy)
    # tail: from the rump (furthest body point toward the median tail tip) out to the tail tip
    ys, xs = np.nonzero(core); cen = np.array([xs.mean(), ys.mean()])
    tt = A(P["tail_tip"]) if "tail_tip" in P else None
    tail = None
    if tt is not None:
        # the tail is its own part (so each species can have its own tail length): cut the body square at the base of the tail,
        # round the cut a little, and describe the tail as base centre + width -> tip + end width. Drawn in the body colour as
        # part of the same filled shape, so body and tail still read as one piece.
        tdir = (tt - cen) / max(1e-6, np.linalg.norm(tt - cen)); tn = np.array([-tdir[1], tdir[0]])
        pts = np.stack([xs, ys], 1) - cen; proj = pts @ tdir; rump = cen + tdir * proj.max()
        base = rump - tdir * 14
        cutp = (np.stack([gx, gy], -1) - cen) @ tdir > (base - cen) @ tdir + 2
        core = core & ~(cutp & (np.abs((np.stack([gx, gy], -1) - base) @ tn) < 70))
        near = np.hypot(gx - base[0], gy - base[1]) < 35; core = np.where(near, morph(core, 7, "close"), core)   # round the cut only near the tail base (elsewhere it would glue a flamingo's neck to its chest)
        a_, b_ = thickness(core, base - tdir * 2, tn, 60); bw = max(8.0, float(a_ + b_)); bc = base + tn * (a_ - b_) / 2
        L = np.linalg.norm(tt - bc); ew = max(5.0, min(bw * .6, 7 + L * .14))
        tail = {"base": r1(bc), "tip": r1(tt), "bw": round(bw, 1), "ew": round(float(ew), 1)}
    outline = resample(trace(joined(soften(core, 1.3), eye)), 5, smooth=4)   # one piece, always (head never left on its own)
    # wing: shoulder (a little below the back, behind the breast) -> wing tip; half-width from the body depth
    wing = None
    if "wing_tip" in P and "back" in P and "breast" in P:
        back, breast, wt = A(P["back"]), A(P["breast"]), A(P["wing_tip"])
        sh = back + (breast - back) * .42 + np.array([0, (belly[1] - back[1]) * .12]); ax = wt - sh; L = np.linalg.norm(ax)
        if L > 8:
            d = ax / L; nrm = np.array([d[1], -d[0]]) if d[0] < 0 else np.array([-d[1], d[0]])   # nrm points down (belly side)
            if nrm[1] < 0: nrm = -nrm
            half = float(np.clip(abs(belly[1] - back[1]) * .36, 6, 40)); top, bot = [], []
            for t in np.linspace(0, 1, 14):
                prof = np.sin(np.pi * t ** .6) ** .8   # broadest about a third of the way, tapering to the tip
                c = sh + ax * t; top.append(c - nrm * half * prof * .45); bot.append(c + nrm * half * prof)
            wing = [r1(q) for q in top + bot[::-1]]
    return {"view": "side", "outline": [r1(q) for q in outline], "eye": r1(eye), "eye_r": round(float(np.clip(np.linalg.norm(A(P["crown"]) - A(P["throat"])) * .1, 2.2, 6)), 1) if "crown" in P and "throat" in P else 3.5,
            "beak": {"base": r1(bb), "tip": r1(bt), "depth": round(depth, 1)}, "wing": wing, "legs": legs, "tail": tail, "back": r1(A(P["back"])) if "back" in P else None,
            "pts": {k: r1(A(v)) for k, v in P.items()}}   # every body point, for placing colour areas (Run 6)

def front_group(g, prob, P):
    sym = lambda a, b: (A(P[a]) + A(P[b]) * [-1, 1] + [360, 0]) / 2   # average a point with its mirror partner (canvas centre x = 180)
    el = sym("eye_l", "eye_r"); er = el * [-1, 1] + [360, 0]
    core = component(morph(prob >= .5, 5, "open"), (el + er) / 2)
    if "tail_tip" in P:
        tt = A(P["tail_tip"]); tt[0] = 180; core = morph(core | poly_mask([[170, tt[1] - 30], [190, tt[1] - 30], [186, tt[1]], [174, tt[1]]]), 5, "close")
    outline = resample(trace(core), 5)
    sl = sym("shoulder_l", "shoulder_r"); bel = A(P["belly"]); bel[0] = 180
    fl = sym("foot_l", "foot_r") if "foot_l" in P else None
    ear = sym("ear_l", "ear_r"); crown = A(P["crown"]); crown[0] = 180; bk = A(P["beak_tip"]); bk[0] = 180
    gap = np.linalg.norm(er - el)
    return {"view": "front", "outline": [r1(q) for q in outline], "eyes": [r1(el), r1(er)], "eye_r": round(float(gap * .3), 1),
            "disc": {"c": r1([180, (el[1] + bk[1]) / 2]), "rx": round(float(gap * 1.15), 1), "ry": round(float((bk[1] - crown[1]) * .95), 1)},
            "beak": r1(bk), "ears": [r1(ear), r1(ear * [-1, 1] + [360, 0])], "shoulders": [r1(sl), r1(sl * [-1, 1] + [360, 0])], "belly": r1(bel),
            "feet": [r1(fl), r1(fl * [-1, 1] + [360, 0])] if fl is not None else None}

out = {}
for g in SH:
    P = PT.get(g) or {}
    need = ["eye_l", "eye_r", "beak_tip", "belly"] if g in FRONT else ["eye", "beak_tip", "beak_base"]
    if any(k not in P for k in need): print("skip (missing points):", g); continue
    prob = np.asarray(Image.open(f"species/out/shapes/{slug(g)}.png")).astype(np.float32) / 255
    if "belly" not in P:   # swimming birds: belly under water -> the lowest point of the shape
        ys, xs = np.nonzero(prob >= .5); i = np.argmax(ys); P = {**P, "belly": {"x": float(xs[i]), "y": float(ys[i])}}
    out[g] = front_group(g, prob, P) if g in FRONT else side_group(g, prob, P)
json.dump(out, open("species/out/group_drawings.json", "w"))
print(len(out), "groups drawn")
