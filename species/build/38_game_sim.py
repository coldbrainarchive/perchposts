# Game simulator for the new Gemini birds (user, 2026-11-29): a copy of the REAL globe page + game, with the server faked
# inside the page (same flight/turn/worm rules as worker.js, nothing touches the live database or anyone's account) and
# your own bird drawn with the morph birds (one picture on a WebGL grid; flap / glide / lean / fold driven by the game's
# own pose). Built into a folder OUTSIDE _deploy (so the Stop hook never ships it) and deployed as a Pages preview branch.
#   species/.venv/bin/python species/build/38_game_sim.py <outdir> "cat|cat|..."
import os, sys, json, shutil, re
import numpy as np
from PIL import Image
OUT = sys.argv[1]; CATS = sys.argv[2].split("|")
G = os.path.join(OUT, "globe"); os.makedirs(os.path.join(G, "simbirds"), exist_ok=True)
SRC = "_deploy/globe"
# 1. the real page's files (the big earth images, libraries, map data, water map)
for f in ("globe.gl-2.46.2-pp1.min.js", "birdkit.js", "earth-blue-marble.jpg", "earth-night.jpg", "earth-s2-4k.jpg", "earth-s2-8k.jpg", "map-data.json", "GLOBE-GL-LICENSE.txt"):
    shutil.copy(os.path.join(SRC, f), os.path.join(G, f))
if not os.path.exists(os.path.join(G, "water")): shutil.copytree(os.path.join(SRC, "water"), os.path.join(G, "water"))
if not os.path.exists(os.path.join(OUT, "birds")): shutil.copytree("_deploy/birds", os.path.join(OUT, "birds"))   # the bird kit's pictures
if os.path.exists("_deploy/favicon.svg"): shutil.copy("_deploy/favicon.svg", os.path.join(OUT, "favicon.svg"))
open(os.path.join(OUT, "index.html"), "w").write('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=/globe/?go=me"><a href="/globe/?go=me">Open the game sim</a>')
# 2. the land map and home-city tables (server side in the real game) as plain scripts
lm = open("land-mask.js").read(); lm = lm[lm.index("export default"):].replace("export default", "window.SIM_LAND =", 1)
tz = open("tz-homes.js").read(); tz = re.sub(r"^export const (\w+) =", r"window.SIM_\1 =", tz, flags=re.M)
# 3. the birds: whole top-down cut-out + shoulder/root points, wing tips, tail spread (same maths as the flight test page)
RT_ALL = json.load(open("species/raw/gen_refs/wing_roots.json")); B = {b["cat"]: b for b in json.load(open("species/raw/gen_refs/birds.json"))}
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-"); names = {slug(k): v["name"] for k, v in B.items()}
birds = []
for c in CATS:
    RT = RT_ALL[c]; full = Image.open(f"species/raw/gen_refs/cut/{c}__top.png").convert("RGBA"); FW, FH = full.size
    A = np.asarray(full)[..., 3] > 40; ys, xs = np.nonzero(A); m = {"cat": c, "name": names.get(c, c), "W": FW, "H": FH}
    cxm = (xs.min() + xs.max()) / 2; ty = RT.get("tail_tip", {}).get("y", 1) * FH
    for sd, f, bk in ((-1, "left_front", "left_back"), (1, "right_front", "right_back")):
        fx, fy = RT[f]["x"] * FW, RT[f]["y"] * FH; bx_, by_ = RT[bk]["x"] * FW, RT[bk]["y"] * FH
        sel = ((xs - fx) * sd > 0) & (ys <= by_ + (ty - by_) * .15)   # wing tip: furthest wing pixel in front of the tail
        d2 = (xs[sel] - fx) ** 2 + (ys[sel] - fy) ** 2; i = int(np.argmax(d2))
        m[f] = [fx, fy]; m[bk] = [bx_, by_]; m["tipL" if sd < 0 else "tipR"] = [float(xs[sel][i]), float(ys[sel][i])]
    by = (m["left_back"][1] + m["right_back"][1]) / 2; th = []
    for yy in range(int(by + (ty - by) * .6), int(ty)):
        r = A[min(yy, FH - 1)]; x = int(cxm)
        if not r[x]: continue
        l = g = x
        while l > 0 and r[l - 1]: l -= 1
        while g < FW - 1 and r[g + 1]: g += 1
        th.append((g - l) / 2)
    rows = (ys >= by + (ty - by) * .6) & (ys <= ty + 4)
    m["cx"] = float(cxm); m["tailHalf"] = float(max(max(th) if th else 0, np.abs(xs[rows] - cxm).max() if rows.any() else 0)); m["tailY"] = ty
    m["bodyFrac"] = (ty - RT.get("head_tip", {}).get("y", 0) * FH) / FW   # head-to-tail length as a share of the wingspan (top-down picture)
    m["midY"] = (RT.get("head_tip", {}).get("y", 0) * FH + ty) / 2   # the middle of the bird, head to tail (the game's bird is drawn about its middle)
    tk = 600 / max(FW, FH); full.resize((round(FW * tk), round(FH * tk)), Image.LANCZOS).save(os.path.join(G, "simbirds", c + ".png"), optimize=True)
    m["src"] = f"/globe/simbirds/{c}.png"
    side = Image.open(f"species/raw/gen_refs/cut/{c}__side.png").convert("RGBA"); SA = np.asarray(side)[..., 3] > 60; SW, SH = side.size
    wd = np.array([(np.nonzero(r)[0].max() - np.nonzero(r)[0].min()) if r.any() else 0 for r in SA]); top = int(np.argmax(wd > 0))
    body = int(np.argmax(wd)); yb = body
    while yb < SH - 1 and wd[yb] > wd[body] * .45: yb += 1   # below the body the legs (or a narrow tail) are all that's left
    yb = min(SH, yb + int(SH * .02)); crop = side.crop((0, top, SW, yb)); bb = crop.getbbox(); crop = crop.crop(bb)
    sk = 360 / max(crop.size); crop = crop.resize((round(crop.size[0] * sk), round(crop.size[1] * sk)), Image.LANCZOS)
    crop.save(os.path.join(G, "simbirds", c + "__nest.png"), optimize=True); m["nest"] = {"src": f"/globe/simbirds/{c}__nest.png", "w": crop.size[0], "h": crop.size[1]}
    birds.append(m)
open(os.path.join(G, "sim-data.js"), "w").write(lm + "\n" + tz + "\nwindow.SIM_BIRDS = " + json.dumps(birds) + ";\n")
shutil.copy(os.path.join(os.path.dirname(__file__), "38_game_sim.js"), os.path.join(G, "sim.js"))
# 4. the real page, with three small patches
pg = open(os.path.join(SRC, "globe-page.js")).read()
def rep(a, b):
    global pg
    assert pg.count(a) == 1, ("patch target not found once", a[:80]); pg = pg.replace(a, b)
rep("const tok = () => { try { return localStorage.getItem('auth_token') || ''; } catch (e) { return ''; } };", "const tok = () => window.SIM_TOKEN;   // SIM: a pretend sign-in (the fake server inside the page answers the game)")
rep("    function drawSleeper(x, y, a, cl, k, t, seed, zs, alpha, name) {\n", "    function drawSleeper(x, y, a, cl, k, t, seed, zs, alpha, name) {\n      if (window.__simNest && name === myName() && window.__simNest(cx, x, y, a, k, t, zs, alpha)) return;   // SIM: your bird sitting in its nest (side picture)\n")
rep("    function drawNest(x, y, k, alpha) {\n", "    window.__simNestFront = (x, y, k) => drawNest(x, y, k);   // SIM: the nest again, for its front rim over the sitting bird\n    function drawNest(x, y, k, alpha) {\n")
rep("    function leave(keep) {\n", "    window.__simLeave = () => leave();   // SIM: the Nest button\n    function leave(keep) {\n")
rep("    function drawBird(x, y, a, name, s, alpha, swoop, ps, colIn) {\n", "    function drawBird(x, y, a, name, s, alpha, swoop, ps, colIn) {\n      if (window.__simDraw && name === myName() && window.__simDraw(cx, x, y, a, s, alpha, swoop, ps)) return;   // SIM: your bird = the new picture bird\n")
open(os.path.join(G, "globe-page.js"), "w").write(pg)
ix = open(os.path.join(SRC, "index.html")).read()
a = '<script src="/globe/globe.gl-2.46.2-pp1.min.js"></script>'; assert ix.count(a) == 1
ix = ix.replace(a, '<script src="/globe/sim-data.js"></script>\n<script src="/globe/sim.js"></script>\n' + a)
ix = ix.replace("<title>", "<title>SIM · ", 1)
open(os.path.join(G, "index.html"), "w").write(ix)
print("built", OUT, len(birds), "birds")
