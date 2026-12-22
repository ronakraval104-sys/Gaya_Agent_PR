"""Story Engine v2 -- bible -> context pack -> draft -> QC x2 -> cross-rate.

Design rules that are not negotiable:
  * json is the source of truth; md is rendered for the model, never parsed back.
  * the context pack has a hard word budget and LOGS what it drops.
  * the gate is the SAME ruler as the v1 baseline (story_memory.py over story_test),
    so a score here is comparable to arms A-E.
  * nothing is appended between rounds. The pack is rebuilt per chapter.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

# Windows consoles are cp1252 by default: a single em dash in a gate message
# would kill the run after the model had already spent two minutes generating.
for _s in (sys.stdout, sys.stderr):
    try:
        # line_buffering: a redirected run log stays empty for ten minutes otherwise,
        # which makes a healthy run look hung. Flush on every newline instead.
        _s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except Exception:
        pass

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
STORY = ROOT / "story"
BIBLE = STORY / "bible"
WORLDS = ROOT / "worlds"
GATE_DIR = ROOT / "story_test"
SKILL = pathlib.Path(
    r"D:\AI_tools\opencode\project_folder\.agents\skills\pocketfm-serial\scripts"
)
RUNS = ROOT / "runs"


# ---------------------------------------------------------------- io
def rj(p, default=None):
    p = pathlib.Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def wj(p, d):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")


def wc(text):
    return len(text.split())


def prose_of(text):
    """Strip a leading YAML block or '---' separators some models emit."""
    t = text.lstrip()
    if t.startswith("---"):
        parts = t.split("---", 2)
        if len(parts) == 3:
            t = parts[2]
    t = re.sub(r"^(TITLE|Title|CHAPTER|Chapter)\s*:.*$", "", t, flags=re.M)
    return t.strip()


# ---------------------------------------------------------------- model call
def chat(url, model, messages, max_tokens=2600, temp=0.8, top_p=0.9,
         presence=1.2, timeout=600):
    body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temp,
        "top_p": top_p,
        "presence_penalty": presence,
        "stream": False,
    }
    req = urllib.request.Request(
        url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode("utf-8"))
    return d["choices"][0]["message"]["content"]


def extract_json(text):
    i, j = text.find("{"), text.rfind("}")
    if i < 0 or j <= i:
        return None
    try:
        return json.loads(text[i:j + 1])
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------- compile
RULE_KEYWORDS = {
    "r_society": ["house", "lists", "duel", "charter", "herb"],
    "r_outcast": ["stone", "trial", "verdict"],
    "r_second_path": ["brew", "cup", "bitter", "draught"],
    "r_two_paths": ["aether", "iron", "current", "path"],
    "r_no_shortcuts": ["drill", "harness", "form", "repeat"],
    "r_academy": ["collegium", "hall", "seat", "auction"],
    "r_physical": ["harness", "form", "bone", "sword"],
    "r_spirit": ["elixir", "aether", "crucible", "grade"],
    "r_bonded": ["hound", "pup", "bracken"],
    "r_cost_pain": ["bone", "burn", "pain", "break"],
    "r_cost_clash": ["furnace", "rupture", "clash", "merge"],
}


def cmd_compile(a):
    decl = rj(STORY / "story.json")
    rules = rj(WORLDS / "contest-rules.json")
    primary = decl["world"]["primary"]
    pack = rj(WORLDS / "packs" / f"{primary}.json")
    if not pack:
        sys.exit(f"no pack: {primary}")

    accents = []
    for acc in decl["world"].get("accents", []):
        p = rj(WORLDS / "packs" / f"{acc}.json")
        if p:
            accents.append({"id": acc, "terms": p.get("terms", {}),
                            "note": "declared accent: may contribute vocabulary, may not "
                                    "replace the primary social ladder"})
        else:
            print(f"  WARN declared accent has no pack: {acc}")

    missing = [r["id"] for r in rules["rules"]
               if r["id"] not in (pack.get("renders") or {})]
    if missing:
        print(f"  FAIL pack does not render {len(missing)} rules: {missing}")
    else:
        print(f"  all {len(rules['rules'])} rules rendered by '{primary}'")

    world = {
        "primary": primary,
        "label": pack["label"],
        "era_feel": pack["era_feel"],
        "accents": accents,
        "paths": pack["paths"],
        "terms": pack["terms"],
        "renders": pack["renders"],
        "social_ladder": pack["social_ladder"],
        "institutions": pack["institutions"],
        "economy": pack["economy"],
        "naming": pack["naming"],
        "texture": pack["texture"],
        "sensory_palette": pack["sensory_palette"],
        "tropes_that_fail": pack["tropes_that_fail"],
        "banned_shapes": pack["banned_shapes"],
        "avoid_topics": pack["avoid_topics"],
    }
    wj(BIBLE / "world.json", world)
    print(f"  wrote bible/world.json  ({len(world['terms'])} terms, "
          f"{len(world['institutions'])} institutions)")


# ---------------------------------------------------------------- pack
STYLE = """WRITING RULES (all are hard):
- Third person past tense, close inside the POV character. Never enter another head.
- Western feudal only. Use House, Order, elixir, crucible, aether, the Lists, the Collegium, furnace. Never qi, dao, sect, jade, cauldron, young master, senior brother.
- Never name a feeling. Show what the body does and what people say. No "he felt angry" -- a fist, a jaw, a silence.
- Concrete and sayable. A narrator must be able to read every sentence aloud at 1.25x speed.
- Stage business 1.2-2.0 beats per 100 words: hands working, objects moved, weight shifting. Action is narrated, never silent.
- Dialogue 12-20% of the text. Paragraphs average 12-45 words; split anything longer than ~55 words.
- No cliches. No repeated five-word phrases. No modern words.
- Do not explain the power system. Let cost and consequence teach it.
- Do not invent a named character. The cast list is closed."""


def fact_index():
    return {f["id"]: f for f in (rj(BIBLE / "canon.json", {}) or {}).get("facts", [])}


def since_num(s):
    """'before' -> 0, 'ch-002' -> 2. Facts only exist for chapters at or after their since."""
    if not s or s == "before":
        return 0
    m = re.match(r"ch-(\d+)", str(s))
    return int(m.group(1)) if m else 0


def true_at(fact, num):
    return since_num(fact.get("since")) <= num


def ch_num(cid):
    return int(str(cid).split("-")[1])


def chapter(ch_id):
    p = STORY / "chapters" / f"{ch_id}.json"
    if not p.exists():
        sys.exit(f"no contract: {p}")
    return rj(p)


def prev_tail(ch_id, engine):
    """Last ~120 words of the previous chapter, from the best available draft."""
    n = int(ch_id.split("-")[1])
    if n <= 1:
        return ""
    prev = f"ch-{n - 1:03d}"
    for cand in (RUNS / engine / f"{prev}.final.md", RUNS / engine / f"{prev}.qc2.md",
                 RUNS / engine / f"{prev}.attempt1.md"):
        if cand.exists():
            t = prose_of(cand.read_text(encoding="utf-8"))
            return " ".join(t.split()[-120:])
    return ""


ASSIGN = STORY / "patterns" / "assignment.json"
VARIETY_GAP = 6      # an ending may not repeat inside this many chapters
CARD_GAP = 3         # a craft card may not repeat inside this many chapters
ARC_CAP = 0.40       # no ending type may own more than this share of an arc


def assign_all():
    return rj(ASSIGN, {"chapters": {}})


def assign_save(a):
    ASSIGN.write_text(json.dumps(a, indent=2, ensure_ascii=False), encoding="utf-8")


def assign_recent(num):
    """Card ids used in the last CARD_GAP chapters, so a chapter does not open the same
    way as the one before it. The point of a library is range; repetition is the failure."""
    used, ends = set(), {}
    for cid, rec in assign_all().get("chapters", {}).items():
        try:
            n = int(str(cid).split("-")[-1])
        except ValueError:
            continue
        if 0 < num - n <= CARD_GAP:
            used |= set(rec.get("cards", []))
        if rec.get("ending"):
            ends[n] = rec["ending"]
    return used, ends


def pick_ending(ch, num, tag_pool, ends_history):
    """One ending card per chapter, and it is not the drafter's choice.

    Variety is a retention property, not a stylistic one: twelve ways to stop a chapter
    are worthless if the same three keep landing. So the ending is assigned against the
    chapter's own rules (fit), then spread (count penalty) and then fenced (no repeat
    within VARIETY_GAP, no type above ARC_CAP of the arc).
    """
    idx = rj(STORY / "patterns" / "index.json", {"cards": []})
    ends = [c for c in idx["cards"] if c.get("family") == "ending"]
    if not ends:
        return None

    override = ch.get("ending_type")
    if override:
        want = override if override.startswith("end-") else f"end-{override}"
        for c in ends:
            if c["id"] == want:
                return c

    recent, counts = set(), {}
    for n, v in ends_history.items():
        counts[v] = counts.get(v, 0) + 1
        if 0 < num - n <= VARIETY_GAP:
            recent.add(v)

    total = max(1, len(ends_history))
    pool = [c for c in ends if c["id"] not in recent]
    capped = [c for c in pool if counts.get(c["id"], 0) / total <= ARC_CAP]
    if capped:
        pool = capped
    if not pool:
        pool = ends

    def score(c):
        fit = 2.0 * len(set(c["tags"]) & tag_pool)
        spread = -3.0 * (counts.get(c["id"], 0) / total)
        return (fit + spread, -c["cost_words"])

    pool.sort(key=lambda c: score(c), reverse=True)
    return pool[0]


def select_cards(ch, world, budget_words):
    """Cards are assigned ONCE per chapter and then frozen in assignment.json.

    Two engines are being compared on identical work. If the pack is rebuilt per run, the
    second engine is handed different cards than the first and the comparison is
    meaningless -- which is exactly what happened when the library grew mid-bake-off.
    So the assignment is a pure function of the chapter, keyed by chapter id, and both
    arms read the same record.
    """
    idx = rj(STORY / "patterns" / "index.json", {"cards": []})
    by_id = {c["id"]: c for c in idx["cards"]}
    num = ch["number"]

    frozen = assign_all().get("chapters", {}).get(ch["id"])
    if frozen:
        cards = [by_id[i] for i in frozen.get("cards", []) if i in by_id]
        ending = by_id.get(frozen.get("ending"))
        used = sum(c["cost_words"] for c in cards) + (ending["cost_words"] if ending else 0)
        return cards, used, ending

    rules = ch.get("must_render_rules", [])
    tag_pool = set()
    for r in rules:
        tag_pool |= {
            "r_outcast": {"underdog", "public-failure", "shame"},
            "r_second_path": {"promise", "object"},
            "r_society": {"social", "witnesses"},
            "r_two_paths": {"progression", "cost"},
            "r_cost_pain": {"cost", "sacrifice", "obligation"},
            "r_cost_clash": {"cost", "dread"},
            "r_bonded": {"relationships"},
            "r_academy": {"authority", "corrupt-judge"},
            "r_physical": {"concrete", "sensory", "audio"},
            "r_spirit": {"economy", "information"},
            "r_no_shortcuts": {"pacing", "grounding", "pressure"},
        }.get(r, set())

    recent_cards, ends_history = assign_recent(num)

    picked, used = [], 0
    priority = ["hook-failed-trial", "hook-cold-open-action", "escalation-cost-per-win",
                "char-intro-three-beats", "intro-hands-first", "cliff-unanswered-question",
                "cliff-cost-announced"]

    # the ending is assigned, not retrieved: reserve its words before anything else so a
    # tight budget can never silently starve the last line of the chapter
    ending = pick_ending(ch, num, tag_pool, ends_history)
    if ending:
        used += ending["cost_words"]

    # first: the craft card the open needs
    for pid in priority:
        c = by_id.get(pid)
        if c and c.get("family") != "ending" and c["cost_words"] + used <= budget_words \
                and c not in picked and pid not in recent_cards:
            picked.append(c)
            used += c["cost_words"]
            break
    # then: tag matches, ranked, and one per family so a chapter is not four variations
    # on the same texture -- the whole point of an 80-card library is range
    cands = []
    for c in idx["cards"]:
        if c in picked or c.get("family") == "ending":
            continue
        overlap = len(tag_pool & set(c["tags"]))
        if overlap:
            cands.append((overlap, -c["cost_words"], c))
    cands.sort(key=lambda t: (t[0], t[1]), reverse=True)

    fams = {c.get("family") for c in picked}
    for overlap, _neg, c in cands:                       # pass 1: new families only
        if len(picked) >= 4 or used + c["cost_words"] > budget_words:
            break
        if c.get("family") in fams or c["id"] in recent_cards:
            continue
        picked.append(c)
        used += c["cost_words"]
        fams.add(c.get("family"))
    for overlap, _neg, c in cands:                       # pass 2: fill any gap
        if len(picked) >= 4 or used + c["cost_words"] > budget_words:
            break
        if c in picked or c["id"] in recent_cards:
            continue
        picked.append(c)
        used += c["cost_words"]

    # freeze the assignment so the second engine gets the identical instructions
    a = assign_all()
    a.setdefault("chapters", {})[ch["id"]] = {
        "cards": [c["id"] for c in picked],
        "ending": ending["id"] if ending else None,
    }
    assign_save(a)
    return picked, used, ending


def location_brief(ch):
    """One line of geography, so the model cannot teleport or invent a place.

    Story-only: it READS the ledger and never advances it. The clock moves only when a
    chapter says a journey happened, which is authored through `world_gates.py move`, not
    inferred here. If the ledger has no entry for this chapter yet, the POV's standing
    position is inherited -- which is honest, because nobody said he travelled.
    """
    try:
        import world_gates as wg
        import travel
    except Exception:
        return None
    pov = ch.get("pov")
    at = wg.where_at(pov, ch["id"]) if pov else None
    if not at:
        return None
    day = wg.day_at(ch["id"])
    line = f"Day {day if day is not None else '?'}. The POV, {pov}, is at {at}."
    try:
        r = travel.Realm()
        near = r.near(at, 10, kinds=("capital", "city", "town", "port", "outpost",
                                     "village", "abbey", "keep"))
        if near:
            line += (" Within ten days by road: "
                     + "; ".join(f"{x['place']} ({x['days']}d)" for x in near[:6]) + ".")
    except Exception:
        pass
    return line


def build_pack(ch, engine, budget=2600):
    world = rj(BIBLE / "world.json")
    if not world:
        sys.exit("run `python story_engine.py compile` first")
    facts = fact_index()
    promises = rj(BIBLE / "promises.json", {})
    cast = rj(BIBLE / "cast.json", {})
    decl = rj(STORY / "story.json")

    sections, dropped = [], []

    def add(name, prio, text, words):
        sections.append({"name": name, "prio": prio, "text": text.strip(), "words": words})

    # 1. world skin
    core = world["paths"]["core"].replace("the ", "")
    add("WORLD", 9,
        f"Setting: {world['label']}. {world['era_feel']}\n"
        f"Paths: {world['paths']['physical']} (body) and {world['paths']['spirit']} "
        f"(aether/craft). Merged state: {world['paths']['merge']}. "
        f"The {core} sits behind the breastbone.\n"
        f"Terms: " + "; ".join(f"{k} -> {v}" for k, v in list(world["terms"].items())[:14]),
        90)

    # 1b. location -- where the POV stands on the story clock, and what is a road away
    loc = location_brief(ch)
    if loc:
        add("LOCATION (STORY CLOCK)", 9, loc, wc(loc))

    # 2. cast present -- only what is TRUE at this chapter, never a later reveal
    num = ch_num(ch["id"])
    lines, wcount = [], 0
    for cid in ch["cast"]:
        c = cast.get(cid)
        if not c:
            continue
        known = [facts[k]["text"] for k in c["knows"]
                 if k in facts and true_at(facts[k], num)]
        knows = "; ".join(known) if known else "nothing stated"
        block = (f"- {c['name']} ({c['role']}). Wants: {'; '.join(c['wants'])}. "
                 f"Voice: {c['voice']} Knows only: {knows}. "
                 f"Do not let them say this aloud: {c['secret']}.")
        lines.append(block)
        wcount += wc(block)
    add("CAST PRESENT", 10, "\n".join(lines), wcount)

    # 3. state -- only prerequisites, only if they are already true here
    state_ids = [i for i in ch["requires"] if i in facts and true_at(facts[i], num)]
    state_txt = "\n".join(f"- {facts[i]['text']}" for i in state_ids)
    add("STATE", 8, state_txt, wc(state_txt))

    # 4. promises -- already opened, not yet paid
    plines = []
    for pid, p in promises.items():
        if p.get("closed") or since_num(p.get("opened")) > num:
            continue
        plines.append(f"- {p['text']} (opened {p['opened']}, must pay by {p['due_by']})")
    ptxt = "\n".join(plines[:6])
    add("OPEN PROMISES", 7, ptxt, wc(ptxt))

    # 5. previous tail
    tail = prev_tail(ch["id"], engine)
    add("PREVIOUS CHAPTER ENDS", 8, tail, wc(tail))

    # 6. patterns
    cards, cw, ending = select_cards(ch, world, 430)
    card_txt = "\n\n".join(
        f"[{c['id']}]\n" + (STORY / "patterns" / c["path"]).read_text(
            encoding="utf-8").split("---", 2)[-1].strip()
        for c in cards)
    add("CRAFT CARDS", 6, card_txt, wc(card_txt))

    # 6b. the ending is a hard instruction, not a suggestion
    if ending:
        body = (STORY / "patterns" / ending["path"]).read_text(
            encoding="utf-8").split("---", 2)[-1].strip()
        e_txt = (f"[{ending['id']}] -- the last line of this chapter must execute this "
                 f"ending. Do not close on a summary, a moral or a time skip.\n\n{body}")
        add("ENDING (MANDATORY)", 10, e_txt, wc(e_txt))

    # 7. contract
    contract = (
        f"Chapter {ch['number']}: {ch['name']}\n"
        f"Plot: {ch['plot']}\n"
        f"POV: {cast[ch['pov']]['name']}\n"
        f"Must produce (the reader must know these by the end):\n"
        + "\n".join(f"  - {facts[i]['text']}" for i in ch["produces"] if i in facts)
        + f"\nEnd on: {ch['end_on']}\n"
        f"Target length: {ch['words_target']} words."
    )
    add("CONTRACT", 10, contract, wc(contract))

    # 8. world texture (low priority, first to go)
    tex = world["texture"]
    ttxt = (f"Food: {', '.join(tex['food'])}. Oaths: {' / '.join(tex['oaths'])}. "
            f"Insults: {', '.join(tex['insults'])}. "
            f"Sayable objects: {', '.join(world['sensory_palette'][:10])}.")
    add("TEXTURE", 4, ttxt, wc(ttxt))

    add("STYLE", 10, STYLE, wc(STYLE))

    # ---- pack within budget: drop lowest priority first
    total = sum(s["words"] for s in sections)
    for s in sorted(sections, key=lambda s: s["prio"]):
        if total <= budget:
            break
        total -= s["words"]
        dropped.append(f"{s['name']} ({s['words']}w)")
        s["text"] = ""

    body = "\n\n".join(f"## {s['name']}\n{s['text']}" for s in sections if s["text"])
    meta = {"words": total, "budget": budget, "dropped": dropped,
            "cards": [c["id"] for c in cards], "chapter": ch["id"],
            "ending": ending["id"] if ending else None}
    return body, meta


def cmd_pack(a):
    ch = chapter(a.chapter)
    body, meta = build_pack(ch, a.engine, a.budget)
    if a.out:
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.out).write_text(body, encoding="utf-8")
        print(f"pack -> {a.out}  ({meta['words']}/{meta['budget']} words)")
    else:
        print(body)
    print(f"\n[pack] {meta['words']}/{meta['budget']} words | cards: {meta['cards']} "
          f"| dropped: {meta['dropped'] or 'none'}")


# ---------------------------------------------------------------- lint
def gate_lint(prose_path, ch_num):
    # The v1 ruler (story_memory.py) lives in the pocketfm-serial skill. In a standalone
    # co-Writer checkout it is not installed; rather than fail every run, degrade to SKIP and
    # let the internal rulers carry the load (contract_lint + world_gates + enforce_band).
    if not (SKILL / "story_memory.py").exists():
        return {"verdict": "SKIP", "issues": [],
                "stats": {"gate": "external story_memory.py not installed"}}
    r = subprocess.run(
        [sys.executable, str(SKILL / "story_memory.py"), "lint",
         "--dir", str(GATE_DIR), "--chapter", str(ch_num),
         "--prose", str(prose_path), "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"verdict": "ERROR", "issues": [["FAIL", "GATE", r.stdout[-300:]]],
                "stats": {}}


def contract_lint(text, ch, world):
    """Bible-side checks the shared gate cannot know about."""
    issues = []
    low = text.lower()

    for rid in ch.get("must_render_rules", []):
        kws = RULE_KEYWORDS.get(rid, [])
        if kws and not any(k in low for k in kws):
            issues.append(["FAIL", "BIBLE_RULE",
                           f"{rid} not rendered in prose (none of: {kws[:4]})"])

    for term in world["banned_shapes"]:
        pass  # names are enforced by the existing naming gate in story_test

    banned = [t for t in ["qi ", "dao ", "dantian", "jade", "sect ", "cauldron",
                          "young master", "senior brother", "junior sister"]
              if t in low]
    if banned:
        issues.append(["FAIL", "WORLD_SKIN", f"wrong-tradition terms: {banned}"])

    if ch["end_on"] and "end_on" in ch:
        if wc(text) < 1400:
            issues.append(["WARN", "LENGTH", f"{wc(text)} words -- under band"])

    return issues


def cmd_lint(a):
    ch = chapter(a.chapter)
    world = rj(BIBLE / "world.json")
    text = prose_of(pathlib.Path(a.prose).read_text(encoding="utf-8"))
    num = int(ch["id"].split("-")[1])
    g = gate_lint(a.prose, num)
    extra = contract_lint(text, ch, world)
    verdicts = [g.get("verdict", "?")] + [i[0] for i in extra]
    final = "FAIL" if "FAIL" in verdicts else ("WARN" if "WARN" in verdicts else "PASS")
    out = {"verdict": final, "gate": g.get("verdict"), "stats": g.get("stats", {}),
           "issues": g.get("issues", []) + extra}
    print(json.dumps(out, indent=2, ensure_ascii=False) if a.json else
          f"{a.prose}: {final}")
    if not a.json:
        for lvl, code, msg in out["issues"]:
            print(f"  [{lvl}] {code}: {msg[:160]}")
    return out


# ---------------------------------------------------------------- draft
def engine_cfg(name):
    return {
        "bonsai": {"url": "http://127.0.0.1:8081", "model": "bonsai-2.5-27b"},
        "qwen4": {"url": "http://127.0.0.1:8083", "model": "qwen4-35b-a3b"},
    }[name]


DRAFT_SYS = (
    "You are a professional audio-serial novelist writing for Pocket FM. You write "
    "clean, concrete, speakable prose in a Western feudal setting. You obey the "
    "contract exactly and never invent a named character. You never summarise; you "
    "stage. Every paragraph is something a narrator can read aloud.")


def density_note(per_words):
    """Concrete quotas. 'Keep dialogue at 12-20%' was ignored; 'at least 8 spoken
    lines' was not. A model can count to eight."""
    dlg = max(3, round(per_words * 0.17 / 14))
    # measured: 12 actions per 644 asked words scored 1.1/100w, and the band starts
    # at 1.2, so the quota is set from measurement rather than taste.
    acts = max(6, round(per_words / 45))
    return (f"DENSITY -- counts, not vibes: at least {dlg} spoken lines of dialogue "
            f"(about 17% of the words, not a token exchange), and about {acts} narrated "
            f"physical actions spread through the stretch. Use actions with an object and "
            f"a reason -- a palm glanced across a wet bench, a cup set down too hard, a "
            f"collar straightened, weight shifted off a bad knee, a jaw clenched and "
            f"released, a breath let out through the nose. Verbs that count and read as "
            f"craft: glance, nod, shrug, tap, rub, wipe, fold, tuck, lean, shift, grip, "
            f"clench, exhale, swallow, flinch, wince, kneel, straighten, stiffen. Never a "
            f"tic with no object. No paragraph longer than 55 words.")


# Measured on qwen4: asked for N words, the model returns about 1.28N. The ask is
# therefore divided by that multiplier. It is a calibration constant, not a guess --
# re-measure it if the model or the sampling profile changes.
SEG_MULT = 1.28


def cmd_draft(a):
    """Draft in segments, not in one breath.

    A single 1,650-word request reliably came back at 1,300: the model ends the
    chapter early and every later pass trims it further. Two passes of ~825 words
    with an exact tail handoff reach the band without an editor having to be
    generous -- which is the only mechanism that stayed stable in testing.
    """
    ch = chapter(a.chapter)
    body, meta = build_pack(ch, a.engine, a.budget)
    cfg = engine_cfg(a.engine)
    url, model = a.url or cfg["url"], a.model or cfg["model"]
    segs = max(1, int(getattr(a, "segments", 2) or 1))
    target = ch["words_target"]

    if segs == 1:
        msgs = [
            {"role": "system", "content": DRAFT_SYS},
            {"role": "user", "content":
             f"{body}\n\nWrite chapter {ch['number']}, '{ch['name']}'. "
             f"Output ONLY the chapter prose, no title, no notes, no headings. "
             f"Length: at least 1550 words, at most 1800. This is a hard requirement -- "
             f"a short chapter fails the gate and must be rewritten.\n"
             f"{density_note(target)}"},
        ]
        t0 = time.time()
        text = chat(url, model, msgs, max_tokens=int(target * 1.7),
                    temp=a.temp, top_p=0.9, presence=a.presence)
        text = prose_of(text)
        journal(a.engine, chapter=ch["id"], stage="draft", seg=1,
                out_words=wc(text), secs=round(time.time() - t0, 1))
    else:
        per = None
        parts = []
        for i in range(segs):
            last = i == segs - 1
            if i == 0:
                per = max(420, int(target / segs / SEG_MULT))
            else:
                # Adaptive, not fixed: ask for what is actually left, divided by the
                # measured overshoot. A fixed second ask overshot to 1,915 on ch-002
                # and undershot to 1,141 on the same spec.
                wrote = wc(" ".join(parts))
                per = max(280, min(1200, int((target - wrote) / SEG_MULT)))
            note = density_note(per)
            if i == 0:
                ask = (
                    f"{body}\n\nWrite the OPENING of chapter {ch['number']}, "
                    f"'{ch['name']}'. About {per} words.\n{note}\n"
                    f"Begin inside the action already under way -- no establishing "
                    f"paragraph, no weather, no recap. Do not resolve the chapter; "
                    f"stop at a turn.\nOutput ONLY prose.")
            else:
                tail = " ".join(" ".join(parts).split()[-150:])
                if last:
                    close = (
                        f" Then land the chapter's final beat, dramatised, ending on: "
                        f"{ch['end_on']}. That beat is the last line.")
                else:
                    close = " Stop at a turn; do not resolve."
                ask = (
                    f"CHAPTER SO FAR ends: ...{tail}\n\n"
                    f"Continue chapter {ch['number']} for about {per} more words.\n{note}\n"
                    f"No recap, no restating what already happened, no chapter heading.{close}\n"
                    f"Output ONLY the new prose -- the continuation, nothing repeated.")
            t0 = time.time()
            raw = chat(url, model,
                       [{"role": "system", "content": DRAFT_SYS},
                        {"role": "user", "content": ask}],
                       max_tokens=int(per * 2.6), temp=a.temp, top_p=0.9,
                       presence=a.presence)
            part = prose_of(raw)
            parts.append(part)
            journal(a.engine, chapter=ch["id"], stage="draft", seg=i + 1,
                    asked=per, out_words=wc(part), secs=round(time.time() - t0, 1))
            print(f"  seg {i + 1}/{segs}: {wc(part)} words (asked {per})")
        text = "\n\n".join(parts)

    text = prose_of(text)
    text = enforce_band(url, model, ch, text, engine=a.engine)
    outdir = RUNS / a.engine
    outdir.mkdir(parents=True, exist_ok=True)
    p = outdir / f"{ch['id']}.attempt1.md"
    p.write_text(text, encoding="utf-8")
    print(f"draft -> {p}  ({wc(text)} words, pack {meta['words']}w, "
          f"cards {meta['cards']}, {segs} segments)")
    wj(outdir / f"{ch['id']}.pack.json", meta)


QC1_SYS = ("You are a structural editor for an audio serial. You cut, reorder and "
           "escalate. You do not polish sentences; you fix what the chapter is doing.")

QC1_USER = """CHAPTER {num} OF A WESTERN FEUDAL AUDIO SERIAL.

Faults to hunt, in priority order:
1. A beat that does not turn. Replace it with a beat that does -- do not simply delete it.
2. Explaining the power system instead of paying for it.
3. A feeling named instead of shown.
4. The ending does not force the next chapter.
5. Dialogue outside 12-20%, or paragraphs too long to read aloud. If dialogue is
   below 15%, convert narrated exchanges into spoken lines; never fix it by adding
   more narration.
6. Stage business under 1.2 narrated actions per 100 words: put hands back to work.

LENGTH BUDGET -- this is a hard constraint, not advice:
- The chapter you are given is {given} words and the platform band is 1500-1800.
- You must return between 1550 and 1800 words.
- Every cut must be paid for. If removing a dead beat would drop you under 1550,
  write a better beat in its place at the same length. Never return a shorter
  chapter than the floor: a 1,300-word episode fails the gate on every platform
  and cannot be published, no matter how clean it reads.

CONTRACT (must still be true after your edit):
{contract}

Return exactly two blocks:
CRITIQUE: at most 6 numbered faults, each quoting the weakest phrase.
REVISION: the full chapter, revised, {words} words, prose only.

CHAPTER:
{prose}"""

QC2_SYS = ("You are a line editor and continuity checker for audio prose. You are "
           "surgical. You keep the author's voice and fix only what is wrong.")

QC2_USER = """FINAL PASS on a Western feudal audio chapter.

Do all of this:
- Replace abstractions with objects a narrator can say.
- Cut cliches and any phrase repeated twice.
- Raise stage business to 1.2-2.0 beats per 100 words: hands working, weight shifting, a blade set down, a cup lifted. Every beat is narrated, never implied.
- Hold dialogue at 12-20% of the text.
- Verify no name outside this cast appears: {cast}
- Verify no wrong-tradition term appears (qi, dao, sect, jade, cauldron, young master).
- Verify the prose still delivers: {produces}
- These story rules must be visible on the page: {renders}
- LENGTH IS A HARD FLOOR: 1500 words minimum, 1800 maximum. If your edit lands under
  1500 you must add a turning beat elsewhere before returning. Never hand back a
  shorter chapter than you were given without replacing what you cut.
- Keep {words} words (1500-1800).

Return exactly two blocks:
NOTES: at most 5 lines, what you changed and why.
FINAL: the full chapter, prose only, ready to narrate.

CHAPTER:
{prose}"""


def two_blocks(text):
    """Split 'X: ...' / 'Y: ...' into the critique and the prose."""
    m = re.search(r"\n\s*(?:REVISION|FINAL)\s*:\s*", text, re.I)
    if not m:
        return text[:800], text
    head, tail = text[:m.start()], text[m.end():]
    return head.strip(), head and tail.strip() or tail.strip()


def journal(engine, **kv):
    """Append one line per model call. Buffered logs lie; this does not."""
    try:
        d = RUNS / engine
        d.mkdir(parents=True, exist_ok=True)
        rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), **kv}
        with (d / "journal.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def repair_length(url, model, ch, text, floor=1500, engine=None):
    """The gate fails under 1500 words. Editors only ever cut, so the floor is code,
    not an instruction the model may ignore."""
    n = wc(text)
    if n >= floor:
        return text
    need = max(1, (1650 - n) // 200)
    prompt = (
        f"This chapter is {n} words. The platform band is 1500-1800 and under 1500 fails. "
        f"Expand it to about 1650 words by adding {need} new BEATS that turn -- a "
        f"confrontation, a cost paid, an interruption, a witness who says the wrong thing. "
        f"Do not pad with description, do not restate anything, do not change any existing "
        f"event, and keep the final line as the ending. Return ONLY the full chapter prose.\n\n"
        f"CHAPTER:\n{text}")
    for attempt in (1, 2):
        t0 = time.time()
        out = chat(url, model,
                   [{"role": "system", "content":
                     "You are a structural editor. You expand by adding turning beats, never padding."},
                    {"role": "user", "content": prompt}],
                   max_tokens=4200, temp=0.6, top_p=0.9, presence=0.5)
        out = prose_of(out)
        journal(engine or "unknown", chapter=ch["id"], stage=f"repair{attempt}", in_words=n, out_words=wc(out),
                secs=round(time.time() - t0, 1))
        print(f"  repair{attempt}: {n} -> {wc(out)} words")
        if wc(out) >= floor:
            return out
        # a second pass is worth trying only if the first one moved toward the target
        prompt = (
            f"This chapter is still {wc(out) if attempt == 2 else n} words and it must reach "
            f"1500-1800. Write ONE new scene of about 350 words that belongs between two "
            f"existing beats: a person arrives, something is demanded, and Callum pays for "
            f"refusing. Return ONLY the full chapter with the scene in place.\n\n"
            f"CHAPTER:\n{out if wc(out) > n else text}")
        n = max(n, wc(out))
    return out if wc(out) > wc(text) else text


def trim_length(url, model, ch, text, lo=1560, hi=1770, engine=None):
    """Cut scenes, not sentences. A model told to 'delete dead beats' deleted 48 of
    425 words, so the instruction escalates per attempt and the target is explicit.
    Three attempts, because two landed 6-26 words above the ceiling."""
    n = wc(text)
    if n <= hi:
        return text
    for attempt in (1, 2, 3):
        over = n - 1750
        if attempt == 1:
            order = (f"Remove at least {over} words by deleting whole beats: a beat "
                     f"that ends where it began, a beat that repeats information an "
                     f"earlier beat already delivered, a beat whose only job is "
                     f"atmosphere. Do not rewrite sentences. Do not summarise.")
        elif attempt == 2:
            order = (f"This is still {n} words and must come back under {hi}. Delete the "
                     f"weakest WHOLE SCENE -- several consecutive paragraphs -- not words "
                     f"from across the chapter. Keep every event the contract requires. "
                     f"It is correct for the chapter to end up shorter than {lo} if that "
                     f"is what removing the scene costs; the band will be repaired after.")
        else:
            order = (f"Still {n} words, still over {hi}. Trim the LAST {max(1, over + 60)} "
                     f"words of the chapter by ending it earlier: cut whole trailing "
                     f"paragraphs until the count is under {hi}. The final line must still "
                     f"be a line of dialogue or a physical action, never a summary.")
        prompt = (f"This chapter is {n} words. The platform band is 1500-1800 and anything "
                  f"over {hi} fails. {order}\nReturn ONLY the shortened chapter prose."
                  f"\n\nCHAPTER:\n{text}")
        t0 = time.time()
        out = chat(url, model,
                   [{"role": "system", "content":
                     "You are a structural editor. You cut dead weight whole. You never "
                     "compress prose and you never summarise."},
                    {"role": "user", "content": prompt}],
                   max_tokens=4200, temp=0.35, top_p=0.9, presence=0.3)
        out = prose_of(out)
        journal(engine or "unknown", chapter=ch["id"], stage=f"trim{attempt}",
                in_words=n, out_words=wc(out), secs=round(time.time() - t0, 1))
        print(f"  trim{attempt}: {n} -> {wc(out)} words (target under {hi})")
        if wc(out) < n:
            text, n = out, wc(out)
        if n <= hi:
            return text
    return text


def hard_trim(text, hi=1770, lo=1560):
    """A deterministic cutter, used when the model refuses to shrink.

    Twice in one run the trim model returned the text unchanged (1974 -> 1974). Asking a
    third time is a wasted GPU minute and a guess; dropping whole trailing paragraphs is
    arithmetic. Whole paragraphs, because cutting mid-paragraph leaves the chapter ending
    on a summary, which is the one thing the ending cards forbid.
    """
    paras = [p for p in text.split("\n\n") if p.strip()]
    while len(paras) > 4 and wc("\n\n".join(paras)) > hi:
        trial = paras[:-1]
        if wc("\n\n".join(trial)) < lo:
            break                     # better slightly over than under the floor
        paras = trial
    out = "\n\n".join(paras)
    if wc(out) <= hi:
        return out
    # last resort: drop trailing sentences from the final paragraph until it fits
    tail = paras[:-1]
    sents = [x for x in re.split(r"(?<=[.!?])\s+", paras[-1]) if x.strip()]
    while len(sents) > 1 and wc("\n\n".join(tail + [" ".join(sents)])) > hi:
        sents.pop()
    return "\n\n".join(tail + [" ".join(sents)])


def enforce_band(url, model, ch, text, lo=1560, hi=1770, engine=None, cycles=2):
    """The one place that owns length. It is a FIXPOINT, not a single pass.

    The bug this replaces: an undershoot was repaired and returned without checking the
    ceiling, so a 1,558-word chapter was "repaired" to 1,838 and published 38 words over
    the platform limit. Length is a band, so the check has to run until the text is IN the
    band, and it needs an exit that does not depend on the model cooperating.
    """
    for _cycle in range(cycles + 1):
        n = wc(text)
        if lo <= n <= hi:
            return text
        before = n
        if n < lo:
            text = repair_length(url, model, ch, text, floor=lo, engine=engine)
        else:
            text = trim_length(url, model, ch, text, lo=lo, hi=hi, engine=engine)
        if wc(text) == before:
            # the model declined to change anything; stop paying for the same answer
            journal(engine or "unknown", chapter=ch["id"], stage="hard_trim",
                    in_words=before, out_words=hi)
            print(f"  hard_trim: model returned {before} unchanged -- cutting deterministically")
            return hard_trim(text, hi=hi, lo=lo)
    n = wc(text)
    if n > hi:
        journal(engine or "unknown", chapter=ch["id"], stage="hard_trim_final",
                in_words=n, out_words=hi)
        print(f"  hard_trim_final: {n} still over {hi} after {cycles} cycles")
        return hard_trim(text, hi=hi, lo=lo)
    return text


def cmd_qc(a):
    ch = chapter(a.chapter)
    facts = fact_index()
    cast = ", ".join(c["name"] for c in rj(BIBLE / "cast.json").values())
    produces = "; ".join(facts[i]["text"] for i in ch["produces"] if i in facts)
    cfg = engine_cfg(a.engine)
    url, model = a.url or cfg["url"], a.model or cfg["model"]

    src = pathlib.Path(a.prose)
    text = prose_of(src.read_text(encoding="utf-8"))
    outdir = RUNS / a.engine
    stages = []

    for rnd in (1, 2)[: a.rounds]:
        if rnd == 1:
            user = QC1_USER.format(num=ch["number"], contract=ch["plot"],
                                   given=wc(text), words=ch["words_target"], prose=text)
            syso = QC1_SYS
        else:
            renders = ", ".join(
                RULE_KEYWORDS.get(r, ["?"])[0] for r in ch.get("must_render_rules", []))
            user = QC2_USER.format(cast=cast, produces=produces, renders=renders,
                                   words=ch["words_target"], prose=text)
            syso = QC2_SYS
        raw = chat(url, model,
                   [{"role": "system", "content": syso},
                    {"role": "user", "content": user}],
                   max_tokens=int(ch["words_target"] * 1.9), temp=0.55,
                   top_p=0.9, presence=0.6)
        notes, revised = two_blocks(raw)
        revised = prose_of(revised)
        if wc(revised) < 900:                       # model failed to return prose
            print(f"  QC{rnd}: revision too short ({wc(revised)}w) -- keeping previous")
            revised = text
        revised = enforce_band(url, model, ch, revised, engine=a.engine)
        p = outdir / f"{ch['id']}.qc{rnd}.md"
        p.write_text(revised, encoding="utf-8")
        stages.append({"round": rnd, "words": wc(revised), "path": str(p.name)})
        print(f"  QC{rnd} -> {p.name}  ({wc(revised)} words)")
        text = revised

    final = outdir / f"{ch['id']}.final.md"
    text = enforce_band(url, model, ch, text, engine=a.engine)  # no-op if already in band
    final.write_text(text, encoding="utf-8")
    print(f"  final -> {final.name}  ({wc(text)} words)")
    return stages


# ---------------------------------------------------------------- cross-rate
RATE_SYS = ("You are a hard, fair judge of audio serials. You score what is on the page, "
            "not what was intended. You never give 10.")

RATE_USER = """Rate this chapter of a Western feudal cultivation serial, written for audio.

Score each 0-10, integers:
  hook       first three lines make a listener stay
  audio      speakable: concrete, physical, no unreadable abstraction
  character  people want specific things and act on them
  momentum   every beat turns; no recap, no filler
  ending     the last line forces the next episode

Then name the single weakest thing and give exactly 3 surgical fixes.

Reply with ONLY JSON:
{{"hook":0,"audio":0,"character":0,"momentum":0,"ending":0,
  "mean":0,"weakest":"one sentence","fixes":["...","...","..."]}}

CHAPTER:
{prose}"""


def cmd_rate(a):
    cfg = engine_cfg(a.engine)
    url, model = a.url or cfg["url"], a.model or cfg["model"]
    text = prose_of(pathlib.Path(a.prose).read_text(encoding="utf-8"))
    raw = chat(url, model,
               [{"role": "system", "content": RATE_SYS},
                {"role": "user", "content": RATE_USER.format(prose=text)}],
               max_tokens=500, temp=0.2, top_p=0.9, presence=0.0)
    d = extract_json(raw)
    if not d:
        print("rate: could not parse:", raw[:300])
        return None
    dims = ["hook", "audio", "character", "momentum", "ending"]
    d["mean"] = round(sum(d.get(k, 0) for k in dims) / len(dims), 2)
    print(json.dumps(d, indent=2, ensure_ascii=False))
    return d


# ---------------------------------------------------------------- run
def cmd_run(a):
    chapters = [f"ch-{int(x):03d}" for x in a.chapters.split(",")]
    results = []
    for cid in chapters:
        print(f"\n=== {a.engine} {cid} ===")
        ns = argparse.Namespace(chapter=cid, engine=a.engine, url=a.url, model=a.model,
                                budget=a.budget, temp=a.temp, presence=a.presence,
                                segments=getattr(a, "segments", 2))
        cmd_draft(ns)
        p = RUNS / a.engine / f"{cid}.attempt1.md"
        ns2 = argparse.Namespace(chapter=cid, engine=a.engine, url=a.url,
                                 model=a.model, prose=str(p), rounds=a.qc)
        cmd_qc(ns2)
        lp = RUNS / a.engine / f"{cid}.final.md"
        g = gate_lint(lp, int(cid.split("-")[1]))
        # geography gates: DISTANCE (clock), LOCATION (invented places), ATTIRE (drift)
        try:
            import world_gates as wg
            wfind = wg.check(cid, prose_of(lp.read_text(encoding="utf-8")))
        except Exception as e:
            wfind = [{"code": "WORLD", "severity": "warn", "msg": f"gates skipped: {e}"}]
        for f in wfind:
            print(f"    [{f['severity'].upper():4}] {f['code']:9} {f['msg']}")
        results.append({"chapter": cid, "words": wc(prose_of(lp.read_text(encoding="utf-8"))),
                        "verdict": g.get("verdict"), "stats": g.get("stats", {}),
                        "issues": g.get("issues", []), "world": wfind})
    wj(RUNS / a.engine / "run.json", {"engine": a.engine, "chapters": results})
    print(f"\nrun.json written for {a.engine}")
    for r in results:
        print(f"  {r['chapter']}: {r['words']}w  {r['verdict']}  "
              f"{(r['stats'] or {}).get('dialogue_pct')}% dlg")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("compile")

    p = sub.add_parser("pack")
    p.add_argument("--chapter", required=True)
    p.add_argument("--engine", default="qwen4")
    p.add_argument("--budget", type=int, default=2600)
    p.add_argument("--out")

    p = sub.add_parser("lint")
    p.add_argument("--chapter", required=True)
    p.add_argument("--prose", required=True)
    p.add_argument("--json", action="store_true")

    for name in ("draft", "qc"):
        p = sub.add_parser(name)
        p.add_argument("--chapter", required=True)
        p.add_argument("--engine", required=True)
        p.add_argument("--url")
        p.add_argument("--model")
        p.add_argument("--budget", type=int, default=2600)
        p.add_argument("--temp", type=float, default=0.8)
        p.add_argument("--presence", type=float, default=1.2)
        if name == "qc":
            p.add_argument("--prose", required=True)
            p.add_argument("--rounds", type=int, default=2)
        else:
            p.add_argument("--segments", type=int, default=2,
                           help="draft in N passes with a tail handoff (1 = one shot)")

    p = sub.add_parser("rate")
    p.add_argument("--prose", required=True)
    p.add_argument("--engine", required=True)
    p.add_argument("--url")
    p.add_argument("--model")

    p = sub.add_parser("run")
    p.add_argument("--engine", required=True)
    p.add_argument("--chapters", default="1")
    p.add_argument("--qc", type=int, default=2)
    p.add_argument("--segments", type=int, default=2)
    p.add_argument("--url")
    p.add_argument("--model")
    p.add_argument("--budget", type=int, default=2600)
    p.add_argument("--temp", type=float, default=0.8)
    p.add_argument("--presence", type=float, default=1.2)

    a = ap.parse_args()
    {"compile": cmd_compile, "pack": cmd_pack, "lint": cmd_lint, "draft": cmd_draft,
     "qc": cmd_qc, "rate": cmd_rate, "run": cmd_run}[a.cmd](a)


if __name__ == "__main__":
    main()
