#!/usr/bin/env python3
"""Reusable bake-off client for OpenAI-compatible llama.cpp servers.

Usage:
  python bench_client.py --url http://127.0.0.1:8081 --out out/bonsai.md \
      --model bonsai --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence 1.0
"""
import argparse, json, re, sys, time, urllib.request, pathlib

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", default="local")
    ap.add_argument("--prompt", default=str(pathlib.Path(__file__).parent / "prompts" / "episode01.md"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-tokens", type=int, default=2400)
    ap.add_argument("--temp", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=0.8)
    ap.add_argument("--top-k", type=int, default=20)
    ap.add_argument("--min-p", type=float, default=0.0)
    ap.add_argument("--presence", type=float, default=1.0)
    ap.add_argument("--timeout", type=int, default=1800)
    args = ap.parse_args()

    text = pathlib.Path(args.prompt).read_text(encoding="utf-8")
    # split "## System" / "## World rules..." style sections
    sys_m = re.search(r"## System\s*\n(.*?)(?=\n## )", text, re.S)
    task_m = re.search(r"## Task\s*\n(.*?)(?=\n## Style)", text, re.S)
    world_m = re.search(r"## World rules.*?\n(.*?)(?=\n## Task)", text, re.S)
    style_m = re.search(r"## Style constraints\s*\n(.*)$", text, re.S)

    system = (sys_m.group(1).strip() if sys_m else "You are a professional novelist.")
    user = ""
    if world_m: user += "World rules:\n" + world_m.group(1).strip() + "\n\n"
    if task_m: user += "Task:\n" + task_m.group(1).strip() + "\n\n"
    if style_m: user += "Style constraints:\n" + style_m.group(1).strip()

    body = {
        "model": args.model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": args.max_tokens,
        "temperature": args.temp,
        "top_p": args.top_p,
        "top_k": args.top_k,
        "min_p": args.min_p,
        "presence_penalty": args.presence,
        "stream": False,
    }
    req = urllib.request.Request(
        args.url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=args.timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = time.time() - t0

    choice = data["choices"][0]["message"]
    content = choice.get("content") or ""
    reasoning = choice.get("reasoning_content") or choice.get("reasoning") or ""
    usage = data.get("usage") or {}
    ct = usage.get("completion_tokens") or max(1, len(content) // 4)
    pt = usage.get("prompt_tokens") or 0
    speed = ct / dt if dt > 0 else 0

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"---\nmodel: {args.model}\nserver: {args.url}\n"
        f"temp: {args.temp} | top_p: {args.top_p} | top_k: {args.top_k} | min_p: {args.min_p} | presence: {args.presence}\n"
        f"prompt_tokens: {pt} | completion_tokens: {ct} | wall_s: {dt:.1f} | tok_per_s: {speed:.1f}\n---\n\n"
    )
    body_out = content
    if reasoning:
        body_out = "<!-- reasoning (hidden from scoring) -->\n" + reasoning + "\n\n<!-- prose -->\n" + content
    out.write_text(header + body_out, encoding="utf-8")
    words = len(content.split())
    print(json.dumps({"out": str(out), "words": words, "tokens": ct, "wall_s": round(dt,1), "tok_per_s": round(speed,1), "prompt_tokens": pt}))

if __name__ == "__main__":
    main()
