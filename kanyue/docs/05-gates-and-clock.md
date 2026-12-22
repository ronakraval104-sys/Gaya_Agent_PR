# 05 — Gates and the story clock

Gates are how a serial stays honest across 60 chapters without a human re-reading everything.
The one rule that keeps gates useful: **a noisy gate gets ignored.** Every gate must be proved
to fire on a planted defect and stay silent on clean input (`world_gates.py selftest`). If a
gate cries wolf, it trains the author to ignore it, and then the real break slips through.

## The three world gates (`world_gates.py`)

### DISTANCE — hard, arithmetic
A character cannot cross more ground than the clock allows. Given the ledger's day numbers and
the road graph, `was → now` must need ≤ `day_now − day_prev` travel days.

```
callum_vane: Vanehold -> Ashcrown needs 24 days, clock allows 1   [FAIL]
```

This is the gate that catches teleporting, and it is pure arithmetic — no judgement, no model.
If a chapter has no day number, it emits a `TIME` warn: travel cannot be checked, so the writer
must add the day.

### LOCATION — hard
Every capitalised, place-looking name in the prose must exist in `places.json`, or be a person,
a House, or a known institution. Invented geography is how a map rots.

The trap that bit twice: a bare suffix match flags English words that merely *end* in a place
suffix. `Instead` ends in "stead"; `Threshold` ends in "hold". Both fired the gate on the first
real run. The fix is prefix-aware: the gate strips the suffix and refuses to fire if the
remaining prefix is a stopword ("thres", "in", "down", …) or shorter than three letters. A
noisy gate left unfixed would have been switched off.

### ATTIRE — advisory
Garment words from cultures that are not applied (kimono, sari, turban, deel, …) are flagged as
drift. Advisory, not hard: a trader from a distant port is legitimate. Warn and let the author
decide.

## The story clock (`ledger/positions.json`)

Positions are per chapter, and unrecorded characters **inherit** the last recorded position —
true, because nobody said they moved. The clock advances only when the author records a move:

```powershell
python engine/world_gates.py move ch-004 callum_vane Ashcrown --day 9
python engine/world_gates.py show ch-004
python engine/world_gates.py check ch-004 data/runs/qwen4/ch-004.final.md
```

Bootstrapping from the cast's starting places:

```powershell
python engine/world_gates.py init --day 1
```

## Wiring into the pipeline

`cmd_run` runs `world_gates.check()` after the length gate and records the findings per
chapter under `world` in `run.json`. The pack also carries a one-line `LOCATION (STORY CLOCK)`
section — *"Day N. The POV is at X. Within ten days by road: …"* — so the drafter is told where
it stands before it can wander.

## Proof

```powershell
python engine/world_gates.py selftest
#   6/6 gate cases behave correctly
```

Six cases, one per behaviour: teleport fires, a legal slow trip does not, an invented place
fires, a real place + real name is clean, a foreign garment warns, a native garment is quiet.
