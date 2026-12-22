#!/usr/bin/env python3
"""Kanyue format profiles for long-form audio novels, micro-dramas, movies, and web serials.

Pure Python standard library — zero external dependencies.
"""
from __future__ import annotations

import json
import urllib.request
from typing import Any

PROFILES: dict[str, dict[str, Any]] = {
    "audio_novel": {
        "label": "Audio Novel (500–3,000 Episodes)",
        "target_episodes_min": 500,
        "target_episodes_max": 3000,
        "arc_size": 50,
        "word_band": {"lo": 1500, "target": 1650, "hi": 1770, "hard_hi": 1800},
        "hook_rule": "Open in motion within 40 words; end every episode on a spoken turn, reveal, or cliffhanger.",
        "style_notes": [
            "Ear-first rhythm: crisp sentences (average 10–16 words), minimal nested clauses.",
            "Tag speakers clearly so audio listeners never lose who is talking.",
            "Limit active named characters per scene to 3–4 voices.",
            "Embed physical sounds and breathing pauses naturally for TTS/voice actors.",
        ],
        "tts_defaults": {"narrator_pace": 0.90, "dialogue_pace": 0.96, "scene_pause_ms": 900},
    },
    "micro_drama": {
        "label": "Short Video Micro-Drama (60–150s Vertical Episodes)",
        "target_episodes_min": 40,
        "target_episodes_max": 300,
        "arc_size": 15,
        "word_band": {"lo": 420, "target": 540, "hi": 650, "hard_hi": 700},
        "hook_rule": "Visual hook in the first 3 seconds; one reversal mid-episode; hard freeze-frame cliffhanger.",
        "style_notes": [
            "Show before tell: every line must translate to a visible frame or audible sting.",
            "Short, punchy dialogue (max 14 words per spoken beat).",
            "One primary location per episode where possible for production continuity.",
        ],
        "tts_defaults": {"narrator_pace": 1.00, "dialogue_pace": 1.04, "scene_pause_ms": 500},
    },
    "movie_script": {
        "label": "Movie / Long-Form Drama Screenplay",
        "target_episodes_min": 1,
        "target_episodes_max": 24,
        "arc_size": 3,
        "word_band": {"lo": 1800, "target": 2400, "hi": 2900, "hard_hi": 3200},
        "hook_rule": "Use INT./EXT. scene headings, present-tense action lines, and act-turn payoffs.",
        "style_notes": [
            "Write strictly what can be seen or heard on screen.",
            "Track time-of-day, wardrobe, and props explicitly across scene boundaries.",
            "End sequences on visual echo or sharp dramatic irony.",
        ],
        "tts_defaults": {"narrator_pace": 0.95, "dialogue_pace": 0.98, "scene_pause_ms": 1100},
    },
    "web_serial": {
        "label": "Web Serial / Epic Fiction (100K–3M Words)",
        "target_episodes_min": 60,
        "target_episodes_max": 3000,
        "arc_size": 50,
        "word_band": {"lo": 1800, "target": 2150, "hi": 2450, "hard_hi": 2600},
        "hook_rule": "Deliver one clear dramatic turn and seed at least one forward question per chapter.",
        "style_notes": [
            "Ground every scene in location, weather/light, and sensory anchor.",
            "Advance at least one character ledger fact, promise, or travel edge.",
        ],
        "tts_defaults": {"narrator_pace": 0.92, "dialogue_pace": 0.97, "scene_pause_ms": 800},
    },
}


def get_profile(name: str = "audio_novel") -> dict[str, Any]:
    key = (name or "audio_novel").strip().lower().replace("-", "_").replace(" ", "_")
    if key not in PROFILES:
        raise ValueError(f"Unknown profile {name!r}. Valid: {', '.join(PROFILES)}")
    return {"id": key, **PROFILES[key]}


def detect_local_llm_endpoints(timeout_s: float = 0.4) -> list[dict[str, str]]:
    """Probe common local OpenAI-compatible & Ollama endpoints."""
    candidates = [
        ("llama.cpp (8081)", "http://127.0.0.1:8081/v1/models"),
        ("llama.cpp (8083)", "http://127.0.0.1:8083/v1/models"),
        ("Ollama (11434)", "http://127.0.0.1:11434/api/tags"),
        ("LM Studio (1234)", "http://127.0.0.1:1234/v1/models"),
        ("vLLM (8000)", "http://127.0.0.1:8000/v1/models"),
    ]
    found: list[dict[str, str]] = []
    for label, url in candidates:
        try:
            with urllib.request.urlopen(url, timeout=timeout_s) as resp:
                if resp.status == 200:
                    found.append({"label": label, "url": url})
        except Exception:
            continue
    return found


if __name__ == "__main__":
    print(json.dumps({
        "profiles": list(PROFILES.keys()),
        "live_endpoints": detect_local_llm_endpoints(),
    }, indent=2))
