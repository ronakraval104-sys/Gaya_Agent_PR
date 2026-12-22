"""Invariant checks for the world model. Run before drafting, and after any regeneration.

Every one of these failures is a chapter-level defect waiting to happen:

  - a character whose home or position is not a real place  -> scene in a village that
    does not exist, and no gate can catch it because the name looks plausible
  - a place with no land route                              -> travel that cannot happen
  - a culture with no state, or a state with no culture      -> clothing descriptions
    from nowhere, which is the exact failure the style packs exist to prevent
  - a wardrobe missing an occasion                          -> the model invents court dress
  - a relation endpoint that is not a character             -> a relationship with nobody
  - a character name absent from the naming authority        -> the NAMES gate fires on
    prose that is actually correct, so the author starts ignoring the gate

    python world_lint.py            # exit 1 on any failure
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
WORLD = ROOT / "world"
CHARS = ROOT / "chars"
NAMING = ROOT / "story_test" / "naming.json"
OCCASIONS = ("formal", "travel", "war", "sleep", "mourning")


def rj(p, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def main():
    fails, warns = [], []
    places = {p["name"]: p for p in rj(WORLD / "places.json", {}).get("places", [])}
    routes = rj(WORLD / "routes.json", {}).get("routes", [])
    cultures = rj(WORLD / "cultures.json", {}).get("applied", {})
    naming = rj(NAMING, {})
    allow = set(naming.get("allow", []))

    if not places:
        fails.append("world/places.json is empty -- run worldgen.py")

    # routes: both ends must exist, leagues must be positive
    for r in routes:
        for side in ("a", "b"):
            if r[side] not in places:
                fails.append(f"route {r['a']} <-> {r['b']}: {side}={r[side]!r} is not a place")
        if not (r.get("leagues") or 0) > 0:
            fails.append(f"route {r['a']} <-> {r['b']}: non-positive leagues")

    # cultures <-> states
    states = {p["state"] for p in places.values() if p["state"] != "0"}
    covered = {c.get("state") for c in cultures.values()}
    for s in sorted(states - covered):
        fails.append(f"state {s} has no culture -- nobody knows what these people wear")
    for s in sorted(covered - states):
        fails.append(f"culture maps to state {s} which owns no land")
    for cid, c in cultures.items():
        for occ in OCCASIONS:
            if not c.get("attire", {}).get(occ):
                fails.append(f"culture {cid}: missing attire.{occ}")
        if not c.get("weapons"):
            fails.append(f"culture {cid}: no weapons")

    # characters
    chars = {}
    for f in CHARS.glob("*.json"):
        if f.name == "relations.json":
            continue
        c = json.loads(f.read_text(encoding="utf-8"))
        chars[c["id"]] = c
        for field in ("home", "where"):
            if c.get(field) not in places:
                fails.append(f"{c['id']}: {field}={c.get(field)!r} is not a place")
        if places.get(c.get("home"), {}).get("isolated"):
            warns.append(f"{c['id']}: home {c['home']} is an island with no land route")
        if c.get("culture") not in cultures:
            fails.append(f"{c['id']}: culture {c.get('culture')!r} unknown")
        if c.get("depth") == "deep":
            if c.get("kind") == "human":
                for occ in OCCASIONS:
                    if not c.get("wardrobe", {}).get(occ):
                        fails.append(f"{c['id']}: wardrobe missing {occ}")
            if not c.get("look"):
                fails.append(f"{c['id']}: deep profile with no look")
            if not c.get("kit"):
                fails.append(f"{c['id']}: deep profile with no kit")
        for token in str(c["name"]).split():
            if token not in allow:
                fails.append(f"{c['id']}: name token {token!r} not in naming.json allow")

    # relations
    rel = rj(CHARS / "relations.json", {"edges": []})
    for e in rel.get("edges", []):
        if e["from"] not in chars:
            fails.append(f"relation from {e['from']}: not a character")
        if e["to"] not in chars:
            fails.append(f"relation to {e['to']}: not a character")
        if not (0 <= e.get("tension", 0) <= 5):
            fails.append(f"relation {e['from']}->{e['to']}: tension out of range")

    # place names must be nameable in prose
    for name in places:
        if name not in allow:
            warns.append(f"place {name} not in naming allowlist -- the NAMES gate will fire")

    print(f"places {len(places)} | routes {len(routes)} | cultures {len(cultures)} | "
          f"characters {len(chars)} | relations {len(rel.get('edges', []))}")
    if warns:
        print(f"\n{len(warns)} warning(s):")
        for w in warns[:12]:
            print(f"  ~ {w}")
    if fails:
        print(f"\n{len(fails)} FAILURE(S):")
        for f in fails:
            print(f"  ! {f}")
        return 1
    print("\nworld model: all invariants hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
