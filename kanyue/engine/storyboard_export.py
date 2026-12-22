#!/usr/bin/env python3
"""Export a drafted Kanyue chapter into a timed movie/micro-drama storyboard & ComfyUI shotlist.

Produces shot-by-shot camera framing, duration, audio line, and a ready-to-render
ComfyUI / MiniMax H3 image-to-video prompt for handoff to Freya & ComfyUI.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SHOT_CYCLE = [
    ("WIDE ESTABLISHING", "slow push-in", 5.0),
    ("MEDIUM TWO-SHOT", "subtle handheld drift", 4.0),
    ("OVER-THE-SHOULDER", "locked frame", 3.5),
    ("CLOSE-UP REACTION", "gentle rack focus", 3.5),
    ("DETAIL INSERT", "macro pan", 3.0),
]


def build_shots(markdown_text: str, style_prefix: str = "cinematic dramatic lighting, rich film grain, 4k photorealistic") -> list[dict[str, Any]]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", markdown_text.strip()) if p.strip() and not p.strip().startswith("#")]
    shots: list[dict[str, Any]] = []
    t = 0.0
    for i, p in enumerate(paras, start=1):
        framing, cam, dur = SHOT_CYCLE[(i - 1) % len(SHOT_CYCLE)]
        clean = re.sub(r"\s+", " ", p)[:220]
        shots.append({
            "shot": f"SH-{i:03d}",
            "start_s": round(t, 1),
            "duration_s": dur,
            "framing": framing,
            "camera": cam,
            "narration_or_dialogue": clean,
            "comfy_prompt": f"{style_prefix}, {framing.lower()}, {cam}, depicting: {clean}",
            "comfy_workflow_hint": "workflows/comfyui/vistara/archviz_minimax_h3_tier2_native_4k_hero.json",
        })
        t += dur
    return shots


def export_storyboard(src: Path, out_dir: Path | None = None) -> tuple[Path, Path]:
    text = src.read_text(encoding="utf-8")
    shots = build_shots(text)
    target = out_dir or src.parent
    target.mkdir(parents=True, exist_ok=True)
    stem = src.stem
    jpath = target / f"{stem}.storyboard.json"
    mpath = target / f"{stem}.storyboard.md"

    total_s = round(sum(s["duration_s"] for s in shots), 1)
    jpath.write_text(json.dumps({"source": str(src), "total_shots": len(shots), "total_duration_s": total_s, "shots": shots}, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [f"# Video Storyboard & Shotlist — {stem}", "", f"Total shots: **{len(shots)}** · Est. runtime: **{total_s}s**", ""]
    for s in shots:
        lines.append(f"## {s['shot']} ({s['start_s']}s, {s['duration_s']}s) — {s['framing']} / {s['camera']}")
        lines.append(f"- **Beat:** {s['narration_or_dialogue']}")
        lines.append(f"- **ComfyUI Prompt:** `{s['comfy_prompt']}`")
        lines.append("")
    mpath.write_text("\n".join(lines), encoding="utf-8")
    return jpath, mpath


def main() -> None:
    ap = argparse.ArgumentParser(description="Export chapter markdown to video storyboard + ComfyUI prompts")
    ap.add_argument("input", help="Path to chapter markdown file")
    ap.add_argument("--out", help="Optional output directory")
    args = ap.parse_args()
    jp, mp = export_storyboard(Path(args.input), Path(args.out) if args.out else None)
    print(f"STORYBOARD_EXPORTED: {jp} | {mp}")


if __name__ == "__main__":
    main()
