# Scope: story instrument, not a simulation

Decided 2026-12-14 by R0n. This file exists so the boundary cannot drift in a later
session, when "the map already knows distances" quietly becomes "the map could run a
season of trade".

## What the world model IS

A **reference instrument for prose**. It answers questions a chapter needs, and nothing
else:

- where is this place, and what kind of place is it
- how long does it take to get from A to B, for this character, in this season, with this load
- who is standing where on the day of this chapter
- what do people in this region wear on five specific occasions, carry, eat, refuse to say
- what does A feel about B, what does B believe A feels, and has the page shown it change

That is the whole product. Distance is a **consistency clock** — it exists to stop a man
being in two towns in one night — not a logistics model.

## What the world model is NOT (and must not become)

- no trade simulation, no cargo flows, no prices moving
- no army movement, recruitment, supply lines or battle resolution
- no turn ticks, no AI factions, no diplomacy states, no unrest
- no population growth, harvest yields, or economy that runs on its own
- no Civ/Total-War mechanics. The map is not played; it is consulted
- no 3D. A generated HTML canvas is the ceiling

## Consequences for the build

| Layer | Status | Note |
|---|---|---|
| terrain raster, states, borders | keep | needed for "which country, what ground" |
| places, routes, A* distances | keep | the one number the prose must obey |
| cultures (attire/weapons/taboo) | keep | prose texture, and gated |
| characters, wardrobe, kit | keep | deep profiles only where a chapter needs them |
| directed relationship edges | keep | with `change_requires` |
| position ledger, story clock | keep, MINIMAL | authored per chapter; no automatic ticking |
| route event decks | keep as *story seeds* | prompts for a filler chapter, rolled once, never simulated |
| contested frontier cells | keep as description | "this is disputed land", not a war simulator |
| ports | keep as places | "a port" is set dressing; no cargo model |

If a proposed feature needs a state that advances by itself between chapters, it is out of
scope. The only thing that advances by itself is the story clock, by one day per day
travelled.
