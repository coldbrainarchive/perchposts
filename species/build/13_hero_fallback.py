# Fallback for skipped species (run after 12_hero_final.py): use the main photo of the species' Wikipedia article anyway,
# without the filters or the one-bird check. Only species whose article has no photo, or a photo that isn't freely licensed,
# stay skipped. Adds them to species/out/hero.json with "fallback": true and rewrites the skipped list.
# Downloads one small preview per species for the colours (deleted after), gently.
import json, os, re, time, hashlib, subprocess, urllib.request, urllib.parse, urllib.error
import numpy as np
from PIL import Image, ImageFilter

UA = {"User-Agent": "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"}
FREE = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? [0-9.]+|cc by(-sa)?|attribution|no restrictions|gfdl|copyrighted free use|fal\b|free art)", re.I)
RES = os.environ.get("RESULTS", "species/raw/hero/results.json")
R = json.load(open(RES)); SP = {s["sci"]: s for s in json.load(open("species/out/species.json"))}
HERO = json.load(open("species/out/hero.json")); SK = json.load(open("species/out/hero_skipped.json"))
TMP = "species/raw/hero/fb_tmp"; os.makedirs(TMP, exist_ok=True)
WANT = ("no photo", "no clear single bird in any candidate photo", "no English Wikipedia article")

def get(url, binary=False):
    wait = 2
    for t in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: return r.read() if binary else json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(max(wait, float(e.headers.get("Retry-After") or 1))); wait *= 2; continue
            if e.code in (400, 403, 404): return None
            time.sleep(4 * (t + 1))
        except Exception: time.sleep(4 * (t + 1))
    return None
def api(host, **p): return get(f"https://{host}/w/api.php?" + urllib.parse.urlencode({"format": "json", "formatversion": 2, **p})) or {}

def colours(path):
    subprocess.run(["species/bin/birdmask", TMP, path], capture_output=True)
    mp = path[:-4] + ".mask.png"
    img = Image.open(path).convert("RGB"); img.thumbnail((320, 320))
    if os.path.exists(mp): m = np.asarray(Image.open(mp).convert("L").resize(img.size).filter(ImageFilter.MinFilter(3))) > 127
    else: m = np.ones(img.size[::-1], bool)
    px = np.asarray(img)[m].reshape(-1, 3)
    if len(px) < 60: px = np.asarray(img).reshape(-1, 3)
    px = px[:: max(1, len(px) // 4000)].astype(np.float32); rng = np.random.default_rng(1); c = px[rng.choice(len(px), 6, replace=False)]
    for _ in range(12):
        lab = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for i in range(6):
            if (lab == i).any(): c[i] = px[lab == i].mean(0)
    sh = np.bincount(lab, minlength=6) / len(px)
    return [["#%02x%02x%02x" % tuple(int(v) for v in c[i]), round(float(sh[i]), 3)] for i in np.argsort(-sh) if sh[i] > .02]

still, added = [], []
for row in SK:
    sci = row["sci"]
    if row["reason"] not in WANT: still.append(row); continue
    title = (R.get(sci) or {}).get("wiki") or sci
    pg = (api("en.wikipedia.org", action="query", titles=title, redirects=1, prop="pageimages", piprop="name").get("query", {}).get("pages") or [{}])[0]
    f = (pg.get("pageimage") or "").replace("_", " "); time.sleep(.5)
    if not f: still.append(dict(row, reason=row["reason"] + "; article has no main photo")); continue
    ii = ((api("commons.wikimedia.org", action="query", titles="File:" + f, prop="imageinfo", iiprop="extmetadata|size").get("query", {}).get("pages") or [{}])[0].get("imageinfo") or [{}])[0]
    md = ii.get("extmetadata", {}); g = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", (md.get(k) or {}).get("value", ""))).strip()
    meta = {"file": f, "page": ii.get("descriptionurl"), "license": g("LicenseShortName"), "license_url": g("LicenseUrl"), "author": g("Artist")[:200], "w": ii.get("width"), "h": ii.get("height")}
    time.sleep(.5)
    if not ii or not FREE.match(meta["license"] or ""): still.append(dict(row, reason=row["reason"] + f"; article photo not free ({meta['license'] or 'not on Commons'})")); continue
    n = f.replace(" ", "_"); h = hashlib.md5(n.encode()).hexdigest(); q = urllib.parse.quote(n)
    url = (f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/330px-{q}" + (".jpg" if n.lower().endswith((".tif", ".tiff")) else "")) if (meta["w"] or 0) > 330 \
        else f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}"
    data = get(url, binary=True); time.sleep(1.5)
    if not data: still.append(dict(row, reason=row["reason"] + "; photo download failed")); continue
    path = f"{TMP}/fb.jpg"; open(path, "wb").write(data)
    meta["colours"] = colours(path)
    for x in os.listdir(TMP): os.remove(os.path.join(TMP, x))
    rec = (R.get(sci) or {})
    HERO[sci] = {"wiki_url": rec.get("wiki_url") or ("https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))), "main": meta, "female": meta,
                 "female_is_main": True, "fallback": True, "fallback_reason": row["reason"]}
    added.append(sci); print("fallback:", row["name"], "->", f, flush=True)

json.dump(HERO, open("species/out/hero.json", "w"))
json.dump(still, open("species/out/hero_skipped.json", "w"), indent=1)
with open("species/out/hero_skipped.txt", "w") as fh:
    fh.write(f"{len(still)} species skipped (most-seen first)\n\n")
    for r in still: fh.write(f"{r['sightings']:>9,}  {r['name']} ({r['sci']}) - {r['reason']}\n")
json.dump(added, open("species/out/hero_fallback.json", "w"))
print(len(added), "rescued with the article photo |", len([r for r in still if r["reason"] not in ("not picked yet", "not coloured yet")]), "still skipped", flush=True)
