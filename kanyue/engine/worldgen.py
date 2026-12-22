"""Generate the realm: terrain grid, borders, places, roads, cultures.

DESIGN LAW
    The map is not a picture, it is a CLOCK. Everything the story engine needs from
    geography reduces to one number -- days between A and B for this character, this
    season, this load -- and that number has to be computable, auditable and stable
    across runs. So the realm is generated once from a seed, written to JSON, and never
    hand-edited: the picture is drawn FROM the data, never the other way round.

WHY A GRID AND NOT A ROUTE TABLE
    Roads are discovered, not authored. Every road here is an A* path over the terrain,
    so it bends around marsh and through passes the way a real road would, and the
    distance it reports is the distance a body would actually walk. Hand-authored
    distances rot silently; A* distances cannot.

WHY BORDERS ARE A RASTER
    Cells belong to states, so "which country is this" is a lookup, not a polygon test,
    and the SVG can colour the map straight from the raster. Borders therefore cannot
    disagree with the places: both come from one ownership grid.

TERRAIN RASTER ENCODING
    One character per cell, one string per row -- 120 chars x 90 rows is legible in a
    diff, which matters when the map is canon.

        ~  deep sea      .  shallow sea (impassable on foot, boat later)
        ,  plain         s  steppe        f  forest      m  marsh
        h  hills         ^  mountain      p  pass        =  river
        :  ford          (only crossable river cells)

    python worldgen.py             # writes world/*.json
    python worldgen.py --seed N    # a different realm, same schema
"""
import argparse
import json
import math
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
WORLD = ROOT / "world"

W, H = 120, 90          # cells
CELL_KM = 8             # km per cell -> 952 x 712 km realm, ~3 weeks on foot
SEED = 20261214

# movement cost per cell, for pathfinding. 9.0 = effectively impassable, not banned,
# because a determined character should be able to cross a ridge at a ruinous price.
COST = {
    "~": None, ".": None,
    ",": 1.00, "s": 1.05, "f": 1.60, "m": 2.20, "h": 1.80, "^": 9.00,
    "p": 1.40, "=": None, ":": 1.30,
}
PASSABLE = {k for k, v in COST.items() if v is not None}

# pace in leagues/day, and league = 5.5 km (a league is a walkable hour-ish)
KM_PER_LEAGUE = 5.5
PACE = {"foot": 6.0, "horse": 12.0, "cart": 5.0, "boat_down": 10.0, "boat_up": 4.0}
TERRAIN_MULT = {"road": 1.00, "open": 0.80, "forest": 0.62, "marsh": 0.50,
                "pass": 0.45, "hills": 0.70, "river": 0.55}
SEASON_MULT = {"summer": 1.00, "autumn": 0.90, "winter": 0.60, "spring": 0.72}


# ----------------------------------------------------------------- noise
def _hash01(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 1013904223) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 0xFFFFFF


def _smooth(t):
    return t * t * (3 - 2 * t)


def vnoise(x, y, seed):
    xi, yi = int(math.floor(x)), int(math.floor(y))
    fx, fy = _smooth(x - xi), _smooth(y - yi)
    a = _hash01(xi, yi, seed)
    b = _hash01(xi + 1, yi, seed)
    c = _hash01(xi, yi + 1, seed)
    d = _hash01(xi + 1, yi + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y, seed, octaves=4, lac=2.0, gain=0.5):
    amp, freq, total, norm = 1.0, 1.0, 0.0, 0.0
    for o in range(octaves):
        total += amp * vnoise(x * freq, y * freq, seed + o * 7919)
        norm += amp
        amp *= gain
        freq *= lac
    return total / norm


# ----------------------------------------------------------------- terrain
def build_terrain(seed):
    """Sea in the west, mountains in the east, rivers wherever water can find a way down.

    The west-east gradient is what makes the realm readable at a glance: coast, farmland,
    forest belt, hills, then a wall of mountains with a handful of passes. That shape
    gives the story a frontier without anyone having to draw one.
    """
    elev = [[0.0] * W for _ in range(H)]
    moist = [[0.0] * W for _ in range(H)]

    for y in range(H):
        for x in range(W):
            u = x / (W - 1)                     # 0 west -> 1 east
            v = y / (H - 1)
            e = fbm(x * 0.030, y * 0.030, seed)
            e += 0.55 * (u - 0.30)              # coastal west, high east
            e -= 0.28 * abs(v - 0.5) ** 2 * 0    # keep rows free; detail comes from noise
            e += 0.22 * fbm(x * 0.011, y * 0.011, seed + 31) - 0.11
            elev[y][x] = e
            moist[y][x] = fbm(x * 0.024 + 40, y * 0.024 + 40, seed + 101)

    lo = min(min(r) for r in elev)
    hi = max(max(r) for r in elev)
    span = (hi - lo) or 1.0

    grid = [[""] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            e = (elev[y][x] - lo) / span
            m = moist[y][x]
            if e < 0.38:
                grid[y][x] = "~"
            elif e < 0.44:
                grid[y][x] = "."
            elif e > 0.84:
                grid[y][x] = "^"
            elif e > 0.70:
                grid[y][x] = "h"
            elif m > 0.66 and e < 0.46:
                grid[y][x] = "m"
            elif m > 0.52:
                grid[y][x] = "f"
            elif m < 0.34:
                grid[y][x] = "s"
            else:
                grid[y][x] = ","
    return grid, elev, moist


def carve_rivers(grid, elev, seed):
    """Trace springs downhill. Water is impassable except at fords, so rivers become
    real obstacles -- and therefore real story: a ford is a place where things happen."""
    rng = random.Random(seed + 7)
    springs = 0
    for _ in range(900):
        x = rng.randrange(2, W - 2)
        y = rng.randrange(2, H - 2)
        if elev[y][x] < 0.55 or grid[y][x] in "~.":
            continue
        if rng.random() > 0.22:
            continue
        springs += 1
        px, py = x, y
        for _step in range(400):
            best, bx, by = elev[py][px], px, py
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = px + dx, py + dy
                    if not (0 <= nx < W and 0 <= ny < H):
                        continue
                    if elev[ny][nx] < best:
                        best, bx, by = elev[ny][nx], nx, ny
            if (bx, by) == (px, py):
                break                      # local basin: lake, stop
            px, py = bx, by
            if grid[py][px] in "~.":
                break                      # reached the sea
            if grid[py][px] == "=":
                break                      # joined another river
            grid[py][px] = "="
    return springs


def place_fords(grid, seed):
    """A river with no crossing is a wall. Fords appear where the river is shallow --
    proxied by plain on both banks -- and they are sparse on purpose."""
    rng = random.Random(seed + 11)
    fords = 0
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if grid[y][x] != "=":
                continue
            banks = [grid[y][x - 1], grid[y][x + 1], grid[y - 1][x], grid[y + 1][x]]
            solid = sum(1 for b in banks if b in ",shf")
            if solid >= 3 and rng.random() < 0.10:
                grid[y][x] = ":"
                fords += 1
    return fords


def place_passes(grid):
    """Every mountain wall needs a few doors, or the east is decoration."""
    passes = 0
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if grid[y][x] != "^":
                continue
            ok = lambda xx, yy: grid[yy][xx] not in "^~."
            saddle = ((ok(x - 1, y) and ok(x + 1, y)) or (ok(x, y - 1) and ok(x, y + 1)))
            if saddle and random.Random(x * 7919 + y).random() < 0.07:
                grid[y][x] = "p"
                passes += 1
    return passes


# ----------------------------------------------------------------- pathfinding
def neighbours(x, y):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                   (1, 1), (1, -1), (-1, 1), (-1, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < W and 0 <= ny < H:
            yield nx, ny, (1.4142 if dx and dy else 1.0)


def astar(grid, start, goal, penalty=None):
    """pathfinding over the terrain raster. `penalty` lets roads avoid re-treading
    existing ones, which is how the network ends up tree-shaped instead of spaghetti."""
    import heapq
    sx, sy = start
    gx, gy = goal
    if grid[sy][sx] not in PASSABLE or grid[gy][gx] not in PASSABLE:
        return None
    openq = [(0.0, 0.0, sx, sy)]
    came = {}
    gcost = {(sx, sy): 0.0}
    seen = set()
    while openq:
        _, g, x, y = heapq.heappop(openq)
        if (x, y) in seen:
            continue
        seen.add((x, y))
        if (x, y) == (gx, gy):
            path = [(gx, gy)]
            while path[-1] in came:
                path.append(came[path[-1]])
            return path[::-1]
        for nx, ny, step in neighbours(x, y):
            t = grid[ny][nx]
            c = COST.get(t)
            if c is None:
                continue
            add = c * step
            if penalty:
                add += penalty(nx, ny)
            ng = g + add
            if ng < gcost.get((nx, ny), 1e18):
                gcost[(nx, ny)] = ng
                came[(nx, ny)] = (x, y)
                hcost = math.hypot(gx - nx, gy - ny)
                heapq.heappush(openq, (ng + hcost * 0.9, ng, nx, ny))
    return None


def path_leagues(path):
    """Walked distance, not straight-line distance. This is the number the story uses."""
    km = 0.0
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        km += CELL_KM * (1.4142 if (x1 != x2 and y1 != y2) else 1.0)
    return round(km / KM_PER_LEAGUE, 2)


# ----------------------------------------------------------------- states
STATE_DEFS = [
    ("vane", "The Vane March", 1, "Vanehold"),
    ("ash", "The Ashen Reach", 2, "Ashcrown"),
    ("hollow", "The Hollow Crownlands", 3, "Hollowgate"),
    ("kell", "The Kell Dominion", 4, "Kellhaven"),
    ("tide", "The Tide Provinces", 5, "Tidemere"),
]
CAP_NAMES = {sid: cname for sid, _n, _i, cname in STATE_DEFS}
STATE_CHARS = "12345"


def build_states(grid, elev):
    """Capitals are the best cells in the realm, and borders are whoever is nearest.

    Voronoi over land is the honest cheap model: a border is where two capitals are
    equally far away, which is also where wars happen.
    """
    land = [(x, y) for y in range(H) for x in range(W) if grid[y][x] not in "~."]
    rng = random.Random(SEED + 3)

    def suitability(x, y):
        t = grid[y][x]
        base = {",": 1.0, "s": 0.72, "f": 0.55, "h": 0.60, "m": 0.20,
                "^": 0.0, "p": 0.25, "=": 0.0, ":": 0.8, "~": 0.0, ".": 0.0}[t]
        river_adj = any(grid[y + dy][x + dx] in "=:"
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if 0 <= x + dx < W and 0 <= y + dy < H)
        return base + (0.55 if river_adj else 0.0)

    caps = []
    for _sid, _name, _i, _cap in STATE_DEFS:
        best = None
        for _try in range(4000):
            x, y = rng.choice(land)
            s = suitability(x, y)
            if s < 0.9:
                continue
            near = min((math.hypot(x - cx, y - cy) for cx, cy, _ in caps), default=999)
            if near < 28:
                continue
            score = s + near / 120 + rng.random() * 0.15
            if best is None or score > best[0]:
                best = (score, x, y)
        if best:
            caps.append((best[1], best[2], _sid))

    owner = [["0"] * W for _ in range(H)]
    dist = {}
    for idx, (cx, cy, sid) in enumerate(caps):
        dist[sid] = (cx, cy)
    sid_char = {sid: STATE_CHARS[i] for i, sid in enumerate(dist)}
    for y in range(H):
        for x in range(W):
            if grid[y][x] in "~.":
                continue
            best, bsid = 1e18, "0"
            for sid, (cx, cy) in dist.items():
                d = math.hypot(x - cx, y - cy)
                if d < best:
                    best, bsid = d, sid
            owner[y][x] = sid_char.get(bsid, "0")

    # contested: land cells that touch a different owner. Engraved on the map, and the
    # natural home of outposts -- the frontier is where the story happens.
    contested = set()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            o = owner[y][x]
            if o == "0":
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if owner[y + dy][x + dx] not in (o, "0"):
                    contested.add((x, y))
                    break
    return caps, owner, contested, dist


# ----------------------------------------------------------------- places
KIND_CHAR = {"capital": "C", "city": "K", "town": "T", "outpost": "O",
             "hamlet": "H", "site": "S", "port": "P"}


def pick_sites(grid, owner, caps, contested, rng):
    """Places are found by scoring cells, not by scattering them: a town needs flat
    ground and water, an outpost needs a border, a site needs to be somewhere nobody
    sensible goes."""
    def free_cell(x, y):
        return grid[y][x] not in "~.="

    places = []
    used = set()

    def add(kind, x, y, sid, name):
        places.append({"kind": kind, "x": x, "y": y, "state": sid, "name": name})
        used.add((x, y))

    # capitals
    for cx, cy, sid in caps:
        add("capital", cx, cy, sid, CAP_NAMES.get(sid))

    def near_water(x, y, r=2):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if 0 <= x + dx < W and 0 <= y + dy < H and grid[y + dy][x + dx] in "=:.":
                    return True
        return False

    def spaced(x, y, gap):
        return all(math.hypot(x - p["x"], y - p["y"]) >= gap for p in places)

    # cities: 2-3 per state, on good ground with water
    for sid, (_cx, _cy) in [(s[2], (s[0], s[1])) for s in caps]:
        want = rng.choice((2, 3))
        placed = 0
        cands = [(x, y) for y in range(H) for x in range(W)
                 if owner[y][x] == STATE_CHARS[[c[2] for c in caps].index(sid)]
                 and grid[y][x] in ",:s" and near_water(x, y)]
        rng.shuffle(cands)
        for x, y in cands:
            if placed >= want:
                break
            if spaced(x, y, 16) and free_cell(x, y):
                add("city", x, y, sid, None)
                placed += 1

    # towns: near cities, 8-14 per state
    for sid, _ in [(s[2], None) for s in caps]:
        want = rng.choice((8, 10, 12))
        placed = 0
        cands = [(x, y) for y in range(H) for x in range(W)
                 if owner[y][x] == STATE_CHARS[[c[2] for c in caps].index(sid)]
                 and grid[y][x] in ",:sf" and near_water(x, y, 3)]
        rng.shuffle(cands)
        for x, y in cands:
            if placed >= want:
                break
            if free_cell(x, y) and not (x, y) in used and spaced(x, y, 6):
                add("town", x, y, sid, None)
                placed += 1

    # outposts: on contested ground, 3-6 per state, and prefer passes and fords
    for sid, _ in [(s[2], None) for s in caps]:
        want = rng.choice((3, 4, 6))
        placed = 0
        cands = [(x, y) for (x, y) in contested
                 if owner[y][x] == STATE_CHARS[[c[2] for c in caps].index(sid)]
                 and grid[y][x] in ",p:shf" and near_water(x, y, 5)]
        rng.shuffle(cands)
        for x, y in cands:
            if placed >= want:
                break
            if free_cell(x, y) and spaced(x, y, 7):
                add("outpost", x, y, sid, None)
                placed += 1

    # hamlets: filler country, near towns
    towns = [p for p in places if p["kind"] == "town"]
    for t in towns[:28]:
        for _try in range(40):
            x = t["x"] + rng.randint(-4, 4)
            y = t["y"] + rng.randint(-4, 4)
            if 0 <= x < W and 0 <= y < H and free_cell(x, y) \
                    and grid[y][x] in ",s:fh" and (x, y) not in used:
                add("hamlet", x, y, owner[y][x] if owner[y][x] != "0" else t["state"], None)
                break

    # sites: the strange places. marsh, mountain, forest, far from towns.
    want = 12
    placed = 0
    cands = [(x, y) for y in range(H) for x in range(W)
             if grid[y][x] in "mf^p" and all(
                 math.hypot(x - p["x"], y - p["y"]) > 12
                 for p in places if p["kind"] in ("town", "city", "capital"))]
    rng.shuffle(cands)
    for x, y in cands:
        if placed >= want:
            break
        if free_cell(x, y) and (x, y) not in used:
            add("site", x, y, owner[y][x], None)
            placed += 1

    # ports: coastal places, on shallow water, where a trade road can meet a boat
    near_town = [p for p in places if p["kind"] in ("city", "capital", "town")]
    placed, tries = 0, 0
    while placed < 10 and tries < 20000:
        tries += 1
        x = rng.randrange(1, W - 1)
        y = rng.randrange(1, H - 1)
        if grid[y][x] not in ",s" or (x, y) in used:
            continue
        if not any(grid[y + dy][x + dx] == "." for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                   if 0 <= x + dx < W and 0 <= y + dy < H):
            continue
        if min(math.hypot(x - q["x"], y - q["y"]) for q in near_town) > 9:
            continue
        if any(p["kind"] == "port" and math.hypot(x - p["x"], y - p["y"]) < 14
               for p in places):
            continue
        add("port", x, y, owner[y][x], None)
        placed += 1
    return places


def repair_connectivity(grid, places, roads):
    """No orphan places. An unreachable village is not a harmless quirk -- it is how a
    model ends up setting a scene somewhere no character can travel to. Any place the
    road network drops gets a path cut to the main component, or is marked isolated
    (a true island) so the story engine can refuse it as a destination."""
    by_name = {p["name"]: p for p in places}
    for _round in range(3):
        adj = {}
        for r in roads:
            adj.setdefault(r["a"], set()).add(r["b"])
            adj.setdefault(r["b"], set()).add(r["a"])
        comps, seen = [], set()
        for p in places:
            if p["name"] in seen:
                continue
            stack, comp = [p["name"]], set()
            while stack:
                n = stack.pop()
                if n in comp:
                    continue
                comp.add(n)
                stack.extend(adj.get(n, set()) - comp)
            seen |= comp
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        if len(comps) == 1:
            break
        main = comps[0]
        for orphan in comps[1:]:
            best = None
            for an in orphan:
                a = by_name[an]
                for bn in main:
                    b = by_name[bn]
                    d = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
                    if best is None or d < best[0]:
                        best = (d, a, b)
            if not best:
                continue
            _d, a, b = best
            path = astar(grid, (a["x"], a["y"]), (b["x"], b["y"]))
            if not path:
                continue
            roads.append({
                "a": a["name"], "b": b["name"], "kind": "path",
                "leagues": path_leagues(path),
                "km": round(path_leagues(path) * KM_PER_LEAGUE, 1),
                "cells": len(path),
                "path": [[x, y] for x, y in path],
                "crosses": sorted({grid[y][x] for x, y in path}),
            })
            main |= orphan

    adj = {}
    for r in roads:
        adj.setdefault(r["a"], set()).add(r["b"])
        adj.setdefault(r["b"], set()).add(r["a"])
    start = places[0]["name"]
    comp, stack = set(), [start]
    while stack:
        n = stack.pop()
        if n in comp:
            continue
        comp.add(n)
        stack.extend(adj.get(n, set()) - comp)
    isolated = 0
    for p in places:
        if p["name"] not in comp:
            p["isolated"] = True
            isolated += 1
    return roads, isolated


def name_pools():
    """Western feudal for THIS realm, because the contest's setting rules require it.
    The schema is what generalises: swap these pools and the same generator renders a
    different world without touching a line of code."""
    return {
        "place_prefix": ["Marrow", "Harren", "Thistle", "Calder", "Wend", "Ost",
                         "Bram", "Sedge", "Fenn", "Grim", "Ald", "Cull", "Thane",
                         "Wynd", "Rook", "Ashe", "Dun", "Holm", "Mere", "Stan"],
        "place_suffix": {
            "capital": ["hold", "gate", "crown"],
            "city": ["bridge", "ford", "cross", "market", "hall", "stead"],
            "town": ["wick", "thorpe", "bury", "field", "ham", "worth"],
            "outpost": ["watch", "keep", "post", "beacon", "ward"],
            "hamlet": ["cot", "end", "row", "hollow", "lea"],
            "site": ["barrow", "ruin", "shrine", "mere", "stones", "pit"],
            "port": ["haven", "mouth", "quay", "strand"],
        },
    }


def assign_names(places, seed):
    rng = random.Random(seed + 17)
    pools = name_pools()
    seen = set()
    for p in places:
        if p["name"]:
            continue
        for _try in range(200):
            stem = rng.choice(pools["place_prefix"])
            tail = rng.choice(pools["place_suffix"][p["kind"]])
            name = f"{stem}{tail}"
            if name.lower() not in seen:
                seen.add(name.lower())
                p["name"] = name
                break
        p["name"] = p["name"] or f"Settlement{rng.randint(100, 999)}"
    return places


# ----------------------------------------------------------------- roads
def build_roads(grid, places, rng):
    """Roads are A* paths between settlements, with a penalty for reusing ground, so the
    network comes out tree-shaped and the trunk roads are the ones that earn traffic."""
    by_kind = {}
    for p in places:
        by_kind.setdefault(p["kind"], []).append(p)

    hubs = by_kind.get("capital", []) + by_kind.get("city", [])
    edges = []
    traffic = {}

    def penalty(nx, ny):
        return traffic.get((nx, ny), 0) * 0.35

    # trunk: minimum spanning tree between capitals and cities, so the realm is connected
    if len(hubs) > 1:
        connected = [hubs[0]]
        remaining = hubs[1:]
        while remaining:
            best = None
            for a in connected:
                for b in remaining:
                    d = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
                    if best is None or d < best[0]:
                        best = (d, a, b)
            _, a, b = best
            edges.append((a, b, "road"))
            connected.append(b)
            remaining.remove(b)

    # extra trunk links: every hub gets its two nearest hubs, so the network has LOOPS.
    # A tree gives one path and one point of failure; a mesh gives alternates, which is
    # what trade, armies and couriers actually need. Without this, one frontier is 41 days
    # from its neighbour instead of 16.
    have = {frozenset((e[0]["name"], e[1]["name"])) for e in edges}
    for a in hubs:
        near = sorted((math.hypot(a["x"] - b["x"], a["y"] - b["y"]), b["name"], b)
                      for b in hubs if b["name"] != a["name"])
        added = 0
        for _d, bname, b in near:
            if added >= 2:
                break
            key = frozenset((a["name"], bname))
            if key in have:
                continue
            have.add(key)
            edges.append((a, b, "road"))
            added += 1

    # towns hang off their nearest city, outposts off their nearest town
    for kind, parent_kinds, label in (("town", ("city", "capital"), "track"),
                                      ("outpost", ("town", "city"), "track"),
                                      ("port", ("city", "capital"), "road"),
                                      ("site", ("town", "hamlet"), "path")):
        for p in by_kind.get(kind, []):
            cands = [q for k2 in parent_kinds for q in by_kind.get(k2, [])]
            if not cands:
                continue
            q = min(cands, key=lambda q: math.hypot(p["x"] - q["x"], p["y"] - q["y"]))
            edges.append((p, q, label))

    out = []
    for a, b, label in edges:
        path = astar(grid, (a["x"], a["y"]), (b["x"], b["y"]), penalty=penalty)
        if not path:
            continue
        for (x, y) in path:
            traffic[(x, y)] = traffic.get((x, y), 0) + 1
        km = path_leagues(path) * KM_PER_LEAGUE
        out.append({
            "a": a["name"], "b": b["name"], "kind": label,
            "leagues": path_leagues(path),
            "km": round(km, 1),
            "cells": len(path),
            "path": [[x, y] for x, y in path],
            "crosses": sorted({grid[y][x] for x, y in path}),
        })
    return out, traffic


# ----------------------------------------------------------------- travel
def days_between(leagues, mode="foot", season="summer", terrain="road", burden=1.0):
    """The one formula the whole map exists to serve. Everything else is decoration."""
    pace = PACE[mode] * TERRAIN_MULT.get(terrain, 0.8) * SEASON_MULT[season] / burden
    return round(leagues / max(pace, 0.5), 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args()
    seed = a.seed
    rng = random.Random(seed)
    WORLD.mkdir(exist_ok=True)

    print(f"generating realm, seed {seed}: {W}x{H} cells @ {CELL_KM} km "
          f"= {W * CELL_KM} x {H * CELL_KM} km")

    grid, elev, moist = build_terrain(seed)
    springs = carve_rivers(grid, elev, seed)
    fords = place_fords(grid, seed)
    passes = place_passes(grid)

    caps, owner, contested, cap_by_state = build_states(grid, elev)
    places = pick_sites(grid, owner, caps, contested, rng)
    # state must be ONE kind of value everywhere: capitals were tagged with the culture id
    # while towns carried the ownership digit, so nothing could join places to states.
    sid_to_digit = {sid: STATE_CHARS[i] for i, (sid, _n, _i, _c) in enumerate(STATE_DEFS)}
    for pl in places:
        pl["state"] = sid_to_digit.get(pl["state"], pl["state"])
    places = assign_names(places, seed)
    roads, traffic = build_roads(grid, places, rng)
    roads, isolated = repair_connectivity(grid, places, roads)

    counts = {}
    for y in range(H):
        for x in range(W):
            counts[grid[y][x]] = counts.get(grid[y][x], 0) + 1
    land = sum(v for k, v in counts.items() if k not in "~.")

    kinds = {}
    for p in places:
        kinds[p["kind"]] = kinds.get(p["kind"], 0) + 1

    (WORLD / "map.json").write_text(json.dumps({
        "width": W, "height": H, "cell_km": CELL_KM,
        "seed": seed,
        "terrain": ["".join(r) for r in grid],
        "owner": ["".join(r) for r in owner],
        "contested": sorted([list(c) for c in contested]),
        "legend": {
            "~": "deep sea", ".": "shallow sea", ",": "plain", "s": "steppe",
            "f": "forest", "m": "marsh", "h": "hills", "^": "mountain",
            "p": "pass", "=": "river", ":": "ford",
        },
        "cost": {k: v for k, v in COST.items()},
    }, indent=1), encoding="utf-8")

    (WORLD / "places.json").write_text(json.dumps({
        "places": sorted(places, key=lambda p: p["name"]),
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    (WORLD / "routes.json").write_text(json.dumps({
        "routes": roads,
        "pace": PACE, "terrain_mult": TERRAIN_MULT, "season_mult": SEASON_MULT,
        "km_per_league": KM_PER_LEAGUE,
    }, indent=1), encoding="utf-8")

    print(f"  terrain: land {land} / {W * H} cells "
          f"({round(100 * land / (W * H))}%)")
    print(f"  water: {springs} springs carved, {fords} fords, {passes} passes")
    print(f"  states: {len(caps)} | contested cells: {len(contested)}")
    print(f"  places: {sum(kinds.values())} -> " +
          ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    print(f"  isolated (island) places: {isolated}")
    print(f"  routes: {len(roads)} "
          f"({sum(1 for r in roads if r['kind'] == 'road')} road, "
          f"{sum(1 for r in roads if r['kind'] == 'track')} track, "
          f"{sum(1 for r in roads if r['kind'] == 'path')} path)")

    # a legibility check: is the map usable, or is it a wall of mountain?
    caps_p = [p for p in places if p["kind"] == "capital"]
    print("\n  capital-to-capital, foot, summer, on road:")
    for i, c in enumerate(caps_p):
        for d in caps_p[i + 1:]:
            e = next((r for r in roads
                      if {r["a"], r["b"]} == {c["name"], d["name"]}), None)
            if e:
                print(f"    {c['name']:14} -> {d['name']:14} {e['leagues']:6.1f} leagues"
                      f"  {days_between(e['leagues'], 'foot', 'summer', 'road'):5.1f} days")
            else:
                path = astar(grid, (c["x"], c["y"]), (d["x"], d["y"]))
                if path:
                    lg = path_leagues(path)
                    print(f"    {c['name']:14} -> {d['name']:14} {lg:6.1f} leagues"
                          f"  {days_between(lg, 'foot', 'summer', 'open'):5.1f} days  (no road)")
                else:
                    print(f"    {c['name']:14} -> {d['name']:14} UNREACHABLE BY LAND")
    print(f"\nwrote {WORLD}/map.json, places.json, routes.json")


if __name__ == "__main__":
    main()
