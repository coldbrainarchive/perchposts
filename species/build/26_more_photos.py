# More photos for a category that has too few usable ones (Run 2 only took the 60 best-known species' main photos):
#   A. add the main photo + up to 2 other article photos of EVERY species in the category not yet a candidate
#   B. download the 500px previews (same gentle Wikimedia fetch as Run 2)
#   C. Opus pose check on the new photos -> pose_opus.json
#   D. photos that now pass the keep rule (21_opus_recheck.py) go on the Opus points list (odd_points.json)
# Then run 21_opus_recheck.py (marks their points, rebuilds the kept list), 19, 20, 23.
# Usage: 26_more_photos.py "Nightjars & frogmouths" [...]. Needs ANTHROPIC_API_KEY (from the Keychain, never printed).
import json, os, re, io, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

GROUPS = sys.argv[1:]; D = "species/raw/group_photos"; MAN = f"{D}/manifest.json"
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
man = json.load(open(MAN)); GR = json.load(open("species/out/shape_groups.json")); HR = json.load(open("species/raw/hero/results.json"))
src = open("species/build/18_group_photos.py").read()
ns = {"UA": eval(src.split("UA = ", 1)[1].split("\n", 1)[0])}; exec("import time, hashlib, urllib.request, urllib.parse, urllib.error\n" + src.split("# ── B.", 1)[1].split("# ── C.", 1)[0].split("\n", 1)[1], ns)
url_for, fetch = ns["url_for"], ns["fetch"]
rc = {}; exec(open("species/build/21_opus_recheck.py").read().split("# ── A.", 1)[0], rc)
popus, ask, ok_pose, cost = rc["popus"], rc["ask"], rc["ok_pose"], rc["cost"]

have = {(v["sci"], v["file"]) for v in man.values()}; added = 0
for sci, g in GR.items():
    if g not in GROUPS: continue
    r = HR.get(sci) or {}; files = ([r["main"]["file"]] + r["main"].get("alts", [])[:2]) if r.get("main") else []
    for i, f in enumerate(files):
        if (sci, f) in have: continue
        key = f"{slug(g)[:20]}-{len(man):05d}"; have.add((sci, f)); added += 1
        man[key] = {"group": g, "sci": sci, "file": f, "w": r["main"].get("w") if i == 0 else None, "path": f"{D}/{slug(g)}/{slug(sci)}__x{i}.jpg"}
json.dump(man, open(MAN, "w")); print(added, "photos added", flush=True)

def get_one(k):
    v = man[k]; os.makedirs(os.path.dirname(v["path"]), exist_ok=True)
    data = fetch(url_for(v["file"], v["w"])) or fetch(url_for(v["file"], v["w"], thumb=False))
    if data:
        try: im = Image.open(io.BytesIO(data)).convert("RGB"); im.thumbnail((500, 500)); im.save(v["path"], "JPEG", quality=86)
        except Exception: v["failed"] = "not an image"
    else: v["failed"] = "download"
    time.sleep(1.0)
todo = [k for k, v in man.items() if v["group"] in GROUPS and not os.path.exists(v["path"]) and not v.get("failed")]
with ThreadPoolExecutor(3) as ex: list(ex.map(get_one, todo))
json.dump(man, open(MAN, "w")); print("downloaded", len(todo), "| failed", sum(1 for k in todo if man[k].get("failed")), flush=True)

lock = threading.Lock(); ks = [k for k, v in man.items() if v["group"] in GROUPS and os.path.exists(v["path"])]
def check(k):
    r = ask(man[k]["path"], rc["POSE_SYSTEM"], rc["POSE_SCHEMA"], "Check this photo.")
    if r:
        with lock: popus[k] = r
with ThreadPoolExecutor(6) as ex: list(ex.map(check, [k for k in ks if k not in popus]))
json.dump(popus, open(f"{D}/pose_opus.json", "w"))
keep = [k for k in ks if ok_pose(popus.get(k), man[k]["group"])]
odd = json.load(open(f"{D}/odd_points.json")); json.dump(odd + [k for k in keep if k not in odd], open(f"{D}/odd_points.json", "w"))
print(len(ks), "photos checked,", len(keep), "usable", f"~${cost():.2f}", flush=True)
