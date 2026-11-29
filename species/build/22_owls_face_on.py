# Owls are drawn FACE-ON (they nearly always sit facing the camera, so side-on owl photos barely exist).
#   A. add the main photo of every owl species not yet in the Run 2 candidates (Run 2 took the best-known 60)
#   B. download the 500px previews (same gentle Wikimedia fetch as Run 2)
#   C. Opus pose check on the new photos (same questions as Run 2) -> pose_opus.json
#   D. Opus marks face-on points on every owl photo that passes the face-on rule (21_opus_recheck.py) -> points_opus.json
# Then rerun 21_opus_recheck.py (rebuilds the kept list), 19_average_shapes.py and 20_keypoints.py.
# Needs ANTHROPIC_API_KEY (read from the Keychain by the caller, never printed).
import json, os, re, io, time, threading
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

D = "species/raw/group_photos"; MAN = f"{D}/manifest.json"
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
man = json.load(open(MAN)); GR = json.load(open("species/out/shape_groups.json")); HR = json.load(open("species/raw/hero/results.json"))

# reuse Run 2's download helpers and the re-check's Opus helpers without running those scripts
src = open("species/build/18_group_photos.py").read()
ns = {"UA": eval(src.split("UA = ", 1)[1].split("\n", 1)[0])}; exec("import time, hashlib, urllib.request, urllib.parse, urllib.error\n" + src.split("# ── B.", 1)[1].split("# ── C.", 1)[0].split("\n", 1)[1], ns)
url_for, fetch = ns["url_for"], ns["fetch"]
src = open("species/build/21_opus_recheck.py").read()
rc = {}; exec(src.split("# ── A.", 1)[0], rc)   # loads files, schemas, ok_pose, ask(), cost()
popus, kopus, ask, ok_pose, cost = rc["popus"], rc["kopus"], rc["ask"], rc["ok_pose"], rc["cost"]
POSE_SYSTEM, POSE_SCHEMA = rc["POSE_SYSTEM"], rc["POSE_SCHEMA"]

# ── A. candidates ──
have = {v["sci"] for v in man.values() if v["group"] == "Owls"}
added = 0
for sci, g in GR.items():
    if g != "Owls" or sci in have: continue
    r = HR.get(sci) or {}
    if not r.get("main"): continue
    key = f"{slug(g)[:20]}-{len(man):05d}"
    man[key] = {"group": g, "sci": sci, "file": r["main"]["file"], "w": r["main"].get("w"), "path": f"{D}/{slug(g)}/{slug(sci)}__0.jpg"}; added += 1
json.dump(man, open(MAN, "w")); print(added, "owl species added", flush=True)

# ── B. downloads ──
def get_one(k):
    v = man[k]; os.makedirs(os.path.dirname(v["path"]), exist_ok=True)
    data = fetch(url_for(v["file"], v["w"])) or fetch(url_for(v["file"], v["w"], thumb=False))
    if data:
        try: im = Image.open(io.BytesIO(data)).convert("RGB"); im.thumbnail((500, 500)); im.save(v["path"], "JPEG", quality=86)
        except Exception: v["failed"] = "not an image"
    else: v["failed"] = "download"
    time.sleep(1.0)
todo = [k for k, v in man.items() if v["group"] == "Owls" and not os.path.exists(v["path"]) and not v.get("failed")]
with ThreadPoolExecutor(3) as ex: list(ex.map(get_one, todo))
json.dump(man, open(MAN, "w")); print("downloaded", len(todo), "| failed", sum(1 for k in todo if man[k].get("failed")), flush=True)

# ── C. pose check (Opus) on owl photos it hasn't seen ──
lock = threading.Lock()
owls = [k for k, v in man.items() if v["group"] == "Owls" and os.path.exists(v["path"])]
def doC(k):
    r = ask(man[k]["path"], POSE_SYSTEM, POSE_SCHEMA, "Check this photo.")
    if r:
        with lock: popus[k] = r
with ThreadPoolExecutor(6) as ex: list(ex.map(doC, [k for k in owls if k not in popus]))
json.dump(popus, open(f"{D}/pose_opus.json", "w"))
keep = [k for k in owls if ok_pose(popus.get(k), "Owls")]
print(len(owls), "owl photos checked,", len(keep), "face-on whole owls", f"~${cost():.2f}", flush=True)

# ── D. face-on points (Opus) ──
FP = ["beak_tip", "eye_l", "eye_r", "crown", "ear_l", "ear_r", "shoulder_l", "shoulder_r", "belly", "foot_l", "foot_r", "tail_tip"]
PT = {"type": "object", "additionalProperties": False, "required": ["x", "y", "visible"], "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "visible": {"type": "boolean"}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": FP, "properties": {p: PT for p in FP}}
SYSTEM = """You mark body parts on a photo of an owl facing the camera, for a tool that measures owl proportions.
Give each point as fractions of the image: x from 0 (left edge) to 1 (right edge), y from 0 (top) to 1 (bottom).
"_l" means the side on the LEFT of the picture, "_r" the side on the RIGHT of the picture (not the owl's own left/right).
beak_tip: the tip of the bill. eye_l, eye_r: the centre of each eye. crown: the top middle of the head.
ear_l, ear_r: the tip of each ear tuft; if the owl has no ear tufts, the top corner of the head on that side.
shoulder_l, shoulder_r: the widest point of the body on each side (the edge of the folded wing).
belly: the lowest middle point of the body, not counting legs or tail. foot_l, foot_r: where each foot grips the perch or ground.
tail_tip: the end of the tail if it shows below the body.
visible: false if that part is hidden or out of the frame (still give your best guess for x and y)."""
def doD(k):
    r = ask(man[k]["path"], SYSTEM, SCHEMA, "Mark the points.")
    if r:
        with lock: kopus[k] = r
with ThreadPoolExecutor(6) as ex: list(ex.map(doD, [k for k in keep if k not in kopus]))
json.dump(kopus, open(f"{D}/points_opus.json", "w"))
print("owl points marked", f"| total ~${cost():.2f}", flush=True)
