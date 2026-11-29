# Shape cross-check (user, 2026-11-29): trace a bird's outline and body points from ONE chosen plate, so the drawing can be
# compared side by side with the exact plate it came from. Input: a JSON {name: {"sci", "file", "page", ...}} of picked plates.
# Same Opus check as 29_illustration_test.py (box, facing, head box, 13 points), cropped, written as a group_photos-style
# list (one "group" per bird, named after its category) + Opus points, into the test folder given as argv[2].
# Needs ANTHROPIC_API_KEY (read from the Keychain by the caller, never printed or saved).
import json, os, sys, re, time, base64, threading
import anthropic
from PIL import Image
D = "species/raw/illustrations"
SRC = open("species/build/29_illustration_test.py").read()   # the same Opus check (schemas, instructions, call) as the group test
exec(SRC[SRC.index("# 3. checks"):SRC.index("cost = [0.0]")].replace('CH = json.load(open(f"{D}/checks.json")) if os.path.exists(f"{D}/checks.json") else {}', "CH = {}"))
PICKS = json.load(open(sys.argv[1])); ROOT = sys.argv[2]
FS = json.load(open("species/out/species_shape.json")); SPN = {s["sci"]: s["name"] for s in json.load(open("species/out/species.json"))}
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
os.makedirs(f"{ROOT}/species/out", exist_ok=True); os.makedirs(f"{ROOT}/species/raw/group_photos", exist_ok=True); os.makedirs("species/raw/illustrations/refcrops", exist_ok=True)
GP, PO, OUT = {}, {}, {}
for name, x in PICKS.items():
    f, u = call("claude-opus-5-5", FSYS, FULL, x["file"], f"Species: {name} ({x['sci']}). File: {x['title']}", "medium")
    OUT[name] = f
    if not f.get("box"): print(name, "check failed", f); continue
    im = Image.open(x["file"]).convert("RGB"); W, H = im.size; b = f["box"]; m = .08 * max(b["x1"] - b["x0"], b["y1"] - b["y0"])
    cx0, cy0, cx1, cy1 = max(0, b["x0"] - m), max(0, b["y0"] - m), min(1, b["x1"] + m), min(1, b["y1"] + m)
    key = "ref-" + slug(name); path = f"species/raw/illustrations/refcrops/{key}.jpg"; im.crop((int(cx0 * W), int(cy0 * H), int(cx1 * W), int(cy1 * H))).save(path, "JPEG", quality=92)
    tx = lambda v: (v - cx0) / (cx1 - cx0); ty = lambda v: (v - cy0) / (cy1 - cy0); hb = f["head_box"]; cat = x.get("group") or FS[x["sci"]]["cat"]
    GP[cat] = [{"key": key, "sci": x["sci"], "path": path, "facing": f["facing"], "pose": f["pose"], "source": x["page"],
                "head_box": {"x0": tx(hb["x0"]), "y0": ty(hb["y0"]), "x1": tx(hb["x1"]), "y1": ty(hb["y1"])}}]
    PO[key] = {p: {"x": tx(q["x"]), "y": ty(q["y"]), "visible": q["visible"]} for p, q in f["points"].items()}
    print(f"{name:20} {cat:24} usable={f.get('usable')} facing={f.get('facing')} pose={f.get('pose')} | {f.get('reason', '')[:90]}")
json.dump(GP, open(f"{ROOT}/species/out/group_photos.json", "w"), indent=0); json.dump(PO, open(f"{ROOT}/species/raw/group_photos/points_opus.json", "w"))
json.dump(OUT, open("species/raw/illustrations/ref_checks.json", "w"), indent=0)
