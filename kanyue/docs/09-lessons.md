# 09 — Lessons (hard-won, dated)

Read this before extending anything. Each line cost a session; each is written so it never
costs another.

## Length
- **A repair that must keep a band is a fixpoint, not a pass.** A single-pass `enforce_band`
  repaired 1,558 → returned → published 1,838 (38 over). Loop until in band; detect a no-op;
  fall back to a deterministic `hard_trim`. (2026-12-16)
- **Aim below the ceiling.** `hi = 1770`, not 1800, because the trim model lands within tens.
- **Ask = words_left ÷ 1.28.** One 1,650-word request returns ~1,300.
- **Counts, not percentages.** "At least 8 spoken lines" works; "12–20% dialogue" does nothing.

## Cards / retrieval
- **The index has one owner.** Two generators writing `index.json` orphaned cards silently. Now
  generators only write cards; `rebuild_index.py` derives the index from disk. (—)
- **A card with no retrievable tag is decoration.** `--check` reports unreachable cards.
- **Assign, don't retrieve, endings.** Variety is retention: spread by count, fence by gap and
  arc cap.
- **Freeze assignments per chapter.** Both engines must read the same `assignment.json`.

## Method
- **Never edit the engine while a run is live.** Editing the packer mid-run gave ch-001 the old
  prompt and ch-002+ the new one — the bake-off was invalidated and re-run. (—)
- **Don't add a gate mid-A/B.** Re-gate both arms offline with the *same* ruler, then disclose
  separately. (2026-12-16)
- **Speed is reported, never scored.** The audience never sees tok/s. Tiebreaker only within
  ~0.3 composite.
- **Self-match pitfall:** filtering processes by `CommandLine -like "*script*"` matches the
  querying shell itself. Exclude `powershell.exe`, or match process names not command lines.

## World model
- **Story-only, by decree.** If it needs a state that advances by itself between chapters, it is
  out of scope. The clock moves only when prose says someone moved.
- **Raster borders + A\* roads** remove a whole class of "the map disagrees with the prose" bugs.
- **Positions inherit.** A single `where` field lies the moment a chapter is rewritten; record
  per chapter and inherit.

## Gates
- **A noisy gate gets ignored.** Prove every gate fires on a planted defect and stays quiet on
  clean input (`selftest`). LOCATION needed prefix-awareness: `Instead`→"stead",
  `Threshold`→"hold" are English words, not places.
- **NAMED allowlist must be complete** or the names gate fires on correct prose.

## Environment (this box)
- **PowerShell is old here**: no `-Directory`, `-File`, `-Depth`. Use `Get-ChildItem` +
  `Where-Object { $_.PSIsContainer }`. No heredocs (`<<`) — patch files with the editor, not a
  shell redirect. `>` writes UTF-16 and breaks `json.load` — write JSON from Python.
- **8 GB VRAM = one model at a time.** Kill the server before loading another (Ollama, ComfyUI,
  llama.cpp are mutually exclusive on this card).
- **Audio/voice:** local Whisper base on CPU + background noise = garbage. The working pattern is
  *speak into Qwen → transcribe + reason → paste → build*. Piper TTS is fine; STT is the trap.

## Visuals
- **ComfyUI install path drifts.** The June path is gone; verify `ComfyUI\main.py` exists before
  trusting any lesson file. Prompt pack is engine-ready regardless (see 08).
