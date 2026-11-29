# Colour-sheet pilot: the 30 stress-test birds, each photo read by three Claude models, which return the bird's colours
# per body part (the exact fields the avatar drawing code uses), its markings, whether the sexes look alike, and which
# sex the photo shows. Writes species/raw/pilot/<model>.json + usage, for the comparison page.
# Needs ANTHROPIC_API_KEY in the environment (read from the Keychain by the caller, never printed or saved).
import json, os, re, sys, time, base64, hashlib, io, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import anthropic
from PIL import Image

UA = {"User-Agent": "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"}
OUT = "species/raw/pilot"; os.makedirs(OUT + "/img", exist_ok=True)
NAMES = json.loads(sys.argv[1])          # [[name, sci], ...] from the stress-test page
MODELS = json.loads(sys.argv[2]) if len(sys.argv) > 2 else ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]
TAG = sys.argv[3] if len(sys.argv) > 3 else ""
EXAMPLES = sys.argv[4] if len(sys.argv) > 4 else ""
R = json.load(open("species/raw/hero/results.json")); C = json.load(open("species/raw/hero/colours.json"))
SP = {s["sci"]: s for s in json.load(open("species/out/species.json"))}

PARTS = ["crown", "face", "throat", "neck", "back", "breast", "belly", "wing", "cov", "prim", "tail", "beak", "legs", "eye"]
MARKS = ["stripe", "mask", "chinstrap", "cheek", "ear", "brow", "bib", "ring", "gorget", "crest", "speculum", "wingbar", "barring",
         "streaks", "scallop", "checker", "rumpband", "primaries", "blackflight", "eyeskin", "beaktip", "lowerbill", "vent", "gullspot", "hackles", "disk", "plumes"]
HEX = {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"}
FEATS = ["crest_spike", "crest_shaggy", "crest_fan", "crest_curved", "crown_bristles", "topknot", "ear_tufts", "nape_plumes",
         "comb", "wattle", "snood", "helmet", "casque", "bill_knob", "bill_bands", "pouch", "throat_sac", "ruff",
         "train", "long_tail", "lyre_tail", "back_plumes", "flank_plumes"]
SCHEMA = {"type": "object", "additionalProperties": False,
  "required": ["photo_sex", "sexes_alike", "sexes_evidence", "colours", "marks", "features", "notes"],
  "properties": {
    "photo_sex": {"type": "string", "enum": ["male", "female", "unknown"]},
    "sexes_alike": {"type": "string", "enum": ["alike", "different", "unclear"]},
    "sexes_evidence": {"type": "string"},
    "colours": {"type": "object", "additionalProperties": False, "required": PARTS, "properties": {p: HEX for p in PARTS}},
    "marks": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["mark", "colour"],
              "properties": {"mark": {"type": "string", "enum": MARKS}, "colour": HEX}}},
    "features": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["feature", "size", "colour", "colour2"],
              "properties": {"feature": {"type": "string", "enum": FEATS}, "size": {"type": "string", "enum": ["small", "medium", "large"]}, "colour": HEX, "colour2": HEX}}},
    "notes": {"type": "string"}}}

SYSTEM = """You fill in colour sheets for a bird-drawing program. You are shown one photo of a bird species, the species name, \
a short description from its Wikipedia article, and colours that were measured from the bird in this photo (background removed).

Give the colour of each body part as it looks in THIS photo, as a hex colour:
crown (top of head), face (around the eye), throat, neck (side/back of neck), back (mantle), breast, belly (and flanks),
wing (folded wing / main wing colour), cov (wing coverts if different from the wing, else the wing colour), prim (primary flight
feathers, the wing tips), tail, beak (main bill colour), legs (legs and feet; if hidden, the usual colour for this species), eye (iris).
Paint the species as a field guide shows a typical adult: its characteristic colours, not the lighting of this one photo.
Use the photo to see this species' real plumage, but if the pose, light, shadow, wet feathers or a display hides or distorts a
part (for example a turkey displaying head-on, a bird in deep shade, a back-lit bird), give that part's colour as the species
normally looks. Clean, clear colours like a field-guide painting, never muddy or grey from shadow. The measured colours are a
guide to the overall palette only.
Keep it simple and iconic: the few colours people picture for this species, strong and clean. Neighbouring parts that look
about the same get the SAME hex (do not invent slight shade differences between crown, face, neck and back).

Markings: list only clear, distinctive markings from this list, each with its colour: stripe (eye stripe), mask (dark face mask),
chinstrap, cheek (cheek patch), ear (ear patch), brow (eyebrow stripe), bib (throat bib), ring (neck ring/collar), gorget
(iridescent throat), crest, speculum (coloured wing patch, ducks), wingbar, barring (fine bars), streaks, scallop (scaled pattern),
checker, rumpband, primaries (dark wing tips), blackflight (black flight feathers), eyeskin (a LARGE patch of bare coloured face skin, like a turkey, vulture,
cassowary or ibis face; never a thin eye ring or eyelid), beaktip
(different-coloured bill tip), lowerbill (different-coloured lower bill), vent (coloured undertail), gullspot (red bill spot),
hackles (shaggy neck feathers), disk (owl facial disk), plumes (long display plumes). Only list a marking a field guide would point out for this
species; a colour boundary is not a marking. "ring" means a distinct contrasting collar (like a male Mallard's white neck ring),
never just where two colours meet. Thin eye rings, eyelids and tiny spots are too small for the drawing: leave them
out. Fewer is better than wrong.

Features: the bird's signature body parts beyond its basic shape, the things a child drawing this species would not leave out.
Pick only from this list, only ones this species (and the sex in the photo) really has and that are clearly visible on a typical
adult, with a size (small/medium/large, compared with the bird's head or tail) and colour (colour2 = a second colour, e.g. tips,
eyespots or bands; repeat colour if none):
crest_spike (one pointed crest swept back: cardinal, Blue Jay, waxwing); crest_shaggy (ragged tufted crest at the back of the head:
kingfisher, merganser); crest_fan (upright fan of thin bare shafts with tufted tips: peafowl, Victoria crowned pigeon; colour2 = tips);
crest_curved (broad feathers rising and curving forward: cockatoo, hoopoe, colour2 = tips); crown_bristles (dense spray of fine stiff
bristles: crowned cranes); topknot (single drooping plume from the forehead: California quail); ear_tufts (feather "horns": eared
owls, horned grebe); nape_plumes (long thin plumes trailing from the back of the head: herons, egrets in breeding plumage);
comb (fleshy comb on the head: junglefowl); wattle (fleshy lobe hanging from the throat or bill base: junglefowl, turkey, cassowary);
snood (fleshy strand hanging over the bill: turkey); helmet (hard casque on top of the HEAD: cassowary, guineafowl); casque (horn on
top of the BILL: hornbills); bill_knob (knob at the base of the bill: Mute Swan, curassows); bill_bands (bill clearly in different
coloured sections: toucans, puffins; colour = middle section, colour2 = tip section); pouch (big throat pouch under the bill:
pelicans; colour = the pouch); throat_sac (inflatable coloured throat sac: male frigatebird, sage-grouse); ruff (frill or ruff of
feathers round the head or neck: Ruff, great crested grebe); train (huge train of feathers far past the tail: male peafowl;
colour2 = eyespots); long_tail (central tail feathers far longer than the body: quetzal, pheasant, golden pheasant);
lyre_tail (lyre-shaped outer tail feathers: lyrebird); back_plumes (lacy plumes draping from the back over the tail: egrets);
flank_plumes (cascading plumes from the flanks: birds-of-paradise). Most species have none: an empty list is normal.
Head features (crests, crest_fan, ear_tufts...) are on the HEAD only: a tail fanned in display is not a feature. Tail streamers of
terns, swallows and similar are already drawn: not long_tail. Do not list a crest unless the species is known for one. A normal tail is not long_tail; a normal bill is not bill_bands.

photo_sex: which sex the photo shows, from plumage and the photo's caption/file name. sexes_alike: do adult males and females of
this species look alike (alike), clearly differently coloured or patterned (different), or you can't tell (unclear). Base it on
the article text and what you know; sexes_evidence: one short sentence. notes: anything the artist should know, one sentence."""
if EXAMPLES: SYSTEM += "\n\nExamples of finished colour sheets for other species, in the style wanted (field-guide colours, few markings):\n" + EXAMPLES

def article(title):
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "prop": "extracts",
          "explaintext": 1, "redirects": 1, "titles": title})
    try: t = (json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))["query"]["pages"][0].get("extract") or "")
    except Exception: return ""
    m = re.search(r"\n=+ ?(Description|Appearance|Identification)[^\n]*=+\n(.{0,3500})", t, re.S)
    return (t[:500] + "\n...\n" + (m.group(2)[:1800] if m else t[500:1500])).strip()

def photo(f, w):
    n = f.replace(" ", "_"); h = hashlib.md5(n.encode()).hexdigest(); q = urllib.parse.quote(n)
    url = f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/500px-{q}" + (".jpg" if n.lower().endswith((".tif", ".tiff")) else "") if (w or 0) > 500 \
        else f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}"
    path = f"{OUT}/img/{h[:12]}.jpg"
    if not os.path.exists(path):
        for t in range(5):
            try:
                data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
                im = Image.open(io.BytesIO(data)).convert("RGB"); im.thumbnail((500, 500)); im.save(path, "JPEG", quality=88); break
            except urllib.error.HTTPError as e:
                if e.code != 429: return None
                time.sleep(max(3, float(e.headers.get("Retry-After") or 1)) * (t + 1))
        time.sleep(1.2)
    return path if os.path.exists(path) else None

# jobs: each bird's main photo, and its female photo if it has its own
jobs = []
for name, sci in NAMES:
    r = R.get(sci)
    if not r or not r.get("main"): print("no photo picked:", name, sci, flush=True); continue
    text = article(r.get("wiki") or sci); time.sleep(.4)
    for k in ("main", "female"):
        m = r.get(k)
        if not m: continue
        c = C.get(sci, {}).get(k); m = c if c and c.get("file") else m
        p = photo(m["file"], m.get("w"))
        if p: jobs.append({"name": name, "sci": sci, "k": k, "img": p, "file": m["file"], "text": text, "measured": (m.get("colours") or [])})
print(len(jobs), "photos ready", flush=True)

client = anthropic.Anthropic()
def ask(model, j):
    b64 = base64.b64encode(open(j["img"], "rb").read()).decode()
    meas = ", ".join(f"{h} ({round(s * 100)}%)" for h, s in j["measured"]) or "none"
    content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}},
               {"type": "text", "text": f"Species: {j['name']} ({j['sci']})\nPhoto file name: {j['file']}\nMeasured colours of the bird in this photo: {meas}\n\nFrom the Wikipedia article:\n{j['text']}"}]
    kw = dict(model=model, max_tokens=4000, system=SYSTEM, messages=[{"role": "user", "content": content}],
              output_config={"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA}})
    t0 = time.time()
    for t in range(4):
        try:
            if model == "claude-haiku-5-5": resp = client.messages.create(**kw)        # Haiku has no server-side fallback
            else: resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
            break
        except anthropic.RateLimitError: time.sleep(10 * (t + 1))
        except anthropic.APIStatusError as e:
            if e.status_code >= 500: time.sleep(5 * (t + 1)); continue
            return {"error": f"{e.status_code} {str(e)[:200]}"}
        except anthropic.APIConnectionError: time.sleep(5 * (t + 1))
    else: return {"error": "gave up"}
    if resp.stop_reason == "refusal": return {"error": "refusal"}
    txt = next((b.text for b in resp.content if b.type == "text"), "")
    try: out = json.loads(txt)
    except Exception: return {"error": "bad json", "raw": txt[:300]}
    # a neck ring is only kept when the article itself mentions a ring / collar / neck band
    if not re.search(r"neck[- ]?ring|ring[- ]?neck|\bcollar|neck[- ]?band|ringed neck|ring (round|around) the neck", j["text"], re.I): out["marks"] = [m for m in out["marks"] if m["mark"] != "ring"]
    u = resp.usage
    out["_usage"] = {"in": u.input_tokens, "out": u.output_tokens, "secs": round(time.time() - t0, 1), "model": resp.model}
    return out

for model in MODELS:
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(lambda j: ask(model, j), jobs))
    out = [{**{k: j[k] for k in ("name", "sci", "k", "img", "file", "measured")}, "sheet": r} for j, r in zip(jobs, res)]
    json.dump(out, open(f"{OUT}/{model}{TAG}.json", "w"), indent=1)
    ok = [r for r in res if "error" not in r]; ti = sum(r["_usage"]["in"] for r in ok); to = sum(r["_usage"]["out"] for r in ok)
    print(model, "|", len(ok), "/", len(res), "ok |", ti, "in /", to, "out tokens |", [r["error"] for r in res if "error" in r][:3], flush=True)
