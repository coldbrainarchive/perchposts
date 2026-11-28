# Part 2 of the passport photos: for each bird chosen by 09_hero_photos.py, download a small 330px preview of the
# chosen photo, check it shows one clear bird (else try the alternates), sample the bird's colours, delete the preview.
# Writes species/raw/hero/colours.json: {sci: {"main": {...}, "female": {...}}}; an entry with a different "file" than
# results.json means the photo was swapped. Runs alongside part 1 (re-reads its results), resumable, gentle.
import json, os, re, time, subprocess, urllib.request, urllib.parse, urllib.error, hashlib
import numpy as np
from PIL import Image, ImageFilter

UA = {"User-Agent": "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"}
DIR = "species/raw/hero"; RES = f"{DIR}/results.json"; OUT = f"{DIR}/colours.json"; TMP = f"{DIR}/tmp"; os.makedirs(TMP, exist_ok=True)
done = json.load(open(OUT)) if os.path.exists(OUT) else {}
# free licences we accept: CC0 / public domain / CC BY / CC BY-SA, GFDL, Free Art License, Copyrighted free use (credit links to the licence)
FREE = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? [0-9.]+|cc by(-sa)?|attribution|no restrictions|gfdl|copyrighted free use|fal\b|free art)", re.I)

def fetch(url, binary=False):
    tries, wait = 0, 2
    while True:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read() if binary else json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404, 410): return None
            if e.code == 429:
                ra = float(e.headers.get("Retry-After") or 1); w = max(wait, ra)
                print("429", url.split("/")[2], time.strftime("%H:%M:%S"), "asked", ra, "waiting", w, flush=True)
                time.sleep(w); wait = min(wait * 2, 300); continue
            tries += 1
        except Exception: tries += 1
        if tries >= 5: return None
        time.sleep(4 * tries)

def preview_url(f, w):
    # Wikimedia's own address scheme: /thumb/<md5[0]>/<md5[:2]>/<name>/330px-<name>
    n = f.replace(" ", "_"); h = hashlib.md5(n.encode()).hexdigest(); q = urllib.parse.quote(n)
    base = f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}"
    if not w or w <= 330: return base
    return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/330px-{q}" + (".jpg" if n.lower().endswith((".tif", ".tiff")) else "")

def info(files):
    r = fetch("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2,
              "titles": "|".join("File:" + f for f in files), "prop": "imageinfo", "iiprop": "extmetadata|size"})) or {}
    out = {}; norm = {x["to"]: x["from"] for x in r.get("query", {}).get("normalized", [])}
    for pg in r.get("query", {}).get("pages", []):
        ii = (pg.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
        g = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", (md.get(k) or {}).get("value", ""))).strip()
        out[norm.get(pg["title"], pg["title"])[5:]] = {"page": ii.get("descriptionurl"), "license": g("LicenseShortName"), "license_url": g("LicenseUrl"),
                                                       "author": g("Artist")[:200], "w": ii.get("width"), "h": ii.get("height")}
    return out

def check(path):
    o = subprocess.run(["species/bin/birdmask", TMP, path], capture_output=True, text=True).stdout.strip()
    try: j = json.loads(o.splitlines()[-1])
    except Exception: return None
    a = [float(x) for x in j.get("areas", [])]
    return {"area": a[0] if a else 0, "others": sum(1 for x in a[1:] if a and x > a[0] * .35)}

def kmeans(px, k=6, it=12):
    rng = np.random.default_rng(1); c = px[rng.choice(len(px), k, replace=False)].astype(np.float32)
    for _ in range(it):
        lab = ((px[:, None, :] - c[None]) ** 2).sum(-1).argmin(1)
        for i in range(k):
            if (lab == i).any(): c[i] = px[lab == i].mean(0)
    share = np.bincount(lab, minlength=k) / len(px)
    return [["#%02x%02x%02x" % tuple(int(v) for v in c[i]), round(float(share[i]), 3)] for i in np.argsort(-share) if share[i] > .02]

def colours(path):
    mp = path[:-4] + ".mask.png"
    if not os.path.exists(mp): return []
    img = Image.open(path).convert("RGB"); img.thumbnail((320, 320))
    m = np.asarray(Image.open(mp).convert("L").resize(img.size).filter(ImageFilter.MinFilter(3))) > 127
    px = np.asarray(img)[m].reshape(-1, 3)
    return kmeans(px[:: max(1, len(px) // 4000)]) if len(px) > 60 else []

def clean():
    for f in os.listdir(TMP): os.remove(os.path.join(TMP, f))

def one(rec):
    # tries the chosen photo, then its alternates; first with one clear bird wins, else the chosen one is kept and flagged
    out, first = dict(rec), None
    # the article's main photo is never swapped: just sample its colours
    cands = [rec] if rec.get("lead") else [rec] + [{"file": f} for f in rec.get("alts", [])]
    for i, c in enumerate(cands[:3]):
        if i and "w" not in c:
            m = info([c["file"]]).get(c["file"]); time.sleep(.3)
            if not m or not FREE.match(m["license"] or ""): continue
            c = dict(m, file=c["file"])
        data = fetch(preview_url(c["file"], c.get("w")), binary=True); time.sleep(1.0)
        if not data: continue
        path = f"{TMP}/p.jpg"; open(path, "wb").write(data)
        try: Image.open(path).verify()
        except Exception: continue
        k = check(path); col = colours(path); clean()
        res = dict(c, area=k and round(k["area"], 3), others=k and k["others"], colours=col); res.pop("alts", None)
        if rec.get("lead") or (k and k["area"] >= .015 and not k["others"]): return res
        if first is None: first = dict(res, flag="several birds or no clear bird")
    return first

while True:
    res = json.load(open(RES)) if os.path.exists(RES) else {}
    todo = [(sci, k, r[k]) for sci, r in res.items() for k in ("main", "female")
            if r.get(k) and not r[k].get("colours") and k not in done.get(sci, {})]
    if not todo:
        if not subprocess.run(["pgrep", "-f", "09_hero_photos.py"], capture_output=True).stdout: break
        time.sleep(120); continue
    for i, (sci, k, rec) in enumerate(todo[:40]):
        r = one(rec)
        done.setdefault(sci, {})[k] = r or {"failed": True}
    json.dump(done, open(OUT, "w"))
    print(len(done), "birds coloured", time.strftime("%H:%M"), "|", len(todo) - 40 if len(todo) > 40 else 0, "photos waiting", flush=True)
print("done", len(done), flush=True)
