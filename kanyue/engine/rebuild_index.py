"""Derive story/patterns/index.json from every card on disk.

The index used to be written by gen_cards.py from its own deck, which meant a second
generator (gen_endings.py) silently orphaned its cards: the index is the retrieval
surface, so a card not in the index does not exist. Two writers, one file, last one wins
-- that defect costs a whole evening of drafting before anyone notices the cards never
arrived.

So the rule is now: generators only WRITE CARDS. This file is the single owner of the
index, and it derives from the filesystem, not from a deck held in Python.

cost_words is measured from the body, never trusted from front-matter -- a budget that
lies is worse than no budget.

    python rebuild_index.py            # rebuild + validate
    python rebuild_index.py --check    # validate only, exit 1 on any problem
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
PATTERNS = ROOT / "story" / "patterns"
CARDS = PATTERNS / "cards"
INDEX = PATTERNS / "index.json"

MAX_CARD_WORDS = 130
REQUIRED = ("id", "family", "tags", "use_when")

# The retriever's vocabulary. Mirrors the rule->tag map in story_engine.select_cards and
# the tags the ending picker scores on. A card carrying none of these can never be
# selected, so it is library weight with no retrieval path -- reported, never fatal,
# because a stale copy of this list should warn rather than block a build.
RETRIEVABLE = {
    # from story_engine rule map
    "underdog", "public-failure", "shame", "promise", "object", "social", "witnesses",
    "progression", "cost", "sacrifice", "dread", "relationships", "authority",
    "corrupt-judge", "concrete", "sensory", "audio", "economy", "information", "pacing",
    "grounding", "pressure", "obligation", "stakes", "threat", "tension", "deadline",
    "betrayal", "mystery", "escalation", "identity", "depth", "silence", "question",
    # scored by the ending picker / used by later gates
    "cliff", "irony", "image", "arrival", "reversal", "social-shame", "humour",
    "mercy", "pride", "loyalty", "legal", "ritual", "timing", "pity", "frustration",
    "coward", "grounding",
}
# families that are selected by an explicit slot rather than by tag overlap
SLOT_FAMILIES = {"ending"}


def parse_card(path):
    """Front-matter is flat key: value -- no YAML dependency for six keys."""
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        return None, "no front-matter"
    try:
        head, body = raw.split("---", 2)[1], raw.split("---", 2)[2]
    except ValueError:
        return None, "unterminated front-matter"

    meta = {}
    for line in head.strip().splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            meta[k.strip()] = [t.strip().strip("'\"") for t in v[1:-1].split(",") if t.strip()]
        else:
            meta[k.strip()] = v.strip("'\"")
    meta["_body"] = body.strip()
    return meta, None


def scan():
    cards, problems = [], []
    if not CARDS.exists():
        return cards, [f"missing directory: {CARDS}"]
    for p in sorted(CARDS.glob("*.md")):
        meta, err = parse_card(p)
        if err:
            problems.append(f"{p.name}: {err}")
            continue
        missing = [k for k in REQUIRED if k not in meta]
        if missing:
            problems.append(f"{p.name}: missing {missing}")
            continue
        words = len(meta["_body"].split())
        if words > MAX_CARD_WORDS:
            problems.append(f"{p.name}: {words}w over the {MAX_CARD_WORDS}w card budget")
        if p.stem != meta["id"]:
            problems.append(f"{p.name}: id '{meta['id']}' does not match filename")
        if not isinstance(meta.get("tags"), list):
            problems.append(f"{p.name}: tags is not a list")
        elif meta["family"] not in SLOT_FAMILIES and not (set(meta["tags"]) & RETRIEVABLE):
            problems.append(f"{p.name}: no retrievable tag {meta['tags']} -- card is unreachable")
        cards.append({
            "id": meta["id"],
            "family": meta["family"],
            "tags": meta.get("tags", []),
            "provenance": meta.get("provenance", "authored"),
            "cost_words": words,
            "path": f"cards/{p.name}",
        })
    return cards, problems


def main():
    check_only = "--check" in sys.argv
    cards, problems = scan()
    cards.sort(key=lambda c: (c["family"], c["id"]))

    dupes = {}
    for c in cards:
        dupes[c["id"]] = dupes.get(c["id"], 0) + 1
    for cid, n in dupes.items():
        if n > 1:
            problems.append(f"duplicate id: {cid} ({n} files)")

    fams = {}
    for c in cards:
        fams[c["family"]] = fams.get(c["family"], 0) + 1

    print(f"cards on disk: {len(cards)}")
    for f in sorted(fams):
        print(f"  {f:12} {fams[f]:3}")
    print(f"total cost_words: {sum(c['cost_words'] for c in cards)}")
    print(f"avg card: {round(sum(c['cost_words'] for c in cards) / max(1, len(cards)))}w")

    if problems:
        print(f"\n{len(problems)} PROBLEM(S):")
        for p in problems:
            print(f"  ! {p}")
        return 1

    if not check_only:
        INDEX.write_text(json.dumps({"cards": cards}, indent=2, ensure_ascii=False),
                         encoding="utf-8")
        print(f"\nwrote {INDEX.relative_to(ROOT)}")
    else:
        print("\nindex not rewritten (--check)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
