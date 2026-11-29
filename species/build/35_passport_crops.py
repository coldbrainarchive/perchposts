# Passport photos from the Gemini side views (user, 2026-11-29): head + bill + a bit of the body, like a human passport photo,
# cut from the clean cut-out (34_cutouts.py) so it sits on the passport page with no white box.
# Claude Haiku marks the head points once per image (bill tip, eye, crown, nape, throat, breast; ~$0.0003 each), then every crop
# is framed the same way: passport photo box ratio 104:132, head height ~38% of the frame, crown near the top, bill fully in.
# Writes species/raw/gen_refs/passport/<cat-slug>.png (312x396 RGBA) and head_points.json.
# Needs ANTHROPIC_API_KEY (read from the Keychain by the caller, never printed or saved).
import os, json, glob, base64, io
import numpy as np
from PIL import Image
import anthropic
SRC = "species/raw/gen_refs"; OUT = f"{SRC}/passport"; os.makedirs(OUT, exist_ok=True)
CUT = json.load(open(f"{SRC}/cut/cut.json")); PF = f"{SRC}/head_points.json"
pts = json.load(open(PF)) if os.path.exists(PF) else {}
P = ["bill_tip", "eye", "crown", "nape", "throat", "breast"]
PT = {"type": "object", "additionalProperties": False, "required": ["x", "y"], "properties": {"x": {"type": "number"}, "y": {"type": "number"}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": P + ["facing"], "properties": {**{p: PT for p in P}, "facing": {"type": "string", "enum": ["left", "right"]}}}
SYS = ("You mark points on a side-view picture of a bird. Give each point as fractions of the image: x from 0 (left) to 1 (right), "
       "y from 0 (top) to 1 (bottom). bill_tip: tip of the bill. eye: centre of the eye. crown: top of the head (top of the crest if it has one). "
       "nape: back of the head where it meets the neck. throat: under the bill where the chin meets the neck. breast: front of the chest. "
       "facing: the way the bill points.")
client = anthropic.Anthropic(); W, H = 312, 396
for p in sorted(glob.glob(f"{SRC}/*__side.png")):
    n = os.path.basename(p)[:-4]; cat = n[:-6]
    if n not in pts:
        im = Image.open(p).convert("RGB"); im.thumbnail((800, 800)); b = io.BytesIO(); im.save(b, "JPEG", quality=85)
        m = client.messages.create(model=os.environ.get("MARK_MODEL", "claude-haiku-5-5"), max_tokens=800, system=SYS, output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}}, {"type": "text", "text": "Mark the points."}]}])
        pts[n] = json.loads(next(x.text for x in m.content if x.type == "text")); json.dump(pts, open(PF, "w"), indent=0)
    q = pts[n]; ow, oh = Image.open(p).size; x0, y0, x1, y1 = CUT[n]["crop"]
    cut = Image.open(f"{SRC}/cut/{n}.png").convert("RGBA")
    xy = {k: ((q[k]["x"] * ow) - x0, (q[k]["y"] * oh) - y0) for k in P}
    if q["facing"] == "right":   # 34_cutouts already flipped this side view to face left: mirror the points to match
        cw = cut.size[0]; xy = {k: (cw - v[0], v[1]) for k, v in xy.items()}
    hh = max(abs(xy["throat"][1] - xy["crown"][1]), 8)   # head height
    if abs(xy["nape"][0] - xy["eye"][0]) > hh * 1.3:   # a nape marked far down the back (seen on puffin, loon...): put it a head-width behind the eye
        xy["nape"] = (xy["eye"][0] + hh * .9, xy["nape"][1])
    # user (2026-11-29): a little more zoomed out, the WHOLE head centred: bill tip on one side, back of the head on the other, eye in the middle
    fh = hh / .30; fw = fh * W / H
    hx0, hx1 = xy["bill_tip"][0], xy["nape"][0] + hh * .35   # the head from bill tip to just behind it
    span = hx1 - hx0
    if span * 1.3 > fw: fw = span * 1.3; fh = fw * H / W   # at least 15% of the frame either side
    left = (hx0 + hx1) / 2 - fw / 2; top = xy["crown"][1] - fh * .16   # room above for crests / the coot's shield
    box = tuple(int(round(v)) for v in (left, top, left + fw, top + fh))
    frame = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), (0, 0, 0, 0)); frame.paste(cut, (-box[0], -box[1]))
    frame.resize((W, H), Image.LANCZOS).save(f"{OUT}/{cat}.png", optimize=True)
print(len(glob.glob(f"{OUT}/*.png")), "passport crops")
