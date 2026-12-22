#!/usr/bin/env python3
"""Export a drafted Kanyue chapter/episode into an OmniVoice-ready audiobook script.

Splits narration vs. character dialogue, tags speakers, infers delivery cues
(calm, tense, whisper, emphatic), and writes JSON + readable Markdown.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

QUOTE_RE = re.compile(r'("([^"]+)"|“([^”]+)”)')
SPEAKER_HINT_RE = re.compile(r'\b([A-Z][a-z]+)\s+(?:said|whispered|asked|replied|muttered|shouted|answered|breathed|called|warned)\b')


def _infer_cue(text: str, surrounding: str) -> tuple[str, float, int]:
    blob = (text + " " + surrounding).lower()
    if any(k in blob for k in ("whisper", "softly", "murmur", "breathed", "hush")):
        return "whisper", 0.85, 650
    if any(k in blob for k in ("shout", "roar", "yell", "scream")) or text.endswith("!"):
        return "intense", 1.04, 500
    if "?" in text:
        return "question", 0.94, 550
    return "narrative", 0.92, 450


def parse_chapter_to_audio_segments(markdown_text: str) -> list[dict[str, Any]]:
    segments: list[dict[str, Any]] = []
    idx = 1
    for raw_para in re.split(r"\n\s*\n", markdown_text.strip()):
        para = raw_para.strip()
        if not para or para.startswith("#"):
            continue
        pos = 0
        speaker_guess = "NARRATOR"
        sh = SPEAKER_HINT_RE.search(para)
        if sh:
            speaker_guess = sh.group(1).upper()
        for m in QUOTE_RE.finditer(para):
            before = para[pos:m.start()].strip()
            if before:
                cue, pace, pause = _infer_cue(before, "")
                segments.append({"idx": idx, "speaker": "NARRATOR", "type": "narration", "cue": cue, "pace": pace, "pause_ms": pause, "text": before})
                idx += 1
            spoken = (m.group(2) or m.group(3) or "").strip()
            if spoken:
                cue, pace, pause = _infer_cue(spoken, para)
                segments.append({"idx": idx, "speaker": speaker_guess, "type": "dialogue", "cue": cue, "pace": pace, "pause_ms": pause, "text": spoken})
                idx += 1
            pos = m.end()
        tail = para[pos:].strip()
        if tail:
            cue, pace, pause = _infer_cue(tail, "")
            segments.append({"idx": idx, "speaker": "NARRATOR", "type": "narration", "cue": cue, "pace": pace, "pause_ms": pause, "text": tail})
            idx += 1
    return segments


def export_audiobook(src: Path, out_dir: Path | None = None) -> tuple[Path, Path]:
    text = src.read_text(encoding="utf-8")
    segs = parse_chapter_to_audio_segments(text)
    target = out_dir or src.parent
    target.mkdir(parents=True, exist_ok=True)
    stem = src.stem
    jpath = target / f"{stem}.audiobook.json"
    mpath = target / f"{stem}.audiobook.md"

    payload = {"source": str(src), "segments": segs, "total_segments": len(segs), "tts_target": "omnivoice"}
    jpath.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [f"# Audiobook Script — {stem}", "", f"Total segments: **{len(segs)}** (OmniVoice-ready)", ""]
    for s in segs:
        lines.append(f"**[{s['idx']:03d}] {s['speaker']}** `({s['cue']} · pace={s['pace']} · pause={s['pause_ms']}ms)`")
        lines.append(s["text"])
        lines.append("")
    mpath.write_text("\n".join(lines), encoding="utf-8")
    return jpath, mpath


def main() -> None:
    ap = argparse.ArgumentParser(description="Export chapter markdown to OmniVoice audiobook script")
    ap.add_argument("input", help="Path to chapter markdown file")
    ap.add_argument("--out", help="Optional output directory")
    args = ap.parse_args()
    jp, mp = export_audiobook(Path(args.input), Path(args.out) if args.out else None)
    print(f"AUDIOBOOK_EXPORTED: {jp} | {mp}")


if __name__ == "__main__":
    main()
