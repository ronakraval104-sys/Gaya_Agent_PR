#!/usr/bin/env python3
"""Render a tuning-loop journal as a markdown table plus a summary.

    python render_journal.py out/loop/bonsai_v3/journal.jsonl
    python render_journal.py out/loop/bonsai/journal.jsonl out/loop/qwen4/journal.jsonl

Separate files are rendered as separate arms. The point is that every arm of
every bake-off is reported by the same code, so a comparison can never be a
different table with different rounding.
"""
import json
import pathlib
import statistics
import sys


def load(path):
    rows = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def table(rows):
    out = ["| rnd | words | dlg% | biz/100w | min | cliché | 5gram | obj | persona | comp | scale | pres |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(
            f"| {r.get('round')} | {r.get('words')} | {r.get('dialogue_pct')} | "
            f"{r.get('business_per_100w')} | {r.get('est_minutes')} | {r.get('cliche')} | "
            f"{r.get('repeats')} | {r.get('objective')} | {r.get('persona_mean')} | "
            f"**{r.get('composite')}** | {r.get('scale_used')} | {r.get('presence_used')} |")
    return out


def summary(rows, title):
    comp = [r["composite"] for r in rows if "composite" in r]
    obj = [r["objective"] for r in rows if "objective" in r]
    pers = [r["persona_mean"] for r in rows if r.get("persona_mean")]
    words = [r["words"] for r in rows if r.get("words")]
    dlg = [r["dialogue_pct"] for r in rows if r.get("dialogue_pct") is not None]
    biz = [r["business_per_100w"] for r in rows if r.get("business_per_100w") is not None]
    best = max(rows, key=lambda r: r.get("composite", -1)) if rows else {}
    in_band = sum(1 for w in words if 1500 <= w <= 1800)

    out = [f"### {title}", ""]
    out += table(rows)
    out += [
        "",
        f"- rounds: **{len(rows)}** | word band hit: **{in_band}/{len(words)}**",
        f"- composite: best **{max(comp):.2f}** (r{best.get('round')}), "
        f"final {comp[-1]:.2f}, median {statistics.median(comp):.2f}" if comp else "",
        f"- objective: median **{statistics.median(obj):.2f}**, best **{max(obj):.2f}**" if obj else "",
        f"- persona: median **{statistics.median(pers):.2f}**, best **{max(pers):.2f}**" if pers else "",
        f"- words: median **{statistics.median(words):.0f}**, range {min(words)}–{max(words)}" if words else "",
        f"- dialogue: median **{statistics.median(dlg):.1f}%**, range {min(dlg):.1f}–{max(dlg):.1f}%" if dlg else "",
        f"- business: median **{statistics.median(biz):.2f}/100w**, range {min(biz):.1f}–{max(biz):.1f}" if biz else "",
    ]
    rollbacks = [r["round"] for r in rows
                 if any(c[0] == "rollback" for c in r.get("tuning") or [])]
    if rollbacks:
        out.append(f"- rollbacks: rounds {rollbacks}")
    out.append("")
    return [x for x in out if x != ""]


def main():
    for path in sys.argv[1:]:
        p = pathlib.Path(path)
        rows = load(p)
        arm = p.parent.name
        print("\n".join(summary(rows, f"{arm} — {p}")))


if __name__ == "__main__":
    main()
