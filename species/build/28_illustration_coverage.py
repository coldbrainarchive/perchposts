# Illustration coverage check (user idea 2026-11-29): could old public-domain ornithological plates (Gould, Keulemans,
# Naumann, Audubon...) replace photos as the source of each group's side-on shape? Wikimedia Commons files illustrations
# under "Category:<scientific name> (illustrations)" (plus "<name> in art"). This counts files in those categories for
# every species, 50 species per request, one request at a time. Writes species/raw/illustrations/coverage.json.
import json, os, time, urllib.request, urllib.parse
UA = {"User-Agent": "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"}
OUT = "species/raw/illustrations"; os.makedirs(OUT, exist_ok=True)
SP = json.load(open("species/out/species.json"))

def api(**q):
    q.update(action="query", format="json", formatversion=2)
    for t in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q), headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(10 * (t + 1))
    raise RuntimeError("gave up")

cov = {}
names = [s["sci"] for s in SP]
for kind in ["(illustrations)", "in art"]:
    for i in range(0, len(names), 50):
        chunk = names[i:i + 50]; titles = {f"Category:{n} {kind}": n for n in chunk}
        r = api(prop="categoryinfo", titles="|".join(titles))
        for pg in r["query"]["pages"]:
            n = titles.get(pg["title"])
            if n and not pg.get("missing") and pg.get("categoryinfo"):
                ci = pg["categoryinfo"]; cov.setdefault(n, {})[kind] = {"files": ci.get("files", 0), "subcats": ci.get("subcats", 0)}
        time.sleep(.6)
        if i % 2000 == 0: print(kind, i, len(cov), flush=True)
json.dump(cov, open(f"{OUT}/coverage.json", "w"), indent=0)
print("species with a category:", len(cov))
