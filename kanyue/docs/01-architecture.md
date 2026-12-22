# 01 — Architecture: bible → pack → draft → QC → gate → score

co-Writer is a strictly linear pipeline. Each stage has one owner and one output on disk, so
a run can be inspected, re-run, or compared without guessing what the model saw.

```
story/  ──compile──▶  bible/world.json
   │                        │
   │                        ▼
   └──chapter contract──▶  build_pack()  ──▶  one bounded prompt  (≤ ~1,300 words + 430 cards)
                                │
                                ▼
                          draft (2 segments, SEG_MULT 1.28)
                                │
                                ▼
                          QC1 (structural) ─▶ enforce_band
                                │
                                ▼
                          QC2 (line + continuity) ─▶ enforce_band
                                │
                                ▼
                     enforce_band (final, no-op if in band)
                                │
                                ▼
                     ch-NNN.final.md
                                │
              ┌─────────────────┼──────────────────┐
              ▼                 ▼                  ▼
        length gate        world gates         craft score
      (1500–1800)     DISTANCE/LOCATION/ATTIRE   (cross-rate)
```

## The stages

**compile** (`cmd_compile`) renders the immutable contest rules (`worlds/contest-rules.json`)
through a pack (`worlds/packs/*`) into `story/bible/world.json`. If the pack does not render
all 11 rules, compile **fails** — you fix the pack, never the prose. This is why a pack is a
*rendering*, not an invention.

**pack** (`build_pack`) assembles the one thing the drafter is allowed to know, in priority
order, and then drops the lowest-priority sections until it fits a word budget (~2,600; in
practice ~1,300). Sections, highest priority first:

| Section | Prio | Job |
|---|---|---|
| CONTRACT | 10 | chapter number, plot, POV, must-produce facts, end_on, target words |
| CAST PRESENT | 10 | only the cast in this chapter, only what they *know by now* (`true_at`) |
| ENDING (MANDATORY) | 10 | the assigned ending card — the last line must execute it |
| STYLE | 10 | prose law (counts, not percentages) |
| WORLD | 9 | skin, paths, terms |
| LOCATION (STORY CLOCK) | 9 | day N, POV at X, places within ten days |
| STATE | 8 | prerequisites already true here |
| PREVIOUS CHAPTER ENDS | 8 | the tail handoff |
| OPEN PROMISES | 7 | threads opened, not yet paid, with due_by |
| CRAFT CARDS | 6 | ≤430 words of distilled shapes (see 03) |
| TEXTURE | 4 | food, oaths, insults, sayable objects — first to go |

**draft** (`cmd_draft`) writes in two segments for length control. The ask per segment is
`words_left ÷ SEG_MULT` (1.28, the measured overshoot). The last ~150 words of segment 1 are
handed to segment 2 as a tail so the prose joins without a seam.

**qc** (`cmd_qc`) runs two editor passes (structural cut/reorder, then line + continuity), and
`enforce_band` after each — plus once more before the final write.

**rate** (`cmd_rate`) is the craft judge used to compare engines: hook, audio, character,
momentum, ending, each 0–10, plus the single weakest thing and three fixes.

## Code map (`engine/`)

| File | Owns |
|---|---|
| `story_engine.py` | the whole pipeline: compile, build_pack, draft, qc, run, `enforce_band`, `hard_trim`, `select_cards`, `pick_ending`, `assign_all` |
| `worldgen.py` | seeded realm: terrain, rivers, fords, passes, states, borders, places, A* roads, connectivity repair |
| `travel.py` | `Realm`: Dijkstra distances + A* fallback, `days(a,b,mode,season,burden)`, `near()`, `matrix()` |
| `chars_gen.py` | 5 cultures, 16 characters, directed relations, naming allowlist sync |
| `rebuild_index.py` | **sole owner** of `story/patterns/index.json`, derived from disk; orphan check |
| `gen_cards*.py`, `gen_endings.py` | card generators (each only WRITES cards; index is rebuilt from disk) |
| `world_gates.py` | position ledger + DISTANCE / LOCATION / ATTIRE gates + `selftest` |
| `filler.py` | road-event seeds (pure fn of route+chapter) + co-location queries |
| `visuals.py` | deterministic image-prompt compiler (rendering on hold) |
| `verdict.py` | declared-weight composite scorer |
| `gate_all.py`, `cross_rate.py`, `judge_arm.py`, `compare.py`, `rescore_arm.py` | bake-off tooling |
| `dashboard.py`, `mapview.py`, `world_lint.py`, `render_journal.py` | inspection surfaces |

## Data layout (`data/`)

```
story/story.json              declaration: world skin, POV, tense, target, promise
story/bible/                  world.json (rendered), cast.json, promises.json, canon.json
story/chapters/ch-NNN.json    the contract: requires, produces, end_on, must_render_rules
story/patterns/cards/*.md     134 distilled cards
story/patterns/index.json     derived retrieval surface (rebuild_index owns it)
story/patterns/assignment.json   frozen per-chapter card + ending choices
world/places.json routes.json cultures.json map.json   terrain grid + borders + roads
chars/*.json                  cast (deep + light), relations.json, visual.prompt_seed
ledger/positions.json         story clock: per-chapter day + who stands where
worlds/contest-rules.json     immutable; packs/ render it
runs/<engine>/                .final.md, journal.jsonl, run.json per engine
```

## Invariants to preserve if you extend it

- One writer per JSON file. `index.json` is rebuilt from disk, never patched in memory.
- `build_pack` is the only place the drafter's worldview is decided.
- `enforce_band` is the only length owner and must be called after *every* text-producing pass.
- A gate must be proved to fire (`selftest`) before you trust it; a noisy gate gets ignored.
