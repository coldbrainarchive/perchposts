# Names for the GADM state/province codes in species/raw/gbif_regions.json (e.g. USA.10_1 = Florida, United States): one GBIF
# request per country (its list of subdivisions), 2 s apart. Writes species/raw/gadm_names.json {gid: [name, country name]}.
import json, os, time, urllib.request, urllib.error
UA = "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"
OUT = "species/raw/gadm_names.json"; names = json.load(open(OUT)) if os.path.exists(OUT) else {}
R = json.load(open("species/raw/gbif_regions.json"))
countries = sorted({g.split(".")[0] for sk in R["_effort"].values() for g in sk})
done_c = {g.split(".")[0] for g in names}
for c in countries:
    if c in done_c: continue
    for t in range(5):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.gbif.org/v1/geocode/gadm/{c}/subdivisions", headers={"User-Agent": UA}), timeout=60)); break
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(max(float(e.headers.get("Retry-After") or 30), 30)); continue
            d = []; break
        except Exception: time.sleep(10 * (t + 1)); d = []
    for x in d: names[x["id"]] = [x["name"], (x.get("higherRegions") or [{}])[-1].get("name", "")]
    json.dump(names, open(OUT, "w")); time.sleep(2)
print(len(countries), "countries,", len(names), "region names")
