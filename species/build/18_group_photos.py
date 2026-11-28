# Run 2 of the avatar rebuild: for every shape group, collect photos and keep only clean side-on ones.
#   A. pick candidates: each species' main photo (best-known species first, up to 60 per group); small groups also use the
#      other photos in their articles and the female photo
#   B. download a 500px preview of each (gently, through Wikimedia's thumbnails, with our contact in the User-Agent)
#   C. pose check with Claude Haiku 5.5 through the Batch API (half price): facing, view, pose, whole bird, other birds, head box
#   D. keep side-on photos of one whole standing/perched bird (swimming is fine for waterbirds) -> species/out/group_photos.json
# Resumable: each step skips what's done. Needs ANTHROPIC_API_KEY for step C (read from the Keychain by the caller, never printed).
import json, os, re, time, hashlib, base64, io, subprocess, urllib.request, urllib.parse, urllib.error
import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request
from PIL import Image

UA = {"User-Agent": "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"}
DIR = "species/raw/group_photos"; os.makedirs(DIR, exist_ok=True); MAN = f"{DIR}/manifest.json"; POSE = f"{DIR}/pose.json"
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
SP = {s["sci"]: s for s in json.load(open("species/out/species.json"))}
GR = json.load(open("species/out/shape_groups.json")); HR = json.load(open("species/raw/hero/results.json"))
WATER = {"Ducks", "Geese", "Swans", "Grebes", "Loons", "Cormorants & anhingas", "Auks & puffins", "Albatrosses & petrels", "Penguins", "Rails & coots", "Gulls", "Pelicans", "Boobies & gannets"}

# ── A. candidates ──
man = json.load(open(MAN)) if os.path.exists(MAN) else {}
if not man:
    by = {}
    for sci, g in GR.items(): by.setdefault(g, []).append(sci)
    for g, lst in by.items():
        lst.sort(key=lambda s: -(SP[s].get("sightings") or 0)); small = len(lst) < 30
        for sci in lst[:60]:
            r = HR.get(sci) or {}; files = []
            if r.get("main"): files.append((r["main"]["file"], r["main"].get("w")))
            if small:
                for k in ("main", "female"):
                    if r.get(k): files += [(f, None) for f in r[k].get("alts", [])[:2]]
                if r.get("female"): files.append((r["female"]["file"], r["female"].get("w")))
            seen = set()
            for i, (f, w) in enumerate(files):
                if f in seen: continue
                seen.add(f); key = f"{slug(g)[:20]}-{len(man):05d}"
                man[key] = {"group": g, "sci": sci, "file": f, "w": w, "path": f"{DIR}/{slug(g)}/{slug(sci)}__{i}.jpg"}
    json.dump(man, open(MAN, "w"))
print(len(man), "candidate photos in", len({v['group'] for v in man.values()}), "groups", flush=True)

# ── B. downloads (wait for the colour job so the two don't trip Wikimedia's limit together) ──
def url_for(f, w, thumb=True):
    n = f.replace(" ", "_"); h = hashlib.md5(n.encode()).hexdigest(); q = urllib.parse.quote(n)
    if thumb and (w is None or w > 500): return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/500px-{q}" + (".jpg" if n.lower().endswith((".tif", ".tiff")) else "")
    return f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}"
def fetch(url):
    wait = 2
    for t in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(max(wait, float(e.headers.get("Retry-After") or 1))); wait = min(wait * 2, 300); continue
            if e.code in (400, 404, 500): return None
            time.sleep(4 * (t + 1))
        except Exception: time.sleep(4 * (t + 1))
    return None
# ── C. pose check with Haiku through the Batch API ──
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["facing", "view", "pose", "whole_bird", "other_birds", "head_box"],
  "properties": {"facing": {"type": "string", "enum": ["left", "right", "toward_camera", "away"]},
    "view": {"type": "string", "enum": ["side", "three_quarter", "front", "back", "flying", "other"]},
    "pose": {"type": "string", "enum": ["standing", "perched", "swimming", "flying", "clinging", "lying", "other"]},
    "whole_bird": {"type": "boolean"}, "other_birds": {"type": "boolean"},
    "head_box": {"type": "object", "additionalProperties": False, "required": ["x0", "y0", "x1", "y1"], "properties": {k: {"type": "number"} for k in ("x0", "y0", "x1", "y1")}}}}
SYSTEM = """You check bird photos for a tool that traces bird outlines. For the main bird in the photo report:
facing: which way its beak points in the picture (left / right), or toward_camera / away.
view: side (a clean side profile), three_quarter, front, back, flying, or other.
pose: standing, perched, swimming, flying, clinging (to a trunk or wall), lying, or other.
whole_bird: true only if head, body, tail and feet are all visible in the frame. other_birds: true if another bird is visible.
head_box: the box around the bird's head including the beak, as fractions of the image (x0, y0 top-left; x1, y1 bottom-right), 0..1."""
pose = json.load(open(POSE)) if os.path.exists(POSE) else {}
todo = [k for k, v in man.items() if os.path.exists(v["path"]) and k not in pose]
client = anthropic.Anthropic()
def req(k):
    b64 = base64.b64encode(open(man[k]["path"], "rb").read()).decode()
    return Request(custom_id=k, params=MessageCreateParamsNonStreaming(model="claude-haiku-5-5", max_tokens=1500, system=SYSTEM,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}}, {"type": "text", "text": "Check this photo."}]}]))
from concurrent.futures import ThreadPoolExecutor
plock = __import__("threading").Lock()
def check_now(k):
    b64 = base64.b64encode(open(man[k]["path"], "rb").read()).decode()
    for t in range(5):
        try:
            m = client.messages.create(model="claude-haiku-5-5", max_tokens=1500, system=SYSTEM, output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}}, {"type": "text", "text": "Check this photo."}]}])
            res = json.loads(next(x.text for x in m.content if x.type == "text")); res["_tok"] = [m.usage.input_tokens, m.usage.output_tokens]
            with plock: pose[k] = res
            return
        except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError): time.sleep(5 * (t + 1))
        except Exception as e: print("check failed", k, e, flush=True); return
pool = ThreadPoolExecutor(4)
for k, v in man.items():
    if os.path.exists(v["path"]) and k not in pose: pool.submit(check_now, k)   # photos already on disk from an earlier run
done = 0; dlock = __import__("threading").Lock()
def get_one(key):
    global done
    v = man[key]; os.makedirs(os.path.dirname(v["path"]), exist_ok=True)
    data = fetch(url_for(v["file"], v["w"])) or fetch(url_for(v["file"], v["w"], thumb=False))   # small originals have no 500px thumb
    if data:
        try:
            im = Image.open(io.BytesIO(data)).convert("RGB"); im.thumbnail((500, 500)); im.save(v["path"], "JPEG", quality=86); pool.submit(check_now, key)
        except Exception: v["failed"] = "not an image"
    else: v["failed"] = "download"
    time.sleep(1.0)
    with dlock:
        done += 1
        if done % 100 == 0:
            json.dump(man, open(MAN, "w"))
            with plock: json.dump(pose, open(POSE, "w")); n = len(pose)
            print(done, "downloaded,", n, "checked", time.strftime("%H:%M"), flush=True)
with ThreadPoolExecutor(3) as dl:   # three downloads at a time
    list(dl.map(get_one, [k for k, v in man.items() if not os.path.exists(v["path"]) and not v.get("failed")]))
json.dump(man, open(MAN, "w")); print("downloads done; finishing the checks", flush=True)
pool.shutdown(wait=True); json.dump(pose, open(POSE, "w"))
tin = sum(p.get("_tok", [0, 0])[0] for p in pose.values()); tout = sum(p.get("_tok", [0, 0])[1] for p in pose.values())
print("checked", len(pose), f"| tokens {tin} in / {tout} out ~${(tin * .10 + tout * .50) / 1e6:.2f}", flush=True)
# anything still unchecked goes through one batch (fallback)
todo = [k for k, v in man.items() if os.path.exists(v["path"]) and k not in pose]

CH = 1500   # ~75 MB per batch, well under the 256 MB limit
for i in range(0, len(todo), CH):
    part = todo[i:i + CH]; b = client.messages.batches.create(requests=[req(k) for k in part]); print("batch", b.id, len(part), "photos", flush=True)
    while True:
        b = client.messages.batches.retrieve(b.id)
        if b.processing_status == "ended": break
        time.sleep(60)
    tin = tout = 0
    for r in client.messages.batches.results(b.id):
        if r.result.type != "succeeded": pose[r.custom_id] = {"error": r.result.type}; continue
        m = r.result.message; tin += m.usage.input_tokens; tout += m.usage.output_tokens
        try: pose[r.custom_id] = json.loads(next(x.text for x in m.content if x.type == "text"))
        except Exception: pose[r.custom_id] = {"error": "bad json"}
    json.dump(pose, open(POSE, "w")); print("batch done:", b.request_counts.succeeded, "ok,", b.request_counts.errored, "errors | tokens", tin, tout, f"~${(tin * .05 + tout * .25) / 1e6:.2f}", flush=True)

# ── D. keep the clean side-on photos ──
keep = {}
for k, v in man.items():
    p = pose.get(k) or {}
    if "error" in p or not p: continue
    ok = p["view"] == "side" and p["facing"] in ("left", "right") and not p["other_birds"] and (
         (p["pose"] in ("standing", "perched") and p["whole_bird"]) or (p["pose"] == "swimming" and v["group"] in WATER))
    if ok: keep.setdefault(v["group"], []).append({"key": k, "sci": v["sci"], "path": v["path"], "facing": p["facing"], "head_box": p["head_box"], "pose": p["pose"]})
json.dump(keep, open("species/out/group_photos.json", "w"), indent=0)
print("kept", sum(len(x) for x in keep.values()), "photos in", len(keep), "groups; fewest:",
      sorted(((len(x), g) for g, x in keep.items()))[:8], flush=True)
print("done", flush=True)
