# Cartoon birds drawn by Claude from the photo: a side view and a top-down flying view as SVG, built from named parts so the
# game can animate them (head bob, wing flap). Usage: 16_svg_pilot.py <jobs.json: [{name, sci, photo, sticker}]> <out dir>
# Needs ANTHROPIC_API_KEY (read from the Keychain by the caller, never printed or saved).
import json, sys, base64, io, os, time
from concurrent.futures import ThreadPoolExecutor
import anthropic
from PIL import Image

JOBS = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
STYLE = """You are the illustrator for a bird game. You draw each species as a clean, flat cartoon in one consistent house style,
using the reference photo for its true shape, proportions, colours and markings. The game has 11,000 species, so every bird must
look like it belongs to the same set: same line weight, same level of detail, same lighting.

HOUSE STYLE
- Flat vector cartoon, like a modern field-guide sticker: smooth confident shapes, no photo texture, no gradients except at most
  one soft linear gradient on the body for roundness.
- Each colour area is a flat fill. Use 2-3 tones per area at most (base, a slightly darker shade, a light highlight).
- Outline: every outer edge has a 3px stroke in a darker shade of the area's own colour (never pure black unless the bird is black),
  stroke-linejoin round. Inner details (feather edges, markings) are thinner, 1.5px, or plain filled shapes.
- Proportions: true to the real bird (copy the photo), very slightly cuter: head about 10% bigger than real, everything else real.
- Keep the species' key markings exactly where they are on the real bird (look closely at the photo: e.g. a House Sparrow's grey
  is only a strip down the middle of the crown, with chestnut on the sides). Leave out tiny details nobody notices at small size.
- Plumage: if the photo's pose or light hides something (e.g. a bird facing the camera), use what you know of the species to draw
  the standard side profile.

SIDE VIEW (svg 1): viewBox="0 0 400 300". The bird stands facing RIGHT, in a clean side profile, feet resting on the line y=280,
filling about 70% of the box width (long-tailed birds may fill more). Groups, back to front, each with these exact ids:
  <g id="tail">, <g id="legs">, <g id="body"> (body and neck), <g id="wing"> (folded wing on top of the body),
  <g id="head" data-pivot="x y"> (head, including eye and beak; data-pivot = the point where the head joins the neck, for a head bob).
  Inside head: <g id="eye"> and <g id="beak">. The head must overlap the body smoothly: no gap, no notch where they join.
TOP-DOWN VIEW (svg 2): viewBox="0 0 400 400". The bird seen from directly above, flying UP the page (head at the top), wings
fully spread, tail fanned. No eyes. Groups: <g id="tail">, <g id="wing-left" data-pivot="x y">, <g id="wing-right" data-pivot="x y">
(pivot = the shoulder, where the wing joins the body), <g id="body"> (body, neck and head as one shape, drawn over the wing roots).
Wings are broad and continuous from shoulder to tip (never thin in the middle), drawn feather-by-feather only as a few
primary tips. The upper side of the bird shows: back, wing tops, crown, tail top - use the right colours for those.

Return only the JSON."""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["side_svg", "top_svg", "notes"],
          "properties": {"side_svg": {"type": "string"}, "top_svg": {"type": "string"}, "notes": {"type": "string"}}}

client = anthropic.Anthropic()
def img_block(path, px):
    im = Image.open(path); im = im.convert("RGBA")
    if im.mode == "RGBA":   # cut-outs on a light background so the model sees edges
        bg = Image.new("RGBA", im.size, (244, 241, 232, 255)); bg.alpha_composite(im); im = bg
    im = im.convert("RGB"); im.thumbnail((px, px)); b = io.BytesIO(); im.save(b, "JPEG", quality=90)
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}}

def draw(j):
    content = [{"type": "text", "text": f"Reference photo of {j['name']} ({j['sci']}):"}, img_block(j["photo"], 900)]
    if j.get("sticker"): content += [{"type": "text", "text": "The same bird cut out of the photo and turned to face right:"}, img_block(j["sticker"], 600)]
    content.append({"type": "text", "text": f"Draw the {j['name']} in the house style: the side view and the top-down flying view."})
    t0 = time.time()
    with client.beta.messages.stream(model="claude-opus-5-5", max_tokens=32000, system=STYLE, betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                                     output_config={"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA}},
                                     messages=[{"role": "user", "content": content}]) as st:
        r = st.get_final_message()
    if r.stop_reason == "refusal": return j["name"], {"error": "refusal"}
    out = json.loads(next(b.text for b in r.content if b.type == "text"))
    out["_usage"] = {"in": r.usage.input_tokens, "out": r.usage.output_tokens, "secs": round(time.time() - t0)}
    return j["name"], out

with ThreadPoolExecutor(3) as ex: res = dict(ex.map(draw, JOBS))
json.dump(res, open(OUT + "/svgs.json", "w"), indent=1)
for k, v in res.items(): print(k, v.get("_usage"), len(v.get("side_svg", "")), len(v.get("top_svg", "")), "|", (v.get("notes") or v.get("error", ""))[:100])
