"""Cross-rating: each engine reads the other's finished chapters and scores them.

Only one model can hold the GPU, so this cannot be a single pass over both directions.
It runs as two independent jobs that merge into one file:

    # while Bonsai is resident
    python cross_rate.py --judge bonsai

    # after swapping the server
    python cross_rate.py --judge qwen4

    # both directions present, show the verdict
    python cross_rate.py --summary

`runs/cross.json` is the merge point: {"<judge>": {"<chapter>": {...}}}. Re-running a
judge overwrites only that judge's rows, so a partial run never destroys the other side.
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
sys.path.insert(0, str(ROOT))

from story_engine import (RATE_SYS, RATE_USER, chat, engine_cfg, extract_json,  # noqa: E402
                          prose_of, wc)

RUNS = ROOT / "runs"
CROSS = RUNS / "cross.json"
DIMS = ["hook", "audio", "character", "momentum", "ending"]
ENGINES = ("qwen4", "bonsai")


def load():
    if CROSS.exists():
        try:
            return json.loads(CROSS.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def save(d):
    RUNS.mkdir(parents=True, exist_ok=True)
    CROSS.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")


def rate_one(judge, prose):
    cfg = engine_cfg(judge)
    raw = chat(cfg["url"], cfg["model"],
               [{"role": "system", "content": RATE_SYS},
                {"role": "user", "content": RATE_USER.format(prose=prose)}],
               max_tokens=600, temp=0.2, top_p=0.9, presence=0.0)
    d = extract_json(raw)
    if not d:
        return {"error": "unparsed", "raw": raw[:200]}
    for k in DIMS:
        try:
            d[k] = int(d.get(k, 0) or 0)
        except (TypeError, ValueError):
            d[k] = 0
    d["mean"] = round(sum(d[k] for k in DIMS) / len(DIMS), 2)
    return d


def judge(engine, subject, chapters, force=False):
    out = load()
    mine = out.setdefault(engine, {})
    done = 0
    for cid in chapters:
        f = RUNS / subject / f"{cid}.final.md"
        if not f.exists():
            print(f"  skip {engine}->{subject}/{cid}: no final")
            continue
        if cid in mine and not force and mine[cid].get("subject") == subject:
            print(f"  have {engine}->{subject}/{cid} ({mine[cid].get('mean')}) -- use --force")
            continue
        text = prose_of(f.read_text(encoding="utf-8"))
        print(f"  {engine} rates {subject}/{cid} ({wc(text)}w) ...", flush=True)
        d = rate_one(engine, text)
        d["subject"] = subject
        d["words"] = wc(text)
        mine[cid] = d
        save(out)                       # merge after every chapter, not at the end
        done += 1
        print(f"    mean {d.get('mean')}  weakest: {str(d.get('weakest'))[:90]}")
    print(f"  {done} new rating(s) for {engine}")


def summary():
    out = load()
    if not out:
        print("no cross.json yet")
        return
    for engine in ENGINES:
        rows = out.get(engine) or {}
        vals = [r.get("mean") for r in rows.values() if isinstance(r.get("mean"), (int, float))]
        subj = next((r.get("subject") for r in rows.values() if r.get("subject")), "?")
        if not vals:
            print(f"  {engine}: nothing yet")
            continue
        print(f"  {engine} scored {subj}: mean {round(sum(vals) / len(vals), 2)} "
              f"across {len(vals)} chapter(s)")
        for cid, r in sorted(rows.items()):
            dims = " ".join(f"{k[:4]}={r.get(k)}" for k in DIMS)
            print(f"    {cid}: {r.get('mean')}  {dims}")
            if r.get("weakest"):
                print(f"      weakest: {str(r['weakest'])[:100]}")
            for i, fx in enumerate(r.get("fixes") or [], 1):
                print(f"      {i}. {str(fx)[:100]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", choices=ENGINES,
                    help="rate with this engine (the other is the subject)")
    ap.add_argument("--subject", choices=ENGINES)
    ap.add_argument("--chapters", default="ch-001,ch-002,ch-003")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()

    if a.summary or not a.judge:
        summary()
        return

    subject = a.subject or ("bonsai" if a.judge == "qwen4" else "qwen4")
    chapters = [c.strip() for c in a.chapters.split(",") if c.strip()]
    print(f"judge={a.judge} subject={subject} chapters={len(chapters)}")
    judge(a.judge, subject, chapters, force=a.force)
    summary()


if __name__ == "__main__":
    main()
