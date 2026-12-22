"""Position ledger, story clock and the three geography gates.

STORY-ONLY BY DECREE (see world/SCOPE.md): nothing here advances by itself. The clock
moves only when a chapter says a journey happened. There is no simulation, no tick, no
standing state that changes between chapters without prose causing it.

WHY A LEDGER AND NOT A `where` FIELD
    A single `where` is a lie the moment a chapter is rewritten: it answers "where is he
    now" when the question is always "where was he on the day of chapter N". So positions
    are recorded per chapter, and a character with no entry inherits the last recorded one
    -- which is true, because people stay put until something moves them.

THE THREE GATES
    DISTANCE   a character cannot cross more ground than the clock allows. This is the
               one that catches teleporting, and it is arithmetic, not judgement.
    LOCATION   every capitalised place-looking name in the prose must exist in
               places.json. Invented geography is how a map rots.
    ATTIRE     advisory only: garment words that belong to no applied culture are flagged,
               because "silk kimono" in a Western feudal hall is drift, and drift is easier
               to prevent than to fix across 60 chapters.

    python world_gates.py init               # bootstrap ch-001 from the cast's `where`
    python world_gates.py show ch-002
    python world_gates.py move ch-004 callum_vane Ashcrown
    python world_gates.py check ch-002 runs/qwen4/ch-002.final.md
    python world_gates.py selftest           # planted defects must all fire
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
WORLD = ROOT / "world"
CHARS = ROOT / "chars"
LEDGER = ROOT / "ledger" / "positions.json"
STORY = ROOT / "story"

GARMENT_WORDS = {
    "coat", "cloak", "boots", "gaiters", "surcoat", "mail", "braid", "gloves", "wool",
    "linen", "shift", "hood", "apron", "belt", "purse", "ring", "pin", "collar", "sleeve",
    "sleeves", "hauberk", "jack", "brigandine", "plate", "helm", "gauntlets", "tunic",
    "hose", "muffler", "shawl", "veil", "kirtle", "doublet", "breeches", "sash", "turban",
    "kimono", "sari", "dhoti", "hanfu", "deel", "kaftan", "sarong", "haori", "obi",
}
# garments from outside the applied cultures. Present only so the gate can name them.
FOREIGN_GARMENTS = {"turban", "kimono", "sari", "dhoti", "hanfu", "deel", "kaftan",
                    "sarong", "haori", "obi"}


def load(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def save(p, data):
    pathlib.Path(p).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(p).write_text(json.dumps(data, indent=2, ensure_ascii=False),
                               encoding="utf-8")


def places():
    return {p["name"]: p for p in load(WORLD / "places.json", {}).get("places", [])}


def chars():
    out = {}
    for f in CHARS.glob("*.json"):
        if f.name == "relations.json":
            continue
        c = load(f)
        out[c["id"]] = c
    return out


def chapter_num(cid):
    return int(str(cid).split("-")[-1])


def ledger():
    return load(LEDGER, {"chapters": {}})


def where_at(cid, chapter, book=None):
    """Positions inherit: a character stays where they were last recorded until a chapter
    moves them. This is not a simulation -- it is the honest reading of 'nobody said he
    travelled'."""
    book = book or ledger()
    target = chapter_num(chapter)
    best = None
    for cid_key, rec in book.get("chapters", {}).items():
        n = chapter_num(cid_key)
        if n <= target:
            at = rec.get("at", {})
            if cid in at and (best is None or n > best[0]):
                best = (n, at[cid])
    if best:
        return best[1]
    c = chars().get(cid)
    return c.get("where") if c else None


def day_at(chapter, book=None):
    book = book or ledger()
    d = book.get("chapters", {}).get(chapter, {}).get("day")
    return d


# ------------------------------------------------------------------ gates
def gate_distance(chapter, book=None):
    """The arithmetic that stops teleporting."""
    book = book or ledger()
    rec = book.get("chapters", {}).get(chapter)
    if not rec:
        return []
    findings = []
    prev = f"ch-{chapter_num(chapter) - 1:03d}"
    prev_rec = book.get("chapters", {}).get(prev)
    if not prev_rec:
        return []
    day_now, day_prev = rec.get("day"), prev_rec.get("day")
    if day_now is None or day_prev is None:
        findings.append({"code": "TIME", "severity": "warn",
                         "msg": f"{chapter} has no day number; travel cannot be checked"})
        return findings
    import travel
    r = travel.Realm()
    for cid, at in rec.get("at", {}).items():
        was = prev_rec.get("at", {}).get(cid)
        if not was or was == at:
            continue
        res = r.days(was, at)
        need = res[0]
        if need is None:
            findings.append({"code": "DISTANCE", "severity": "fail",
                             "msg": f"{cid}: {was} -> {at} has no land route"})
            continue
        have = day_now - day_prev
        if have + 1e-9 < need:
            findings.append({
                "code": "DISTANCE", "severity": "fail",
                "msg": f"{cid}: {was} -> {at} needs {need} days, clock allows {have}"})
    return findings


def gate_location(text, chapter=None):
    """Any capitalised multiword name that looks like a place must exist, or be a person,
    a House, or a known institution. Cheap, and it catches invented geography cold."""
    known = set(places())
    cast_names = set()
    for c in chars().values():
        cast_names.update(str(c["name"]).split())
    for t in load(ROOT / "story_test" / "naming.json", {}).get("allow", []):
        cast_names.add(t)

    findings = []
    seen = set()
    for m in re.finditer(r"\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})?)\b", text):
        name = m.group(1)
        if name in seen:
            continue
        seen.add(name)
        if name in known or name in cast_names:
            continue
        head = name.split()[0]
        if head in cast_names or name.split()[-1] in cast_names:
            continue
        # A place word must be a NAME, not an English word that happens to end in a
        # place suffix. "Instead" ends in "stead", "Threshold" ends in "hold" -- both
        # fired the gate on the first real run, and a noisy gate gets ignored.
        SUFFIXES = ("hold", "gate", "wick", "thorpe", "bury", "ford", "cross",
                    "haven", "mouth", "watch", "keep", "post", "barrow", "ruin",
                    "shrine", "mere", "stones", "pit", "cote", "lea", "worth",
                    "field", "ham", "stead", "hall", "market", "bridge")
        NOT_A_NAME = {"in", "out", "up", "down", "over", "under", "after", "before",
                      "then", "there", "here", "where", "some", "any", "every", "no",
                      "not", "thres", "house", "home", "farm", "bed", "road", "mill",
                      "work", "book", "shep", "gild", "guild", "stea", "whole", "half"}
        hit = next((suf for suf in SUFFIXES if name.lower().endswith(suf)), None)
        if hit and len(name) > len(hit) + 2:
            prefix = name.lower()[:-len(hit)]
            if prefix not in NOT_A_NAME and len(prefix) >= 3:
                findings.append({"code": "LOCATION", "severity": "fail",
                                 "msg": f"place-like name not in places.json: {name!r}"})
    return findings


def gate_attire(text, chapter=None):
    """Advisory. Foreign costume is drift, not a hard error -- a trader from a distant
    port is legitimate -- so this warns and lets the author decide."""
    lowered = text.lower()
    hits = sorted({w for w in FOREIGN_GARMENTS if re.search(rf"\b{w}s?\b", lowered)})
    return [{"code": "ATTIRE", "severity": "warn",
             "msg": f"garment outside the applied cultures: {w}"} for w in hits]


def check(chapter, text=None):
    book = ledger()
    findings = gate_distance(chapter, book)
    if text:
        findings += gate_location(text, chapter)
        findings += gate_attire(text, chapter)
    return findings


# ------------------------------------------------------------------ commands
def cmd_init(a):
    cs = chars()
    rec = {"day": a.day, "at": {cid: c.get("where") or c.get("home") for cid, c in cs.items()}}
    book = ledger()
    book.setdefault("chapters", {})["ch-001"] = rec
    save(LEDGER, book)
    print(f"ch-001: day {a.day}, {len(rec['at'])} characters placed")
    for cid, at in list(rec["at"].items())[:20]:
        print(f"  {cid:14} {at}")


def cmd_show(a):
    book = ledger()
    rec = book.get("chapters", {}).get(a.chapter, {})
    print(f"{a.chapter}: day {rec.get('day', '?')}")
    for cid, at in sorted(rec.get("at", {}).items()):
        print(f"  {cid:14} {at}")


def cmd_move(a):
    book = ledger()
    ch = book.setdefault("chapters", {}).setdefault(a.chapter, {"at": {}})
    ch.setdefault("at", {})[a.character] = a.place
    if a.day:
        ch["day"] = a.day
    save(LEDGER, book)
    print(f"{a.chapter}: {a.character} -> {a.place}")


def cmd_check(a):
    text = pathlib.Path(a.file).read_text(encoding="utf-8") if a.file else None
    findings = check(a.chapter, text)
    if not findings:
        print(f"{a.chapter}: clean")
        return 0
    fails = [f for f in findings if f["severity"] == "fail"]
    for f in findings:
        print(f"  [{f['severity'].upper():4}] {f['code']:9} {f['msg']}")
    return 1 if fails else 0


def cmd_selftest(a):
    """Every gate must fire on a planted defect and stay quiet on clean input. A gate that
    cannot be proved to fire is decoration."""
    book = {"chapters": {
        "ch-001": {"day": 1, "at": {"callum_vane": "Vanehold", "dorian_vane": "Vanehold"}},
        "ch-002": {"day": 2, "at": {"callum_vane": "Ashcrown", "dorian_vane": "Vanehold"}},
    }}
    cases = []

    f = gate_distance("ch-002", book)
    cases.append(("teleport Vanehold->Ashcrown in 1 day", any(x["code"] == "DISTANCE" for x in f), f))

    book_ok = {"chapters": {
        "ch-001": {"day": 1, "at": {"callum_vane": "Vanehold"}},
        "ch-002": {"day": 40, "at": {"callum_vane": "Ashcrown"}},
    }}
    f = gate_distance("ch-002", book_ok)
    cases.append(("same trip over 39 days is legal", not f, f))

    f = gate_location("He rode to Marrowgate before dawn.")
    cases.append(("invented place 'Marrowgate'", any(x["code"] == "LOCATION" for x in f), f))

    f = gate_location("He rode to Vanehold before dawn. Callum Vane said nothing.")
    cases.append(("real place + real name clean", not f, f))

    f = gate_attire("She wore a silk kimono to the hall.")
    cases.append(("foreign garment warns", any(x["code"] == "ATTIRE" for x in f), f))

    f = gate_attire("She wore a wool coat and gloves to the hall.")
    cases.append(("native garment quiet", not f, f))

    bad = 0
    for name, passed, f in cases:
        print(f"  {'ok  ' if passed else 'FAIL'}  {name}")
        if not passed:
            bad += 1
            for x in f:
                print(f"          {x}")
    print(f"\n{len(cases) - bad}/{len(cases)} gate cases behave correctly")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    i = sub.add_parser("init")
    i.add_argument("--day", type=int, default=1)

    s = sub.add_parser("show")
    s.add_argument("chapter")

    m = sub.add_parser("move")
    m.add_argument("chapter")
    m.add_argument("character")
    m.add_argument("place")
    m.add_argument("--day", type=int, default=None)

    c = sub.add_parser("check")
    c.add_argument("chapter")
    c.add_argument("file", nargs="?", default=None)

    sub.add_parser("selftest")

    a = ap.parse_args()
    if a.cmd == "init":
        cmd_init(a)
    elif a.cmd == "show":
        cmd_show(a)
    elif a.cmd == "move":
        cmd_move(a)
    elif a.cmd == "check":
        sys.exit(cmd_check(a))
    else:
        sys.exit(cmd_selftest(a))


if __name__ == "__main__":
    main()
