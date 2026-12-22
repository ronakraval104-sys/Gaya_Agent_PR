# 04 — The bake-off: Qwen4 vs Bonsai on identical chapters

**Result: Qwen4 wins, composite 6.64 vs 5.21 — margin +1.43.** Full record in
`data/runs/verdict.json`.

## The question

Two local engines on the same 8 GB card. Which writes the better serial chapter, and by how
much? A single engine can't answer that; you need the *same work* handed to both.

## The method (what makes it fair)

- **Identical instructions.** Cards and endings are frozen per chapter in
  `assignment.json`, so both arms read the same pack. (This file exists because a bake-off was
  once invalidated: the packer was edited mid-run, so ch-001 got the old prompt and ch-002+ the
  new one. Never edit the engine while a run is live.)
- **Same gate as v1.** The length/continuity gate is the same ruler used earlier, so v2 scores
  are comparable to past arms.
- **Cross-rated craft.** Each engine judges the *other's* chapters (self-scores excluded), on
  five 0–10 dimensions.
- **Declared weights, not inferred.** The composite is fixed in code (`verdict.py`):

```
composite = 0.45·gate + 0.35·craft + 0.20·length
  gate    PASS 10 / WARN 7 / FAIL 3.5 per chapter, averaged
  craft   the OTHER engine's cross-rating mean (self excluded)
  length  10 × fraction of chapters inside 1500–1800
```

- **Speed is reported, never scored.** The audience never sees tok/s. It only becomes a
  tiebreaker if the composite is within ~0.3 — and here the margin (1.43) is far outside that,
  so no tiebreaker applies. Bonsai was faster (~48 vs ~27 tok/s), and it still lost on craft.

## The numbers

| Dimension | Qwen4 | Bonsai | gap |
|---|---|---|---|
| **composite** | **6.64** | 5.21 | **+1.43** |
| hook | — | — | +2.0 |
| audio | — | — | +2.4 |
| character | — | — | +2.7 |
| momentum | — | — | +3.4 |
| ending | — | — | +2.7 |

Qwen4 sweeps all five cross-rated dimensions. Gate verdicts: Qwen4 WARN/WARN/FAIL; Bonsai
WARN/FAIL/FAIL. The biggest gap is **momentum** (+3.4): Bonsai recaps and pads where Qwen4
turns every beat.

## The geography column (disclosed separately)

`LOCATION` was deliberately **not** part of the scored bake-off (adding a hard gate mid-run
would judge the two arms by different rules). It was re-run offline, level, over both arms and
disclosed beside the verdict (`data/runs/geo_audit.json`):

| engine | invented places | attire drift |
|---|---|---|
| Qwen4 | **2** — `Harrowick` (ch-001), `Blackhaven` (ch-003) | 0 |
| Bonsai | **0** | 0 |

The honest read: Bonsai was cleaner on geography *because it invented less* — but it also wrote
flatter, lower-momentum prose. Winning craft while inventing two names is the real trade, and
it is reported, not hidden.

## Sample size warning

Three chapters. A 0.5 margin on three chapters is a hint, not a law. Report per-dimension
splits alongside the composite, and treat the result as strong evidence, not proof.
