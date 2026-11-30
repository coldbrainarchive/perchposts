# Gemini reference images, one bird per drawing category (user, 2026-11-29): Nano Banana 2 Lite for both views.
#   side = standing, exact side profile facing left, wings folded, legs and feet showing (style example: the user's gen-mallard)
#   top  = seen from directly above, flying, both wings fully spread
# The bird's real photo is sent along so colours and markings stay true. Pure white background asked for (a light grey one is
# fine: the cut-out handles it). Input: JSON list [{cat, name, sci, photo}]. Skips images that already exist.
# Writes species/raw/gen_refs/<cat-slug>__{side,top}.png and species/raw/gen_refs/meta.json (which bird, usage).
# Needs GEMINI_API_KEY (read from the Keychain by the caller: service perchposts-gemini, account api; never printed or saved).
import json, os, re, sys, base64, time, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = "species/raw/gen_refs"; os.makedirs(OUT, exist_ok=True)
KEY = os.environ["GEMINI_API_KEY"]; MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite-image")
BIRDS = json.load(open(sys.argv[1])); STYLE = "species/raw/user_refs/gen-mallard.png"
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
WHITE = ("The background must be pure flat white (#FFFFFF) everywhere except the bird: no ground, no floor, no shadow, no perch, "
         "no branch, no grass, no water, no props, no text, no border.")
PROMPT = {
  "side": "Create a realistic, photo-quality image of this exact species, a {name} ({sci}), as an adult: standing on its feet, full body in "
          "exact side profile facing left, wings folded, both legs and feet visible, the whole bird in frame including the bill and the tail tip. "
          "Use the first image only to get the species' true colours, markings and proportions right. Match the clean look of the second "
          "image. " + WHITE,
  "top":  "Create a realistic, photo-quality image of this exact species, a {name} ({sci}), as an adult, seen from directly above "
          "(top-down, looking straight down at its back): flying, both wings fully spread out to the sides, tail spread, head pointing to the "
          "top of the image, the whole bird in frame including both wing tips and the tail. Use the image only to get the species' true "
          "colours, markings and proportions right. " + WHITE,
  "topwalk": "Create a realistic, photo-quality image of this exact species, a {name} ({sci}), as an adult, seen from directly above "
          "(top-down, looking straight down at its back): walking on the ground, wings (or flippers) held folded against the body, head pointing "
          "to the top of the image, the whole bird in frame. Only the bird's back and upperparts are visible. Use the image only to get the "
          "species' true colours, markings and proportions right. " + WHITE}
RULES = {   # learned from the user's reviews (2026-11-29): applied to every image of that view
  "top": " Level flight: the body flat and straight, both wings fully extended straight out to their full span, not banking or turning, "
         "not tilted, symmetrical left and right. Match the pose and camera angle of the last image (an approved example), but NOT its wing shape: the wings must have this species' own true shape, length and width (e.g. short broad rounded wings, long narrow pointed wings) as in the first image.",
  "side": " A calm, natural resting pose: no display (no inflated throat pouch, no fanned display tail, no raised crest unless the species "
          "always shows it)."}
POSE_EX = {"top": os.environ.get("POSE_TOP", "species/raw/gen_refs/gulls__top.png")}   # POSE_TOP: use another approved top view as the example (e.g. the plain version of the same bird)   # approved top-down example sent along as the pose to copy
BACK = (" It must be seen from ABOVE: the camera looks down on the bird's back, so the back, rump and upper wing surfaces face the viewer. "
        "The belly, the underside of the wings and the legs and feet must NOT be visible (legs tucked away out of sight).")
def part(path):
    mt = "image/png" if path.endswith(".png") else "image/jpeg"
    return {"inline_data": {"mime_type": mt, "data": base64.b64encode(open(path, "rb").read()).decode()}}
meta = json.load(open(f"{OUT}/meta.json")) if os.path.exists(f"{OUT}/meta.json") else {}; lock = threading.Lock(); tok = [0]
def gen(job):
    b, view = job; path = f"{OUT}/{slug(b['cat'])}__{view}.png"
    if os.path.exists(path): return
    pk = "topwalk" if view == "top" and b.get("top_mode") == "walk" else view
    txt = PROMPT[pk].format(name=b["name"], sci=b["sci"]) + (BACK if pk == "top" else "") + (RULES[pk] if pk in RULES else "") + (" " + b["extra_" + view] if b.get("extra_" + view) else "")
    parts = [part(b["photo"])] + ([part(STYLE)] if view == "side" else []) + ([part(POSE_EX[pk])] if pk in POSE_EX and os.path.exists(POSE_EX[pk]) else []) + [{"text": txt}]
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "16:9" if view == "side" else "1:1"}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent", data=json.dumps(body).encode(),
                                 headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    r = None
    for t in range(5):
        try: r = json.load(urllib.request.urlopen(req, timeout=180)); break
        except urllib.error.HTTPError as e:
            msg = e.read()[:200].decode(errors="replace")
            if e.code in (429, 500, 503): time.sleep(15 * (t + 1)); continue
            print(b["cat"], view, "HTTP", e.code, msg, flush=True); return
        except Exception as e: time.sleep(10 * (t + 1))
    if not r: print(b["cat"], view, "gave up", flush=True); return
    img = next((p["inlineData"]["data"] for c in r.get("candidates", []) for p in c.get("content", {}).get("parts", []) if "inlineData" in p), None)
    if not img: print(b["cat"], view, "no image:", json.dumps(r)[:200], flush=True); return
    open(path, "wb").write(base64.b64decode(img))
    with lock:
        meta.setdefault(b["cat"], {"name": b["name"], "sci": b["sci"], "photo": b["photo"]})[view] = {"file": path, "model": MODEL, "prompt": pk, "usage": r.get("usageMetadata", {})}
        tok[0] += r.get("usageMetadata", {}).get("candidatesTokenCount", 0); json.dump(meta, open(f"{OUT}/meta.json", "w"), indent=1)
    print("ok", path, flush=True)
jobs = [(b, v) for b in BIRDS for v in ("side", "top")]
with ThreadPoolExecutor(4) as ex: list(ex.map(gen, jobs))
print("done |", sum(1 for b, v in jobs if os.path.exists(f"{OUT}/{slug(b['cat'])}__{v}.png")), "/", len(jobs), "images | output tokens this run", tok[0], flush=True)
