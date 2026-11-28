# Cleanup of the passport photo picks (run after 09_hero_photos.py finishes, with 10_hero_colours.py stopped; restart 10 after).
#  1. Main photo = the photo at the top of the species' Wikipedia article (the article's own pick, kept current by editors).
#     Wikidata's photo or whatever was picked before becomes the first alternate.
#  2. Drop picks that are range maps, template images shared by 3+ species, action shots by file name,
#     and (for anything that isn't the article's main photo) files whose name doesn't mention the bird at all
#     (e.g. a flea captioned "female" on the House-Martin page). Falls back to the alternates that pass.
#  3. Any bird whose photo changed loses its colours, so 10_hero_colours.py samples the new photo.
import json, os, re, time, collections, urllib.request, urllib.parse, urllib.error

UA = {"User-Agent": "PerchPostsSpeciesBuild/1.0 (https://perchposts.com; bird species database, one request at a time)"}
DIR = "species/raw/hero"; RES = f"{DIR}/results.json"; COL = f"{DIR}/colours.json"
R = json.load(open(RES)); C = json.load(open(COL)) if os.path.exists(COL) else {}
SP = {s["sci"]: s for s in json.load(open("species/out/species.json"))}
# free licences we accept: CC0 / public domain / CC BY / CC BY-SA, GFDL, Free Art License, Copyrighted free use (credit links to the licence)
FREE = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? [0-9.]+|cc by(-sa)?|attribution|no restrictions|gfdl|copyrighted free use|fal\b|free art)", re.I)
MAPLIKE = re.compile(r"iucn|\brange\b|\bmap\b|distribution|verbreitung|carte|mapa|\.svg$", re.I)
ACTION = re.compile(r"\bfleas?\b|\blouse\b|\blice\b|\bmites?\b|\bticks?\b|parasite|slide image|specimen|\bskull|skeleton|\bmuseum\b|\beggs?\b|\bstamps?\b|\bdrawing|\billustration|\bbeats\b|\beating\b|\beats\b|\bprey\b|\bkill(s|ed|ing)?\b|\bcatch(es|ing)?\b|\battack|duckling|\bcarcass|\bdead\b|with (a )?fish|swallowing|fighting", re.I)  # whole words only (Killdeer, Osprey, Gnatcatcher are fine)
FEM = re.compile(r"\bfemales?\b|femelle|weibchen|hembra|♀|\bhen\b", re.I)
GENERIC = {"common", "great", "greater", "lesser", "little", "northern", "southern", "eastern", "western", "american", "african",
           "european", "asian", "black", "white", "red", "blue", "green", "brown", "grey", "gray", "yellow", "small", "large", "bird"}

def api(host, **p):
    url = f"https://{host}/w/api.php?" + urllib.parse.urlencode({"format": "json", "formatversion": 2, **p})
    wait = 2
    for t in range(8):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(max(wait, float(e.headers.get("Retry-After") or 1))); wait *= 2; continue
            time.sleep(4 * (t + 1))
        except Exception: time.sleep(4 * (t + 1))
    return {}

def norm(f): return f.replace("_", " ").strip()

# 1. the article's main photo, 50 articles per request
titles = sorted({r["wiki"] for r in R.values() if r.get("wiki")})
lead = {}
for i in range(0, len(titles), 50):
    j = api("en.wikipedia.org", action="query", titles="|".join(titles[i:i + 50]), redirects=1, prop="pageimages", piprop="name")
    q = j.get("query", {}); back = {}
    for x in q.get("normalized", []) + q.get("redirects", []): back[x["to"]] = back.get(x["from"], x["from"])
    for pg in q.get("pages", []):
        if pg.get("pageimage"):
            t = pg["title"]; orig = back.get(t, t)
            while orig in back: orig = back[orig]
            lead[orig] = norm(pg["pageimage"]); lead[t] = lead[orig]
    time.sleep(.3)
print("article main photos:", len(lead), "of", len(titles), flush=True)

# shared files (templates): in 3+ species' picks or alternates
use = collections.Counter()
for r in R.values():
    for k in ("main", "female"):
        if r.get(k):
            for f in {r[k]["file"], *r[k].get("alts", [])}: use[f] += 1
shared = {f for f, n in use.items() if n >= 3}

def mentions(sci, f):
    s = SP.get(sci, {}); words = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", s.get("name", ""))} - GENERIC
    words |= {sci.split()[0].lower()} | ({sci.split()[1].lower()} if len(sci.split()) > 1 else set())
    fl = f.lower().replace("_", " ")
    return any(w in fl for w in words)

def ok(sci, f, is_lead=False):
    # the bird's own name is taken out first, so "Worm-eating Warbler" or "Killdeer" never counts as an action word
    nm = SP.get(sci, {}).get("name", "")
    bare = re.sub(re.escape(nm).replace("\\ ", "[ _-]?").replace("\\-", "[ _-]?"), " ", f.replace("_", " "), flags=re.I) if nm else f
    if MAPLIKE.search(f) or f in shared or ACTION.search(bare): return False
    return is_lead or mentions(sci, f)

# candidate order per bird: main = the article's photo, then the earlier pick and its alternates; female = earlier pick + alternates
order = {}
for sci, r in R.items():
    L = lead.get(r.get("wiki") or ""); m = r.get("main"); fm = r.get("female")
    mc = ([L] if L else []) + (([m["file"]] + m.get("alts", [])) if m else [])
    fc = ([fm["file"]] + fm.get("alts", [])) if fm else []
    order[sci] = {"main": list(dict.fromkeys(mc)), "female": list(dict.fromkeys(fc)), "lead": L, "p18": m and m["file"]}

# credits for every candidate we don't already have, 50 per request (files stored only on English Wikipedia
# rather than Commons come back missing and are skipped)
meta = {}
for r in R.values():
    for k in ("main", "female"):
        if r.get(k): meta[r[k]["file"]] = {x: r[k].get(x) for x in ("page", "license", "license_url", "author", "w", "h")}
need = sorted({f for o in order.values() for k in ("main", "female") for f in o[k][:4] if f not in meta})
for i in range(0, len(need), 50):
    j = api("commons.wikimedia.org", action="query", titles="|".join("File:" + f for f in need[i:i + 50]), prop="imageinfo", iiprop="extmetadata|size")
    q = j.get("query", {}); back = {x["to"]: x["from"] for x in q.get("normalized", [])}
    for pg in q.get("pages", []):
        ii = (pg.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
        g = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", (md.get(k) or {}).get("value", ""))).strip()
        if not ii or pg.get("missing"): continue
        meta[norm(back.get(pg["title"], pg["title"])[5:])] = {"page": ii.get("descriptionurl"), "license": g("LicenseShortName"), "license_url": g("LicenseUrl"),
                                                             "author": g("Artist")[:200], "w": ii.get("width"), "h": ii.get("height")}
    time.sleep(.3)
print("credits looked up:", len(need), flush=True)

usable = lambda f: f in meta and FREE.match(meta[f].get("license") or "")
changed = collections.Counter()
for sci, o in order.items():
    r = R[sci]; picked = {}
    for k in ("main", "female"):
        trusted = {o["lead"]} | ({o["p18"]} if k == "main" else set())   # article photo + the earlier Wikipedia/Wikidata pick
        if k == "main" and o["lead"] and usable(o["lead"]): f = o["lead"]   # RULE: the article's main photo always wins, no filters
        else: f = next((f for f in o[k] if usable(f) and ok(sci, f, f in trusted) and f != picked.get("main")), None)
        picked[k] = f; old = r.get(k)
        alts = [x for x in o[k] if x != f][:4]
        is_lead = k == "main" and f == o["lead"]
        if old and f == old["file"]:
            old["alts"] = alts; old["lead"] = is_lead
            cc = C.get(sci, {}).get(k)
            if is_lead and cc and cc.get("file") != f:      # part 2 had swapped the article photo out: put it back
                del C[sci][k]; old.pop("flag", None)
                if not old.get("colours"): pass
            if old.get("flag"):                               # flagged before backups existed: let part 2 try the backups now
                old.pop("flag"); old.pop("colours", None)
                if sci in C and k in C[sci]: del C[sci][k]
            continue
        if not f:
            if old: changed[k + " removed"] += 1
            r[k] = None
        else:
            r[k] = dict(meta[f], file=f, alts=alts, lead=is_lead); changed[k + " changed"] += 1
        if sci in C and k in C[sci]: del C[sci][k]          # so part 2 samples the new photo
print(dict(changed), "| shared template files:", len(shared), flush=True)
if os.environ.get("PREVIEW_OUT"):   # write the cleaned picks somewhere else, leave the real files alone
    json.dump(R, open(os.environ["PREVIEW_OUT"], "w")); raise SystemExit("preview written")
if os.environ.get("DRY"):
    for sci in ["Menura novaehollandiae", "Buteo rufinus", "Larus marinus", "Delichon urbicum", "Campylorhynchus griseus", "Anas platyrhynchos"]:
        if sci in R: print(sci, "| main:", (R[sci].get("main") or {}).get("file"), "| female:", (R[sci].get("female") or {}).get("file"))
    raise SystemExit("dry run, nothing saved")
json.dump(R, open(RES, "w")); json.dump(C, open(COL, "w"))
print("saved", flush=True)
