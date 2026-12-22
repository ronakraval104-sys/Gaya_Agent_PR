#!/usr/bin/env python3
"""Segmented long-form drafter for OpenAI-compatible llama.cpp servers.

Single-pass generation truncates: give a 27B model nine beats and it writes
seven, compressing each. This drafter splits the episode into segments with
their own word budgets, carries the tail of the previous segment as context,
and stitches the result. Length comes from the segment plan, not from the model's
patience.

Usage:
  python draft_segmented.py --url http://127.0.0.1:8081 --model bonsai \
      --spec prompts/ep01_segments.json --out out/bonsai_segmented.md
"""
import argparse, json, pathlib, re, time, urllib.request


def post(url, body, timeout):
    req = urllib.request.Request(
        url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clean(text):
    t = text.strip()
    # models sometimes echo a scaffolding label back at us
    t = re.sub(r"^(Story so far|Segment|Beat \d+)[^\n]*\n+", "", t, flags=re.I)
    # strip markdown headings/bullets that leak from the instruction
    lines = [ln for ln in t.split("\n") if not re.match(r"^\s*(#|[-*]\s|```)", ln)]
    return "\n".join(lines).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", default="local")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--temp", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=0.8)
    ap.add_argument("--top-k", type=int, default=20)
    ap.add_argument("--min-p", type=float, default=0.0)
    ap.add_argument("--presence", type=float, default=1.5)
    ap.add_argument("--tail-words", type=int, default=300)
    ap.add_argument("--scale", type=float, default=1.0,
                    help="multiply every segment target; compensate measured drift "
                         "(under-writes with a dialogue quota, over-writes without)")
    ap.add_argument("--timeout", type=int, default=900)
    args = ap.parse_args()

    spec = json.loads(pathlib.Path(args.spec).read_text(encoding="utf-8"))
    system = spec["system"]
    if spec.get("world"):
        system += "\n\nWorld rules (must respect):\n" + spec["world"]

    segs = spec["segments"]
    style = spec.get("style", "").strip()

    if args.scale and args.scale != 1.0:
        for seg in segs:
            seg["target"] = max(60, round(seg["target"] * args.scale))
            seg["max_tokens"] = max(120, round(seg.get("max_tokens", seg["target"] * 1.8) * args.scale))

    parts, stats = [], []
    for i, seg in enumerate(segs):
        last = i == len(segs) - 1
        user = ""
        if parts:
            tail = " ".join(parts).split()[-args.tail_words:]
            user += (
                "The episode so far, ending mid-action. Continue directly from "
                "the final line, in the same voice, without recapping:\n\n"
                + " ".join(tail) + "\n\n---\n\n"
            )
        user += f"Write {seg['label']}. Target {seg['target']} words.\n\n"
        user += "Cover these beats, in order, at this length:\n" + seg["beats"].strip() + "\n\n"
        if seg.get("dialog"):
            user += (
                f"This segment must contain at least {seg['dialog']} separate "
                "lines of spoken dialogue, including at least one exchange of "
                "three or more lines. Never go more than two paragraphs of "
                "narration without a spoken line.\n"
            )
        user += (
            "Rules: do not summarise. Do not skip a beat. Do not compress two "
            "beats into one. Every beat needs a spoken line or a deliberate "
            "silence someone reacts to. Concrete, hearable detail. No headings, "
            "no beat numbers, no commentary.\n"
        )
        if last:
            user += "End at the peak of the final beat. Do not resolve it.\n"
        else:
            user += "End on a turn, not a conclusion. The next segment continues immediately.\n"
        if style:
            user += "\nStyle:\n" + style

        body = {
            "model": args.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": seg.get("max_tokens", int(seg["target"] * 1.8)),
            "temperature": args.temp,
            "top_p": args.top_p,
            "top_k": args.top_k,
            "min_p": args.min_p,
            "presence_penalty": args.presence,
            "stream": False,
        }

        t0 = time.time()
        data = post(args.url, body, args.timeout)
        dt = time.time() - t0
        msg = data["choices"][0]["message"]
        content = clean(msg.get("content") or "")
        usage = data.get("usage") or {}
        ct = usage.get("completion_tokens") or max(1, len(content) // 4)
        w = len(content.split())
        parts.append(content)
        stats.append({
            "label": seg["label"], "target": seg["target"], "words": w,
            "tokens": ct, "wall_s": round(dt, 1),
            "tok_per_s": round(ct / dt, 1) if dt else 0,
        })
        print(f"  {seg['label']:<22} {w:>5} words (target {seg['target']})  "
              f"{ct} tok in {dt:.0f}s", flush=True)

    text = "\n\n".join(parts)
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "---\n"
        f"model: {args.model}\nserver: {args.url}\nsegments: {len(segs)}\n"
        f"temp: {args.temp} | top_p: {args.top_p} | top_k: {args.top_k} | "
        f"min_p: {args.min_p} | presence: {args.presence}\n"
        "---\n\n"
    )
    out.write_text(header + text, encoding="utf-8")

    total = len(text.split())
    print(json.dumps({
        "out": str(out), "words": total,
        "target": sum(s["target"] for s in segs),
        "per_segment": stats,
    }, indent=2))


if __name__ == "__main__":
    main()
