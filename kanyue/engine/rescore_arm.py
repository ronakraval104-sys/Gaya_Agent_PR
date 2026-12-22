#!/usr/bin/env python3
"""Re-score a finished loop arm with the *current* lint code.

Why: a ten-round arm can straddle a detector fix. Rounds scored before the fix
and after it are not comparable, and a report that mixes them is wrong. This
re-runs the same deterministic gates over every saved draft and rewrites the
objective/composite columns, so all rounds are measured by one version of the
metric. Persona scores are kept — they came from the model, not from lint.

    python rescore_arm.py out/loop/bonsai_v3 --strategy story_test --chapter 1
"""
import argparse
import json
import pathlib
import sys

SKILL_SCRIPTS = pathlib.Path(
    r"D:\AI_tools\opencode\project_folder\.agents\skills\pocketfm-serial\scripts")
sys.path.insert(0, str(SKILL_SCRIPTS))
import loop_run as L  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm")
    ap.add_argument("--strategy", default="story_test")
    ap.add_argument("--chapter", type=int, default=1)
    ap.add_argument("--out", default="journal.rescored.jsonl")
    args = ap.parse_args()

    arm = pathlib.Path(args.arm)
    src = arm / "journal.jsonl"
    rows = [json.loads(x) for x in src.read_text(encoding="utf-8").splitlines() if x.strip()]

    out = []
    for r in rows:
        md = arm / f"r{r['round']:02d}.md"
        if not md.exists():
            out.append(r)
            continue
        li = L.lint(args.strategy, args.chapter, md)
        stats = li.get("stats", {})
        by = L.issues_by_code(li.get("issues"))
        stats["cliche_hits"] = [p for m in by.get("CLICHE", []) for p in L._phrases(m)]
        stats["repeats"] = [p for m in by.get("REPETITION", []) for p in L._phrases(m)]
        obj, parts = L.objective_scores(stats, li.get("verdict"), li.get("issues"))
        new = dict(r)
        new.update({
            "words": stats.get("words"),
            "dialogue_pct": stats.get("dialogue_pct"),
            "business_per_100w": stats.get("business_per_100w"),
            "est_minutes": stats.get("est_minutes"),
            "cliche": len(stats.get("cliche_hits") or []),
            "repeats": len(stats.get("repeats") or []),
            "verdict": li.get("verdict"),
            "objective": obj,
            "objective_parts": parts,
            "composite": round(0.6 * obj + 0.4 * (r.get("persona_mean") or 0), 2)
            if r.get("persona_mean") else obj,
            "rescored": True,
        })
        out.append(new)

    (arm / args.out).write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n", encoding="utf-8")

    print(f"{'rnd':>3} {'words':>5} {'dlg%':>5} {'biz':>4} {'min':>5} "
          f"{'obj':>5} {'pers':>5} {'comp':>5}  tuning")
    for r in out:
        print(f"{r['round']:>3} {r.get('words'):>5} {r.get('dialogue_pct'):>5} "
              f"{r.get('business_per_100w'):>4} {r.get('est_minutes'):>5} "
              f"{r.get('objective'):>5} {r.get('persona_mean'):>5} "
              f"{r.get('composite'):>5}  {[c[0] for c in r.get('tuning') or []]}")
    best = max(out, key=lambda r: r.get("composite", -1))
    print(f"\nbest: round {best['round']} composite {best['composite']} "
          f"({best.get('words')} words) -> {arm / 'best.md'}")


if __name__ == "__main__":
    main()
