# 03 — The pattern (card) library

A **card** is a shape: a mechanism with a provenance and a failure condition, in ~60 words.
It is **not** a quote and **not** a retelling. Cards are distilled, so a chapter is handed a
few *shapes* — never a library it must read.

## Why distilled, not retrieved raw

The pack is a hard budget (~2,600 words; realistically ~1,300 + 430 of cards). Reading raw
passages at draft time blows the budget and drags prose toward pastiche. So the library is
**compressed to shapes** and the drafter gets at most a handful. The seven-question
interrogation behind each card ends with the seventh: *"when does this shape fail?"* — stored
as `Fails when:` on every body.

## The library (134 cards)

| family | n | source | what it gives |
|---|---|---|---|
| passage | 42 | European epic/saga + Asian chronicle/court (public domain) | texture of being trapped by law, custom, prophecy, household arithmetic |
| vow | 12 | Mahabharata | the bond that outlives its reason |
| leverage | 11 | Chanakya | ground-truth power, debts, positioning |
| position | 11 | Art of War | strategy of position |
| power | 10 | The Prince | pragmatism, the room, the trap |
| pacing | 12 | comic/manga panel craft (technique only) | rhythm, withholding, negative space, cut-on-motion |
| ending | 12 | authored | one assigned per chapter |
| hook-open, char-intro, conflict, escalation, reveal, cliffhanger | rest | authored | open/close craft |

Every card carries `provenance` (licence-clean: public domain, or "technique only; no text or
art reproduced") and `cost_words`. Average 63 words.

## Retrieval (`select_cards` in `story_engine.py`)

1. **Ending is reserved first.** `pick_ending` chooses one ending card before anything else,
   so a tight budget can never starve the last line.
2. **Tag overlap.** Each chapter's `must_render_rules` maps to a live tag set; cards are ranked
   by `|tags ∩ chapter_tags|`.
3. **Forced family diversity.** At most one card per family per chapter (4 distinct families),
   so a chapter isn't four variations on one texture.
4. **Anti-repeat.** `CARD_GAP = 3` — a card cannot reappear within 3 chapters.
5. **Freeze.** The result is written to `story/patterns/assignment.json` for the chapter. Both
   engines in a bake-off read that same record, so they are handed identical instructions.

A card is retrievable only if it carries a tag the retriever actually uses. `rebuild_index.py`
reports "unreachable" cards (no retrievable tag) — a card you can never select is decoration.
The `pacing` family all carry `pacing` (live via `r_no_shortcuts`) plus another live tag.

## Ending assignment (`pick_ending`)

Endings are **assigned, not retrieved**, because variety is a retention property:

- fit = 2 × tag overlap with the chapter's rules,
- spread = −3 × (how often this ending has been used),
- fence: no ending repeats within `VARIETY_GAP = 6` chapters, and no ending type exceeds
  `ARC_CAP = 40%` of an arc.

The chosen ending arrives in the pack as `ENDING (MANDATORY)`: *the last line must execute
this.* Do not close on a summary, a moral, or a time skip.

## Licence discipline

Comics and manga are copyrighted. `gen_cards_pacing.py` records **technique only** — the
rhythm a page uses to make a reader wait — restated as prose instruction, no panel, caption or
line reproduced. This is the honest use: a technique is not a text.

## Regenerating the index

`rebuild_index.py` is the **single owner** of `story/patterns/index.json`, derived from the
files on disk. Two generators once wrote the index and the last one silently orphaned cards.
Now generators only *write cards*; the index is rebuilt from the filesystem. Always verify with:

```powershell
python engine/rebuild_index.py --check    # exit 0 = no orphans, no dupes, no over-budget cards
```
