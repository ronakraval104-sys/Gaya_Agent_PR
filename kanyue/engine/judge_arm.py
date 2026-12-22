#!/usr/bin/env python3
"""Re-score the persona panel of a finished arm with a single, named judge.

The loop's default is self-judging: the model that wrote a draft also scores it.
That is fine while tuning one engine, and wrong when comparing two engines —
Bonsai's 5.6 and Qwen4's 5.6 would come from different scales of self-regard.

This pass points every draft of every arm at the same judge, then recomputes
the composite with the existing objective score, which is deterministic and
therefore already comparable.

    python judge_arm.py out/loop/bonsai_v3 --url http://127.0.0.1:8083 --model qwen4
    python judge_arm.py out/loop/qwen4     --url http://127.0.0.1:8083 --model qwen4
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
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--source", default="journal.jsonl")
    ap.add_argument("--out", default="journal.judged.jsonl")
    ap.add_argument("--only-best", action="store_true")
    args = ap.parse_args()

    arm = pathlib.Path(args.arm)
    rows = [json.loads(x) for x in
            (arm / args.source).read_text(encoding="utf-8").splitlines() if x.strip()]
    if args.only_best:
        rows = [max(rows, key=lambda r: r.get("objective", -1))]

    out = []
    for r in rows:
        md = arm / f"r{r['round']:02d}.md"
        if not md.exists():
            out.append(r)
            continue
        body = md.read_text(encoding="utf-8").split("---", 2)[-1]
        log = []
        scores, notes = L.persona_panel(args.url, args.model, body, log)
        mean = round(sum(scores.values()) / len(scores), 2) if scores else 0.0
        new = dict(r)
        new.update({
            "persona_scores": scores,
            "persona_notes": notes,
            "persona_mean": mean,
            "persona_judge": args.model,
            "composite": round(0.6 * (r.get("objective") or 0) + 0.4 * mean, 2)
            if r.get("objective") is not None else mean,
        })
        out.append(new)
        print(f"r{r['round']:>2} obj {r.get('objective'):>5} persona {mean:>5} "
              f"comp {new['composite']:>5}  {scores}", flush=True)

    (arm / args.out).write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n", encoding="utf-8")
    best = max(out, key=lambda r: r.get("composite", -1))
    print(f"\nbest: round {best['round']} composite {best['composite']} "
          f"({best.get('words')} words) -> {arm / 'best.md'}")


if __name__ == "__main__":
    main()
