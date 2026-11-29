# Illustration test (user, 2026-11-29): old ornithological plates instead of photos as the source of each group's shape.
# For a few test groups: list each species' "(illustrations)" files on Wikimedia Commons (public domain first, Creative
# Commons after; artist + licence + link saved for the credits page), download them, a quick Haiku pass drops obvious junk
# (photos, skeletons, eggs, flying birds), then ONE Opus call per plate: usable?, which bird (box), facing, head box and the
# 13 body points. Keepers are cropped to their bird and written as a group_photos-style list for the normal pipeline
# (19 average -> 20 points -> 23 drawing), run in a separate test folder so the live drawings are untouched.
# Writes species/raw/illustrations/{files,checks}.json, img/, crops/, test_group_photos.json, test_points_opus.json.
# Needs ANTHROPIC_API_KEY (read from the Keychain by the caller, never printed or saved).
import json, os, re, sys, time, base64, io, html, threading, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import anthropic

UA = {"User-Agent": "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"}
D = "species/raw/illustrations"; os.makedirs(f"{D}/img", exist_ok=True); os.makedirs(f"{D}/crops", exist_ok=True)
GROUPS = json.loads(sys.argv[1]) if len(sys.argv) > 1 else ["Loons", "Swifts", "Auks & puffins", "Pigeons & doves", "Cormorants & anhingas", "Kingfishers"]
PER_GROUP = 50
FS = json.load(open("species/out/species_shape.json")); COV = json.load(open(f"{D}/coverage.json"))
SPN = {s["sci"]: s["name"] for s in json.load(open("species/out/species.json"))}
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
FREE = ("public domain", "no restrictions", "cc0", "pd")

def api(**q):
    q.update(action="query", format="json", formatversion=2)
    for t in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q), headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(10 * (t + 1))
    raise RuntimeError("gave up")
strip = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()

# 1. list files per species (public domain first), round-robin across species up to PER_GROUP per group
FILES = json.load(open(f"{D}/files.json")) if os.path.exists(f"{D}/files.json") else {}
for g in GROUPS:
    if g in FILES: continue
    per_sp = {}
    for sci in [s for s, v in FS.items() if v["cat"] == g and s in COV]:
        r = api(generator="categorymembers", gcmtitle=f"Category:{sci} (illustrations)", gcmtype="file", gcmlimit=40, prop="imageinfo", iiprop="url|extmetadata|mime", iiurlwidth=1000); time.sleep(.6)
        L = []
        for pg in r.get("query", {}).get("pages", []):
            ii = (pg.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {})
            if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff", "image/gif"): continue
            lic = strip(em.get("LicenseShortName", {}).get("value")); L.append({"sci": sci, "title": pg["title"], "thumb": ii.get("thumburl"), "page": ii.get("descriptionurl"),
                "licence": lic, "artist": strip(em.get("Artist", {}).get("value"))[:200], "free": lic.lower().startswith(FREE)})
        if L: per_sp[sci] = sorted(L, key=lambda x: not x["free"])
    pick, i = [], 0
    while len(pick) < PER_GROUP and any(len(v) > i for v in per_sp.values()):
        for v in per_sp.values():
            if len(v) > i and len(pick) < PER_GROUP: pick.append(v[i])
        i += 1
    FILES[g] = pick; print(g, len(per_sp), "species,", len(pick), "files", flush=True)
    json.dump(FILES, open(f"{D}/files.json", "w"), indent=0)

# 2. download (1000 px), one at a time
for g, L in FILES.items():
    if g not in GROUPS: continue
    for x in L:
        x["img"] = f"{D}/img/{slug(x['title'][5:])[:80]}.jpg"
        if os.path.exists(x["img"]) or not x["thumb"]: continue
        for t in range(4):
            try:
                im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(x["thumb"], headers=UA), timeout=60).read())).convert("RGB")
                im.thumbnail((1000, 1000)); im.save(x["img"], "JPEG", quality=88); break
            except urllib.error.HTTPError as e:
                if e.code != 429: break
                time.sleep(10 * (t + 1))
            except Exception: break
        time.sleep(1.0)
json.dump(FILES, open(f"{D}/files.json", "w"), indent=0)

# 3. checks
client = anthropic.Anthropic(); lock = threading.Lock(); CH = json.load(open(f"{D}/checks.json")) if os.path.exists(f"{D}/checks.json") else {}
BOX = {"type": "object", "additionalProperties": False, "required": ["x0", "y0", "x1", "y1"], "properties": {k: {"type": "number"} for k in ["x0", "y0", "x1", "y1"]}}
PTS = ["beak_tip", "beak_base", "eye", "crown", "nape", "throat", "back", "breast", "belly", "wing_tip", "tail_tip", "leg_top", "foot"]
PT = {"type": "object", "additionalProperties": False, "required": ["x", "y", "visible"], "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "visible": {"type": "boolean"}}}
QUICK = {"type": "object", "additionalProperties": False, "required": ["kind", "has_side_bird"],
         "properties": {"kind": {"type": "string", "enum": ["painted_or_drawn_bird", "photo", "skeleton_anatomy_or_head_only", "eggs_or_nest", "text_or_other"]},
                        "has_side_bird": {"type": "boolean"}}}
FULL = {"type": "object", "additionalProperties": False, "required": ["usable", "reason", "box", "facing", "pose", "head_box", "points"],
        "properties": {"usable": {"type": "boolean"}, "reason": {"type": "string"}, "box": BOX, "head_box": BOX,
                       "facing": {"type": "string", "enum": ["left", "right", "toward", "away"]},
                       "pose": {"type": "string", "enum": ["standing", "perched", "swimming", "clinging", "lying", "flying", "other"]},
                       "points": {"type": "object", "additionalProperties": False, "required": PTS, "properties": {p: PT for p in PTS}}}}
QSYS = """You sort old book illustrations of birds. kind: what the picture is. has_side_bird: true if at least one whole bird is drawn
in side view (profile) with its wings folded (standing, perched, swimming or resting; not flying)."""
FSYS = """You prepare old ornithological illustrations for a tool that averages bird outlines. The picture should show the named
species. Pick the ONE best bird of that species on the page: a whole adult bird in side view (profile), wings folded, standing,
perched, swimming or resting, not hidden behind other birds, leaves or the frame. usable = false if there is no such bird
(flying, facing the viewer, head only, cut off, heavily overlapped, a different species, a skeleton or diagram).
Give all positions as fractions of the WHOLE image: x from 0 (left) to 1 (right), y from 0 (top) to 1 (bottom).
box: tight box around that whole bird (bill and tail tip included). head_box: tight box around its head (not the bill).
facing: the way the bill points. Points on that bird:
beak_tip: tip of the bill. beak_base: where the top of the bill meets the forehead. eye: centre of the eye. crown: highest point of the head.
nape: back of the head where it meets the neck. throat: under the bill where the chin meets the neck. back: highest point of the back
(not the head). breast: most forward point of the chest. belly: lowest point of the body, not counting legs. wing_tip: tip of the
folded wing. tail_tip: end of the tail. leg_top: where the legs leave the body. foot: where the foot touches the perch, ground or water.
visible: false if the part is hidden (still give your best guess)."""
def b64(p): return base64.b64encode(open(p, "rb").read()).decode()
def call(model, system, schema, img, text, effort):
    for t in range(5):
        try:
            kw = dict(model=model, max_tokens=3000, system=system, output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
                      messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64(img)}}, {"type": "text", "text": text}]}])
            m = client.messages.create(**kw) if model.startswith("claude-haiku") else client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
            return json.loads(next(x.text for x in m.content if x.type == "text")), m.usage
        except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError): time.sleep(5 * (t + 1))
        except Exception as e: return {"error": str(e)[:200]}, None
    return {"error": "gave up"}, None
cost = [0.0]
def check(x):
    k = x["title"]
    if k in CH or not os.path.exists(x.get("img", "")): return
    q, u = call("claude-haiku-5-5", QSYS, QUICK, x["img"], "Sort this picture.", "low")
    if u: cost[0] += (u.input_tokens * .10 + u.output_tokens * .50) / 1e6
    res = {"quick": q}
    if q.get("kind") == "painted_or_drawn_bird" and q.get("has_side_bird"):
        f, u = call("claude-opus-5-5", FSYS, FULL, x["img"], f"Species: {SPN.get(x['sci'], '')} ({x['sci']}). File: {x['title']}", "medium")
        if u: cost[0] += (u.input_tokens * 4 + u.output_tokens * 20) / 1e6
        res["full"] = f
    with lock: CH[k] = res
todo = [x for g in GROUPS for x in FILES[g]]
with ThreadPoolExecutor(4) as ex: list(ex.map(check, todo))
json.dump(CH, open(f"{D}/checks.json", "w"), indent=0)
print(f"checked {len(todo)} | cost this run ~${cost[0]:.2f}", flush=True)

# 4. keepers -> crops + a group_photos-style list + Opus points in crop coordinates
OK_POSE = {"standing", "perched", "swimming", "clinging", "lying"}
GP, PO = {}, {}
for g in GROUPS:
    for i, x in enumerate(FILES[g]):
        f = (CH.get(x["title"]) or {}).get("full") or {}
        if not f.get("usable") or f.get("facing") not in ("left", "right") or f.get("pose") not in OK_POSE: continue
        im = Image.open(x["img"]); W, H = im.size; b = f["box"]; m = .08 * max(b["x1"] - b["x0"], b["y1"] - b["y0"])
        cx0, cy0, cx1, cy1 = max(0, b["x0"] - m), max(0, b["y0"] - m), min(1, b["x1"] + m), min(1, b["y1"] + m)
        if cx1 - cx0 < .05 or cy1 - cy0 < .05: continue
        crop = im.crop((int(cx0 * W), int(cy0 * H), int(cx1 * W), int(cy1 * H))); key = f"{slug(g)}-ill-{i:03d}"; path = f"{D}/crops/{key}.jpg"; crop.save(path, "JPEG", quality=90)
        tx = lambda v: (v - cx0) / (cx1 - cx0); ty = lambda v: (v - cy0) / (cy1 - cy0); hb = f["head_box"]
        GP.setdefault(g, []).append({"key": key, "sci": x["sci"], "path": path, "facing": f["facing"], "pose": f["pose"], "source": x["page"],
                                     "head_box": {"x0": tx(hb["x0"]), "y0": ty(hb["y0"]), "x1": tx(hb["x1"]), "y1": ty(hb["y1"])}})
        PO[key] = {p: {"x": tx(q["x"]), "y": ty(q["y"]), "visible": q["visible"]} for p, q in f["points"].items()}
json.dump(GP, open(f"{D}/test_group_photos.json", "w"), indent=0); json.dump(PO, open(f"{D}/test_points_opus.json", "w"))
for g in GROUPS: print(f"{g:24} {len(FILES[g]):3} plates -> {len(GP.get(g, [])):3} usable", flush=True)
