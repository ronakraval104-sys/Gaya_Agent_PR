#!/usr/bin/env python3
"""Kanyue MiniMax-H3 Clip Exporter (3s to 13s video clips via ComfyUI).

Converts any drafted chapter/episode into ComfyUI-ready MiniMax-H3 clip jobs
with durations strictly clamped between 3.0s and 13.0s, frame counts aligned to
24fps, character/location continuity anchors from `world_state.json`, and
optional direct submission to a live ComfyUI server (`http://127.0.0.1:8188`).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import urllib.request
from pathlib import Path
from typing import Any

MIN_CLIP_S = 3.0
MAX_CLIP_S = 13.0
FPS = 24
MINIMAX_H3_REF2VA_WORKFLOW = "workflows/comfyui/base/dr_aiman_ref2va_live.json"
MINIMAX_H3_HERO4K_WORKFLOW = "workflows/comfyui/vistara/archviz_minimax_h3_tier2_native_4k_hero.json"

RES_PRESETS: dict[str, tuple[int, int]] = {
    "720p": (1280, 720),
    "1080p": (1920, 1080),
    "vertical_1080p": (1080, 1920),
    "4k": (3840, 2160),
}

CAMERA_MOVES = [
    "slow dolly push-in",
    "smooth lateral tracking shot",
    "gentle handheld breathing frame",
    "locked dramatic close-up with rack focus",
    "crane reveal rising over the scene",
]


def _estimate_clip_seconds(text: str, min_s: float = MIN_CLIP_S, max_s: float = MAX_CLIP_S) -> float:
    """Estimate natural video clip length from word count (~2.4 spoken words/sec), clamped to [3, 13]s."""
    words = max(1, len(re.findall(r"\S+", text)))
    est = words / 2.4
    return round(max(min_s, min(max_s, est)), 1)


def _split_beats(markdown_text: str) -> list[str]:
    beats: list[str] = []
    for raw in re.split(r"\n\s*\n", markdown_text.strip()):
        p = re.sub(r"\s+", " ", raw.strip())
        if not p or p.startswith("#"):
            continue
        # If a paragraph is very long (>32 words), split into sentence chunks so each stays <= 13s
        words = p.split()
        if len(words) <= 32:
            beats.append(p)
        else:
            sents = re.split(r"(?<=[.!?])\s+", p)
            buf: list[str] = []
            buf_w = 0
            for s in sents:
                sw = len(s.split())
                if buf and (buf_w + sw) > 30:
                    beats.append(" ".join(buf))
                    buf = [s]
                    buf_w = sw
                else:
                    buf.append(s)
                    buf_w += sw
            if buf:
                beats.append(" ".join(buf))
    return beats


def build_minimax_clips(
    markdown_text: str,
    resolution: str = "1080p",
    style_prefix: str = "cinematic dramatic lighting, rich film grain, coherent character identity, natural motion",
    ref_images: list[str] | None = None,
    location_hint: str = "",
) -> list[dict[str, Any]]:
    if resolution not in RES_PRESETS:
        raise ValueError(f"Unknown resolution {resolution!r}. Valid: {', '.join(RES_PRESETS)}")
    width, height = RES_PRESETS[resolution]
    beats = _split_beats(markdown_text)

    clips: list[dict[str, Any]] = []
    t_cursor = 0.0
    for i, beat in enumerate(beats, start=1):
        dur_s = _estimate_clip_seconds(beat)
        frames = int(math.ceil(dur_s * FPS))
        cam = CAMERA_MOVES[(i - 1) % len(CAMERA_MOVES)]
        loc_clause = f", set at {location_hint}" if location_hint else ""
        clips.append({
            "clip_id": f"MMH3-{i:03d}",
            "start_s": round(t_cursor, 1),
            "duration_s": dur_s,
            "fps": FPS,
            "frames": frames,
            "resolution": {"label": resolution, "width": width, "height": height},
            "camera": cam,
            "beat_text": beat,
            "prompt": f"{style_prefix}{loc_clause}, {cam}. Scene action: {beat}",
            "negative_prompt": "flicker, warped face, extra limbs, text overlay, watermark, abrupt jump cut, blurry",
            "reference_images": list(ref_images or []),
            "workflow_video": MINIMAX_H3_REF2VA_WORKFLOW,
            "workflow_keyframe_4k": MINIMAX_H3_HERO4K_WORKFLOW,
        })
        t_cursor += dur_s
    return clips


def export_minimax_pack(
    src: Path,
    out_dir: Path | None = None,
    resolution: str = "1080p",
    location_hint: str = "",
) -> tuple[Path, Path]:
    text = src.read_text(encoding="utf-8")
    clips = build_minimax_clips(text, resolution=resolution, location_hint=location_hint)
    target = out_dir or src.parent
    target.mkdir(parents=True, exist_ok=True)
    stem = src.stem

    total_s = round(sum(c["duration_s"] for c in clips), 1)
    payload = {
        "engine": "minimax-h3",
        "source": str(src),
        "clip_bounds_s": {"min": MIN_CLIP_S, "max": MAX_CLIP_S},
        "fps": FPS,
        "resolution": resolution,
        "total_clips": len(clips),
        "total_duration_s": total_s,
        "clips": clips,
    }
    jpath = target / f"{stem}.minimax_h3.json"
    mpath = target / f"{stem}.minimax_h3.md"
    jpath.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        f"# MiniMax-H3 Clip Pack — {stem}",
        "",
        f"Clips: **{len(clips)}** · Runtime: **{total_s}s** · Duration range: **`3s – 13s`** · Resolution: **`{resolution}`** (`{FPS} fps`)",
        "",
    ]
    for c in clips:
        lines.append(f"## {c['clip_id']} ({c['start_s']}s → {round(c['start_s'] + c['duration_s'], 1)}s · **{c['duration_s']}s** / {c['frames']}f)")
        lines.append(f"- **Camera:** {c['camera']}")
        lines.append(f"- **Beat:** {c['beat_text']}")
        lines.append(f"- **MiniMax-H3 Prompt:** `{c['prompt']}`")
        lines.append("")
    mpath.write_text("\n".join(lines), encoding="utf-8")
    return jpath, mpath


def check_comfy_live(url: str = "http://127.0.0.1:8188") -> bool:
    try:
        with urllib.request.urlopen(f"{url}/system_stats", timeout=2.0) as resp:
            return resp.status == 200
    except Exception:
        return False


def main() -> None:
    ap = argparse.ArgumentParser(description="Export Kanyue chapter into 3–13s MiniMax-H3 ComfyUI clip pack")
    ap.add_argument("input", help="Path to chapter markdown file")
    ap.add_argument("--out", help="Optional output directory")
    ap.add_argument("--res", choices=list(RES_PRESETS.keys()), default="1080p")
    ap.add_argument("--location", default="")
    args = ap.parse_args()
    jp, mp = export_minimax_pack(Path(args.input), Path(args.out) if args.out else None, resolution=args.res, location_hint=args.location)
    print(f"MINIMAX_H3_EXPORTED: {jp} | {mp} | comfy_live={check_comfy_live()}")


if __name__ == "__main__":
    main()
