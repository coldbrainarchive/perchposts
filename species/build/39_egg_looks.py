# Egg looks per GENUS for the sign-up eggs (user, 2026-11-30: eggs coloured like the real species' eggs). Measured egg-colour data
# exists for only a few hundred species, so Claude writes the typical egg of each genus from field-guide knowledge: base colour,
# marking colour, marking style, gloss, shape, a short description and how sure it is. Every species uses its genus's egg.
# 30 genera per request. Writes species/out/egg_looks.json {genus: {...}}. Resumable. Needs ANTHROPIC_API_KEY (from the Keychain,
# read by the caller, never printed or saved).
import os, sys, json, collections
import anthropic
OUT = "species/out/egg_looks.json"; MODEL = os.environ.get("EGG_MODEL", "claude-sonnet-5-5")
done = json.load(open(OUT)) if os.path.exists(OUT) else {}
S = json.load(open("species/out/species.json"))
by_genus = collections.defaultdict(list)
for r in S: by_genus[r["sci"].split()[0]].append(r)
todo = [g for g in sorted(by_genus) if g not in done]
if os.environ.get("ONLY"): todo = [g for g in os.environ["ONLY"].split(",") if g in by_genus and g not in done]   # a trial on a few genera
print(len(by_genus), "genera,", len(todo), "to do", flush=True)
HEX = {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"}
ITEM = {"type": "object", "additionalProperties": False, "required": ["genus", "base", "mark", "style", "gloss", "shape", "desc", "confidence"],
        "properties": {"genus": {"type": "string"}, "base": HEX, "mark": {"anyOf": [HEX, {"type": "null"}]},
                       "style": {"type": "string", "enum": ["none", "speckle", "blotch", "scrawl"]}, "gloss": {"type": "number"},
                       "shape": {"type": "string", "enum": ["round", "oval", "elongated", "pointed"]}, "desc": {"type": "string"},
                       "confidence": {"type": "string", "enum": ["high", "medium", "low"]}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["genera"], "properties": {"genera": {"type": "array", "items": ITEM}}}
SYS = ("You are an ornithologist describing birds' eggs, as a field guide or museum egg collection would show them. For each genus, describe "
       "the TYPICAL egg of its species (if the species differ, the most common look). base: the ground colour as a hex colour, as the egg "
       "looks in daylight (e.g. sky blue #7fc4d8 for an American robin, glossy plum for many tinamous, olive brown for large gulls, white for "
       "owls, kingfishers and woodpeckers, creamy buff for ducks). mark: the colour of the markings as hex, or null if the egg is plain. "
       "style: none (plain), speckle (fine spots), blotch (large patches), scrawl (lines and squiggles, e.g. blackbirds, buntings). gloss: "
       "0 (chalky or matt) to 1 (very glossy, e.g. tinamous, woodpeckers). shape: round (owls, kingfishers), oval (most birds), elongated "
       "(swifts, hummingbirds, grebes), pointed (pear-shaped: shorebirds, murres, penguins). desc: at most 6 words, plain English, like "
       "'pale blue, dark speckles'. confidence: high if well known, medium if inferred from close relatives, low if guessed. Answer for "
       "every genus listed, in the same order, with the genus name exactly as given.")
client = anthropic.Anthropic()
for i in range(0, len(todo), 30):
    chunk = todo[i:i + 30]
    lines = []
    for g in chunk:
        sp = by_genus[g]; f = sp[0]
        lines.append(f"{g} ({f['familyName']}, {f['family']}; {len(sp)} species, e.g. " + ", ".join(x["name"] for x in sp[:3]) + ")")
    m = client.messages.create(model=MODEL, max_tokens=8000, system=SYS, output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                               messages=[{"role": "user", "content": "Genera:\n" + "\n".join(lines)}])
    res = json.loads(next(x.text for x in m.content if x.type == "text"))["genera"]
    got = 0
    for e in res:
        if e["genus"] in chunk: done[e["genus"]] = {k: v for k, v in e.items() if k != "genus"}; got += 1
    json.dump(done, open(OUT, "w"), indent=0)
    print(f"{min(i + 30, len(todo))}/{len(todo)} (+{got}) in {m.usage.input_tokens} out {m.usage.output_tokens}", flush=True)
print("done", len(done), "genera")
