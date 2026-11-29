# Wing split for the game's top-down flying birds (user plan, 2026-11-29): each top-down cut-out becomes three pieces so the
# wings can flap, glide and fold: BODY (head, body, tail) + LEFT WING + RIGHT WING.
#   - centre line = the bird's own left-right middle (top-downs are symmetric)
#   - body half-width = measured on the rows just above and below the wings (neck/shoulders and belly)
#   - wing band = rows where the bird is much wider than the body; wing pixels = in the band and outside the body column
#   - under the wing roots the body gets a small fill in its own colour, so nothing shows through when a wing moves
#   - each wing has a pivot (its shoulder: the root edge, middle of the band) for the animation
# Writes species/raw/gen_refs/wings/<cat>/{body,wingL,wingR}.png + split.json (piece offsets, pivots, sizes).
import os, sys, json, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SRC = "species/raw/gen_refs/cut"; OUT = "species/raw/gen_refs/wings"; os.makedirs(OUT, exist_ok=True)
ONLY = sys.argv[1].split("|") if len(sys.argv) > 1 else None
res = {}; ROOTS = json.load(open("species/raw/gen_refs/wing_roots.json")) if os.path.exists("species/raw/gen_refs/wing_roots.json") else {}
CUTJ = json.load(open("species/raw/gen_refs/cut/cut.json"))
for p in sorted(glob.glob(f"{SRC}/*__top.png")):
    cat = os.path.basename(p)[:-9]
    if ONLY and cat not in ONLY: continue
    CX0 = CY0 = 0
    im = Image.open(p).convert("RGBA"); A = np.asarray(im)[..., 3] > 40; h, w = A.shape
    xs_all = np.nonzero(A.any(0))[0]; cx = (xs_all.min() + xs_all.max()) / 2
    widths = np.array([(np.nonzero(r)[0].max() - np.nonzero(r)[0].min()) if r.any() else 0 for r in A])
    band = widths > widths.max() * .45   # rows the wings span
    rows = np.nonzero(band)[0]
    if not len(rows): print("no wings", cat); continue
    y0, y1 = rows.min(), rows.max()
    def half_width(rr):   # body half-width from the bird's own column around the centre line on the given rows
        hw = []
        for y in rr:
            if 0 <= y < h and A[y].any():
                r = A[y]; x = int(cx); l = x; rgt = x
                if not r[x]: continue
                while l > 0 and r[l - 1]: l -= 1
                while rgt < w - 1 and r[rgt + 1]: rgt += 1
                hw.append((rgt - l) / 2)
        return np.median(hw) if hw else w * .06
    above = range(max(0, y0 - int((y1 - y0) * .35)), y0); below = range(y1 + 1, min(h, y1 + 1 + int((y1 - y0) * .5)))
    bh = max(half_width(above) * 1.45, w * .035)   # the neck/shoulders just above the wings (the tail below is often fanned wider)
    yy, xx = np.mgrid[0:h, 0:w]
    wing_zone = (yy >= y0 - (y1 - y0) * .15) & (yy <= y1 + (y1 - y0) * .1)
    RT = ROOTS.get(cat)
    if RT:   # cut each wing off along the line through its two root points (marked by Opus, 36b_wing_roots.py)
        def side_mask(f, b, sgn):
            fx, fy = RT[f]["x"] * w - CX0, RT[f]["y"] * h - CY0; bx, by = RT[b]["x"] * w - CX0, RT[b]["y"] * h - CY0
            nx, ny = by - fy, -(bx - fx)   # normal of the root line
            if (cx - fx) * nx + (yy.mean() - fy) * ny > 0: nx, ny = -nx, -ny   # point it away from the body's centre
            dist = ((xx - fx) * nx + (yy - fy) * ny) / max(np.hypot(nx, ny), 1e-6)   # signed distance out from the root line
            out = dist > 0
            tty = RT.get("tail_tip", {}).get("y", 1) * h; depth = max(8, (tty - by) * .25)   # trailing edge reaches only a little behind the armpit
            tail = (yy > by) & ((np.abs(xx - cx) <= abs(bx - cx)) | (yy > by + depth))   # behind the armpit, the centre column is tail/body; the wing's
            wing = A & out & ~tail                                    # trailing edge further out still belongs to the wing
            return wing, (fx, fy), wing & (dist <= SH)               # last: the wing's shoulder strip, also kept on the body
        SH = max(6, w * .03)   # shoulder strip width: the body keeps this much of each wing root, drawn over it, so no gap opens
        L, pivL, Ls = side_mask("left_front", "left_back", -1); R, pivR, Rs = side_mask("right_front", "right_back", 1)
    else:
        ey0, ey1 = y0 - (y1 - y0) * .2, y1 + (y1 - y0) * .25; ecy = (ey0 + ey1) / 2; ery = (ey1 - ey0) / 2
        inside_body = ((xx - cx) / bh) ** 2 + ((yy - ecy) / ery) ** 2 <= 1
        L = A & wing_zone & ~inside_body & (xx < cx); R = A & wing_zone & ~inside_body & (xx > cx); pivL = (cx - bh, ecy); pivR = (cx + bh, ecy)
        Ls = Rs = np.zeros_like(A)
    body = (A & ~L & ~R) | Ls | Rs   # body + the wing shoulder strips (covers the seam when the wings move)
    arr = np.asarray(im).copy()
    def piece(mask):
        a = arr.copy(); a[..., 3] = np.where(mask, arr[..., 3], 0); return Image.fromarray(a)
    bimg = piece(body)
    body_full = bimg
    d = os.path.join(OUT, cat); os.makedirs(d, exist_ok=True)
    out = {"size": [w, h], "cx": round(float(cx), 1), "body_half": round(float(bh), 1), "band": [int(y0), int(y1)]}
    for name, img, m in (("body", body_full, None), ("wingL", piece(L), L), ("wingR", piece(R), R)):
        bb = img.getbbox()
        if not bb: continue
        img.crop(bb).save(f"{d}/{name}.png", optimize=True); out[name] = {"x": bb[0], "y": bb[1], "w": bb[2] - bb[0], "h": bb[3] - bb[1]}
        if m is not None:   # pivot = the wing's root: inner edge, middle of its own rows
            ys = np.nonzero(m.any(1))[0]; py = (ys.min() + ys.max()) / 2
            pv = pivL if name == "wingL" else pivR; out[name]["pivot"] = [round(float(pv[0]), 1), round(float(pv[1]), 1)]   # the shoulder (front root point)
            wy, wx = np.nonzero(m); dd = (wx - pv[0]) ** 2 + (wy - pv[1]) ** 2; ti = int(np.argmax(dd))
            out[name]["tip"] = [int(wx[ti]), int(wy[ti])]   # the wing tip: the wing point furthest from the shoulder (folding swings it back)
    res[cat] = out; print(cat, "body half", round(bh), "band", y0, y1)
json.dump(res, open(f"{OUT}/split.json", "w"), indent=0)
