# Cut-outs of the Gemini reference images (user, 2026-11-29: use the images themselves, not drawings).
# For every species/raw/gen_refs/<cat>__{side,top}.png:
#   1. Apple Vision soft mask (species/bin/birdmask)
#   2. clean edge, so no white (or grey) fringe shows over the map:
#      - the background colour is measured from the image border (white, or the light grey some top-downs have)
#      - colour decontamination: edge pixels are part bird, part background; the background's share is taken back out
#        (F = (C - (1 - a) * bg) / a), so a half-transparent edge pixel shows the bird's colour, not a pale halo
#      - the edge is pulled in by about a pixel and softened (feathered) so it fades instead of stopping hard
#   3. cropped to the bird with a small margin, saved as RGBA PNG in species/raw/gen_refs/cut/
import os, sys, glob, subprocess, json
import numpy as np
from PIL import Image, ImageFilter
# trapped background (gaps between legs, toes, wing-tip feathers) the Vision mask filled in: removed by colour + position
def comps(mask):   # 4-connected components (no scipy): label via iterative flood per seed
    h, w = mask.shape; lab = np.zeros((h, w), np.int32); n = 0
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        if lab[y, x]: continue
        n += 1; st = [(y, x)]; lab[y, x] = n
        while st:
            cy, cx = st.pop()
            for ny, nx in ((cy+1,cx),(cy-1,cx),(cy,cx+1),(cy,cx-1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]: lab[ny, nx] = n; st.append((ny, nx))
    return lab, n
def bg_pockets(im, a, bg, T=6, ring_min=60, min_area=12, band_px=4):
    """background-coloured pixels to drop: (1) connected to the image border through background colour; (2) enclosed pockets whose
    surroundings are clearly NOT background-coloured (a gap between legs or toes), never a white patch inside white plumage"""
    h, w, _ = im.shape; d = np.abs(im.astype(np.int16) - bg).max(2); cand = d <= T
    lab, n = comps(cand); drop = np.zeros((h, w), bool)
    inner = np.asarray(Image.fromarray(a.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(2 * band_px + 1))) > 0; band = a & ~inner
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    for k in range(1, n + 1):
        cm = lab == k
        if k in border: drop |= cm & band; continue   # background reaching in from outside: only along the bird's edge
        area = cm.sum()
        if area < min_area: continue
        ring = np.asarray(Image.fromarray(cm.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
        ring &= ~cm
        if d[ring].mean() > ring_min: drop |= cm
    return drop

SRC = "species/raw/gen_refs"; OUT = f"{SRC}/cut"; MASKS = f"{SRC}/masks"; os.makedirs(OUT, exist_ok=True); os.makedirs(MASKS, exist_ok=True)
files = sorted(glob.glob(f"{SRC}/*__side.png") + glob.glob(f"{SRC}/*__top.png"))
todo = [p for p in files if not os.path.exists(f"{MASKS}/{os.path.splitext(os.path.basename(p))[0]}.mask.png")]
for i in range(0, len(todo), 40): subprocess.run(["species/bin/birdmask", MASKS, *todo[i:i + 40]], capture_output=True)
stats = {}; HP = json.load(open(f"{SRC}/head_points.json")) if os.path.exists(f"{SRC}/head_points.json") else {}
for p in files:
    n = os.path.splitext(os.path.basename(p))[0]; mp = f"{MASKS}/{n}.mask.png"
    if not os.path.exists(mp): print("no mask", n); continue
    im = np.asarray(Image.open(p).convert("RGB")).astype(np.float32); h, w, _ = im.shape
    a = np.asarray(Image.open(mp).convert("L").resize((w, h), Image.BILINEAR)).astype(np.float32) / 255
    b = max(4, int(min(h, w) * .02)); border = np.concatenate([im[:b].reshape(-1, 3), im[-b:].reshape(-1, 3), im[:, :b].reshape(-1, 3), im[:, -b:].reshape(-1, 3)])
    bg = np.median(border, 0)   # background colour (white or light grey)
    # drop trapped background: worked out at half size (speed), then scaled back up
    sm = Image.fromarray(im.astype(np.uint8)).resize((w // 2, h // 2)); am = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((w // 2, h // 2))) > 127
    drop = bg_pockets(np.asarray(sm), am, bg) & am
    drop = np.asarray(Image.fromarray(drop.astype(np.uint8) * 255).resize((w, h), Image.NEAREST).filter(ImageFilter.MaxFilter(3))) > 0
    a = np.where(drop, 0, a)
    # decontaminate the edge colours against the background
    ae = np.clip(a, 1e-3, 1)[..., None]; F = np.clip((im - (1 - ae) * bg) / ae, 0, 255)
    rgb = np.where(a[..., None] > .98, im, F)
    # pull the edge in ~1 px and feather it
    a2 = np.clip((a - .3) / .6, 0, 1)
    ai = Image.fromarray((a2 * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
    A = np.asarray(ai)
    ys, xs = np.nonzero(A > 8)
    if not len(xs): print("empty", n); continue
    m = int(max(xs.max() - xs.min(), ys.max() - ys.min()) * .03) + 2
    x0, y0, x1, y1 = max(0, xs.min() - m), max(0, ys.min() - m), min(w, xs.max() + m + 1), min(h, ys.max() + m + 1)
    out = Image.fromarray(np.dstack([rgb, A]).astype(np.uint8)[y0:y1, x0:x1])
    hp = HP.get(n)   # side views all face left (as asked): flip the ones Gemini drew facing right
    if n.endswith("__side") and hp and hp.get("facing") == "right": out = out.transpose(Image.FLIP_LEFT_RIGHT)
    out.save(f"{OUT}/{n}.png", optimize=True)
    stats[n] = {"bg": [round(float(v)) for v in bg], "crop": [int(x0), int(y0), int(x1), int(y1)], "size": [int(x1 - x0), int(y1 - y0)]}
json.dump(stats, open(f"{OUT}/cut.json", "w"), indent=0)
print(len(stats), "cut-outs")
