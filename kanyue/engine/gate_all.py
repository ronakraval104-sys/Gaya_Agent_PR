"""Gate every finished chapter for both arms and write the comparison table.

The ruler here is the same `story_memory.py` gate used for the v1 baseline, plus the
bible-side checks, so a v2 score is directly comparable to arms A-E.
"""
import json
import pathlib
import statistics as st
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
sys.path.insert(0, str(ROOT))

import story_engine as E  # noqa: E402

ENGINES = ("qwen4", "bonsai")


def chapters():
    return sorted(p.stem for p in (E.STORY / "chapters").glob("ch-*.json"))


def lint_final(eng, cid):
    f = E.RUNS / eng / f"{cid}.final.md"
    if not f.exists():
        return None
    text = E.prose_of(f.read_text(encoding="utf-8"))
    ch = E.chapter(cid)
    num = int(cid.split("-")[1])
    gate = E.gate_lint(f, num)
    extra = E.contract_lint(text, ch, E.rj(E.BIBLE / "world.json") or {})
    verdicts = [gate.get("verdict", "?")] + [i[0] for i in extra]
    final = "FAIL" if "FAIL" in verdicts else ("WARN" if "WARN" in verdicts else "PASS")
    stats = gate.get("stats") or {}
    attempt = E.RUNS / eng / f"{cid}.attempt1.md"
    a_words = E.wc(attempt.read_text(encoding="utf-8")) if attempt.exists() else None
    return {
        "engine": eng,
        "chapter": cid,
        "words": E.wc(text),
        "draft_words": a_words,
        "verdict": final,
        "gate": gate.get("verdict"),
        "dialogue_pct": stats.get("dialogue_pct"),
        "business": stats.get("business_per_100w"),
        "est_minutes": stats.get("est_minutes"),
        "issues": [[i[0], i[1], str(i[2])[:160]]
                   for i in (gate.get("issues", []) + extra)],
    }


def main():
    rows = []
    for eng in ENGINES:
        for cid in chapters():
            r = lint_final(eng, cid)
            if r:
                rows.append(r)

    if not rows:
        print("no finals to gate yet")
        return

    print(f"{'engine':8} {'chapter':8} {'draft':>6} {'final':>6} {'gate':6} "
          f"{'dlg%':>6} {'biz/100w':>9} {'min@1x':>7}")
    print("-" * 66)
    for r in rows:
        print(f"{r['engine']:8} {r['chapter']:8} {r['draft_words'] or 0:6d} "
              f"{r['words']:6d} {r['verdict']:6} "
              f"{r['dialogue_pct'] if r['dialogue_pct'] is not None else '-':>6} "
              f"{r['business'] if r['business'] is not None else '-':>9} "
              f"{r['est_minutes'] if r['est_minutes'] is not None else '-':>7}")

    print()
    for eng in ENGINES:
        mine = [r for r in rows if r["engine"] == eng]
        if not mine:
            continue
        words = [r["words"] for r in mine]
        inband = sum(1 for w in words if 1500 <= w <= 1800)
        passes = sum(1 for r in mine if r["verdict"] == "PASS")
        warns = sum(1 for r in mine if r["verdict"] == "WARN")
        fails = sum(1 for r in mine if r["verdict"] == "FAIL")
        dlg = [r["dialogue_pct"] for r in mine if r["dialogue_pct"] is not None]
        biz = [r["business"] for r in mine if r["business"] is not None]
        print(f"{eng}: {len(mine)} chapters | in band {inband}/{len(mine)} | "
              f"PASS {passes} WARN {warns} FAIL {fails} | "
              f"words median {st.median(words):.0f} | "
              f"dialogue {st.median(dlg):.1f}% | "
              f"business {st.median(biz):.2f}/100w" if dlg and biz else
              f"{eng}: {len(mine)} chapters | in band {inband}/{len(mine)}")

    codes = {}
    for r in rows:
        for lvl, code, _ in r["issues"]:
            codes.setdefault((lvl, code), {"hits": 0, "chapters": set(), "engines": set()})
            e = codes[(lvl, code)]
            e["hits"] += 1
            e["chapters"].add(r["chapter"])
            e["engines"].add(r["engine"])
    if codes:
        print("\nfailure codes, worst first:")
        for (lvl, code), e in sorted(codes.items(), key=lambda kv: (kv[0][0] != "FAIL", kv[0][1])):
            print(f"  [{lvl}] {code:14} hits {e['hits']}  chapters "
                  f"{len(e['chapters'])}  engines {','.join(sorted(e['engines']))}")

    out = E.RUNS / "gates.json"
    out.write_text(json.dumps({"rows": rows,
                               "codes": {f"{lvl}:{c}": {"hits": e["hits"],
                                                        "chapters": sorted(e["chapters"]),
                                                        "engines": sorted(e["engines"])}
                                         for (lvl, c), e in codes.items()}},
                              indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {out.name}")


if __name__ == "__main__":
    main()
