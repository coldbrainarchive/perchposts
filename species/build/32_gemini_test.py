# Gemini reference-image test (user, 2026-11-29): for a few species, generate a clean reference image of the REAL species
# (its own photo is sent along so colours and markings stay true) in two views:
#   side  = standing, exact side profile facing left, wings folded, legs and feet showing
#   top   = seen from directly above, flying, both wings fully spread
# on a pure white background (no ground, no shadow). One of the user's earlier Gemini images is sent as a style example for the
# side view. Each view on two models (Nano Banana 2 Lite and Nano Banana 2) to compare.
# Writes species/raw/gen_test/<slug>__<view>__<model>.png and usage.json.
# Needs GEMINI_API_KEY (read from the Keychain by the caller: service perchposts-gemini, account api; never printed or saved).
import json, os, re, sys, base64, time, urllib.request
OUT = "species/raw/gen_test"; os.makedirs(OUT, exist_ok=True)
KEY = os.environ["GEMINI_API_KEY"]
MODELS = {"lite": "gemini-3.1-flash-lite-image", "nb2": "gemini-3.1-flash-image"}
BIRDS = json.loads(sys.argv[1])   # [[name, sci, photo path], ...]
STYLE = "species/raw/user_refs/gen-mallard.png"
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
WHITE = ("The background must be pure flat white (#FFFFFF) everywhere except the bird: no ground, no floor, no shadow, no perch, "
         "no grass, no water, no props, no text, no border.")
PROMPT = {
  "side": "Create a realistic, photo-quality image of this exact species, a {name} ({sci}), as an adult: standing, full body in exact "
          "side profile facing left, wings folded, both legs and feet visible, the whole bird in frame including the bill and the tail tip. "
          "Use the first image only to get the species' true colours, markings and proportions right. Match the clean look of the second "
          "image. " + WHITE,
  "top":  "Create a realistic, photo-quality image of this exact species, a {name} ({sci}), as an adult, seen from directly above "
          "(top-down, looking straight down at its back): flying, both wings fully spread out to the sides, tail spread, head pointing to the "
          "top of the image, the whole bird in frame including both wing tips and the tail. Use the image only to get the species' true "
          "colours, markings and proportions right. " + WHITE}
def part(path):
    mt = "image/png" if path.endswith(".png") else "image/jpeg"
    return {"inline_data": {"mime_type": mt, "data": base64.b64encode(open(path, "rb").read()).decode()}}
usage = []
for name, sci, photo in BIRDS:
    for view in ("side", "top"):
        for mk, model in MODELS.items():
            path = f"{OUT}/{slug(name)}__{view}__{mk}.png"
            if os.path.exists(path): continue
            parts = [part(photo)] + ([part(STYLE)] if view == "side" else []) + [{"text": PROMPT[view].format(name=name, sci=sci)}]
            body = {"contents": [{"role": "user", "parts": parts}],
                    "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "16:9" if view == "side" else "1:1"}}}
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", data=json.dumps(body).encode(),
                                         headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
            for t in range(4):
                try: r = json.load(urllib.request.urlopen(req, timeout=180)); break
                except urllib.error.HTTPError as e:
                    msg = e.read()[:300].decode(errors="replace")
                    if e.code in (429, 500, 503): time.sleep(10 * (t + 1)); continue
                    print(name, view, mk, "HTTP", e.code, msg); r = None; break
            else: r = None
            if not r: continue
            img = next((p["inlineData"]["data"] for c in r.get("candidates", []) for p in c.get("content", {}).get("parts", []) if "inlineData" in p), None)
            u = r.get("usageMetadata", {}); usage.append({"name": name, "view": view, "model": model, "usage": u})
            if not img: print(name, view, mk, "no image:", json.dumps(r)[:300]); continue
            open(path, "wb").write(base64.b64decode(img)); print("ok", path, u.get("candidatesTokenCount"), flush=True)
json.dump(usage, open(f"{OUT}/usage.json", "w"), indent=1)
