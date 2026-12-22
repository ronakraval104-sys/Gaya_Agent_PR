"""Travel engine: the clock the map exists to serve.

One promise, kept deliberately narrow: given two places, a mode, a season and a load,
return the DAYS it takes. Everything the story needs from geography -- can he be there by
dawn, who is within three days, what can happen on the way, how much time a filler chapter
has to fill -- follows from that single number.

WHY DIJKSTRA OVER THE ROAD GRAPH, NOT A TABLE
    A table of pairs rots the moment a road is added, and it cannot answer "who is within
    three days" without enumerating everything. A graph answers both, cheaply, and the
    route it returns is the route a character would actually take.

    Off-road travel is not banned -- it costs. If no road connects two places, we fall back
    to A* over the terrain raster, which is why a mountain shortcut is possible and
    ruinously slow, exactly as it should be.

    python travel.py days Fenngate Marrowgate
    python travel.py days Fenngate Marrowgate --mode horse --season winter
    python travel.py near Fenngate 3
    python travel.py matrix
"""
import argparse
import heapq
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
WORLD = ROOT / "world"

KM_PER_LEAGUE = 5.5
PACE = {"foot": 6.0, "horse": 12.0, "cart": 5.0, "boat_down": 10.0, "boat_up": 4.0}
SEASON_MULT = {"summer": 1.00, "autumn": 0.90, "winter": 0.60, "spring": 0.72}
# an edge follows its own kind of ground; a track is worse than a road, a path worse still
KIND_MULT = {"road": 1.00, "track": 0.88, "path": 0.62}
OFFROAD_MULT = 0.75
COST = {"~": None, ".": None, ",": 1.00, "s": 1.05, "f": 1.60, "m": 2.20,
        "h": 1.80, "^": 9.00, "p": 1.40, "=": None, ":": 1.30}


class Realm:
    def __init__(self):
        self.map = json.loads((WORLD / "map.json").read_text(encoding="utf-8"))
        self.places = {p["name"]: p for p in
                       json.loads((WORLD / "places.json").read_text(encoding="utf-8"))["places"]}
        routes = json.loads((WORLD / "routes.json").read_text(encoding="utf-8"))
        self.routes = routes["routes"]
        self.terrain = self.map["terrain"]
        self.adj = {n: [] for n in self.places}
        for r in self.routes:
            a, b, lg, kind = r["a"], r["b"], r["leagues"], r["kind"]
            if a in self.adj and b in self.adj:
                self.adj[a].append((b, lg, kind))
                self.adj[b].append((a, lg, kind))

    # ---------------------------------------------------------------- graph
    def _pace(self, mode, season, burden, kind):
        mult = KIND_MULT.get(kind, OFFROAD_MULT) if kind else OFFROAD_MULT
        return PACE[mode] * mult * SEASON_MULT[season] / max(burden, 0.1)

    def days(self, a, b, mode="foot", season="summer", burden=1.0):
        """Returns (days, leagues, via, path). via is 'road' when the graph answered,
        'terrain' when we had to walk it. Path is the settlement chain, so a chapter can
        name the places the character passed through -- which is free texture."""
        if a == b:
            return 0.0, 0.0, "same", [a]
        if a not in self.places or b not in self.places:
            raise KeyError(f"unknown place: {a if a not in self.places else b}")

        best = {a: 0.0}
        came = {}
        via = {}
        pq = [(0.0, a)]
        seen = set()
        while pq:
            d, n = heapq.heappop(pq)
            if n in seen:
                continue
            seen.add(n)
            if n == b:
                path = [b]
                while path[-1] in came:
                    path.append(came[path[-1]])
                path.reverse()
                leagues = sum(w for _n, w, _k in
                              [e for e in self._chain_edges(path)])
                return round(d, 2), round(leagues, 1), "road", path
            for m, lg, kind in self.adj[n]:
                nd = d + lg / self._pace(mode, season, burden, kind)
                if nd < best.get(m, 1e18):
                    best[m] = nd
                    came[m] = n
                    via[m] = kind
                    heapq.heappush(pq, (nd, m))

        off = self._offroad(a, b, mode, season, burden)
        if off is None:
            return None, None, "unreachable", []
        return off[0], off[1], "terrain", off[2]

    def _chain_edges(self, path):
        for x, y in zip(path, path[1:]):
            for m, lg, kind in self.adj[x]:
                if m == y:
                    yield x, lg, kind
                    break

    def _offroad(self, a, b, mode, season, burden):
        """A* over the raster. The direct route is legal and slow: mountains cost 9x."""
        grid = self.terrain
        H, W = len(grid), len(grid[0])
        sx, sy = self.places[a]["x"], self.places[a]["y"]
        gx, gy = self.places[b]["x"], self.places[b]["y"]
        pq = [(0.0, 0.0, sx, sy)]
        best = {(sx, sy): 0.0}
        came = {}
        seen = set()
        cell_km = self.map["cell_km"]
        while pq:
            f, g, x, y = heapq.heappop(pq)
            if (x, y) in seen:
                continue
            seen.add((x, y))
            if (x, y) == (gx, gy):
                cells = [(gx, gy)]
                while cells[-1] in came:
                    cells.append(came[cells[-1]])
                cells.reverse()
                km = 0.0
                for (x1, y1), (x2, y2) in zip(cells, cells[1:]):
                    km += cell_km * (1.4142 if (x1 != x2 and y1 != y2) else 1.0)
                leagues = km / KM_PER_LEAGUE
                pace = self._pace(mode, season, burden, "path")
                return round(leagues / pace, 2), round(leagues, 1), [a, b]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < W and 0 <= ny < H):
                    continue
                c = COST.get(grid[ny][nx])
                if c is None:
                    continue
                step = 1.4142 if dx and dy else 1.0
                ng = g + c * step
                if ng < best.get((nx, ny), 1e18):
                    best[(nx, ny)] = ng
                    came[(nx, ny)] = (x, y)
                    heapq.heappush(pq, (ng + (abs(gx - nx) + abs(gy - ny)) * 0.9, ng, nx, ny))
        return None

    # ---------------------------------------------------------------- queries
    def near(self, origin, within_days, mode="foot", season="summer", kinds=None):
        """Everyone reachable inside N days. This is the co-location query: it is how a
        wedding, a funeral or a chance meeting gets discovered instead of invented."""
        out = []
        for name, p in self.places.items():
            if name == origin:
                continue
            if kinds and p["kind"] not in kinds:
                continue
            d, lg, via, path = self.days(origin, name, mode, season)
            if d is not None and d <= within_days:
                out.append({"place": name, "kind": p["kind"], "days": d,
                            "leagues": lg, "via": via, "through": path[1:-1]})
        out.sort(key=lambda r: r["days"])
        return out

    def matrix(self, kinds=("capital", "city", "town", "port", "outpost")):
        names = sorted(n for n, p in self.places.items() if p["kind"] in kinds)
        cells = {}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                d, lg, via, _p = self.days(a, b)
                if d is not None:
                    cells[f"{a}|{b}"] = {"days": d, "leagues": lg, "via": via}
        return {"places": names, "pairs": cells,
                "mode": "foot", "season": "summer"}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("days")
    d.add_argument("a")
    d.add_argument("b")
    d.add_argument("--mode", default="foot", choices=list(PACE))
    d.add_argument("--season", default="summer", choices=list(SEASON_MULT))
    d.add_argument("--burden", type=float, default=1.0)

    n = sub.add_parser("near")
    n.add_argument("place")
    n.add_argument("days", type=float)
    n.add_argument("--mode", default="foot", choices=list(PACE))
    n.add_argument("--season", default="summer", choices=list(SEASON_MULT))
    n.add_argument("--kinds", default="")

    sub.add_parser("matrix")

    a = ap.parse_args()
    r = Realm()

    if a.cmd == "days":
        days, leagues, via, path = r.days(a.a, a.b, a.mode, a.season, a.burden)
        if days is None:
            print(f"{a.a} -> {a.b}: UNREACHABLE ({via})")
            return
        print(f"{a.a} -> {a.b}")
        print(f"  {days} days, {leagues} leagues, by {via}, {a.mode}, {a.season}, "
              f"burden x{a.burden}")
        if len(path) > 2:
            print(f"  through: {' -> '.join(path)}")
    elif a.cmd == "near":
        kinds = tuple(k for k in a.kinds.split(",") if k) or None
        rows = r.near(a.place, a.days, a.mode, a.season, kinds)
        print(f"{len(rows)} places within {a.days} days of {a.place} ({a.mode}, {a.season}):")
        for row in rows[:40]:
            thru = f"  via {', '.join(row['through'])}" if row["through"] else ""
            print(f"  {row['days']:5.1f}d  {row['place']:16} {row['kind']:8}"
                  f" {row['leagues']:6.1f} lg{thru}")
    else:
        m = r.matrix()
        (WORLD / "distances.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
        print(f"matrix: {len(m['places'])} places, {len(m['pairs'])} pairs "
              f"-> world/distances.json")


if __name__ == "__main__":
    main()
