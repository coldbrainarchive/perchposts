# Run 5c: bill and tail SHAPES (AVONET has lengths but not shapes), from family / genus rules.
# Adds to species/out/species_shape.json:
#   bt = bill type: cone (default), hook, parrot, duck, spatula, bent, pouch, shoe (shoebill);  bc = curve (+ down, - up, fraction of bill length)
#   tt = tail type: none (ratites), round (default), fork, wedge, cocked, fan, streamers, racket;  tf = how strong (fork depth, streamer share)
# First match wins: species, then genus, then family. Run after 24_species_proportions.py.
import json
SP = {s["sci"]: s for s in json.load(open("species/out/species.json"))}; FS = json.load(open("species/out/species_shape.json"))

BILL_GENUS = {   # (type, curve)
    **{g: ("cone", .3) for g in ["Numenius", "Plegadis", "Eudocimus", "Threskiornis", "Geronticus", "Bostrychia", "Theristicus", "Lophotibis", "Mesembrinibis", "Phimosus", "Cercibis", "Pseudibis", "Thaumatibis", "Nipponia"]},
    **{g: ("cone", .55) for g in ["Eutoxeres", "Campylorhamphus", "Falculea"]},
    **{g: ("cone", .4) for g in ["Drepanis", "Hemignathus", "Akialoa", "Rhinopomastus", "Epimachus", "Drepanornis"]},
    **{g: ("cone", .2) for g in ["Phaethornis", "Glaucis", "Threnetes", "Anopetia", "Ramphodon", "Arachnothera", "Promerops", "Ptiloris", "Toxostoma", "Certhia", "Upupa", "Clytomyias", "Campylopterus"]},
    **{g: ("cone", .1) for g in ["Apteryx", "Climacteris", "Xiphorhynchus", "Dendrocolaptes", "Lepidocolaptes", "Myzomela", "Acanthorhynchus", "Campylorhynchus", "Cinnyris", "Nectarinia", "Chalcomitra", "Leptocoma", "Aethopyga"]},
    "Recurvirostra": ("cone", -.3), "Xenus": ("cone", -.12), "Limosa": ("cone", -.06), "Platalea": ("spatula", 0),
    "Mergus": ("hook", 0), "Mergellus": ("hook", 0), "Lophodytes": ("hook", 0), "Loxia": ("cone", .15),
}
BILL_FAMILY = {
    "Threskiornithidae": ("cone", .3), "Phoeniculidae": ("cone", .35), "Nectariniidae": ("cone", .18), "Meliphagidae": ("cone", .06), "Certhiidae": ("cone", .15), "Upupidae": ("cone", .12),
    "Dendrocolaptidae": ("cone", .06), "Promeropidae": ("cone", .2), "Bucerotidae": ("cone", .15), "Bucorvidae": ("cone", .15), "Ramphastidae": ("cone", .08),
    "Phoenicopteridae": ("bent", 0), "Pelecanidae": ("pouch", 0), "Balaenicipitidae": ("shoe", 0), "Anatidae": ("duck", 0), "Anhimidae": ("hook", 0),
    **{f: ("parrot", 0) for f in ["Psittacidae", "Psittaculidae", "Cacatuidae", "Strigopidae", "Nestoridae", "Psittrichasiidae"]},
    **{f: ("hook", 0) for f in ["Accipitridae", "Falconidae", "Cathartidae", "Sagittariidae", "Pandionidae", "Strigidae", "Tytonidae", "Laniidae", "Vangidae",
                                "Procellariidae", "Diomedeidae", "Hydrobatidae", "Oceanitidae", "Phalacrocoracidae", "Fregatidae", "Stercorariidae", "Malaconotidae",
                                "Cracticidae", "Laridae", "Spheniscidae", "Sulidae", "Phaethontidae"]},
}
TAIL_SPECIES = {"Tyrannus forficatus": ("fork", .55), "Tyrannus savana": ("fork", .65), "Dicrurus paradiseus": ("racket", .55), "Dicrurus remifer": ("racket", .6),
                "Elanoides forficatus": ("fork", .5), "Gallus gallus": ("wedge", 0)}
TAIL_GENUS = {
    **{g: ("fork", .35) for g in ["Sterna", "Thalasseus", "Onychoprion", "Sternula", "Gelochelidon", "Hydroprogne", "Gygis", "Larosterna", "Milvus", "Chelictinia", "Hydropsalis", "Psalidoprocne", "Hemiprocne", "Apus", "Cypseloides", "Panyptila", "Tachornis", "Cypsiurus"]},
    "Chlidonias": ("fork", .12), "Anous": ("wedge", 0), "Procnias": ("round", 0),
    **{g: ("wedge", 0) for g in ["Pica", "Urocissa", "Cissa", "Dendrocitta", "Temnurus", "Crypsirina", "Cyanopica", "Calocitta", "Psilorhinus", "Phasianus", "Syrmaticus", "Chrysolophus", "Crossoptilon", "Catreus", "Polyplectron",
                                 "Ara", "Anodorhynchus", "Cyanopsitta", "Primolius", "Orthopsittaca", "Diopsittaca", "Psittacula", "Aratinga", "Psittacara", "Pyrrhura", "Thectocercus", "Eupsittula", "Myiopsitta", "Melopsittacus", "Polytelis", "Aprosmictus", "Alisterus", "Platycercus", "Northiella", "Psephotus", "Neophema", "Charmosyna", "Trichoglossus", "Pavo", "Afropavo", "Lophura", "Argusianus", "Rheinardia"]},
    **{g: ("streamers", .55) for g in ["Merops", "Terpsiphone", "Vidua", "Astrapia", "Euplectes", "Aglaiocercus", "Lesbia", "Phaethon", "Menura", "Stercorarius", "Uratelornis", "Prioniturus"]},
    **{g: ("racket", .45) for g in ["Momotus", "Eumomota", "Baryphthengus", "Electron", "Hylomanes"]},
    **{g: ("cocked", 0) for g in ["Scytalopus", "Pteroptochos", "Scelorchilus", "Rhinocrypta", "Teledromas", "Acropternis", "Liosceles", "Psilorhamphus", "Merulaxis", "Eugralla", "Myornis"]},
    **{g: ("fan", 0) for g in ["Rhipidura"]},
}
TAIL_FAMILY = {
    "Hirundinidae": ("fork", .3), "Fregatidae": ("fork", .5), "Dicruridae": ("fork", .25), "Apodidae": ("fork", .12),
    "Cuculidae": ("wedge", 0), "Picidae": ("wedge", 0), "Coliidae": ("wedge", 0), "Phoeniculidae": ("wedge", 0), "Dendrocolaptidae": ("wedge", 0), "Certhiidae": ("wedge", 0),
    **{f: ("none", 0) for f in ["Casuariidae", "Dromaiidae", "Struthionidae", "Rheidae", "Apterygidae"]},   # ratites: no visible tail, a rounded rump
    "Troglodytidae": ("cocked", 0), "Rhipiduridae": ("fan", 0), "Phaethontidae": ("streamers", .65), "Momotidae": ("racket", .45),
}
def pick(sci, sp_rules, genus_rules, fam_rules, default):
    s = SP.get(sci, {}); g = sci.split()[0]
    return sp_rules.get(sci) or genus_rules.get(g) or fam_rules.get(s.get("family")) or default
counts = {}
for sci, f in FS.items():
    bt, bc = pick(sci, {}, BILL_GENUS, BILL_FAMILY, ("cone", 0)); tt, tf = pick(sci, TAIL_SPECIES, TAIL_GENUS, TAIL_FAMILY, ("round", 0))
    f.update({"bt": bt, "bc": bc, "tt": tt, "tf": tf}); counts[("bill", bt if not bc else f"{bt} curved" if bc > 0 else f"{bt} upturned")] = counts.get(("bill", bt if not bc else f"{bt} curved" if bc > 0 else f"{bt} upturned"), 0) + 1
    counts[("tail", tt)] = counts.get(("tail", tt), 0) + 1
json.dump(FS, open("species/out/species_shape.json", "w"))
for k in sorted(counts): print(f"{k[0]:5} {k[1]:16} {counts[k]}")
