# Run 1 of the avatar rebuild: sort every species into a SHAPE GROUP (birds in a group share a body plan, e.g. all gulls,
# all pigeons, all parrots). Mostly by family; a few mixed families are split by genus (ducks/geese/swans, gulls/terns,
# pheasants/grouse/partridges/turkeys/peafowl, Old World vultures out of the hawks). Writes species/out/shape_groups.json.
import json, collections

G = {}   # family -> group
def put(group, *fams):
    for f in fams: G[f] = group
# big flightless birds and other non-songbirds
put("Ostriches & rheas", "Struthionidae", "Rheidae"); put("Cassowaries & emu", "Casuariidae"); put("Kiwis", "Apterygidae")
put("Tinamous", "Tinamidae"); put("Megapodes", "Megapodiidae"); put("Guans & curassows", "Cracidae", "Opisthocomidae")
put("Guineafowl", "Numididae"); put("Partridges & quail", "Odontophoridae", "Turnicidae", "Pedionomidae")
put("Ducks", "Anatidae"); put("Geese", "Anhimidae", "Anseranatidae")
put("Pigeons & doves", "Columbidae"); put("Sandgrouse", "Pteroclidae"); put("Bustards", "Otididae"); put("Turacos", "Musophagidae")
put("Cuckoos", "Cuculidae"); put("Nightjars & frogmouths", "Caprimulgidae", "Nyctibiidae", "Steatornithidae", "Podargidae", "Aegothelidae")
put("Swifts", "Apodidae", "Hemiprocnidae"); put("Hummingbirds", "Trochilidae")
put("Rails & coots", "Rallidae", "Sarothruridae", "Heliornithidae", "Mesitornithidae", "Rhynochetidae")
put("Cranes", "Gruidae", "Aramidae", "Psophiidae"); put("Seriemas & secretarybird", "Cariamidae", "Sagittariidae")
put("Plovers", "Charadriidae", "Burhinidae", "Glareolidae", "Pluvianidae", "Pluvianellidae", "Thinocoridae", "Dromadidae", "Chionidae")
put("Sandpipers", "Scolopacidae", "Haematopodidae", "Rostratulidae", "Jacanidae", "Ibidorhynchidae"); put("Stilts & avocets", "Recurvirostridae")
put("Gulls", "Laridae", "Stercorariidae"); put("Auks & puffins", "Alcidae"); put("Flamingos", "Phoenicopteridae"); put("Grebes", "Podicipedidae")
put("Tropicbirds", "Phaethontidae"); put("Loons", "Gaviidae"); put("Penguins", "Spheniscidae")
put("Albatrosses & petrels", "Diomedeidae", "Oceanitidae", "Hydrobatidae", "Procellariidae")
put("Storks", "Ciconiidae", "Scopidae", "Balaenicipitidae"); put("Frigatebirds", "Fregatidae"); put("Boobies & gannets", "Sulidae")
put("Cormorants & anhingas", "Phalacrocoracidae", "Anhingidae"); put("Ibises & spoonbills", "Threskiornithidae")
put("Herons & egrets", "Ardeidae", "Eurypygidae"); put("Pelicans", "Pelecanidae")
put("Vultures", "Cathartidae"); put("Hawks & eagles", "Accipitridae", "Pandionidae"); put("Falcons", "Falconidae")
put("Owls", "Strigidae", "Tytonidae"); put("Mousebirds", "Coliidae"); put("Trogons", "Trogonidae")
put("Hoopoes", "Upupidae", "Phoeniculidae"); put("Hornbills", "Bucerotidae")
put("Kingfishers", "Alcedinidae", "Todidae"); put("Rollers & motmots", "Coraciidae", "Momotidae", "Leptosomidae"); put("Ground-rollers", "Brachypteraciidae")
put("Bee-eaters", "Meropidae"); put("Puffbirds & jacamars", "Bucconidae", "Galbulidae")
put("Barbets", "Lybiidae", "Megalaimidae", "Capitonidae", "Semnornithidae", "Indicatoridae"); put("Toucans", "Ramphastidae")
put("Woodpeckers", "Picidae"); put("Cockatoos", "Cacatuidae"); put("Parrots", "Psittaculidae", "Psittacidae", "Strigopidae")
# songbirds, by build
put("Crows & jays", "Corvidae", "Corcoracidae", "Platylophidae", "Artamidae", "Pityriasidae")
put("Birds-of-paradise & bowerbirds", "Paradisaeidae", "Ptilonorhynchidae", "Cnemophilidae")
put("Lyrebirds", "Menuridae", "Atrichornithidae")
put("Thrushes & chats", "Turdidae", "Muscicapidae", "Petroicidae", "Cinclidae", "Mimidae", "Prunellidae")
put("Starlings", "Sturnidae", "Buphagidae")
put("Waxwings", "Bombycillidae", "Ptiliogonatidae", "Dulidae", "Hypocoliidae", "Hylocitreidae")
put("Tyrant flycatchers", "Tyrannidae", "Tityridae", "Onychorhynchidae", "Oxyruncidae", "Sapayoidae")
put("Manakins, cotingas & broadbills", "Pipridae", "Cotingidae", "Eurylaimidae", "Calyptomenidae", "Philepittidae")
put("Antbirds & ovenbirds", "Thamnophilidae", "Furnariidae", "Formicariidae", "Melanopareiidae", "Conopophagidae")
put("Pittas & antpittas", "Pittidae", "Grallariidae", "Rhinocryptidae", "Orthonychidae", "Pnoepygidae")
put("Treecreepers & nuthatches", "Climacteridae", "Certhiidae", "Salpornithidae", "Tichodromidae", "Sittidae", "Neosittidae")
put("Tits & chickadees", "Paridae", "Remizidae", "Aegithalidae", "Panuridae", "Paradoxornithidae", "Hyliidae", "Stenostiridae")
put("Warblers", "Parulidae", "Phylloscopidae", "Acrocephalidae", "Locustellidae", "Cettiidae", "Sylviidae", "Cisticolidae",
    "Macrosphenidae", "Bernieridae", "Regulidae", "Polioptilidae", "Acanthizidae", "Pardalotidae", "Dasyornithidae",
    "Vireonidae", "Zosteropidae", "Teretistridae", "Peucedramidae", "Erythrocercidae", "Hyliotidae", "Donacobiidae", "Rhagologidae", "Mohouidae")
put("Wrens", "Troglodytidae", "Maluridae", "Acanthisittidae", "Elachuridae")
put("Sparrows & finches", "Passeridae", "Fringillidae", "Emberizidae", "Passerellidae", "Calcariidae", "Estrildidae", "Ploceidae",
    "Viduidae", "Urocynchramidae")
put("Tanagers & cardinals", "Thraupidae", "Cardinalidae", "Mitrospingidae", "Rhodinocichlidae", "Calyptophilidae", "Phaenicophilidae", "Zeledoniidae")
put("Blackbirds & orioles", "Icteridae", "Oriolidae")
put("Swallows", "Hirundinidae"); put("Larks, pipits & wagtails", "Alaudidae", "Motacillidae")
put("Bulbuls & babblers", "Pycnonotidae", "Timaliidae", "Pellorneidae", "Leiothrichidae", "Pomatostomidae", "Psophodidae",
    "Cinclosomatidae", "Picathartidae", "Chaetopidae", "Eupetidae", "Modulatricidae", "Nicatoridae")
put("Shrikes & cuckooshrikes", "Laniidae", "Malaconotidae", "Vangidae", "Pachycephalidae", "Falcunculidae", "Oreoicidae", "Campephagidae",
    "Platysteiridae", "Aegithinidae", "Machaerirhynchidae", "Eulacestomatidae")
put("Fantails, monarchs & drongos", "Rhipiduridae", "Monarchidae", "Dicruridae", "Ifritidae", "Melampittidae")
put("Honeyeaters & sunbirds", "Meliphagidae", "Nectariniidae", "Promeropidae", "Dicaeidae", "Melanocharitidae", "Notiomystidae",
    "Callaeidae", "Paramythiidae", "Chloropseidae", "Irenidae")

GENUS = {   # mixed families split by genus
    "Geese": "Anser Branta Cereopsis Chloephaga Neochen Alopochen Cyanochen Nettapus Plectropterus Sarkidiornis",
    "Swans": "Cygnus Coscoroba",
    "Terns": "Sterna Thalasseus Sternula Chlidonias Gelochelidon Hydroprogne Onychoprion Phaetusa Larosterna Anous Gygis Procelsterna Rynchops",
    "Turkeys": "Meleagris", "Peafowl": "Pavo Afropavo",
    "Grouse": "Tetrao Lyrurus Bonasa Tetrastes Lagopus Dendragapus Falcipennis Centrocercus Tympanuchus Canachites",
    "Pheasants & junglefowl": "Phasianus Chrysolophus Syrmaticus Lophura Crossoptilon Catreus Lophophorus Tragopan Pucrasia Ithaginis Polyplectron Argusianus Rheinardia Gallus",
    "Vultures": "Gyps Aegypius Torgos Trigonoceps Necrosyrtes Neophron Gypohierax Sarcogyps Gypaetus",
    # long-legged members split out of mixed groups (run 1 review: their leg lengths differ a lot from the rest)
    "Ground cuckoos & coucals": "Geococcyx Morococcyx Neomorphus Dromococcyx Centropus Carpococcyx Coua",
    "Caracaras": "Caracara Phalcoboenus Milvago Daptrius Ibycter Herpetotheres",
}
BYGENUS = {g: grp for grp, gs in GENUS.items() for g in gs.split()}

SP = json.load(open("species/out/species.json"))
out, missing = {}, collections.Counter()
for s in SP:
    genus = s["sci"].split()[0]; grp = G.get(s["family"])
    if s["family"] in ("Anatidae", "Laridae", "Phasianidae", "Accipitridae", "Cuculidae", "Falconidae") and genus in BYGENUS: grp = BYGENUS[genus]
    elif s["family"] == "Phasianidae": grp = "Partridges & quail"   # the rest of the pheasant family: partridges, francolins, quail, snowcocks
    if not grp: missing[s["family"]] += 1; continue
    out[s["sci"]] = grp
json.dump(out, open("species/out/shape_groups.json", "w"), indent=0)
cnt = collections.Counter(out.values())
print(len(cnt), "groups,", len(out), "species placed; missing families:", dict(missing))
for g, n in sorted(cnt.items(), key=lambda x: -x[1]): print(f"{n:5}  {g}")
