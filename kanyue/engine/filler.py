"""Road-event seeds and co-location queries. STORY-ONLY, BY DECREE (see world/SCOPE.md).

WHAT THIS IS NOT
    Not a simulator. Nothing here advances the clock, moves a character, changes a border or
    rolls a random encounter that "happens". There is no turn, no tick, no state that differs
    after you call it. The output of every function is either a STRING the author may use or
    a READ-ONLY answer to a question about where people already are.

WHY A SEED AND NOT AN EVENT
    A random encounter generator that mutates the world makes the author its passenger. A
    seed generator hands the author a situation and stops. "A tax-cart has shed a wheel and
    the driver fears lateness more than damage" is a seed; whether it becomes a beat, a
    delay, or nothing is the author's call, made in prose.

ROLLED ONCE
    The seed is a pure function of (route, chapter). Re-running it gives the same seeds, so a
    plan built on them cannot shift under you the way a live dice roll would. A seed you
    cannot reproduce is a gamble wearing the costume of a plan.

    python filler.py seeds Vanehold Ashcrown --chapter ch-004
    python filler.py near Ashcrown --days 6 --chapter ch-004
"""
import argparse
import json
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
WORLD = ROOT / "world"
LEDGER = ROOT / "ledger" / "positions.json"


def _load(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def _map():
    return _load(WORLD / "map.json")


def _legend():
    return _map().get("legend", {})


# ------------------------------------------------------------------ event decks
# Keyed by terrain name from map.json's legend. "any" is drawn for every route.
DECKS = {
    "plain": [
        "A tax-cart has shed a wheel at the crossroads; the driver fears being late more than the damage.",
        "Two households' shepherds argue over a boundary stone someone moved half a rod in the night.",
        "A funeral party walks the road against them, and custom says the living step off it first.",
        "A child sells water from a bucket and will not say who set her to it.",
    ],
    "steppe": [
        "A herd is driven across the road, and the drovers will not break it for anyone's hurry.",
        "A rider keeps pace at a fixed distance, unsaddled, and never closes it.",
        "A boundary cairn has been pulled down and the stones restacked in a pattern no one admits to making.",
    ],
    "forest": [
        "A woodward blocks the path and demands to know whose wood they think they stand in.",
        "A hanged man is cut down by someone who calls him neighbour, and keeps the rope.",
        "Fresh axe-work shows a grove being felled that the charter protects.",
    ],
    "marsh": [
        "The causeway is breached; a peat-cutter offers the safe way for a price he will not name yet.",
        "A body lies facedown in the reeds, and no one will touch it to turn it over.",
        "A light is followed off the path out of desperation, and the one who follows is not missed till morning.",
    ],
    "hills": [
        "A stone circle is in use by people who stop when strangers come and do not resume.",
        "A shepherd's dog comes back alone, three days after the shepherd.",
        "A boundary is being settled with stones thrown by hand, and the losing side is counting aloud.",
    ],
    "mountain": [
        "A pass is closed by a rockfall that fell at a convenient hour, and the men who cleared it are waiting.",
        "A toll is demanded by men with no lord's badge and the numbers to enforce it.",
        "A wayside shrine has been used, and the offering is a thing that belonged to a person.",
    ],
    "pass": [
        "A pass is closed by a rockfall that fell at a convenient hour, and the men who cleared it are waiting.",
        "A toll is demanded by men with no lord's badge and the numbers to enforce it.",
    ],
    "ford": [
        "The ford is swollen; the ferryman is gone and his boat sits on the far bank.",
        "Two men pull a drowning from the water and cannot agree whose field the body belongs to.",
    ],
    "river": [
        "A bridge has a broken rail and a toll-keeper, freshly paid, who swears it is sound.",
        "A barge is grounded with a cargo someone needs moved before dark.",
    ],
    "any": [
        "A messenger is changing horses and has no letter to show, only a token.",
        "A corpse on a gibbet has been cut down and laid out properly by an unknown hand.",
        "A wedding and a funeral meet at the same inn; neither will yield the good room.",
        "A seal is shown and withdrawn before anyone can read the name on it.",
        "Coin changes hands in a doorway, and the payment stops when the payer is seen.",
    ],
}


def _route(a, b):
    """Find the route record between two names, either direction."""
    for r in _load(WORLD / "routes.json").get("routes", []):
        if {r.get("a"), r.get("b")} == {a, b}:
            return r
    return None


def route_terrain(a, b):
    """Terrain names the route crosses, from the road's recorded cell path."""
    r = _route(a, b)
    if not r:
        return set()
    names = {_legend().get(ch) for ch in r.get("crosses", [])}
    return {n for n in names if n}


def seeds(a, b, chapter="ch-001", n=3):
    """Deterministic event seeds for a route in a given chapter. Pure: same input, same output."""
    rng = random.Random(f"{a}->{b}@{chapter}")
    crossed = route_terrain(a, b)
    pools = [DECKS[t] for t in crossed if t in DECKS] + [DECKS["any"]]
    flat = [s for pool in pools for s in pool]
    picks = rng.sample(flat, min(n, len(flat)))
    return {"route": f"{a} -> {b}", "terrain": sorted(crossed), "seeds": picks}


# ------------------------------------------------------------------ co-location
def where_at(cid, chapter):
    """Inherit the last recorded position at or before this chapter (same rule as world_gates)."""
    book = _load(LEDGER).get("chapters", {})
    target = int(str(chapter).split("-")[-1])
    best = None
    for ck, rec in book.items():
        if int(str(ck).split("-")[-1]) <= target:
            at = rec.get("at", {})
            if cid in at and (best is None or int(str(ck).split("-")[-1]) > best[0]):
                best = (int(str(ck).split("-")[-1]), at[cid])
    return best[1] if best else None


def who_near(place, days, chapter, mode="foot"):
    """Everyone already positioned within N travel-days of a place. Read-only: discovers a
    chance meeting instead of inventing one. Uses the real road graph, so it cannot lie."""
    import travel
    realm = travel.Realm()
    book = _load(LEDGER).get("chapters", {})
    cast = set()
    for rec in book.values():
        cast.update(rec.get("at", {}))
    out = []
    for cid in sorted(cast):
        here = where_at(cid, chapter)
        if not here:
            continue
        if here == place:
            out.append({"character": cid, "from": here, "days": 0.0})
            continue
        d = realm.days(here, place, mode=mode)
        need = d[0]
        if need is not None and need <= days:
            out.append({"character": cid, "from": here, "days": need})
    out.sort(key=lambda r: (r["days"], r["character"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("seeds")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--chapter", default="ch-001")
    s.add_argument("--n", type=int, default=3)

    n = sub.add_parser("near")
    n.add_argument("place")
    n.add_argument("--days", type=float, default=5)
    n.add_argument("--chapter", default="ch-001")

    a = ap.parse_args()
    if a.cmd == "seeds":
        r = seeds(a.a, a.b, a.chapter, a.n)
        print(f"{r['route']}  (crosses: {', '.join(r['terrain']) or 'n/a'})")
        for i, s in enumerate(r["seeds"], 1):
            print(f"  {i}. {s}")
    else:
        rows = who_near(a.place, a.days, a.chapter)
        print(f"Within {a.days:g} days of {a.place} at {a.chapter}:")
        if not rows:
            print("  (nobody)")
        for r in rows:
            tag = "here" if r["days"] == 0 else f"{r['days']:.1f}d from {r['from']}"
            print(f"  {r['character']:14} {tag}")


if __name__ == "__main__":
    main()
