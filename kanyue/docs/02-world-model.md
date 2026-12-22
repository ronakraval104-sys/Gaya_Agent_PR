# 02 — The world model (story-only, by decree)

The world is a **map and a clock**, not a simulation. Read `data/world/SCOPE.md` first; it is
the constitution. The one test for any feature:

> If a proposed feature needs a state that advances by itself between chapters, it is out of
> scope.

So: no trade, no armies, no turn ticks, no factions, no diplomacy, no population, no unrest,
no harvests, no Civ/Total-War mechanics. What exists is what prose can see.

## Generation (`worldgen.py`)

A seeded realm so the map is reproducible and cannot lie:

- **Grid**: 120 × 90 cells at 8 km = 960 × 720 km, ~73% land.
- **Terrain**: deep/shallow sea, plain, steppe, forest, marsh, hills, mountain, pass, river,
  ford. Each char has a travel cost (mountain ×9, marsh ×2.2, forest ×1.6, ford ×1.3).
- **Water**: 141 rivers, 29 fords, 3 mountain passes — the chokepoints a story actually uses.
- **States**: 5, with a raster of **cell ownership** → borders. A border is where ownership
  changes, so the map and the places can never disagree.
- **Places**: 123 (capitals, cities, towns, ports, outposts, sites, hamlets). Each has
  `kind`, `state` (1–5), `x`, `y`. Capitals are named for their state (`Vanehold`,
  `Ashcrown`, `Hollowgate`, `Kellhaven`, `Tidemere`).
- **Roads**: 154 routes, each an **A\* path** over the cost grid, stored with its `cells`,
  `path`, and the terrain it `crosses`. Distances are derived from the path, so a road can
  never be shorter than the ground it crosses.
- **Connectivity repair**: any place cut off by water gets a road or is marked an isolated
  island (2 such), so the graph is honest about what is unreachable.

## Travel (`travel.py`)

`Realm.days(a, b, mode="foot", season="summer", burden=1.0)` returns
`(days, leagues, via, path)` using Dijkstra, with an A\* fallback. Measured: capital-to-capital
mean 19.2 days, max 29.7 days. This is the only source of truth for "how long does that take",
which is what the `DISTANCE` gate checks against.

`near(origin, within_days)` is the **co-location** primitive: "everyone reachable inside N
days". `matrix()` precomputes all capital pairs.

## Cultures and cast (`chars_gen.py`)

Five applied cultures, each with ethnicity (hair/skin/eyes/build/marks) and attire per
occasion (formal/travel/war/sleep/mourning):

| culture | state | feel |
|---|---|---|
| vane-march | 1 | border lords of wool, iron and stone |
| ashen-reach | 2 | charcoal, forest, the Alembic Guild |
| hollow-crown | 3 | court, charter, old money |
| kell-coast | 4 | ports, tide-law, cargo |
| tide-province | 5 | marsh, ferry, river law |

16 characters: 7 **deep** (full look, kit, wardrobe, props, secret, knows) + 9 **light**
(name, place, hook). `relations.json` holds **directed** relationship edges (16), so "owes" is
not "is owed". Every character carries a stable `visual.prompt_seed` (see 08).

## The story clock (`ledger/positions.json` + `world_gates.py`)

Positions are recorded **per chapter**, and a character with no entry **inherits** the last
recorded one — which is true, because nobody said they moved. There is no `where` field,
because a single `where` lies the moment a chapter is rewritten; the real question is always
"where was he on the day of chapter N".

The clock moves **only** when prose says a journey happened, recorded by the author:

```powershell
python engine/world_gates.py move ch-004 callum_vane Ashcrown --day 9
```

This is the entire "simulation": a ledger the author edits. Nothing ticks.

## Why a raster border and an A\* road

Both choices remove a class of bug the moment it is written:

- A border that is a raster (cell ownership) cannot disagree with the places inside it.
- A road that is an A\* path cannot be shorter than the terrain it crosses, so a chapter that
  says "three days" over a mountain range is checkable arithmetic, not vibes.
