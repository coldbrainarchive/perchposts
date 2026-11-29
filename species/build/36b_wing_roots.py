# Wing roots on each top-down image (Opus, ~1 cent each): where each wing's FRONT (leading) edge and BACK (trailing) edge meet the
# body. The wing split (36_wing_split.py) cuts each wing off along the line between its two root points.
# Writes species/raw/gen_refs/wing_roots.json. Needs ANTHROPIC_API_KEY (read from the Keychain by the caller, never printed or saved).
import os, sys, json, base64, io
from PIL import Image
import anthropic
SRC = "species/raw/gen_refs/cut"; PF = "species/raw/gen_refs/wing_roots.json"
ONLY = sys.argv[1].split("|") if len(sys.argv) > 1 else None
d = json.load(open(PF)) if os.path.exists(PF) else {}
P = ["left_front", "left_back", "right_front", "right_back", "head_tip", "tail_tip"]
PT = {"type": "object", "additionalProperties": False, "required": ["x", "y"], "properties": {"x": {"type": "number"}, "y": {"type": "number"}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": P, "properties": {p: PT for p in P}}
SYS = ("This is a bird seen from directly above, flying with its wings spread, head towards the top of the picture. Mark where each wing "
       "joins the body, as fractions of the image (x 0 = left edge, 1 = right; y 0 = top, 1 = bottom): left_front = where the LEADING (front) "
       "edge of the wing on the left of the picture meets the body (the shoulder); left_back = where the TRAILING (back) edge of that wing meets "
       "the body (the armpit); right_front and right_back the same for the wing on the right of the picture. head_tip = tip of the bill, "
       "tail_tip = end of the tail. The root points sit ON the body's outline, where the wing feathers start.")
client = anthropic.Anthropic()
for f in sorted(os.listdir(SRC)):
    if not f.endswith("__top.png"): continue
    cat = f[:-9]
    if (ONLY and cat not in ONLY) or cat in d: continue
    im = Image.open(f"{SRC}/{f}").convert("RGBA"); bg = Image.new("RGB", im.size, (255, 255, 255)); bg.paste(im, (0, 0), im); bg.thumbnail((900, 900))
    b = io.BytesIO(); bg.save(b, "JPEG", quality=88)
    m = client.messages.create(model="claude-opus-5-5", max_tokens=800, system=SYS, output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}}, {"type": "text", "text": "Mark the points."}]}])
    d[cat] = json.loads(next(x.text for x in m.content if x.type == "text")); json.dump(d, open(PF, "w"), indent=0); print("ok", cat)
