"""Generate the story bible: declaration, cast, canon facts, promises, contracts.

json is the source of truth. The md cast files are rendered from the same data so the
model reads prose and the gates read json — one direction, no divergence.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
STORY = ROOT / "story"
BIBLE = STORY / "bible"
CAST = BIBLE / "cast"


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("  wrote", path.relative_to(ROOT))


# --------------------------------------------------------------------- declaration
DECL = {
    "title": "The Bitter Cup",
    "series": "Rise of the Supreme Master",
    "contest": "rise-of-the-supreme-master",
    "world": {"primary": "western-feudal", "accents": []},
    "genre": ["fantasy", "system and superpowers"],
    "protagonist": "callum_vane",
    "pov": "third limited, past tense, inside the POV character only",
    "tense": "past",
    "target_words": [1500, 1800],
    "target_minutes": [9.0, 11.5],
    "naming_authority": "story_test/naming.json",
    "premise": (
        "Callum Vane fails the trial stone before his House, is disowned by his "
        "betrothed the same hour, and is offered a bitter brew by a one-eyed sweeper "
        "who is not what he seems. Two opposing paths -- iron and aether -- must be "
        "held in one furnace, and the Houses will kill to keep that from happening."
    ),
    "promise": "An outcast who was told he had no furnace will make the Houses answer to him.",
    "lie_protagonist_believes": "If I am useful enough, they will let me back in.",
    "truth_he_learns": "The door was never locked from the inside; it was welded by people who needed him outside.",
}

# --------------------------------------------------------------------- cast
CHARACTERS = {
    "callum_vane": {
        "name": "Callum Vane",
        "role": "protagonist",
        "age": 17,
        "house": "House Vane",
        "wants": ["a name that is his, not the House's", "to be worth the name he was given"],
        "fears": ["that the verdict was right", "that he will beg to be taken back"],
        "secret": "As a child he heard the trial stone answer him -- once -- and told no one.",
        "wound": "His mother was cast out for a failed furnace and died in the Marches.",
        "voice": "Short sentences. Counts things under his breath when frightened. Never explains himself twice.",
        "body": "Chalk-dusted palms, split knuckles, a stone harness worn under his shirt.",
        "knows": ["fact:callum_failed_trial", "fact:betrothal_dissolved", "fact:furnace_dormant"],
        "must_not_know": ["fact:rusk_concord_scar", "fact:varro_takes_cut", "fact:elise_sends_coin"],
        "arc": {"start": "believes the verdict", "end": "believes his own ledger"},
        "backstory": (
            "Raised in the east wing on promises. His mother was put out at the trial stone "
            "when her furnace would not hold, and the House said she died of the cold, which "
            "was true and also a lie. Callum swept the yard for two years to stay near the "
            "stone. He learned the exact sound it makes when it refuses a candidate, and he "
            "has never told anyone that he once heard it make a different sound for him."
        ),
    },
    "dorian_vane": {
        "name": "Dorian Vane",
        "role": "cousin, heir, first antagonist",
        "age": 19,
        "house": "House Vane",
        "wants": ["the charter without the wait", "to be feared in a room he enters"],
        "fears": ["being ordinary", "being compared to his father"],
        "secret": "He paid a clerk to read the trial results a day early.",
        "wound": "His father has never once praised him in public.",
        "voice": "Warm in front of witnesses, precise when alone. Uses people's full names as a warning.",
        "body": "Clean hands. A ring he turns when he is losing.",
        "knows": ["fact:callum_failed_trial", "fact:house_vane_charter", "fact:varro_takes_cut"],
        "must_not_know": ["fact:furnace_ignited"],
        "arc": {"start": "heir with nothing to prove", "end": "heir with everything to lose"},
        "backstory": (
            "Dorian was raised as the answer to a question nobody asked. He is better than "
            "Callum at every form and knows it, which is why losing to him would not matter "
            "and being replaced by him would. He bought the trial results a day early, not "
            "to cheat, but to be ready with the right words when his cousin fell."
        ),
    },
    "elise_hale": {
        "name": "Elise Hale",
        "role": "betrothed, dissolved the match",
        "age": 18,
        "house": "House Hale",
        "wants": ["to save her House's charter", "to be forgiven without having to ask"],
        "fears": ["poverty, which she has seen", "being pitied"],
        "secret": "She still sends coin to the servants' yard anonymously, every month.",
        "wound": "Her House's herb rights expire in three years and no one will say it aloud.",
        "voice": "Formal, complete sentences. Says the cruellest thing in the gentlest register.",
        "body": "Gloves indoors. A coin purse she never opens in front of anyone.",
        "knows": ["fact:betrothal_dissolved", "fact:house_vane_charter"],
        "must_not_know": ["fact:furnace_ignited", "fact:rusk_is_warden"],
        "arc": {"start": "chooses the charter", "end": "chooses the person"},
        "backstory": (
            "House Hale has herb rights for three more years and a debt it cannot service. "
            "Elise dissolved the betrothal because a failed furnace is a liability and she is "
            "the only one in her family who can count. She did it in public because private "
            "mercy would have looked like doubt, and doubt would have cost her House the match "
            "anyway, later and worse."
        ),
    },
    "gideon_rusk": {
        "name": "Gideon Rusk",
        "role": "the sweeper, mentor",
        "age": 61,
        "house": "none -- Warden's Chapter, struck from the roll",
        "wants": ["a student who will outlive him", "to see one furnace hold both currents"],
        "fears": ["dying before the ledger is settled", "that he broke the only candidate he taught"],
        "secret": "He was a Concord candidate once. His furnace ruptured on purpose, to save someone.",
        "wound": "The someone he saved became an Elder who struck him from the roll.",
        "voice": "Monosyllables. Answers questions with worse questions. Never gives an order he cannot enforce.",
        "body": "One eye. A hand that shakes until it holds a blade. Smells of burnt cider.",
        "knows": ["fact:furnace_dormant", "fact:rusk_concord_scar", "fact:rusk_is_warden"],
        "must_not_know": ["fact:elise_sends_coin"],
        "arc": {"start": "hides in a yard", "end": "stands in the open"},
        "backstory": (
            "Forty years on the Marches, then a rupture, then a yard. Rusk keeps the hounds and "
            "the brooms of House Vane and is addressed by no rank at all, which suits him. He "
            "has watched eleven candidates walk to the trial stone. He offers the brew to the "
            "one who does not beg, because begging is what the stone punishes."
        ),
    },
    "marius_thorne": {
        "name": "Marius Thorne",
        "role": "Head Elder of House Vane",
        "age": 58,
        "house": "House Vane",
        "wants": ["order", "the charter renewed without incident"],
        "fears": ["an exception that becomes a precedent"],
        "secret": "He signed the order that put Callum's mother out, and he remembers the date.",
        "wound": "He was right, and it has cost him every night since.",
        "voice": "Recites rules. Says 'we' for decisions he made alone.",
        "body": "Ledger under one arm. A seal he touches before speaking.",
        "knows": ["fact:house_vane_charter", "fact:callum_failed_trial", "fact:elise_sends_coin"],
        "must_not_know": ["fact:rusk_concord_scar"],
        "arc": {"start": "the law", "end": "a man who wrote the law"},
        "backstory": (
            "Thorne has kept House Vane's charter alive for thirty years by never allowing a "
            "single exception. He put out his own sister's son's mother and wrote the date in "
            "the ledger in a steady hand. He believes the charter is the only thing standing "
            "between the House and the Marches, and he is not entirely wrong."
        ),
    },
    "varro": {
        "name": "Varro",
        "role": "Elder of the trial, corrupt judge",
        "age": 44,
        "house": "the Collegium",
        "wants": ["his cut of the Masked Auction", "a Collegium seat that cannot be bought"],
        "fears": ["a written record of anything"],
        "secret": "He takes a percentage of every hall seat sold, and Dorian knows it.",
        "wound": "He was never chosen for a hall and has never said so.",
        "voice": "Courteous. Never lies; only omits. Uses 'I am sure' as a threat.",
        "body": "Gloves that fit. Ink on the second finger.",
        "knows": ["fact:varro_takes_cut", "fact:callum_failed_trial"],
        "must_not_know": ["fact:furnace_ignited"],
        "arc": {"start": "the judge", "end": "the judged"},
        "backstory": (
            "Varro reads the trial results aloud because he likes the sound of his own "
            "impartiality. He has never taken a bribe in coin, only in seats, which he "
            "considers a different thing. He is the reason the Collegium's worst hall exists: "
            "someone has to be sold the bottom."
        ),
    },
    "bracken": {
        "name": "Bracken",
        "role": "ward-hound pup, bonded later",
        "age": 1,
        "house": "the yard",
        "wants": ["to be near the one who feeds it"],
        "fears": ["the dark of the kennel"],
        "secret": "none -- it is a dog, and that is the point",
        "wound": "the runt of a litter the House meant to drown",
        "voice": "does not speak; is spoken to",
        "body": "Too big for its paws. One ear that will not stand.",
        "knows": [],
        "must_not_know": [],
        "arc": {"start": "runt", "end": "bonded"},
        "backstory": (
            "Rusk pulled it out of the bucket. It follows Callum because Callum is the only "
            "person in the yard who is lower than it is."
        ),
    },
}

# --------------------------------------------------------------------- canon facts
FACTS = [
    {"id": "fact:house_vane_charter", "text": "House Vane holds the Marches herb charter; it renews on the Elder's word.", "public": True, "since": "before"},
    {"id": "fact:callum_failed_trial", "text": "Callum Vane failed the trial stone in front of the House.", "public": True, "since": "ch-001"},
    {"id": "fact:betrothal_dissolved", "text": "Elise Hale dissolved her betrothal to Callum in public, the same hour.", "public": True, "since": "ch-001"},
    {"id": "fact:furnace_dormant", "text": "Callum's furnace has never held a current.", "public": True, "since": "ch-001"},
    {"id": "fact:furnace_ignited", "text": "Callum's furnace lit for the first time after the bitter brew.", "public": False, "since": "ch-002"},
    {"id": "fact:rusk_is_warden", "text": "The sweeper Gideon Rusk is a struck Warden of the Chapter.", "public": False, "since": "ch-002"},
    {"id": "fact:rusk_concord_scar", "text": "Rusk's furnace was ruptured on purpose to save another man.", "public": False, "since": "before"},
    {"id": "fact:elise_sends_coin", "text": "Elise anonymously pays coin into the servants' yard every month.", "public": False, "since": "ch-003"},
    {"id": "fact:varro_takes_cut", "text": "Varro takes a share of every Collegium hall seat sold.", "public": False, "since": "before"},
    {"id": "fact:stone_answered_once", "text": "As a child Callum heard the trial stone answer him, once.", "public": False, "since": "before"},
    {"id": "fact:stone_harness_bought", "text": "Callum owns a stone harness, bought on debt from the smith.", "public": False, "since": "ch-003"},
]

# --------------------------------------------------------------------- promises
PROMISES = {
    "p:second_path": {"opened": "ch-001", "due_by": "ch-008", "closed": None, "weight": "primary",
                      "text": "Does the brew really open a second path?"},
    "p:stone_answered": {"opened": "ch-001", "due_by": "ch-020", "closed": None, "weight": "major",
                         "text": "Why did the stone answer a child it now refuses?"},
    "p:concord": {"opened": "ch-002", "due_by": "ch-040", "closed": None, "weight": "primary",
                  "text": "Can one furnace hold iron and aether without rupturing?"},
    "p:elises_coin": {"opened": "ch-003", "due_by": "ch-015", "closed": None, "weight": "minor",
                      "text": "Who is paying the servants' yard, and why?"},
    "p:varro_corrupt": {"opened": "ch-004", "due_by": "ch-012", "closed": None, "weight": "major",
                        "text": "Who bought the trial, and what did it cost them?"},
}

# --------------------------------------------------------------------- chapters
CHAPTERS = [
    {
        "id": "ch-001", "arc": "arc-01", "number": 1,
        "name": "The Trial Stone",
        "plot": (
            "Callum walks to the trial stone before the whole House and it refuses him. "
            "Dorian names him a stone-failed hedge-born in front of the yard; Elise dissolves "
            "the betrothal the same hour with perfect courtesy. That night in the servants' "
            "yard a one-eyed sweeper offers him a bitter brew and says only that it will hurt."
        ),
        "pov": "callum_vane",
        "cast": ["callum_vane", "dorian_vane", "elise_hale", "marius_thorne", "varro", "gideon_rusk"],
        "requires": [],
        "produces": ["fact:callum_failed_trial", "fact:betrothal_dissolved", "fact:furnace_dormant"],
        "promises_open": ["p:second_path", "p:stone_answered"],
        "promises_close": [],
        "must_render_rules": ["r_outcast", "r_second_path", "r_society"],
        "end_on": "the cup is in his hand and the sweeper will not say what it does",
        "words_target": 1650,
    },
    {
        "id": "ch-002", "arc": "arc-01", "number": 2,
        "name": "Bitter Root",
        "plot": (
            "Callum drinks and his furnace lights for the first time -- badly, and at a cost "
            "he can feel in his teeth. Rusk stops pretending to be a sweeper and explains "
            "almost nothing. By dawn Callum understands that the pain is the price, not the "
            "accident, and that Rusk was once more than he is now."
        ),
        "pov": "callum_vane",
        "cast": ["callum_vane", "gideon_rusk", "bracken"],
        "requires": ["fact:callum_failed_trial"],
        "produces": ["fact:furnace_ignited", "fact:rusk_is_warden"],
        "promises_open": ["p:concord"],
        "promises_close": [],
        "must_render_rules": ["r_two_paths", "r_cost_pain", "r_cost_clash", "r_bonded"],
        "end_on": "Rusk names the thing Callum is now carrying: a furnace with two doors, one of them nailed shut",
        "words_target": 1650,
    },
    {
        "id": "ch-003", "arc": "arc-01", "number": 3,
        "name": "What the Sweeper Knows",
        "plot": (
            "Rusk drills him in the yard with a stone harness until his legs fail, and refuses "
            "to teach him anything that could be mistaken for a shortcut. Callum buys the "
            "harness on debt from the smith, and finds an unmarked coin in the yard strongbox "
            "that nobody in the House will account for."
        ),
        "pov": "callum_vane",
        "cast": ["callum_vane", "gideon_rusk", "bracken"],
        "requires": ["fact:furnace_ignited"],
        "produces": ["fact:stone_harness_bought"],
        "promises_open": ["p:elises_coin"],
        "promises_close": [],
        "must_render_rules": ["r_no_shortcuts", "r_physical", "r_spirit"],
        "end_on": "the coin is dated the month his mother was put out",
        "words_target": 1650,
    },
]

ARC = {
    "id": "arc-01",
    "name": "The Refusal",
    "chapters": [c["id"] for c in CHAPTERS],
    "entry_state": [],
    "exit_state": ["fact:callum_failed_trial", "fact:betrothal_dissolved",
                   "fact:furnace_ignited", "fact:rusk_is_warden", "fact:stone_harness_bought"],
    "promises_opened": ["p:second_path", "p:stone_answered", "p:concord", "p:elises_coin"],
    "promises_closed": [],
    "target_words": 1650 * len(CHAPTERS),
}


def main():
    print("story declaration")
    w(STORY / "story.json", DECL)

    print("cast")
    for cid, c in CHARACTERS.items():
        body = [f"---", f"id: {cid}", f"name: {c['name']}", f"role: {c['role']}",
                f"knows: [{', '.join(c['knows'])}]",
                f"must_not_know: [{', '.join(c['must_not_know'])}]", "---", "",
                f"**Wants** " + "; ".join(c["wants"]),
                f"**Fears** " + "; ".join(c["fears"]),
                f"**Voice** {c['voice']}",
                f"**Body** {c['body']}",
                f"**Secret** {c['secret']}", "",
                "## Backstory", "", c["backstory"], ""]
        CAST.mkdir(parents=True, exist_ok=True)
        (CAST / f"{cid}.md").write_text("\n".join(body), encoding="utf-8")
    print(f"  wrote {len(CHARACTERS)} cast files")

    print("canon")
    w(BIBLE / "canon.json", {"facts": FACTS})
    w(BIBLE / "promises.json", PROMISES)
    w(BIBLE / "cast.json", CHARACTERS)

    print("chapters")
    for c in CHAPTERS:
        w(STORY / "chapters" / f"{c['id']}.json", c)
    w(STORY / "arcs" / "arc-01.json", ARC)

    print("\ntotals: %d characters, %d facts, %d promises, %d chapters"
          % (len(CHARACTERS), len(FACTS), len(PROMISES), len(CHAPTERS)))


if __name__ == "__main__":
    main()
