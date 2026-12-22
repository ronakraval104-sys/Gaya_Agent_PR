"""Verdict: compare the two engines on identical chapters and report the margin.

The scoring is declared here so the result can be argued with, not just believed.

  gate     0-10  from the shared ruler: PASS 10, WARN 7, FAIL 3.5 per chapter
  craft    0-10  the OTHER engine's cross-rating mean (a model scoring its own prose
                 is not evidence, so self-scores are excluded by construction)
  length   0-10  10 * fraction of chapters inside the 1500-1800 platform band

  composite = 0.45*gate + 0.35*craft + 0.20*length

Why those weights: the gate decides whether an episode can be published at all
(compliance), the cross-rating decides whether a listener stays, and length decides
whether the platform accepts it. Everything else -- speed, words per call -- is
reported but not scored, because it is invisible to the audience.

    python verdict.py
"""
import json
import pathlib
import statistics as st
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
sys.path.insert(0, str(ROOT))
RUNS = ROOT / "runs"

ENGINES = ("qwen4", "bonsai")
LABEL = {"qwen4": "Qwen4 35B-A3B", "bonsai": "Bonsai 2.5 27B"}
VERDICT_POINTS = {"PASS": 10.0, "WARN": 7.0, "FAIL": 3.5}
WEIGHTS = {"gate": 0.45, "craft": 0.35, "length": 0.20}
DIMS = ["hook", "audio", "character", "momentum", "ending"]


def load(p, default):
    p = pathlib.Path(p)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def journal_stats(eng):
    rows = []
    p = RUNS / eng / "journal.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    calls = [r for r in rows if "secs" in r]
    return {
        "calls": len(calls),
        "secs": round(sum(r["secs"] for r in calls), 1),
        "words": sum(r.get("out_words", 0) for r in calls),
    }


def main():
    gates = load(RUNS / "gates.json", {"rows": []})
    cross = load(RUNS / "cross.json", {})
    rows = gates.get("rows", [])

    per = {}
    for eng in ENGINES:
        mine = [r for r in rows if r["engine"] == eng]
        if not mine:
            continue
        verdicts = [r["verdict"] for r in mine]
        gate_score = sum(VERDICT_POINTS.get(v, 0) for v in verdicts) / len(verdicts)
        words = [r["words"] for r in mine]
        inband = sum(1 for w in words if 1500 <= w <= 1800) / len(words)
        length_score = 10.0 * inband

        # the other engine's judgement of this engine's chapters
        judge = "bonsai" if eng == "qwen4" else "qwen4"
        ratings = {cid: d for cid, d in (cross.get(judge) or {}).items()
                   if isinstance(d, dict) and d.get("subject") == eng}
        means = [d["mean"] for d in ratings.values()
                 if isinstance(d.get("mean"), (int, float))]
        craft = round(st.mean(means), 2) if means else None

        parts = {"gate": round(gate_score, 2), "length": round(length_score, 2),
                 "craft": craft}
        scored = {k: v for k, v in parts.items() if v is not None}
        wsum = sum(WEIGHTS[k] for k in scored)
        composite = round(sum(WEIGHTS[k] * v for k, v in scored.items()) / wsum, 2) \
            if wsum else None

        dims = {d: [r2[d] for r2 in ratings.values() if isinstance(r2.get(d), (int, float))]
                for d in DIMS}

        per[eng] = {
            "chapters": len(mine),
            "verdicts": verdicts,
            "words": words,
            "words_median": round(st.median(words)),
            "dialogue": [r["dialogue_pct"] for r in mine if r.get("dialogue_pct") is not None],
            "business": [r["business"] for r in mine if r.get("business") is not None],
            "inband": inband,
            "parts": parts,
            "composite": composite,
            "judged_by": judge if means else None,
            "judge_mean": craft,
            "dims": {d: round(st.mean(v), 1) if v else None for d, v in dims.items()},
            "rows": mine,
            "cost": journal_stats(eng),
        }

    # ---------------------------------------------------------------- report
    print("=" * 74)
    print("VERDICT -- identical chapters, identical ruler, identical spec")
    print("=" * 74)

    for eng in ENGINES:
        e = per.get(eng)
        if not e:
            print(f"\n{LABEL[eng]}: no finished chapters")
            continue
        p = e["parts"]
        print(f"\n{LABEL[eng]}  ({eng})")
        print(f"  chapters      {e['chapters']}   verdicts: {', '.join(e['verdicts'])}")
        print(f"  words         median {e['words_median']}  ({', '.join(map(str, e['words']))})"
              f"  in band {e['inband'] * 100:.0f}%")
        if e["dialogue"]:
            print(f"  dialogue      median {st.median(e['dialogue']):.1f}%"
                  f"   (band 12-20)")
        if e["business"]:
            print(f"  business      median {st.median(e['business']):.2f}/100w"
                  f"   (band 1.2-2.0)")
        judged = f"  [judged by {e['judged_by']}]" if e["judged_by"] else "  [not cross-rated yet]"
        print(f"  gate score    {p['gate']:.2f}/10     "
              f"length {p['length']:.1f}/10     "
              f"craft {p['craft'] if p['craft'] is not None else '—'}/10"
              f"{judged}")
        if e["composite"] is not None:
            print(f"  COMPOSITE     {e['composite']:.2f}/10")
        c = e["cost"]
        if c["calls"]:
            print(f"  cost          {c['calls']} calls, {c['secs']:.0f}s, "
                  f"{c['words']} words out "
                  f"({c['secs'] / max(1, c['calls']):.0f}s/call)")

    a, b = per.get("qwen4"), per.get("bonsai")
    if a and b and a["composite"] is not None and b["composite"] is not None:
        print("\n" + "-" * 74)
        lead = a if a["composite"] >= b["composite"] else b
        trail = b if lead is a else a
        margin = lead["composite"] - trail["composite"]
        print(f"WINNER: {LABEL['qwen4' if lead is a else 'bonsai']}")
        print(f"MARGIN: {margin:.2f} composite points "
              f"({lead['composite']:.2f} vs {trail['composite']:.2f})")
        print("\n  breakdown (positive = Qwen4 ahead):")
        for k in ("gate", "craft", "length"):
            av, bv = a["parts"].get(k), b["parts"].get(k)
            if av is None or bv is None:
                print(f"    {k:7} incomparable (one side missing)")
                continue
            d = av - bv
            bar = "+" if d > 0 else ("" if d == 0 else "")
            print(f"    {k:7} {av:5.2f} vs {bv:5.2f}   {bar}{d:+.2f}  "
                  f"(weight {WEIGHTS[k]:.2f})")

        print("\n  cross-rating dimension by dimension (each judged by the OTHER model):")
        for d in DIMS:
            av, bv = a["dims"].get(d), b["dims"].get(d)
            if av is None or bv is None:
                continue
            print(f"    {d:10} {av:4.1f} vs {bv:4.1f}   {av - bv:+.1f}")

        wins = sum(1 for d in DIMS
                   if a["dims"].get(d) is not None and b["dims"].get(d) is not None
                   and a["dims"][d] > b["dims"][d])
        losses = sum(1 for d in DIMS
                     if a["dims"].get(d) is not None and b["dims"].get(d) is not None
                     and a["dims"][d] < b["dims"][d])
        print(f"\n  Qwen4 takes {wins} of {len(DIMS)} cross-rated dimensions, "
              f"Bonsai takes {losses}")

        both = [r for r in a["rows"] + b["rows"]]
        fails = {}
        for r in both:
            for lvl, code, _ in r["issues"]:
                k = (r["engine"], lvl, code)
                fails[k] = fails.get(k, 0) + 1
        if fails:
            print("\n  compliance codes still firing:")
            for (eng, lvl, code), n in sorted(fails.items(), key=lambda x: -x[1]):
                print(f"    {eng:7} [{lvl}] {code}: {n}")

        out = RUNS / "verdict.json"
        out.write_text(json.dumps(
            {"winner": "qwen4" if lead is a else "bonsai",
             "margin": round(margin, 2),
             "weights": WEIGHTS,
             "engines": {k: {kk: vv for kk, vv in v.items() if kk != "rows"}
                         for k, v in per.items()}},
            indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nwrote {out.name}")
    else:
        print("\nnot enough finished chapters on both sides for a verdict yet")


if __name__ == "__main__":
    main()
