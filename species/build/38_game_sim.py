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
SPX = {}
for r in json.load(open("species/out/species.json")): SPX[r["sci"].lower()] = r
# land speed estimate (no measured running speeds exist for most birds): from AVONET leg (tarsus) length and lifestyle.
# Running speed grows with leg length^0.75 (an ostrich's legs ~15x a pigeon's -> ~70 km/h); ground birds faster, perching
# and water birds slower, aerial birds (swifts, swallows) barely walk. Anchor: a pigeon (~30 mm tarsus) ~9 km/h.
import openpyxl
ws_ = openpyxl.load_workbook("species/raw/avonet.xlsx", read_only=True)["AVONET2_eBird"]; it = ws_.iter_rows(values_only=True); hd = next(it)
AV = {str(r[hd.index("Species2")]).lower(): r for r in it if r[hd.index("Species2")]}
LIFE = {"Terrestrial": 1.6, "Generalist": 1.0, "Insessorial": .75, "Aquatic": .7, "Aerial": .4}
def land_kmh(sci):
    r = AV.get(sci.lower())
    if not r: return None, None
    try: ts = float(r[hd.index("Tarsus.Length")])
    except (TypeError, ValueError): return None, None
    life = r[hd.index("Primary.Lifestyle")]; return round(9 * (ts / 30) ** .75 * LIFE.get(life, 1), 1), life
birds = []
for c in CATS:
    RT = RT_ALL[c]; full = Image.open(f"species/raw/gen_refs/cut/{c}__top.png").convert("RGBA"); FW, FH = full.size
    A = np.asarray(full)[..., 3] > 40; ys, xs = np.nonzero(A); m = {"cat": c, "name": names.get(c, c), "W": FW, "H": FH}
    sp = SPX.get(next(b["sci"] for k, b in B.items() if slug(k) == c).lower(), {}); m["wingspanCm"] = sp.get("wingspanCm"); m["massG"] = sp.get("mass"); m["kmh"] = sp.get("kmh"); m["landKmh"], m["life"] = land_kmh(next(b["sci"] for k, b in B.items() if slug(k) == c))   # real size (species database)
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
# the nest (user's photo, cut out and split at the rim by scratchpad nest/nest_cut.py; kept out of the repo): NEST_DIR env
nest_js = ""
ND = os.environ.get("NEST_DIR")
if ND and os.path.exists(os.path.join(ND, "nest.json")):
    NJ = json.load(open(os.path.join(ND, "nest.json")))
    for part in ("back", "front"):
        im = Image.open(os.path.join(ND, f"nest_{part}.png")); k = 600 / im.size[0]
        im.resize((600, round(im.size[1] * k)), Image.LANCZOS).save(os.path.join(G, "simbirds", f"nest_{part}.png"), optimize=True)
    nest_js = "window.SIM_NEST = " + json.dumps({**NJ, "back": "/globe/simbirds/nest_back.png", "front": "/globe/simbirds/nest_front.png"}) + ";\n"
open(os.path.join(G, "sim-data.js"), "w").write(lm + "\n" + tz + "\nwindow.SIM_BIRDS = " + json.dumps(birds) + ";\n" + nest_js)
shutil.copy(os.path.join(os.path.dirname(__file__), "38_game_sim.js"), os.path.join(G, "sim.js"))
# 4. the real page, with three small patches
pg = open(os.path.join(SRC, "globe-page.js")).read()
def rep(a, b):
    global pg
    assert pg.count(a) == 1, ("patch target not found once", a[:80]); pg = pg.replace(a, b)
rep("const tok = () => { try { return localStorage.getItem('auth_token') || ''; } catch (e) { return ''; } };", "const tok = () => window.SIM_TOKEN;   // SIM: a pretend sign-in (the fake server inside the page answers the game)")
rep("    function drawSleeper(x, y, a, cl, k, t, seed, zs, alpha, name) {\n", "    function drawSleeper(x, y, a, cl, k, t, seed, zs, alpha, name) {\n      if (window.__simNest && name === myName() && window.__simNest(cx, x, y, a, k, t, zs, alpha)) return;   // SIM: your bird sitting in its nest (side picture)\n")
# with the photo nest, the game's own stick nest isn't drawn under your bird (and it fades out on take-off as the old one did);
# the sprite box for your nest is made bigger so a big bird's nest isn't cut off
rep("else if (!tko) intoSprite('me', msz, msz, s.x, s.y, (x, y) => { drawNest(x, y, 0.8 * km2); drawSleeper(", "else if (!tko) intoSprite('me', msz, msz, s.x, s.y, (x, y) => { if (!window.SIM_NEST) drawNest(x, y, 0.8 * km2); drawSleeper(")
rep("                else { drawNest(x, y, 0.8 * km2, 1 - ez);", "                else { if (window.__simNestPic) window.__simNestPic(cx, x, y, 0.8 * km2, 1 - ez); else drawNest(x, y, 0.8 * km2, 1 - ez);")
rep("            const msz = 96 * Math.max(0.5, km2);", "            const msz = 96 * Math.max(0.5, km2) * (window.SIM_NEST ? 3 : 1);")
rep("    function drawNest(x, y, k, alpha) {\n", "    window.__simNestFront = (x, y, k) => drawNest(x, y, k);   // SIM: the nest again, for its front rim over the sitting bird\n    function drawNest(x, y, k, alpha) {\n")
rep("    function leave(keep) {\n", "    window.__simLeave = () => leave();   // SIM: the Nest button\n    function leave(keep) {\n")
rep("    function drawBird(x, y, a, name, s, alpha, swoop, ps, colIn) {\n", "    function drawBird(x, y, a, name, s, alpha, swoop, ps, colIn) {\n      if (window.__simDraw && name === myName() && window.__simDraw(cx, x, y, a, s, alpha, swoop, ps)) return;   // SIM: your bird = the new picture bird\n")
# walking (sim test of a later mechanic): each trip can carry its own speed (f.v); a tap while landed walks there instead
# of taking off; the walking bird is drawn with folded wings and a waddle
rep("if (T > 0) { const k = SPEED / (s * TURN);", "const V = f.v || SPEED; if (T > 0) { const k = V / (s * TURN);")
rep("if (u > T) { x += SPEED * (u - T) * Math.sin(f.b1); y += SPEED * (u - T) * Math.cos(f.b1); }\n      return [x, y, u < T ? bt : f.b1]; };\n    const flyAt", "if (u > T) { x += V * (u - T) * Math.sin(f.b1); y += V * (u - T) * Math.cos(f.b1); }\n      return [x, y, u < T ? bt : f.b1]; };\n    const flyAt")
rep("      const go = () => { landed = false; flyDir(bearing(p, [g.lat, g.lng])); target = { lat: g.lat, lng: g.lng, t0: performance.now() }; };\n",
    "      if (landed && window.__simWalk) { const t = srv(), brg = bearing(p, [g.lat, g.lng]), v = window.__simWalk, f = { from: p, to: p, b0: brg, b1: brg, depart: t, v }; f.arrive = t + km(p, [g.lat, g.lng]) / v * 1000; me = f; flySent = Date.now(); flyWait++; target = { lat: g.lat, lng: g.lng, t0: performance.now() };   // SIM: walk there (with the tap ring)\n        sendQ(() => api('/hunt/fly', { brg, t, walk: v, dist: km(p, [g.lat, g.lng]) })).then(x => { flyWait = Math.max(0, flyWait - 1); if (x.s === 200 && x.j.me && !x.j.stale && on && flyWait === 0) setMe(x.j.me, 'fly'); }); return; }\n      const go = () => { landed = false; flyDir(bearing(p, [g.lat, g.lng])); target = { lat: g.lat, lng: g.lng, t0: performance.now() }; };\n")
rep("          else drawBird(s.x, s.y, ang, mine, 1, 1, swoop, pose('@me', moving, bankAt(me, now), dt)); } }",
    "          else if (landed && moving) drawBird(s.x, s.y, ang, mine, 1.25, 1, 1, { span: 0.32, bk: 0, lift: 0, walk: 1 });   // SIM: walking\n          else drawBird(s.x, s.y, ang, mine, 1, 1, swoop, pose('@me', moving, bankAt(me, now), dt)); } }")
# each bird flies at its own speed (SIM 'Speeds: Real'): flights carry v, the flight's length, stamina and the server use it
rep("      const f = fTurn({ from: p, to: p, b0: h == null ? brg : h, b1: brg, depart: t }); f.arrive = t + flyFor(f._T); me = f; flySent = Date.now(); flyWait++;",
    "      const v = window.__simFlySpeed ? window.__simFlySpeed() : 0, f = fTurn({ from: p, to: p, b0: h == null ? brg : h, b1: brg, depart: t, ...(v ? { v } : {}) }); f.arrive = t + (f._T + 14 / (v || SPEED)) * 1000; me = f; flySent = Date.now(); flyWait++;   // SIM: own speed")
rep("sendQ(() => api('/hunt/fly', { brg, t })).then(", "sendQ(() => api('/hunt/fly', { brg, t, ...(v ? { speed: v } : {}) })).then(")
rep("if (flying) { if (wet) { wet = false; } enAdd(-SPEED * Math.min(5000, dms) / 1000); }", "if (flying) { if (wet) { wet = false; } enAdd(-(me.v || SPEED) * Math.min(5000, dms) / 1000); }")
# while walking, a small pulsing ring stays on the spot it's walking to, until it gets there
rep("      if (target) { const s = sc(target.lat, target.lng), age = (performance.now() - target.t0) / 1000;",
    "      if (landed && me && me.v && now < me.arrive) { const q = posAt(me, me.arrive), s = q && sc(q[0], q[1]);   // SIM: where it's walking to\n        if (s) { const ph = (performance.now() / 1000) % 1.2 / 1.2; c.save(); c.strokeStyle = '#fff'; c.lineWidth = 1.5; c.globalAlpha = 0.85; c.beginPath(); c.arc(s.x, s.y, 4, 0, 7); c.stroke();\n          c.globalAlpha = 0.6 * (1 - ph); c.beginPath(); c.arc(s.x, s.y, 4 + 9 * ph, 0, 7); c.stroke(); c.restore(); } }\n      if (target) { const s = sc(target.lat, target.lng), age = (performance.now() - target.t0) / 1000;")
# zoomed-in game (SIM 'Zoom'): the camera comes down Z times lower; everything measured in km on the map (speed, catch reach)
# is divided by Z too, so on screen it moves and reaches the same as now and the birds/worms are drawn the same size
rep("    const SPEED = 0.35, CATCH_KM = 0.18, PILL_ALT = 0.0032, GAME_ALT = innerWidth < 600 ? 0.0016 : 0.00135, EXIT_ALT = 0.05;",
    "    const SZ = window.__simZoom || 1, SPEED = 0.35 / SZ, CATCH_KM = 0.18 / SZ, PILL_ALT = 0.0032, GAME_ALT = (innerWidth < 600 ? 0.0016 : 0.00135) / SZ, EXIT_ALT = 0.05;   // SIM: zoom")
# worms only when landed (standing or walking)
rep("        if (p && km(p, [q.lat, q.lng]) < CATCH_KM) tryCatch(w);", "        if (p && landed && km(p, [q.lat, q.lng]) < CATCH_KM) tryCatch(w);   // SIM: only on the ground")
rep("    function landNow(quiet) {\n", "    window.__simCtl = { state: () => ({ on, landed, moving: !!(me && srv() < me.arrive) }), land: () => { if (on && !landed && me) landNow(); }, fly: () => { if (on && landed && me) { const t = srv(), h = headAt(me, t); landed = false; me = { ...me, arrive: Math.min(me.arrive, t) }; flyDir(h != null ? h : (me.b1 ?? 0)); } } };   // SIM: Land / Fly button\n    function landNow(quiet) {\n")
open(os.path.join(G, "globe-page.js"), "w").write(pg)
ix = open(os.path.join(SRC, "index.html")).read()
a = '<script src="/globe/globe.gl-2.46.2-pp1.min.js"></script>'; assert ix.count(a) == 1
ix = ix.replace(a, '<script src="/globe/sim-data.js"></script>\n<script src="/globe/sim.js"></script>\n' + a)
ix = ix.replace("<title>", "<title>SIM · ", 1)
open(os.path.join(G, "index.html"), "w").write(ix)
print("built", OUT, len(birds), "birds")
