# co-Writer

**A local-model engine for long-form serial fiction.** Canon in files, a bounded context pack,
segmented drafting, hard gates, and a fair bake-off between engines — all offline, on one 8 GB
GPU.

Built for the Pocket FM contest *"Rise of the Supreme Master"* (100K words, ~60 chapters,
western-feudal canon), but the engine is genre-agnostic: give it a world pack and a cast and it
writes any serial that must stay consistent and land inside a word band.

---

## What problem it solves

A 100K-word serial does not fail on sentence quality. It fails on three things:

1. **Continuity** — a promise forgotten, a fact known too early, a character in two places.
2. **Length** — chapters drift outside the 1500–1800 band the platform enforces.
3. **Geography** — invented place names and teleporting characters rot the world.

co-Writer fixes all three with one idea: *the model only ever sees a bounded pack built from
canon files, and a script checks the page it writes.*

## The pipeline

```
story bible ──compile──▶ world.json
     │                        │
     └──contract──▶ build_pack ──▶ drafter (2 segments) ──▶ QC×2 ──▶ enforce_band
                                                                        │
                                          length gate + world gates + craft score
```

See [`docs/01-architecture.md`](docs/01-architecture.md) for the full design and code map.

## Quickstart

The engine is **pure Python standard library** — no `pip install`, no dependencies.

```powershell
cd data
python ..\engine\story_engine.py compile
python ..\engine\story_engine.py pack --chapter ch-001 --engine qwen4
python ..\engine\story_engine.py run  --engine qwen4 --chapters 1,2,3
python ..\engine\world_gates.py selftest
python ..\engine\rebuild_index.py --check
```

A local model server must be listening (llama.cpp / Ollama compatible, OpenAI-ish
`/v1/chat/completions`). The engine talks to `127.0.0.1:8081`/`8083` by default — see
`engine_cfg()` in `engine/story_engine.py`.

## The six laws

1. Canon lives in files with gates, not in memory.
2. Length is a fixpoint (`enforce_band` + `hard_trim`), never a single pass.
3. Cards are distilled shapes; a chapter gets a handful, ending reserved first.
4. Assignments are frozen per chapter so two engines can be compared fairly.
5. Endings are assigned and spread, never repeatedly retrieved.
6. Story-only, by decree: nothing advances by itself between chapters.

## Repository map

```
SKILL.md              the skill entry point (frontmatter + operating loop)
agent/co-writer.md    the subagent definition (write/edit/bash)
docs/                 detailed design + dated lessons
  ├ 01-architecture.md
  ├ 02-world-model.md
  ├ 03-pattern-library.md
  ├ 04-bake-off.md
  ├ 05-gates-and-clock.md
  ├ 06-length-band.md
  ├ 07-filler.md
  ├ 08-visuals.md
  └ 09-lessons.md
engine/               runnable python (29 modules, stdlib only)
data/                 a worked canon: bible, world, cast, ledger, cards, run artifacts
```

## Status

- **Bake-off done:** Qwen4 6.64 vs Bonsai 5.21 (+1.43). See `docs/04-bake-off.md` and
  `data/runs/verdict.json`.
- **World model:** 120×90 grid, 5 states, 123 places, 154 A* roads, travel clock verified.
- **Gates:** DISTANCE / LOCATION / ATTIRE wired into the run, `selftest` 6/6.
- **Card library:** 134 distilled cards, `rebuild_index --check` clean.
- **Visuals:** prompt pack (85 shots) finished; rendering **on hold** (`docs/08-visuals.md`).

## Licence note

Strategy and epic cards are distilled from public-domain works (Homer, Shakespeare, Sophocles,
the Sagas, the Chinese classics, Musashi, etc.). Comics/manga contribute **technique only** — no
text or art is reproduced. Cards store a shape, a provenance and a failure condition; the
observation is the asset.

## Using it as an opencode skill / agent

Copy this repo to `.agents/skills/co-writer/` (skill) and/or `.opencode/agent/co-writer.md`
(agent). `SKILL.md` and `agent/co-writer.md` carry the frontmatter opencode expects.
