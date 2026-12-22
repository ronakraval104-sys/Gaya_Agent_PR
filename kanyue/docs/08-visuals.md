# 08 — Visuals: a deterministic prompt pack (rendering ON HOLD)

> **Status: ON HOLD (2026-12-16, R0n).** Do not render or chase image generation until the
> hold is lifted. The prompt pipeline is finished and parked.

## What exists

`visuals.py` is **middleware, not a renderer**. It turns canon (characters + cultures + places)
into a stable **prompt pack** — one prompt per shot — so whichever engine renders it is handed
the same, reviewable instructions.

```powershell
python engine/visuals.py                 # writes world/visual_prompts.json + visual_sheet.html
python engine/visuals.py --kind portrait # portraits only
```

Output: **85 deterministic shots** — 80 portraits (16 characters × their wardrobe variants) +
5 capital building exteriors. Each shot carries `prompt`, `negative`, `seed`, and a save path.

## Why the composition order is fixed

The prompt is assembled in one order for a reason:
**subject → culture ethnicity → individual look → wardrobe variant → framing → negatives.**
A fixed order means two renders of the same person are comparable, and an age/rights review
reads the same skeleton every time. Composition is drawn from:

- culture `ethnicity` (hair, skin, eyes, build, marks) and per-occasion `attire`,
- the character's own `look` and `wardrobe` (individual detail wins over the generic culture),
- `visual.framing` (with the "no text" clause moved to negatives, where it belongs),
- `visual.prompt_seed` carried through unchanged so a rerun never reshuffles the cast.

Light characters (no `visual` block) get a stable fallback seed (`hash(id) % 100000`) so no shot
is left with `seed: None`.

## Why rendering is on hold

Both render paths are unavailable without R0n:

- **Hosted `generate_image`**: fails — the OpenCode API **balance is empty** (billing).
- **Local ComfyUI**: **not installed** — a search found no `ComfyUI\main.py` and no `*klein*`
  model files. (The June-2026 install path in memory is stale; it is flagged in the lesson.)

The pack is engine-ready: feed `prompt` + `negative` + `seed` to ComfyUI (Klein Flux chain:
`UNETLoader → CLIPLoader(type=flux2) → VAELoader`, euler, ~28 steps, CFG ~3.5) the moment the
install or the balance is restored.

## The wardrobe system

Every character has outfit variants (formal / travel / war / sleep / mourning). Each variant is
its own shot, because costume carries the scene: the same face in "oiled leather" vs "his
father's coat, braid unpicked" is a different chapter. This is also why attire drift is gateable
(see 05) — the wardrobe is canon, not a moodboard.
