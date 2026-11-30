# Sightings per STATE / PROVINCE (GADM level 1) for every species, by season for migratory ones (sign-up: "where could this
# egg hatch right now"; user, 2026-11-30: e.g. a Canada goose in winter is more likely Florida than Canada).
#   - migratory species (AVONET migration 2 or 3): 4 seasons, Dec-Feb / Mar-May / Jun-Aug / Sep-Nov (northern-hemisphere
#     month groups; the south's seasons are the same months flipped, which the counts handle by themselves)
#   - everyone else: all year (they don't move with the seasons; still needed for the state-level "possible regions")
#   - "_effort": ALL bird sightings per region and season, to divide by (places with many birdwatchers don't win by default)
# Resumable: progress saved to species/raw/gbif_regions.json. Gentle: 2 requests at a time, waits when GBIF asks.
import json, os, time, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
OUT = "species/raw/gbif_regions.json"
THREADS = int(os.environ.get("THREADS", "1")); PAUSE = float(os.environ.get("PAUSE", "1.5"))   # GBIF throttled 2 threads x 0.3 s after ~1,700 species (2026-11-30)
UA = "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"
SEASONS = {"DJF": [12, 1, 2], "MAM": [3, 4, 5], "JJA": [6, 7, 8], "SON": [9, 10, 11]}
done = json.load(open(OUT)) if os.path.exists(OUT) else {}
S = json.load(open("species/out/species.json"))
def get(p):
    tries = 0
    while tries < 6:
        try:
            req = urllib.request.Request("https://api.gbif.org/v1/occurrence/search?" + urllib.parse.urlencode(p, doseq=True), headers={"User-Agent": UA})
            j = json.load(urllib.request.urlopen(req, timeout=90)); time.sleep(PAUSE); return j
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(max(float(e.headers.get("Retry-After") or 3), 30)); continue   # throttled: back right off (at least 30 s)
            tries += 1; time.sleep(4 * tries)
        except Exception:
            tries += 1; time.sleep(4 * tries)
    return None
def facets(base, limit, months=None):
    p = {**base, "limit": 0, "facet": "gadmLevel1Gid", "facetLimit": limit, "occurrenceStatus": "PRESENT", "basisOfRecord": "HUMAN_OBSERVATION"}
    if months: p["month"] = months
    j = get(p)
    if j is None: return None
    f = (j.get("facets") or [{}])[0].get("counts", []) if j.get("facets") else []
    return {"n": j.get("count", 0), "r": {x["name"]: x["count"] for x in f}}
# effort: all birds (class Aves, GBIF taxon 212), every region, each season and all year (paged)
if "_effort" not in done:
    eff = {}
    for sk, months in [("all", None)] + list(SEASONS.items()):
        reg = {}
        for off in range(0, 6000, 1000):
            p = {"taxonKey": 212, "limit": 0, "facet": "gadmLevel1Gid", "facetLimit": 1000, "facetOffset": off, "occurrenceStatus": "PRESENT", "basisOfRecord": "HUMAN_OBSERVATION"}
            if months: p["month"] = months
            j = get(p); cs = (j.get("facets") or [{}])[0].get("counts", []) if j and j.get("facets") else []
            reg.update({x["name"]: x["count"] for x in cs})
            if len(cs) < 1000: break
        eff[sk] = reg; print("effort", sk, len(reg), "regions", flush=True)
    done["_effort"] = eff; json.dump(done, open(OUT, "w"))
def fetch(r):
    base = {"scientificName": r["sci"]}
    if str(r.get("migration")) in ("2", "3"):
        out = {}
        for sk, months in SEASONS.items():
            x = facets(base, 80, months)
            if x is None: return r["sci"], None
            out[sk] = x
        return r["sci"], out
    x = facets(base, 80)
    return r["sci"], (None if x is None else {"all": x})
todo = [r for r in S if r["sci"] not in done]
# migratory species first (they matter most for the seasonal idea)
todo.sort(key=lambda r: 0 if str(r.get("migration")) in ("2", "3") else 1)
print(len(todo), "species to fetch", flush=True)
n = 0
with ThreadPoolExecutor(THREADS) as ex:
    for fut in as_completed([ex.submit(fetch, t) for t in todo]):
        sci, res = fut.result()
        if res is not None: done[sci] = res
        n += 1
        if n % 100 == 0: json.dump(done, open(OUT, "w")); print(n, "/", len(todo), flush=True)
json.dump(done, open(OUT, "w")); print("done", len(done), flush=True)
