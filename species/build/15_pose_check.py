# Pose check for sticker photos: Claude looks at each photo and reports which way the bird faces, whether it is side-on,
# and where its head is (for the idle animation). Usage: 15_pose_check.py <photos.json: {key: path}> <out.json>
# Needs ANTHROPIC_API_KEY (read from the Keychain by the caller, never printed or saved).
import json, sys, base64, io
from concurrent.futures import ThreadPoolExecutor
import anthropic
from PIL import Image

PHOTOS = json.load(open(sys.argv[1])); OUT = sys.argv[2]
MODEL = sys.argv[3] if len(sys.argv) > 3 else "claude-opus-5-5"; PX = int(sys.argv[4]) if len(sys.argv) > 4 else 800
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["facing", "view", "head_box", "whole_bird", "other_birds", "notes"],
  "properties": {
    "facing": {"type": "string", "enum": ["left", "right", "toward_camera", "away"]},
    "view": {"type": "string", "enum": ["side", "three_quarter", "front", "back", "flying", "other"]},
    "head_box": {"type": "object", "additionalProperties": False, "required": ["x0", "y0", "x1", "y1"],
                 "properties": {k: {"type": "number"} for k in ("x0", "y0", "x1", "y1")}},
    "whole_bird": {"type": "boolean"}, "other_birds": {"type": "boolean"}, "notes": {"type": "string"}}}
SYSTEM = """You check bird photos for a sticker-making tool. For the main bird in the photo report:
facing: which way its beak points in the picture (left / right), or toward_camera / away if it faces the viewer or turns away.
view: side (a clean side profile), three_quarter, front, back, flying, or other.
head_box: the box around the bird's head including the beak, as fractions of the image (x0, y0 = top-left corner, x1, y1 = bottom-right), 0..1 from the top-left of the image.
whole_bird: true if the whole bird (head, body, tail, feet) is in the frame. other_birds: true if another bird is visible.
notes: one short sentence about anything that would make a poor side-view sticker."""

client = anthropic.Anthropic()
def ask(item):
    key, path = item
    im = Image.open(path).convert("RGB"); im.thumbnail((PX, PX)); b = io.BytesIO(); im.save(b, "JPEG", quality=88)
    kw = dict(model=MODEL, max_tokens=2000, system=SYSTEM, output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}},
                                               {"type": "text", "text": "Check this photo."}]}])
    # Haiku has no server-side fallback; the Opus/Sonnet calls keep it
    r = client.messages.create(**kw) if "haiku" in MODEL else client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
    if r.stop_reason == "refusal": return key, {"error": "refusal"}
    out = json.loads(next(x.text for x in r.content if x.type == "text")); out["_tok"] = [r.usage.input_tokens, r.usage.output_tokens]; return key, out
with ThreadPoolExecutor(4) as ex: res = dict(ex.map(ask, PHOTOS.items()))
json.dump(res, open(OUT, "w"), indent=1)
for k, v in res.items(): print(k, "|", v.get("facing"), v.get("view"), v.get("head_box"), "|", v.get("notes", "")[:90])
