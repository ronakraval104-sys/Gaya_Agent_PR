# 06 — The length band: a fixpoint, not a pass

The platform band is **1500–1800 words**; anything over fails. `enforce_band` is the single
owner of length, and it is called after every text-producing pass (draft, QC1, QC2) and once
more right before the final write.

## The defect this replaced

The first version was a **single pass**: if short, repair and return; if long, trim and return.
It repaired an undershoot (1,558 words) and **returned without re-checking the ceiling** — the
"repaired" chapter came back 1,838 words, published **38 over the platform limit**.

The bug is a whole class, wider than length: *any function whose job is "make X satisfy a
constraint"* must loop until the constraint holds, and must have an exit that does not assume
the model will comply.

## The fix: loop to a fixpoint, then cut deterministically

```
for cycle in range(cycles + 1):
    if lo <= words <= hi: return text        # done, for real this time
    before = words
    if under: repair_length(...)             # grow by adding beats
    else:     trim_length(...)               # cut whole scenes
    if words == before:                      # model declined to change anything
        return hard_trim(text)               # cut it ourselves
return hard_trim(text) if still over else text
```

Two ideas make it robust:

1. **Fixpoint.** Re-check after every action; do not trust that one repair landed it in band.
2. **No-op detection + deterministic fallback.** Twice in one run the trim model returned the
   text unchanged (1974 → 1974). Asking a third time is a wasted GPU minute and a guess.
   `hard_trim` is arithmetic: drop **whole trailing paragraphs** (not mid-paragraph, so the
   chapter never ends on a summary — the ending card forbids that), then whole trailing
   sentences, stopping at the floor.

Proven on the real defect: Qwen4 `ch-003.final.md` **1,838 → 1,736 words**, in band, and the
cut ends on dialogue — *"Finish your bread," he said. "Then go to bed."* — not a summary.

## Why the ask is divided by 1.28

Segmented drafting is the length mechanism. One 1,650-word request returns ~1,300. So the ask
per segment is `words_left ÷ SEG_MULT`, with `SEG_MULT = 1.28` (the measured overshoot). Ask
640 per segment and you get roughly 1,600; you learned early that asking 644 produced 1,602 and
1,915 on two chapters.

## The other length rule: counts, not percentages

Style instructions only work as **counts**. "Keep dialogue 12–20%" did nothing (came out 8.9%).
"**At least 8 spoken lines**" produced 19.8%. State the count, not the ratio.

## Why hi sits at 1770, not 1800

`hi = 1770` in `enforce_band` on purpose: `trim_length` is a model, not a cutter, and lands
within tens of words of its target. Aiming at 1800 lands you at 1,838. Aiming at 1770, with a
deterministic floor beneath it, lands you in band.

## The law, stated plainly

> Length is a drafting problem with a fixpoint owner. Never let a "repair" return without
> re-checking the thing it was supposed to repair.
