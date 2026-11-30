# Small copies of every species' Wikipedia hero photo (species/out/hero.json "main") for the field notes (user, 2026-11-30):
# 480 px JPEGs in species/raw/hero_img/<Genus_species>.jpg (git-ignored; later uploaded to our own storage so visitors never
# contact Wikipedia). Gentle: one request at a time, a second apart, backs off when Wikimedia asks. Resumable.
import os, json, time, io, urllib.request, urllib.parse, urllib.error
from PIL import Image
UA = "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"
OUT = "species/raw/hero_img"; os.makedirs(OUT, exist_ok=True)
H = json.load(open("species/out/hero.json")); fails = {}
todo = [(s, h["main"]) for s, h in sorted(H.items()) if h.get("main") and not os.path.exists(f"{OUT}/{s.replace(' ', '_')}.jpg")]
print(len(todo), "to download", flush=True)
for n, (sci, m) in enumerate(todo, 1):
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(m["file"].replace(" ", "_")) + "?width=480"
    for t in range(6):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read()
            im = Image.open(io.BytesIO(data)).convert("RGB"); im.thumbnail((480, 480)); im.save(f"{OUT}/{sci.replace(' ', '_')}.jpg", "JPEG", quality=84)
            break
        except urllib.error.HTTPError as e:
            if e.code in (429, 503): time.sleep(max(float(e.headers.get("Retry-After") or 30), 30)); continue
            fails[sci] = e.code; break
        except Exception as e:
            time.sleep(5 * (t + 1))
    else: fails[sci] = "gave up"
    time.sleep(1.0)
    if n % 200 == 0: print(n, "/", len(todo), "| failed", len(fails), flush=True); json.dump(fails, open(f"{OUT}/_failed.json", "w"))
json.dump(fails, open(f"{OUT}/_failed.json", "w")); print("done | failed", len(fails))
