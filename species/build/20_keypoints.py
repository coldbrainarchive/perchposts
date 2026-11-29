# Run 4 of the avatar rebuild: body-part points on every photo used for the average shapes (Claude Haiku 5.5), lined up the
# same way as the outlines (Run 3), then the MEDIAN position of each point per group (robust to a few misplaced points).
# Writes species/raw/group_photos/points.json (per photo) and species/out/shape_points.json (per group).
# Needs ANTHROPIC_API_KEY (read from the Keychain by the caller, never printed or saved).
import json, os, re, time, base64, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import anthropic

SH = json.load(open("species/out/shapes.json")); KEEP = json.load(open("species/out/group_photos.json"))
BYK = {it["key"]: (g, it) for g, items in KEEP.items() for it in items}
PTS = ["beak_tip", "beak_base", "eye", "crown", "nape", "throat", "back", "breast", "belly", "wing_tip", "tail_tip", "leg_top", "foot"]
FRONT = {"Owls"}   # face-on groups: their own points, marked by Opus in 22_owls_face_on.py
FRONT_PTS = ["beak_tip", "eye_l", "eye_r", "crown", "ear_l", "ear_r", "shoulder_l", "shoulder_r", "belly", "foot_l", "foot_r", "tail_tip"]
OUTP = "species/raw/group_photos/points.json"; MASKS = "species/raw/group_masks"
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
PT = {"type": "object", "additionalProperties": False, "required": ["x", "y", "visible"],
      "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "visible": {"type": "boolean"}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": PTS, "properties": {p: PT for p in PTS}}
SYSTEM = """You mark body parts on a side-view photo of a bird, for a tool that measures bird proportions.
Give each point as fractions of the image: x from 0 (left edge) to 1 (right edge), y from 0 (top) to 1 (bottom).
beak_tip: the tip of the bill. beak_base: where the top of the bill meets the forehead. eye: the centre of the eye.
crown: the highest point of the head. nape: the back of the head where it meets the neck. throat: under the bill where the chin meets the neck.
back: the highest point of the back (not the head). breast: the most forward point of the chest. belly: the lowest point of the body, not counting legs.
wing_tip: the tip of the folded wing (the longest wing feathers). tail_tip: the end of the tail.
leg_top: where the legs come out of the body. foot: where the foot touches the perch or ground.
visible: false if that part is hidden or out of the frame (still give your best guess for x and y)."""

pts = json.load(open(OUTP)) if os.path.exists(OUTP) else {}
OPUS = "species/raw/group_photos/points_opus.json"   # Opus's second opinion (21_opus_recheck.py) wins where it has one
opus = json.load(open(OPUS)) if os.path.exists(OPUS) else {}
todo = [k for g, r in SH.items() if g not in FRONT for k in r["used"] if k not in pts and k not in opus]
print(len(todo), "photos to mark", flush=True)
client = anthropic.Anthropic(); lock = threading.Lock(); tok = [0, 0]
def mark(k):
    g, it = BYK[k]; b64 = base64.b64encode(open(it["path"], "rb").read()).decode()
    for t in range(5):
        try:
            m = client.messages.create(model="claude-haiku-5-5", max_tokens=2500, system=SYSTEM,
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}}, {"type": "text", "text": "Mark the points."}]}])
            r = json.loads(next(x.text for x in m.content if x.type == "text"))
            with lock: pts[k] = r; tok[0] += m.usage.input_tokens; tok[1] += m.usage.output_tokens
            return
        except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError): time.sleep(5 * (t + 1))
        except Exception as e: print("failed", k, e, flush=True); return
with ThreadPoolExecutor(6) as ex:
    for i, _ in enumerate(ex.map(mark, todo)):
        if i % 200 == 199:
            with lock: json.dump(pts, open(OUTP, "w"))
            print(i + 1, "marked", time.strftime("%H:%M"), flush=True)
json.dump(pts, open(OUTP, "w"))
print("marked", len(pts), f"| ~${(tok[0] * .10 + tok[1] * .50) / 1e6:.2f}", flush=True)
pts = {**pts, **opus}; print(len(opus), "photos use Opus's points", flush=True)

# ── line the points up exactly like the outlines in run 3 (head centre + body centre), then the median per group ──
HEAD = np.array([255., 95.]); REACH = 95.
def transform(k, g, it):
    n = os.path.splitext(os.path.basename(it["path"]))[0]; mp = f"{MASKS}/{n}__{slug(g)}.png"
    if not os.path.exists(mp): return None
    m = np.asarray(Image.open(mp).convert("L")) > 128; h, w = m.shape; b = it["head_box"]; right = it["facing"] == "right"
    hx, hy = (b["x0"] + b["x1"]) / 2 * w, (b["y0"] + b["y1"]) / 2 * h
    if it["facing"] == "left": m = m[:, ::-1]; hx = w - hx
    right = it["facing"] != "left"; H0 = np.array([180., 95.]) if g in FRONT else HEAD
    body = m.copy(); bx0, bx1 = sorted([(b["x0"] if right else 1 - b["x1"]) * w, (b["x1"] if right else 1 - b["x0"]) * w])
    body[int(b["y0"] * h):int(b["y1"] * h), int(bx0):int(bx1)] = False
    ys, xs = np.nonzero(body)
    if len(xs) < 200: return None
    c = np.array([xs.mean(), ys.mean()]); d = np.hypot(*(np.array([hx, hy]) - c))
    if d < 5: return None
    k_ = REACH / d
    return lambda x, y: ((((w - x * w) if not right else x * w) - hx) * k_ + H0[0], (y * h - hy) * k_ + H0[1])
out = {}
for g, r in SH.items():
    names = FRONT_PTS if g in FRONT else PTS; acc = {p: [] for p in names}
    for k in r["used"]:
        if k not in pts: continue
        f = transform(k, BYK[k][0], BYK[k][1])
        if not f: continue
        for p in names:
            q = pts[k].get(p) or {}
            if q.get("visible") and 0 <= q["x"] <= 1 and 0 <= q["y"] <= 1: acc[p].append(f(q["x"], q["y"]))
    med = {}
    for p, v in acc.items():
        if len(v) >= (1 if r.get("reference") else 2):
            a = np.array(v); m = np.median(a, 0); spread = float(np.median(np.hypot(*(a - m).T)))
            med[p] = {"x": round(float(m[0]), 1), "y": round(float(m[1]), 1), "n": len(v), "spread": round(spread, 1)}
    out[g] = med
json.dump(out, open("species/out/shape_points.json", "w"), indent=0)
print("groups with points:", len(out), flush=True)
