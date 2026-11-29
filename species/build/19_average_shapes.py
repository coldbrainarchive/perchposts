# Run 3 of the avatar rebuild: an AVERAGE OUTLINE per shape group from its clean side-on photos (Run 2).
#   1. cut each bird out (Apple Vision, species/bin/birdmask) and turn it to face right
#   2. line them up: the head centre (from the pose check's head box) goes to one fixed point and the distance from the head
#      to the middle of the body sets the scale, so every bird is the same size with its head in the same place
#   3. drop outlines that are far from the group's typical shape (wrong poses the quick check let through)
#   4. average the rest: a "heat" map (how many photos cover each pixel) and the outline where half of them agree
# Writes species/out/shapes/<group>.png (heat map), species/out/shapes.json (outline points + which photos were used).
import json, os, re, subprocess
import numpy as np
from PIL import Image, ImageFilter

KEEP = json.load(open("species/out/group_photos.json")); OUT = "species/out/shapes"; os.makedirs(OUT, exist_ok=True)
DRAW_AS = {k: v for k, v in json.load(open("species/build/draw_as.json")).items() if not k.startswith("_")}
POOLS = {}   # pooled categories (the host isn't a category of its own): their photos are averaged together
for g, host in DRAW_AS.items(): POOLS.setdefault(host, []).append(g)
for host, gs in POOLS.items():
    if host not in KEEP: KEEP[host] = [it for g in gs for it in KEEP.pop(g, [])]
MASKS = "species/raw/group_masks"; os.makedirs(MASKS, exist_ok=True)
W, H = 360, 300; HEAD = np.array([255., 95.]); REACH = 95.   # canvas, where the head centre goes, head-to-body distance
PICKS = json.load(open("species/raw/group_photos/reference_picks.json")) if os.path.exists("species/raw/group_photos/reference_picks.json") else {}   # hand-picked reference photos
REF_MIN = 8   # categories with fewer usable photos than this use one reference photo instead of an average
FRONT = {"Owls"}   # face-on groups (owls sit facing the camera): head centred, no flip, averaged with their mirror image
head_for = lambda g: np.array([180., 95.]) if g in FRONT else HEAD
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def masks_for(group, items):   # one birdmask run per group folder
    todo = [it["path"] for it in items if not os.path.exists(f"{MASKS}/{os.path.splitext(os.path.basename(it['path']))[0]}__{slug(group)}.png")]
    tmp = f"{MASKS}/tmp"; os.makedirs(tmp, exist_ok=True)
    for i in range(0, len(todo), 40):
        subprocess.run(["species/bin/birdmask", tmp, *todo[i:i + 40]], capture_output=True)
        for p in todo[i:i + 40]:
            n = os.path.splitext(os.path.basename(p))[0]; mp = f"{tmp}/{n}.mask.png"
            if os.path.exists(mp): os.replace(mp, f"{MASKS}/{n}__{slug(group)}.png")
            lp = f"{tmp}/{n}.labels.png"
            if os.path.exists(lp): os.remove(lp)

def aligned(it, group):
    n = os.path.splitext(os.path.basename(it["path"]))[0]; mp = f"{MASKS}/{n}__{slug(group)}.png"
    if not os.path.exists(mp): return None
    m = np.asarray(Image.open(mp).convert("L")) > 128
    if m.sum() < 300: return None
    h, w = m.shape; b = it["head_box"]; hx, hy = (b["x0"] + b["x1"]) / 2 * w, (b["y0"] + b["y1"]) / 2 * h
    if it["facing"] == "left": m = m[:, ::-1]; hx = w - hx
    # body centre: the bird's pixels outside the head box
    body = m.copy(); bx0, bx1 = sorted([(b["x0"] if it["facing"] == "right" else 1 - b["x1"]) * w, (b["x1"] if it["facing"] == "right" else 1 - b["x0"]) * w])
    body[int(b["y0"] * h):int(b["y1"] * h), int(bx0):int(bx1)] = False
    ys, xs = np.nonzero(body)
    if len(xs) < 200: return None
    c = np.array([xs.mean(), ys.mean()]); d = np.hypot(*(np.array([hx, hy]) - c))
    if d < 5: return None
    k = REACH / d   # scale so the head sits REACH px from the body centre
    HEAD = head_for(group)
    # resample into the common canvas: canvas point p -> photo point (p - HEAD) / k + head
    gy, gx = np.mgrid[0:H, 0:W]; sx = ((gx - HEAD[0]) / k + hx).astype(int); sy = ((gy - HEAD[1]) / k + hy).astype(int)
    ok = (sx >= 0) & (sx < w) & (sy >= 0) & (sy < h); out = np.zeros((H, W), bool); out[ok] = m[sy[ok], sx[ok]]
    return out

def outline(prob, level=.5):
    # the boundary where half the photos agree, as points round the shape (marching along the thresholded mask's edge)
    mk = prob >= level
    if mk.sum() < 50: return []
    edge = mk & ~np.asarray(Image.fromarray(mk.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) .astype(bool)
    ys, xs = np.nonzero(edge); cx, cy = xs.mean(), ys.mean(); ang = np.arctan2(ys - cy, xs - cx); o = np.argsort(ang)
    pts = np.stack([xs[o], ys[o]], 1)[::max(1, len(o) // 180)]
    return pts.tolist()

res = {}
for group, items in sorted(KEEP.items()):
    masks_for(group, items)
    A, used = [], []
    for it in items:
        a = aligned(it, group)
        if a is not None: A.append(a); used.append(it["key"])
    if not A: continue
    S = np.stack(A).astype(np.float32)
    # drop the outliers: compare each outline with the group's typical shape (median), keep those that overlap it well
    med = np.median(S, 0) >= .5
    iou = np.array([(a & med).sum() / max(1, (a | med).sum()) for a in A])
    cut = max(.35, np.median(iou) - 2.2 * np.median(np.abs(iou - np.median(iou)))) if len(A) >= 5 else 0
    keepm = iou >= cut
    prob = S[keepm].mean(0) if keepm.sum() else S.mean(0)
    ref = None
    if keepm.sum() < REF_MIN:   # too few photos to average well: use the single most typical photo as the shape (user's call)
        b = used.index(PICKS[group]) if PICKS.get(group) in used else int(np.argmax(iou)); ref = used[b]; prob = S[b]; keepm = np.zeros(len(A), bool); keepm[b] = True   # hand-picked if there is one
    if group in FRONT: prob = (prob + prob[:, ::-1]) / 2   # face-on: left and right sides the same (head is at the canvas centre)
    Image.fromarray((prob * 255).astype(np.uint8)).save(f"{OUT}/{slug(group)}.png")
    res[group] = {"photos": len(items), "aligned": len(A), "used": [u for u, k in zip(used, keepm) if k], "dropped": [u for u, k in zip(used, keepm) if not k],
                  "iou": [round(float(x), 3) for x in iou], "consistency": round(float(np.median(iou)), 3), "outline": outline(prob), "reference": ref}
    print(f"{group:32} photos {len(items):3}  lined up {len(A):3}  used {int(keepm.sum()):3}  consistency {np.median(iou):.2f}", flush=True)
json.dump(res, open("species/out/shapes.json", "w"))
