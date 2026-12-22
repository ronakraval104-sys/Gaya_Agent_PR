"""Characters, cultures and the relationship graph.

WHY CULTURES ARE TABLES, NOT ADJECTIVES
    "Northern, weathered folk" tells a model nothing it will not already invent. A table
    of what they wear on five specific occasions, what they carry, how they greet, and
    what they will not say aloud is something a chapter can be checked against. That is
    the difference between texture and flavour text.

WHY RELATIONSHIPS ARE DIRECTED EDGES
    Dorian's contempt and Callum's grievance are not the same quantity, and neither is
    symmetrical. Each edge therefore stores what A feels, what B believes A feels, whether
    it is public, when it started, and what a chapter must SHOW for it to be allowed to
    change. A relation that changes without evidence is the most common continuity bug in
    serial fiction, because nobody can point at the page where it changed.

WHY THIS REALM IS WESTERN
    The contest's setting rules require a Western feudal world and Anglo-European names.
    So all five cultures here sit inside a northern-European spectrum -- highland border,
    forest guild, court heartland, coastal trade, river marsh -- and each is distinct in
    clothing, weapons and taboo rather than in continent. The generator is not limited to
    that: world/styles.json carries three further style packs (steppe, imperial east,
    trade coast) marked unapplied, so a future story can be rendered from the same code
    without touching this file's logic.

    python chars_gen.py        # writes world/cultures.json, chars/*.json, chars/relations.json
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
WORLD = ROOT / "world"
CHARS = ROOT / "chars"
NAMING = ROOT / "story_test" / "naming.json"

# ------------------------------------------------------------------ cultures
CULTURES = {
    "vane-march": {
        "state": "1",
        "label": "Vane March -- border lords of wool, iron and stone",
        "seat": "capital",
        "ethnicity": {
            "descriptor": "northern European border stock",
            "hair": "dark auburn to muddy brown, worn long or cropped short",
            "skin": "weathered, wind-red on the cheekbones",
            "eyes": "grey, green, hazel",
            "build": "broad-shouldered, heavy hands, short necks",
            "marks": "chalk dust, split knuckles, old breaks set badly",
        },
        "attire": {
            "formal": "high-collared wool coat, house braid at the shoulder, boots to the knee",
            "travel": "oiled leather over undyed wool, gaiters wrapped to the calf",
            "war": "mail shirt under a quartered surcoat, no crest on the helm",
            "sleep": "linen shift, wool cap, boots kept beside the bed",
            "mourning": "undyed wool, no metal anywhere, sleeves cut short",
        },
        "weapons": ["hand-axe", "long seax", "boar spear", "stone harness (craft, not steel)"],
        "greeting": "forearm to forearm; a bow is what you give a man you do not trust",
        "customs": ["a guest is fed before he is asked his business",
                    "the trial stone answers before the House speaks",
                    "a debt is named aloud or it is not a debt"],
        "taboos": ["never eat before the household has eaten",
                   "never touch another man's harness",
                   "never say a dead woman's name indoors"],
        "palette": ["slate grey", "chalk white", "woad blue", "rust"],
        "food": ["black bread", "salt pork", "hard cheese", "burnt cider"],
    },
    "ashen-reach": {
        "state": "2",
        "label": "Ashen Reach -- charcoal, forest and the Alembic Guild",
        "seat": "capital",
        "ethnicity": {
            "descriptor": "forest and upland stock, guild-mixed",
            "hair": "black to dark brown, often bound back against the smoke",
            "skin": "sallow, smoke-grey at the knuckles",
            "eyes": "brown, dark hazel",
            "build": "lean, long-armed, stooped from low doorways",
            "marks": "burn scars on the forearms, soot in the creases",
        },
        "attire": {
            "formal": "charcoal wool, guild pin worn plainly on the left breast",
            "travel": "hooded cloak, rope belt, satchel of samples",
            "war": "leather jack with sewn plates, soot-blackened",
            "sleep": "coarse shirt, no cap; boots on",
            "mourning": "ash grey, a black cord at the wrist",
        },
        "weapons": ["billhook", "cudgel", "crossbow", "firepot (guild work)"],
        "greeting": "a nod and the guild sign; talk is for indoors",
        "customs": ["a fire is never left without a name spoken to it",
                    "apprentices are silent in the presence of a working still",
                    "the Guild settles its own disputes before the House hears them"],
        "taboos": ["never spill a distillate on the ground",
                   "never bring naked flame into a drying shed",
                   "never ask a guildman what he is making"],
        "palette": ["charcoal", "ash", "amber", "soot black"],
        "food": ["rye bread", "smoked eel", "mushroom pottage", "bitter herb beer"],
    },
    "hollow-crown": {
        "state": "3",
        "label": "Hollow Crownlands -- court, charter and old money",
        "seat": "capital",
        "ethnicity": {
            "descriptor": "court heartland, mixed by generations of marriage",
            "hair": "fair to light brown, oiled and kept",
            "skin": "pale, unweathered; hands kept soft",
            "eyes": "blue, grey, pale brown",
            "build": "tall, narrow, trained rather than worked",
            "marks": "ink on the second finger, a seal-ring's white band",
        },
        "attire": {
            "formal": "brocade coat, long sleeves, fur at the collar, gloves indoors",
            "travel": "riding coat with a hundred buttons, gloves, no mud permitted",
            "war": "polished plate for those who can afford it, padded jack for those who cannot",
            "sleep": "embroidered linen, a knife under the pillow",
            "mourning": "black wool, white gloves, a coin sewn into the hem",
        },
        "weapons": ["longsword", "parrying dagger", "mace (ceremonial, and used)"],
        "greeting": "a bow by rank, precisely measured; the depth is the message",
        "customs": ["the charter is read before any decision is argued",
                    "a favour is never refused at table and never granted after",
                    "the House speaks with one voice or not at all"],
        "taboos": ["never discuss money in the hall",
                   "never correct an Elder in front of the Collegium",
                   "never sit before the seal is set down"],
        "palette": ["deep green", "gilt", "bone white", "blood red"],
        "food": ["white bread", "roast fowl", "spiced wine", "sugar in small dishes"],
    },
    "kell-coast": {
        "state": "4",
        "label": "Kell Dominion -- ports, tide-law and cargo",
        "seat": "capital",
        "ethnicity": {
            "descriptor": "coastal trading stock, sailors and factors",
            "hair": "sandy to black, salt-stiff, often braided",
            "skin": "tanned and salt-burned, freckled across the nose",
            "eyes": "grey-blue, pale brown",
            "build": "wiry, wide through the shoulders, short-legged and strong",
            "marks": "tar under the nails, rope burns, a thumb worn flat",
        },
        "attire": {
            "formal": "wool coat with a fur collar, seal-ring, good boots that have been at sea",
            "travel": "tarred cloak, sea boots, a belt of small pouches",
            "war": "brigandine and boarding axe; no shield, both hands wanted",
            "sleep": "shirt and trousers; a hammock is a bed",
            "mourning": "dark blue, a knot of rope at the belt",
        },
        "weapons": ["cutlass", "boarding axe", "harpoon", "shortbow"],
        "greeting": "a hand on the shoulder and the other man's name; rank is for clerks",
        "customs": ["a contract is witnessed by two men and a coin",
                    "the tide decides the hour, not the lord",
                    "cargo is counted twice: once at the quay, once at the door"],
        "taboos": ["never whistle aboard",
                   "never weigh a man's word against his manifest",
                   "never sail on the turn of a feast day"],
        "palette": ["sea blue", "tar black", "rope brown", "verdigris"],
        "food": ["salted fish", "ship's biscuit", "onion stew", "rum cut with water"],
    },
    "tide-province": {
        "state": "5",
        "label": "Tide Provinces -- marsh, ferry and river law",
        "seat": "capital",
        "ethnicity": {
            "descriptor": "marsh and river folk",
            "hair": "dark, flat, cut at the jaw",
            "skin": "pale with a green undertone from the water light",
            "eyes": "brown, very dark",
            "build": "short, deep-chested, long toes",
            "marks": "reed cuts on the shins, mud to the knee in all seasons",
        },
        "attire": {
            "formal": "good wool with shell buttons, boots dried and oiled for the occasion",
            "travel": "oilskin over wool, wading boots to the thigh, a pole",
            "war": "leather and a round shield; the marsh is the armour",
            "sleep": "rough shirt, a reed mat, the door barred with a boat hook",
            "mourning": "green-grey, a reed tied at the wrist",
        },
        "weapons": ["spear", "sling", "gutting knife", "boat hook"],
        "greeting": "a raised open hand, palm out, at a distance",
        "customs": ["the ferryman is owed before the lord is owed",
                    "a body found in the water is buried where it was found",
                    "names are given at the far bank, not the near one"],
        "taboos": ["never call across water after dark",
                   "never take the last eel from a pool",
                   "never carry a fire across a ford"],
        "palette": ["reed green", "silt brown", "mist grey", "iron"],
        "food": ["eel", "reed flour cakes", "duck", "sour beer"],
    },
}

# Three further style packs, deliberately NOT applied to this realm. They exist so a
# future story can be rendered from the same generator, and so the difference between
# "the world" and "the skin" stays explicit.
STYLE_LIBRARY = {
    "steppe-khanate": {
        "applied": False,
        "ethnicity": "central Asian steppe pastoralists",
        "attire": {"formal": "deel with a silk sash, fur hat by season",
                   "travel": "layered felt and leather, a whole household on horseback",
                   "war": "lamellar over quilted silk", "sleep": "felt tent, boots kept on",
                   "mourning": "undyed felt, no metal, no song"},
        "weapons": ["composite bow", "sabre", "lasso", "horse-pick"],
        "taboos": ["never strike a horse's face", "never step on a threshold"],
    },
    "imperial-east": {
        "applied": False,
        "ethnicity": "east Asian imperial court and scholar-gentry",
        "attire": {"formal": "layered robe with rank badge, sleeves past the wrist",
                   "travel": "short jacket, leg wraps, a staff",
                   "war": "lamellar or paper armour by rank", "sleep": "cotton robe",
                   "mourning": "raw hemp, no ornament, no music"},
        "weapons": ["dao", "spear", "crossbow", "fan (as a signal)"],
        "taboos": ["never hand a blade edge-first", "never write a name in red"],
    },
    "trade-coast": {
        "applied": False,
        "ethnicity": "Indian Ocean trading ports, mixed by cargo",
        "attire": {"formal": "cotton wrap with a worked border, gold at the ear",
                   "travel": "loose cotton, a cloth over the head, bare feet",
                   "war": "quilted coat, curved sword, round buckler",
                   "sleep": "cotton sheet, a mosquito frame", "mourning": "white, unworked"},
        "weapons": ["talwar", "katar", "spear", "sling"],
        "taboos": ["never refuse salt once taken", "never count money in a shrine"],
    },
}

# ------------------------------------------------------------------ characters
# 7 deep (full look/kit/wardrobe) + 9 light (name, place, hook). Light profiles get
# promoted to deep when an arc actually needs them on the page.
DEEP = {
    "callum_vane": {
        "name": "Callum Vane", "kind": "human", "culture": "vane-march",
        "role": "protagonist; failed the trial stone", "age": 17,
        "look": {
            "build": "seventeen and still filling out; heavy in the shoulder, light on his feet",
            "face": "a face that gives everything away and hates itself for it",
            "hair": "dark auburn, cut short by his own hand, badly",
            "eyes": "grey, and they go flat when he is frightened",
            "hands": "chalk-dusted palms, three split knuckles, a callus across the left",
            "marks": "a white line on the forearm from the furnace door",
        },
        "kit": ["a stone harness worn under the shirt", "a knife with no sheath",
                "a chalk stub in his pocket"],
        "wardrobe": {
            "formal": "his father's coat, too long in the sleeve, the house braid unpicked",
            "travel": "oiled leather, gaiters, boots that were someone else's",
            "war": "a mail shirt he has not been given the right to wear",
            "sleep": "shirt and nothing else; the harness stays on",
            "mourning": "the coat with the braid unpicked, and nothing else changed",
        },
        "props": ["the unpicked braid", "chalk stub", "a coin Elise returned"],
    },
    "dorian_vane": {
        "name": "Dorian Vane", "kind": "human", "culture": "vane-march",
        "role": "cousin, heir, first antagonist", "age": 19,
        "look": {
            "build": "tall, narrow, carries his shoulders like a coat he is proud of",
            "face": "handsome in a way he has been told about too often",
            "hair": "light brown, kept",
            "eyes": "hazel, and they never leave the other man's hands",
            "hands": "clean; a ring he turns when he is losing",
            "marks": "none, which is itself a statement",
        },
        "kit": ["a signet ring", "a riding crop he uses on horses only, in public",
                "a purse he opens easily"],
        "wardrobe": {
            "formal": "house colours, braid at both shoulders, gloves indoors",
            "travel": "good leather, a fur-lined cloak",
            "war": "plate that has never been struck",
            "sleep": "linen, and a knife he does not mention",
            "mourning": "black, correct to the inch, and expensive",
        },
        "props": ["the ring", "a ledger page he keeps folded"],
    },
    "elise_hale": {
        "name": "Elise Hale", "kind": "human", "culture": "hollow-crown",
        "role": "betrothed, dissolved the match the same hour", "age": 18,
        "look": {
            "build": "straight-backed, still; she has been trained not to fidget",
            "face": "composed; the mouth does the work the eyes refuse",
            "hair": "fair brown, pinned by a maid in the morning and never touched again",
            "eyes": "pale brown, steady, unreadable by design",
            "hands": "gloved indoors; the left ring finger has a paler band than the rest",
            "marks": "a small burn on the wrist from sealing wax",
        },
        "kit": ["a coin purse she never opens in front of anyone", "a seal",
                "a written list of House Hale's obligations"],
        "wardrobe": {
            "formal": "deep green, gloves, a fur collar that is hers and not her father's",
            "travel": "a riding coat with too many buttons; she counts them",
            "war": "she has never been in a war and does not pretend otherwise",
            "sleep": "linen and a lamp left burning",
            "mourning": "black, and the gloves changed to white",
        },
        "props": ["the purse", "the seal", "a wax seal with his name scratched off"],
    },
    "gideon_rusk": {
        "name": "Gideon Rusk", "kind": "human", "culture": "ashen-reach",
        "role": "the sweeper; struck from the Warden's roll", "age": 61,
        "look": {
            "build": "wiry and bent, and quicker than anything that bent should be",
            "face": "one eye, and the scar argues with the beard",
            "hair": "grey, cut with a knife, the beard uneven",
            "eyes": "the one that remains is pale and does not blink when it should",
            "hands": "shakes until it holds a blade, then does not",
            "marks": "burn scars to the elbow in the pattern of a splash",
        },
        "kit": ["a broom", "a short blade worn under the coat", "a flask of burnt cider"],
        "wardrobe": {
            "formal": "a Warden's coat with the chapter-badge cut away, the holes intact",
            "travel": "the same coat, a rope belt added",
            "war": "no armour; he has opinions about armour",
            "sleep": "fully dressed, on the floor, near the door",
            "mourning": "the coat worn inside out, deliberately, for one day",
        },
        "props": ["the cut-away badge", "the flask", "the broom he does not need"],
    },
    "marius_thorne": {
        "name": "Marius Thorne", "kind": "human", "culture": "hollow-crown",
        "role": "Head Elder of House Vane", "age": 58,
        "look": {
            "build": "thick through the middle, with a clerk's narrow hands",
            "face": "patient; he has outlasted better men and remembers them",
            "hair": "iron grey, combed flat",
            "eyes": "grey; he looks at the seal, not the man",
            "hands": "a ledger under one arm and a seal he touches before speaking",
            "marks": "ink on the second finger like a guildman",
        },
        "kit": ["a ledger", "a seal in a leather case", "three pens, all bad"],
        "wardrobe": {
            "formal": "charcoal, cut plain; the plainness is the power",
            "travel": "a practical cloak and a horse he does not love",
            "war": "a padded jack and the tone of a man who has counted the dead",
            "sleep": "a nightshirt and the ledger on the chair",
            "mourning": "black, and the seal covered in black cloth",
        },
        "props": ["the ledger", "the seal", "a list of names with one crossed out"],
    },
    "varro": {
        "name": "Varro", "kind": "human", "culture": "hollow-crown",
        "role": "Elder of the trial; the Collegium's judge", "age": 44,
        "look": {
            "build": "trim, precise, moves like a man who pays for his boots",
            "face": "courteous; nothing in it is ever wasted",
            "hair": "black, greying at the temple only",
            "eyes": "dark; he watches the room, not the speaker",
            "hands": "gloves that fit; ink on the second finger, kept clean",
            "marks": "a small Collegium mark behind the left ear",
        },
        "kit": ["a judge's rod", "gloves", "a book of the trial's forms"],
        "wardrobe": {
            "formal": "Collegium black with a single silver thread at the cuff",
            "travel": "black wool, a hood, no ornament a thief would want",
            "war": "a judge does not go to war; he signs for it",
            "sleep": "plain linen, and the door locked from the inside",
            "mourning": "black on black, with a white stitch at the collar",
        },
        "props": ["the rod", "the book of forms", "a letter he has not sent"],
    },
    "bracken": {
        "name": "Bracken", "kind": "animal", "culture": "vane-march",
        "role": "ward-hound pup; bonded later", "age": 1,
        "look": {
            "build": "too big for its paws and will be bigger",
            "face": "the brow of something that will be trusted with a gate",
            "hair": "brindle, rough, the ribs still showing",
            "eyes": "one ear that will not stand, one that will",
            "hands": "not applicable; the paws are the size of a man's palm",
            "marks": "a docked tail and a notch in the left ear",
        },
        "kit": ["a rope collar", "a harness it will grow into", "no name-tag"],
        "wardrobe": {
            "formal": "the rope collar",
            "travel": "the harness, borrowed",
            "war": "a spiked collar, made by the smith, not yet worn",
            "sleep": "wherever Callum is",
            "mourning": "it will not understand the day and will wait at the door",
        },
        "props": ["the harness", "a chewed strap"],
    },
}

LIGHT = {
    "wren_ashby": {"name": "Wren Ashby", "culture": "vane-march", "role": "steward of House Vane",
                   "hook": "keeps three sets of accounts: the one shown, the one true, and the one she keeps for herself",
                   "promote_when": "the first chapter where money has to be traced"},
    "aldric_weir": {"name": "Aldric Weir", "culture": "hollow-crown", "role": "Collegium examiner, blade-sworn",
                    "hook": "was failed by the trial stone himself and was never told why",
                    "promote_when": "the first chapter that revisits the trial"},
    "hilda_marle": {"name": "Hilda Marle", "culture": "ashen-reach", "role": "heal-wife and herbalist",
                    "hook": "knows what the bitter brew is and has refused to make it twice",
                    "promote_when": "the first injury that needs more than a bandage"},
    "osric_vale": {"name": "Osric Vale", "culture": "vane-march", "role": "chapel keeper",
                   "hook": "records every death on the east bank, and one name twice",
                   "promote_when": "the first funeral"},
    "tamsin_rook": {"name": "Tamsin Rook", "culture": "vane-march", "role": "kitchen girl; the house's mouth",
                    "hook": "the only person who hears everything and is trusted with nothing",
                    "promote_when": "the first rumour that needs to travel"},
    "edric_sallow": {"name": "Edric Sallow", "culture": "kell-coast", "role": "stablemaster at the capital",
                     "hook": "sells horses to both sides of a feud and calls it bookkeeping",
                     "promote_when": "the first chapter that requires a horse to be borrowed"},
    "sable_corr": {"name": "Sable Corr", "culture": "kell-coast", "role": "Alembic Guild factor at the port",
                   "hook": "will not sell to a House without a charter, and sells to hedge-born anyway",
                   "promote_when": "the first purchase of a grade-two distillate"},
    "rowan_dace": {"name": "Rowan Dace", "culture": "tide-province", "role": "ferryman on the west crossing",
                   "hook": "charges a coin, a promise, or a secret, and prefers the last",
                   "promote_when": "the first crossing that matters"},
    "alder_tarn": {"name": "Alder Tarn", "culture": "ashen-reach", "role": "charcoal burner in the Reach",
                   "hook": "found the furnace cold a day before anyone was told it was cold",
                   "promote_when": "the first chapter that questions the furnace"},
}

# (from, to, type, since_ch, public, a_believes, b_believes, tension)
EDGES = [
    ("callum_vane", "dorian_vane", "grievance", 1, True,
     "He is what I was supposed to be, and he is enjoying it.",
     "Callum wants my place and will say something honest and ruinous.",
     4),
    ("dorian_vane", "callum_vane", "contempt performed as courtesy", 1, True,
     "He is a stone-failed hedge-born who should be grateful for the wall he is given.",
     "Dorian is afraid of me and calls it standards.",
     4),
    ("callum_vane", "elise_hale", "love unresolved, shame on top", 1, False,
     "She saw me fail and did the correct thing; I would do the same in her place and hate myself.",
     "He thinks I chose the House over him, and he is right, and I would do it again.",
     5),
    ("elise_hale", "callum_vane", "obligation dissolved, guilt retained", 1, False,
     "The match is dead. The coin purse is still his.", "not applicable -- he cannot see her ledger",
     3),
    ("marius_thorne", "callum_vane", "duty computed as ledger", 1, True,
     "He is an entry that may yet balance. If not, he is a crossed line.",
     "Marius would spend me and call it the House's need.",
     3),
    ("varro", "callum_vane", "professional appraisal", 1, False,
     "A failed trial is a filing problem. The boy is a problem that talks back.",
     "Varro never lies, so whatever he tells me is a shape I cannot step outside.",
     4),
    ("gideon_rusk", "callum_vane", "recognition, unsentimental", 1, False,
     "He counted something in the yard and got it wrong in a way that matters.",
     "Rusk knows what the cup is and will not say it plainly.",
     3),
    ("callum_vane", "gideon_rusk", "reluctant dependency", 1, False,
     "He gives me worse questions instead of answers, and I keep going back.",
     "not applicable -- he does not think in ledgers",
     2),
    ("bracken", "callum_vane", "bonded", 2, True,
     "This is the one who feeds me and is frightened at night.", "not applicable",
     0),
    ("dorian_vane", "marius_thorne", "apprentice testing the master", 1, True,
     "The old man will die and I will inherit his arithmetic.", "The heir is a ring being turned.",
     2),
    ("elise_hale", "dorian_vane", "courtship under negotiation", 1, True,
     "A Vane is a Vane. This one at least knows what a ledger is.",
     "House Hale will come round once Callum is forgotten.", 3),
    ("marius_thorne", "varro", "alliance of convenience", 1, False,
     "The Collegium's judgement is a tool. Tools are not honoured, they are used.",
     "House Vane needs the trial's authority more than the trial needs House Vane.", 3),
    ("sable_corr", "marius_thorne", "counterparty", 1, False,
     "A House that pays on time is a House worth bending a rule for.",
     "The Guild's price is the Guild's price.", 1),
    ("rowan_dace", "callum_vane", "owes a crossing", 1, False,
     "Never seen him. Heard the name. The name is worth one free crossing.",
     "not applicable", 0),
    ("wren_ashby", "marius_thorne", "keeps the true accounts", 1, False,
     "The Head Elder's version and the true version differ by eleven marks.",
     "Wren keeps excellent accounts, which is why she is kept.", 2),
    ("alder_tarn", "marius_thorne", "unpaid informant", 1, False,
     "The furnace went cold before the House knew. That is a fact with a price.",
     "A charcoal burner's word is worth a penny and a look.", 2),
]


TRIAL_SEAT = "Vanehold"     # House Vane's seat: the trial stone stands in its yard
TRIAL_PRESENT = {"callum_vane", "dorian_vane", "elise_hale", "gideon_rusk",
                 "marius_thorne", "varro", "bracken"}


def load_places():
    p = json.loads((WORLD / "places.json").read_text(encoding="utf-8"))["places"]
    return p


def pick_homes(places):
    """"Home" must be a real place, and the capital of a culture's state is the honest
    default: it is where the institutions are. Named seats override where a character's
    post demands it."""
    caps = {p["state"]: p["name"] for p in places if p["kind"] == "capital"}
    towns = {}
    for p in places:
        if p["kind"] in ("town", "city"):
            towns.setdefault(p["state"], []).append(p["name"])
    homes = {}
    for cid, c in CULTURES.items():
        homes[cid] = {"capital": caps.get(c["state"]), "towns": sorted(towns.get(c["state"], []))}
    return homes


def main():
    places = load_places()
    names = {p["name"] for p in places}
    homes = pick_homes(places)
    CHARS.mkdir(exist_ok=True)

    # cultures
    (WORLD / "cultures.json").write_text(json.dumps({
        "applied": CULTURES,
        "styles": STYLE_LIBRARY,
        "_note": "applied cultures are canon for this serial; styles are unapplied packs "
                 "for future stories, kept so the generator is reusable",
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    # deep profiles
    written, problems = [], []
    for cid, c in DEEP.items():
        h = homes.get(c["culture"], {})
        home = h.get("capital")
        c = dict(c)
        c["id"] = cid
        c["home"] = home
        c["where"] = TRIAL_SEAT if cid in TRIAL_PRESENT else home
        c["depth"] = "deep"
        c["visual"] = {
            "prompt_seed": abs(hash(cid)) % 100000,
            "framing": "three-quarter portrait, medieval European, no text in image",
            "wardrobe_variants": list(c.get("wardrobe", {}).keys()),
        }
        if home not in names:
            problems.append(f"{cid}: home place {home!r} does not exist")
        (CHARS / f"{cid}.json").write_text(json.dumps(c, indent=2, ensure_ascii=False),
                                           encoding="utf-8")
        written.append((cid, c["name"], c["culture"], home))

    for cid, c in LIGHT.items():
        h = homes.get(c["culture"], {})
        home = h.get("capital")
        c = dict(c)
        c["id"] = cid
        c["home"] = home
        c["where"] = home
        c["depth"] = "light"
        c["kind"] = "human"
        c["age"] = None
        if home not in names:
            problems.append(f"{cid}: home place {home!r} does not exist")
        (CHARS / f"{cid}.json").write_text(json.dumps(c, indent=2, ensure_ascii=False),
                                          encoding="utf-8")
        written.append((cid, c["name"], c["culture"], home))

    # relations
    ids = set(DEEP) | set(LIGHT)
    edges = []
    for f, t, typ, since, public, ab, bb, tension in EDGES:
        if f not in ids:
            problems.append(f"edge source {f} is not a character")
            continue
        if t not in ids:
            problems.append(f"edge target {t} is not a character")
            continue
        edges.append({
            "from": f, "to": t, "type": typ, "since_ch": since, "public": public,
            "a_believes": ab, "b_believes": bb, "tension": tension,
            "change_requires": "a scene where both are present and the change is shown",
        })
    (CHARS / "relations.json").write_text(json.dumps({
        "edges": edges,
        "_note": "directed by design: what A feels is not what B feels, and b_believes "
                 "records what B thinks A feels. A relation may only change on the page.",
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    # the naming authority must know every new name, or the NAMES gate fails on real prose
    naming = json.loads(NAMING.read_text(encoding="utf-8"))
    allow = list(naming.get("allow", []))
    added = []
    for cid, c in list(DEEP.items()) + list(LIGHT.items()):
        full = c["name"]
        parts = full.split()
        for token in [full] + parts:
            if token and token not in allow:
                allow.append(token)
                added.append(token)
        naming.setdefault("cast", {})[cid] = {"name": full, "role": c["role"], "alias": []}
    for pl in places:
        for token in [pl["name"]]:
            if token not in allow:
                allow.append(token)
                added.append(token)
    naming["allow"] = allow
    NAMING.write_text(json.dumps(naming, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"cultures: {len(CULTURES)} applied, {len(STYLE_LIBRARY)} style packs stored")
    print(f"characters: {len(DEEP)} deep, {len(LIGHT)} light -> {CHARS}")
    print(f"relations: {len(edges)} directed edges")
    print(f"naming allowlist: +{len(added)} tokens")
    if problems:
        print(f"\n{len(problems)} PROBLEM(S):")
        for p in problems:
            print(f"  ! {p}")
    print("\n  id            name             culture        home")
    for cid, nm, cul, home in written:
        print(f"  {cid:14} {nm:16} {cul:14} {home}")


if __name__ == "__main__":
    main()
