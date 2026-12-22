# Session report — resume pass (all Next-Move items)

Date: 2026-12-16
Scope: finish the 7-item "Next Move" list from RESUME.md, AFK, without disturbing the frozen bake-off record.

## 1. Length defect — FIXED and PROVEN
- `enforce_band` was a single pass that repaired an undershoot and returned without
  checking the ceiling: 1,558 → "repaired" → 1,838, published 38 over the 1,800 limit.
- Rewrote as a **fixpoint** (loops until in band) with a deterministic **`hard_trim`**
  fallback for when the model refuses to shrink (it returned 1974→1974 twice).
- Belt-and-suspenders: `enforce_band` now also runs right before every final write, so no
  path (including `--rounds 0`) can publish out-of-band.
- Proof on the real defect: Qwen4 `ch-003.final.md` 1,838 → **1,736 words**, in band, and the
  cut ends on dialogue ("Finish your bread," he said. "Then go to bed.") not a summary.

## 2. World gates — WIRED into the pipeline
- `build_pack` now emits a `LOCATION (STORY CLOCK)` section: "Day N. The POV is at X. Within
  ten days by road: …". Verified Day 1/3/6 for ch-001/002/003.
- `cmd_run` runs `world_gates.check()` after `gate_lint` and records `world` findings per
  chapter in `run.json` (DISTANCE hard, LOCATION hard, ATTIRE advisory).
- `world_gates.selftest` = **6/6** gate cases pass.

## 3. Story clock + level re-gate of both arms
- Ledger seeded: ch-001 day 1, ch-002 day 3, ch-003 day 6 (positions inherit; no moves
  authored — story-only, nothing advances by itself).
- Re-gated both arms offline with the SAME gates (`runs/geo_audit.json`):
  - **Qwen4: 2 invented places** — `Harrowick` (ch-001), `Blackhaven` (ch-003). 0 attire drift.
  - **Bonsai: 0 invented places**, 0 attire drift.
  - Honest read: Bonsai was cleaner on geography because it invented less, but it lost the
    craft bake-off 5.21 vs 6.64. Winning craft but inventing two names is the real trade.

## 4. P4 — 12 pacing/withholding cards (comics/manga technique-only)
- `gen_cards_pacing.py` → family `pacing`, 12 cards, avg ~70w, technique only, **no text/art
  reproduced** (provenance states this).
- Examples: `pac-silent-beat`, `pac-withhold-face`, `pac-cut-on-motion`, `pac-negative-space`,
  `pac-hold-the-answer`, `pac-two-track-cut`, `pac-callback-frame`.
- Library now **134 cards**, avg 63w, `rebuild_index.py --check` = **exit 0, zero problems**.
- All 12 carry `pacing` (live via r_no_shortcuts) + another live tag → genuinely retrievable.
  Frozen ch-001..003 assignments mean the bake-off was not contaminated.

## 5. W6 — filler: road-event seeds + co-location (story-only)
- `filler.py`: terrain-keyed event DECKS; `seeds(a,b,chapter)` is a pure function of
  (route, chapter) → identical output every run (verified twice, byte-identical).
- Terrain-aware: a forest/mountain route draws forest/mountain seeds (verified).
- `who_near(place, days, chapter)` reads the ledger + real road graph → discovers a chance
  meeting, never invents one. Story-only: no state advances.

## 6. W5 — visuals: prompt pipeline COMPLETE, rendering ON HOLD (R0n)
- **HOLD placed 2026-12-16.** Do not render or chase image generation until R0n lifts it.
- `visuals.py` compiles **85 deterministic shots** (80 portrait = 16 chars × wardrobe
  variants, 5 capital buildings) from canon → `world/visual_prompts.json` + `visual_sheet.html`.
- Fixed: light chars now get a stable fallback seed (no `seed: None`); framing no longer
  reads "…no text in image of Callum".
- Rendering needs R0n (parked, not blocking anything else):
  - Hosted `generate_image` failed: **OpenCode API balance empty** (billing).
  - Local ComfyUI is **not installed** (search found no `ComfyUI\main.py`, no `*klein*` model).
  - The prompt pack is engine-ready: feed prompt+negative+seed to ComfyUI when restored.

## 7. Verdict + geography reported together
- `runs/verdict.json` (frozen) — Qwen4 6.64 vs Bonsai 5.21, margin +1.43.
- `runs/geo_audit.json` (new) — the geography counts, disclosed beside the craft verdict.

## Open decisions still waiting on R0n (not tasks)
- World-pack scope, arc rhythm (8 default), pattern depth, cast sign-off, contest join date.
- W5 render: add API balance, or install ComfyUI locally, then run `visuals.py` pack → render.
