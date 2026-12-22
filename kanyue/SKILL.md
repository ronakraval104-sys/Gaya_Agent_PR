---
name: co-writer
description: >-
  Build and run a local-model long-form serial fiction engine: a story-only world model
  (terrain, borders, roads, travel clock, cultures, cast), a distilled craft-card library,
  a chapter context packer, a segmented drafter, and hard gates (length band, geography,
  continuity). Use for Pocket FM / web-serial novels (100K words, 60+ chapters), a
  Qwen-vs-local-model bake-off, or any serial that must stay consistent and land inside a
  word band while running entirely offline on one 8 GB GPU.
---

# co-Writer — Local Serial Engine: Canon in Files, Gates on the Page

A 100K-word serial does not fail on sentence quality. It fails on **continuity**, on
**length**, and on **invented geography**. co-Writer fixes all three with the same idea:
*canon lives in files with gates, the model only reads a bounded pack, and a script checks
the page.* Nothing here advances a simulated world.

This repository is both a **skill** (this file + `docs/`) and an **agent**
(`agent/co-writer.md`). The runnable engine is in `engine/`; a worked western-feudal canon
is in `data/`.

## When to use

- Writing / continuing / auditing a serial with a local model (Qwen4, Bonsai, llama.cpp).
- Planning a 60-chapter arc that must reach 100K words inside a deadline.
- Comparing two local engines on identical chapters (a fair bake-off — see `docs/04`).
- Any story that needs a real map (roads are A*, distances can't lie) and a story clock.

## The operating loop

```powershell
cd data
python ../engine/story_engine.py compile                 # bible -> world.json (rules render 11/11)
python ../engine/story_engine.py pack --chapter ch-001 --engine qwen4   # inspect the pack
python ../engine/story_engine.py run --engine qwen4 --chapters 1,2,3    # draft -> qc -> gates
python ../engine/world_gates.py selftest                 # 6/6 gate cases
python ../engine/rebuild_index.py --check                # card library integrity
```

Prose output lands in `data/runs/<engine>/ch-NNN.final.md`. Every model call is logged to
`data/runs/<engine>/journal.jsonl` (stage, words in/out, seconds).

## The six laws (each one earned, see `docs/09-lessons.md`)

1. **Length is a drafting problem, and the band owner is a fixpoint.** `enforce_band` loops
   until the text is in 1500–1800, and if the model refuses to shrink it cuts whole trailing
   paragraphs deterministically (`hard_trim`). A single "repair" pass once published a
   1,838-word chapter 38 over the limit.
2. **Cards are distilled, not read at draft time.** The whole library is ~134 shapes; a
   chapter gets ≤ ~430 words of cards, ending reserved first, one per family, no repeat
   within 3 chapters.
3. **Assignments are frozen per chapter.** Both engines in a bake-off read the *same*
   `assignment.json`. Code drift mid-run invalidated a bake-off once; never edit the packer
   while a run is live.
4. **Endings are assigned, not retrieved.** One ending card per chapter, spread by count,
   fenced so no type exceeds 40% of an arc and none repeats within 6 chapters.
5. **Roads are A\*, not authored.** Distances come from the pathfinding graph, so they
   cannot disagree with the map; borders are a raster of cell ownership.
6. **Story-only, by decree.** If a proposed feature needs a state that advances by itself
   between chapters, it is out of scope. The clock moves only when prose says someone moved.
   (See `data/world/SCOPE.md`.)

## What is in this repo

```
SKILL.md              this file — the skill entry point
agent/co-writer.md    the agent definition (subagent, write/edit/bash)
docs/                 detailed design + lessons (read 01 then 09 first)
engine/               the runnable python (pure stdlib, no pip installs)
data/                 a worked canon: story bible, world, cast, ledger, card library
```

Read `docs/01-architecture.md` for the pipeline and the code map. For the state of the
world, models, and a completed bake-off result, start at `docs/04-bake-off.md`.

## Model facts (RTX 3070 8 GB + Ryzen 7 5800X + 64 GB RAM)

| Role | Model | Speed | Note |
|---|---|---|---|
| Drafter A | Qwen4-35B-A3B (IQ3_XXS, 8192 ctx) | ~27 tok/s | won the bake-off 6.64 vs 5.21 |
| Drafter B | Bonsai 2.5 27B | ~48 tok/s | faster, flatter prose |
| TTS (downstream) | Piper | — | fine offline |
| STT | **avoid local Whisper base** | — | see memory `voice-assist-lesson.md` |

One model resident at a time. Image/visual generation is **on hold** (`docs/08-visuals.md`).
