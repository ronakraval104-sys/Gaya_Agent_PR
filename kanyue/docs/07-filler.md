# 07 — Filler: road-event seeds and co-location

`filler.py` answers two questions a serial asks constantly, without ever advancing the world.
Story-only, per the decree in `data/world/SCOPE.md`.

## Road-event seeds — a situation, not an event

`seeds(a, b, chapter)` returns a few **seed** lines for a journey between two places. A seed is
a *situation the author may use*, never a mutation. "A tax-cart has shed a wheel and the driver
fears lateness more than the damage" is a seed; whether it becomes a beat, a delay, or nothing
is decided in prose.

- **Terrain-aware.** Decks are keyed by terrain name (plain, steppe, forest, marsh, hills,
  mountain, pass, ford, river, plus `any`). The route's `crosses` from `routes.json` selects the
  decks, so a forest road draws forest seeds.
- **Rolled once, reproducibly.** The seed is a pure function of `(route, chapter)`. Re-running
  it gives identical output, so a plan built on it cannot shift under you the way a live dice
  roll would. A seed you cannot reproduce is a gamble wearing the costume of a plan.

```powershell
python engine/filler.py seeds Vanehold Fenncross --chapter ch-004 --n 3
```

## Co-location — discover a meeting, don't invent one

`who_near(place, days, chapter)` reads the ledger positions and the real road graph and returns
everyone already within N travel-days of a place. A chance meeting is **discovered**, not
manufactured, and it cannot lie about distance because it uses the same road graph the gate
checks.

```powershell
python engine/filler.py near Ashcrown --days 6 --chapter ch-003
#   Within 6 days of Ashcrown at ch-003:
#     alder_tarn     here
#     hilda_marle    here
```

## What this is not

- Not a random-encounter generator that "happens" and mutates state.
- Not a simulation tick. Nothing differs after you call it.
- Output is always either a **string** the author may use, or a **read-only** answer about where
  people already are.
