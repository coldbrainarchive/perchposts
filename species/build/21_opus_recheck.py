# Second opinion with Claude Opus 5.5 on the photos we're unsure of (after Runs 2 and 4):
#   A. re-check the pose of photos Haiku threw out in the thin categories (under 10 usable photos)
#   B. re-mark the body points on photos where a point sat far from the rest of its category (odd_points.json),
#      and mark points on any photo A rescues
#   C. rebuild species/out/group_photos.json with Opus's answers taking priority; woodpeckers and swifts may also be clinging
# Writes species/raw/group_photos/pose_opus.json and points_opus.json (20_keypoints.py prefers these over Haiku's).
# Then rerun 19_average_shapes.py and 20_keypoints.py. Needs ANTHROPIC_API_KEY (read from the Keychain, never printed).
import json, os, sys, time, base64, threading
from concurrent.futures import ThreadPoolExecutor
import anthropic

D = "species/raw/group_photos"
man = json.load(open(f"{D}/manifest.json")); pose = json.load(open(f"{D}/pose.json"))
SH = json.load(open("species/out/shapes.json")); KEEP = json.load(open("species/out/group_photos.json"))
odd = json.load(open(f"{D}/odd_points.json"))
P_OUT, K_OUT = f"{D}/pose_opus.json", f"{D}/points_opus.json"
popus = json.load(open(P_OUT)) if os.path.exists(P_OUT) else {}
kopus = json.load(open(K_OUT)) if os.path.exists(K_OUT) else {}
WATER = {"Ducks", "Geese", "Swans", "Grebes", "Loons", "Cormorants & anhingas", "Auks & puffins", "Albatrosses & petrels", "Penguins", "Rails & coots", "Gulls", "Pelicans", "Boobies & gannets"}
CLING = {"Woodpeckers", "Swifts"}
LIE = {"Nightjars & frogmouths"}   # nightjars rest flat on the ground or along a branch: "lying" is their normal side pose
FRONT = {"Owls"}   # owls are drawn face-on: keep photos of a whole owl facing the camera

# same questions and answers as Run 2 (pose) and Run 4 (points)
src = open("species/build/18_group_photos.py").read()
POSE_SCHEMA = eval(src.split("SCHEMA = ", 1)[1].split("\nSYSTEM", 1)[0]); POSE_SYSTEM = eval(src.split("SYSTEM = ", 1)[1].split("\npose = ", 1)[0])
src = open("species/build/20_keypoints.py").read()
PTS = eval(src.split("PTS = ", 1)[1].split("\n", 1)[0])
PT = {"type": "object", "additionalProperties": False, "required": ["x", "y", "visible"], "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "visible": {"type": "boolean"}}}
PT_SCHEMA = {"type": "object", "additionalProperties": False, "required": PTS, "properties": {p: PT for p in PTS}}
PT_SYSTEM = eval(src.split("SYSTEM = ", 1)[1].split("\n\npts = ", 1)[0])

def ok_pose(p, group):
    if not p or "error" in p: return False
    if group in FRONT: return p["view"] == "front" and p["facing"] == "toward_camera" and p["whole_bird"] and not p["other_birds"] and p["pose"] in ("perched", "standing")
    poses = ("standing", "perched", "clinging") if group in CLING else ("standing", "perched")
    if group in LIE: poses = poses + ("lying",)
    return p["view"] == "side" and p["facing"] in ("left", "right") and not p["other_birds"] and (
        (p["pose"] in poses and p["whole_bird"]) or (p["pose"] == "swimming" and group in WATER))

client = anthropic.Anthropic(); lock = threading.Lock(); tok = [0, 0]
def ask(path, system, schema, text):
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    for t in range(6):
        try:
            m = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                model="claude-opus-5-5", max_tokens=4000, system=system,
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
                messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}}, {"type": "text", "text": text}]}])
            with lock: tok[0] += m.usage.input_tokens; tok[1] += m.usage.output_tokens
            return json.loads(next(x.text for x in m.content if x.type == "text"))
        except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError): time.sleep(6 * (t + 1))
        except Exception as e: print("failed", path, e, flush=True); return None
cost = lambda: (tok[0] * 4 + tok[1] * 20) / 1e6

# ── A. pose re-check: photos Haiku threw out in thin categories ──
used = {g: len(r["used"]) for g, r in SH.items()}
kept = {it["key"] for v in KEEP.values() for it in v}
thin = {v["group"] for v in man.values() if used.get(v["group"], 0) < 10}
todoA = [k for k, v in man.items() if v["group"] in thin and k not in kept and k in pose and os.path.exists(v["path"]) and k not in popus]
print(len(todoA), "photos to re-check (pose)", flush=True)
def doA(k):
    r = ask(man[k]["path"], POSE_SYSTEM, POSE_SCHEMA, "Check this photo.")
    if r:
        with lock: popus[k] = r
with ThreadPoolExecutor(6) as ex:
    for i, _ in enumerate(ex.map(doA, todoA)):
        if i % 50 == 49:
            with lock: json.dump(popus, open(P_OUT, "w"))
            print(i + 1, "re-checked", f"~${cost():.2f}", time.strftime("%H:%M"), flush=True)
json.dump(popus, open(P_OUT, "w"))
rescued = [k for k, p in popus.items() if ok_pose(p, man[k]["group"])]
print("pose re-check done:", len(rescued), "photos rescued", f"~${cost():.2f}", flush=True)

# ── B. points: odd photos + rescued photos ──
todoB = [k for k in dict.fromkeys(odd + rescued) if k not in kopus and man[k]["group"] not in FRONT]
print(len(todoB), "photos to re-mark (points)", flush=True)
def doB(k):
    r = ask(man[k]["path"], PT_SYSTEM, PT_SCHEMA, "Mark the points.")
    if r:
        with lock: kopus[k] = r
with ThreadPoolExecutor(6) as ex:
    for i, _ in enumerate(ex.map(doB, todoB)):
        if i % 50 == 49:
            with lock: json.dump(kopus, open(K_OUT, "w"))
            print(i + 1, "re-marked", f"~${cost():.2f}", time.strftime("%H:%M"), flush=True)
json.dump(kopus, open(K_OUT, "w"))
print("points done", f"~${cost():.2f}", flush=True)

# ── C. rebuild the kept list: Opus's pose answer wins where it has one ──
keep = {}
for k, v in man.items():
    p = popus.get(k) or pose.get(k)
    if ok_pose(p, v["group"]):
        keep.setdefault(v["group"], []).append({"key": k, "sci": v["sci"], "path": v["path"], "facing": "front" if v["group"] in FRONT else p["facing"], "head_box": p["head_box"], "pose": p["pose"]})
json.dump(keep, open("species/out/group_photos.json", "w"), indent=0)
print("kept", sum(len(x) for x in keep.values()), "photos in", len(keep), "groups; fewest:", sorted(((len(x), g) for g, x in keep.items()))[:10], flush=True)
print(f"total ~${cost():.2f}", flush=True)
