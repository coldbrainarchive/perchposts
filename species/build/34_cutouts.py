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
SRC = "species/raw/gen_refs"; OUT = f"{SRC}/cut"; MASKS = f"{SRC}/masks"; os.makedirs(OUT, exist_ok=True); os.makedirs(MASKS, exist_ok=True)
files = sorted(glob.glob(f"{SRC}/*__side.png") + glob.glob(f"{SRC}/*__top.png"))
todo = [p for p in files if not os.path.exists(f"{MASKS}/{os.path.splitext(os.path.basename(p))[0]}.mask.png")]
for i in range(0, len(todo), 40): subprocess.run(["species/bin/birdmask", MASKS, *todo[i:i + 40]], capture_output=True)
stats = {}
for p in files:
    n = os.path.splitext(os.path.basename(p))[0]; mp = f"{MASKS}/{n}.mask.png"
    if not os.path.exists(mp): print("no mask", n); continue
    im = np.asarray(Image.open(p).convert("RGB")).astype(np.float32); h, w, _ = im.shape
    a = np.asarray(Image.open(mp).convert("L").resize((w, h), Image.BILINEAR)).astype(np.float32) / 255
    b = max(4, int(min(h, w) * .02)); border = np.concatenate([im[:b].reshape(-1, 3), im[-b:].reshape(-1, 3), im[:, :b].reshape(-1, 3), im[:, -b:].reshape(-1, 3)])
    bg = np.median(border, 0)   # background colour (white or light grey)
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
    out = np.dstack([rgb, A]).astype(np.uint8)[y0:y1, x0:x1]
    Image.fromarray(out, "RGBA").save(f"{OUT}/{n}.png", optimize=True)
    stats[n] = {"bg": [round(float(v)) for v in bg], "crop": [int(x0), int(y0), int(x1), int(y1)], "size": [int(x1 - x0), int(y1 - y0)]}
json.dump(stats, open(f"{OUT}/cut.json", "w"), indent=0)
print(len(stats), "cut-outs")
