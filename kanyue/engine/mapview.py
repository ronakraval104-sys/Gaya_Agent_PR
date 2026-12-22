"""Render the realm to a single self-contained HTML file: world/map.html.

WHY A GENERATED FILE, NOT A SERVER
    The map must never be able to disagree with the record. It is generated FROM
    world/*.json and chars/*.json, so it cannot drift: regenerate and it is true again.
    One file, no build step, no dependencies, works offline in a tab.

WHY CANVAS AND WHY DIJKSTRA IN THE BROWSER
    10,800 cells is too many DOM nodes and trivial for a canvas. Powering the travel
    answers from the same route graph the CLI uses -- rather than a baked table -- means
    the numbers on screen cannot go stale when a road changes, and the map stays honest
    about the one thing it exists to answer: how long it takes to get there.

    python mapview.py         # writes world/map.html
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
WORLD = ROOT / "world"
CHARS = ROOT / "chars"

STATE_LABELS = {
    "1": "The Vane March", "2": "The Ashen Reach", "3": "The Hollow Crownlands",
    "4": "The Kell Dominion", "5": "The Tide Provinces",
}
TERRAIN_COLOR = {
    "~": "#1b2b3a", ".": "#25455c", ",": "#6f7d52", "s": "#8d8a55",
    "f": "#3f5c3a", "m": "#4a5a4a", "h": "#6e6449", "^": "#5a5754",
    "p": "#8a8070", "=": "#2f6f8f", ":": "#5aa0b5",
}
STATE_COLOR = {"1": "#8c4a4a", "2": "#4a6b8c", "3": "#8a7a3a", "4": "#3f7a6a", "5": "#6a4a8c"}
KIND_STYLE = {           # radius, label size (0 = no label at this zoom)
    "capital": (7.0, 13), "city": (5.4, 11), "town": (3.9, 0), "port": (4.2, 0),
    "outpost": (3.4, 0), "site": (3.0, 0), "hamlet": (2.2, 0),
}

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>__TITLE__ -- realm map</title>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body { margin:0; background:#0f1216; color:#dfe6ee;
         font: 13px/1.45 "Segoe UI", system-ui, sans-serif; display:flex; height:100vh; }
  #stage { position:relative; flex:1; overflow:hidden; cursor:grab; }
  #stage.dragging { cursor:grabbing; }
  canvas { display:block; width:100%; height:100%; }
  #hud { position:absolute; left:12px; top:12px; background:#0b0e12cc; border:1px solid #2a3341;
         border-radius:8px; padding:10px 12px; backdrop-filter: blur(6px); max-width:280px; }
  #hud h1 { font-size:13px; margin:0 0 2px; letter-spacing:.4px; text-transform:uppercase; }
  #hud .sub { color:#8b9aa9; font-size:11px; }
  #legend { position:absolute; left:12px; bottom:12px; background:#0b0e12cc;
            border:1px solid #2a3341; border-radius:8px; padding:9px 11px; font-size:11px;
            display:grid; grid-template-columns:1fr 1fr; gap:2px 14px; }
  #legend i { display:inline-block; width:9px; height:9px; border-radius:2px; margin-right:6px; }
  #panel { width:360px; border-left:1px solid #232c38; background:#12161c; overflow-y:auto;
           padding:16px 16px 40px; }
  #panel h2 { font-size:16px; margin:0 0 2px; }
  #panel .kind { color:#8b9aa9; font-size:11px; text-transform:uppercase; letter-spacing:.6px; }
  #panel section { margin-top:16px; }
  #panel h3 { font-size:11px; text-transform:uppercase; letter-spacing:.7px; color:#7d8b9a;
              margin:0 0 6px; border-bottom:1px solid #1e2733; padding-bottom:4px; }
  .row { display:flex; justify-content:space-between; gap:10px; padding:2px 0; }
  .row span:last-child { color:#9fb0c0; text-align:right; }
  .chip { display:inline-block; border:1px solid #2c3a49; border-radius:20px; padding:2px 9px;
          margin:0 4px 4px 0; font-size:11px; color:#c3d0dc; }
  .chip b { color:#fff; font-weight:600; }
  .who { padding:6px 0; border-bottom:1px solid #1a222c; }
  .who .n { font-weight:600; }
  .who .r { color:#8b9aa9; font-size:11px; }
  .empty { color:#6b7887; font-style:italic; }
  .travel { font-variant-numeric: tabular-nums; }
  #zoomhint { position:absolute; right:12px; bottom:12px; color:#5d6a78; font-size:11px; }
</style></head>
<body>
<div id="stage"><canvas id="cv"></canvas>
  <div id="hud">
    <h1>__TITLE__</h1>
    <div class="sub">__W__ &times; __H__ cells &middot; __CELL__ km each &middot;
      __KM_W__ &times; __KM_H__ km &middot; seed __SEED__</div>
    <div class="sub" id="stat"></div>
  </div>
  <div id="legend"></div>
  <div id="zoomhint">drag to pan &middot; wheel to zoom &middot; click a place</div>
</div>
<div id="panel"><h3>Select a place</h3>
  <p class="empty">Click any settlement on the map. Travel times are computed live from
  the road graph, so they match what the engine will enforce.</p></div>
<script>
const MAP = __MAP__;
const PLACES = __PLACES__;
const ROUTES = __ROUTES__;
const CHARS = __CHARS__;
const CULTURES = __CULTURES__;
const STATE_LABELS = __STATE_LABELS__;
const TERRAIN_COLOR = __TERRAIN_COLOR__;
const STATE_COLOR = __STATE_COLOR__;
const KIND_STYLE = __KIND_STYLE__;

const W = MAP.width, H = MAP.height;
const TER = MAP.terrain.map(r => r.split(""));
const OWN = MAP.owner.map(r => r.split(""));
const CONTESTED = new Set(MAP.contested.map(c => c[0] + "," + c[1]));

// ---- travel graph, mirrored from travel.py so the numbers cannot disagree
const PACE = { foot: 6.0, horse: 12.0, cart: 5.0 };
const SEASON = { summer: 1.0, autumn: 0.9, winter: 0.6, spring: 0.72 };
const KIND_MULT = { road: 1.0, track: 0.88, path: 0.62 };
const ADJ = {};
for (const p of PLACES) ADJ[p.name] = [];
for (const r of ROUTES) {
  if (!ADJ[r.a] || !ADJ[r.b]) continue;
  ADJ[r.a].push([r.b, r.leagues, r.kind]);
  ADJ[r.b].push([r.a, r.leagues, r.kind]);
}
function days(a, b, mode, season) {
  if (a === b) return 0;
  const dist = {}; dist[a] = 0;
  const seen = new Set(); const q = [[0, a]];
  while (q.length) {
    q.sort((x, y) => x[0] - y[0]);
    const [d, n] = q.shift();
    if (seen.has(n)) continue; seen.add(n);
    if (n === b) return d;
    for (const [m, lg, kind] of ADJ[n]) {
      const nd = d + lg / (PACE[mode] * KIND_MULT[kind] * SEASON[season]);
      if (nd < (dist[m] ?? 1e18)) { dist[m] = nd; q.push([nd, m]); }
    }
  }
  return null;
}

// ---- canvas setup
const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const stage = document.getElementById("stage");
let scale = 9, ox = 0, oy = 0, hover = null, selected = null;
let mode = "foot", season = "summer";

function resize() {
  const r = stage.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  cv.width = r.width * dpr; cv.height = r.height * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  draw();
}
window.addEventListener("resize", resize);

function draw() {
  const r = stage.getBoundingClientRect();
  ctx.clearRect(0, 0, r.width, r.height);
  ctx.save(); ctx.translate(ox, oy); ctx.scale(scale, scale);

  // terrain
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const t = TER[y][x];
    ctx.fillStyle = TERRAIN_COLOR[t] || "#000";
    ctx.fillRect(x, y, 1.02, 1.02);
  }
  // state tint, very light, then a border line where ownership changes
  ctx.globalAlpha = 0.20;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const o = OWN[y][x];
    if (o === "0") continue;
    ctx.fillStyle = STATE_COLOR[o] || "#888";
    ctx.fillRect(x, y, 1.02, 1.02);
  }
  ctx.globalAlpha = 1;
  ctx.lineWidth = Math.max(0.6, 1.6 / scale); ctx.strokeStyle = "#0b0e12";
  ctx.beginPath();
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const o = OWN[y][x];
    if (o === "0") continue;
    if (x + 1 < W && OWN[y][x + 1] !== o) { ctx.moveTo(x + 1, y); ctx.lineTo(x + 1, y + 1); }
    if (y + 1 < H && OWN[y + 1][x] !== o) { ctx.moveTo(x, y + 1); ctx.lineTo(x + 1, y + 1); }
  }
  ctx.stroke();

  // contested frontier: dashes, because that is where the story lives
  ctx.strokeStyle = "#e8d9a0"; ctx.globalAlpha = 0.55;
  ctx.lineWidth = Math.max(0.5, 1.2 / scale);
  ctx.beginPath();
  for (const key of CONTESTED) {
    const [x, y] = key.split(",").map(Number);
    ctx.moveTo(x + 0.5, y + 0.15); ctx.lineTo(x + 0.5, y + 0.85);
  }
  ctx.stroke(); ctx.globalAlpha = 1;

  // roads
  for (const rt of ROUTES) {
    ctx.beginPath();
    const p = rt.path;
    ctx.moveTo(p[0][0] + 0.5, p[0][1] + 0.5);
    for (let i = 1; i < p.length; i++) ctx.lineTo(p[i][0] + 0.5, p[i][1] + 0.5);
    ctx.strokeStyle = rt.kind === "road" ? "#d9c48a" : rt.kind === "track" ? "#a8916a" : "#7e6f58";
    ctx.lineWidth = (rt.kind === "road" ? 2.0 : rt.kind === "track" ? 1.3 : 0.9) / scale * 3;
    ctx.stroke();
  }

  // places
  const showLabels = scale > 7;
  for (const p of PLACES) {
    const [rad, lsz] = KIND_STYLE[p.kind] || [2.5, 0];
    const isSel = selected && selected.name === p.name;
    const isHov = hover && hover.name === p.name;
    ctx.beginPath();
    ctx.arc(p.x + 0.5, p.y + 0.5, (rad / scale) * 1.5, 0, 7);
    ctx.fillStyle = isSel ? "#ffffff" : isHov ? "#ffe9a8" : "#0b0e12";
    ctx.fill();
    ctx.lineWidth = 1.6 / scale; ctx.strokeStyle = p.isolated ? "#b06a6a" : "#e6eef7";
    ctx.stroke();
    if (lsz && showLabels && p.kind !== "town") {
      ctx.font = `${lsz / scale * 1.4}px "Segoe UI", sans-serif`;
      ctx.fillStyle = "#eef4fa"; ctx.strokeStyle = "#0b0e12"; ctx.lineWidth = 3.2 / scale;
      const tx = p.x + 1 + 8 / scale, ty = p.y + 0.5 + 3 / scale;
      ctx.strokeText(p.name, tx, ty); ctx.fillText(p.name, tx, ty);
    }
  }
  ctx.restore();
  document.getElementById("stat").textContent =
    `${PLACES.length} places · ${ROUTES.length} routes · ${Object.keys(CHARS).length} characters`;
}

// ---- interaction
function toWorld(ev) {
  const r = stage.getBoundingClientRect();
  return [(ev.clientX - r.left - ox) / scale, (ev.clientY - r.top - oy) / scale];
}
function nearestPlace(ev) {
  const [wx, wy] = toWorld(ev);
  let best = null, bd = 1e9;
  for (const p of PLACES) {
    const d = Math.hypot(p.x + 0.5 - wx, p.y + 0.5 - wy);
    if (d < bd) { bd = d; best = p; }
  }
  return bd < Math.max(1.6, 14 / scale) ? best : null;
}
let drag = null;
stage.addEventListener("mousedown", e => { drag = [e.clientX - ox, e.clientY - oy]; stage.classList.add("dragging"); });
window.addEventListener("mouseup", () => { drag = null; stage.classList.remove("dragging"); });
stage.addEventListener("mousemove", e => {
  if (drag) { ox = e.clientX - drag[0]; oy = e.clientY - drag[1]; draw(); return; }
  const p = nearestPlace(e);
  if ((p && p.name) !== (hover && hover.name)) { hover = p; draw(); }
});
stage.addEventListener("wheel", e => {
  e.preventDefault();
  const [wx, wy] = toWorld(e);
  scale = Math.min(60, Math.max(3, scale * (e.deltaY < 0 ? 1.15 : 0.87)));
  const r = stage.getBoundingClientRect();
  ox = e.clientX - r.left - wx * scale; oy = e.clientY - r.top - wy * scale;
  draw();
}, { passive: false });
stage.addEventListener("click", e => {
  const p = nearestPlace(e);
  if (p) { selected = p; show(p); draw(); }
});

// ---- panel
function whoIsAt(name) {
  return Object.values(CHARS).filter(c => (c.where || c.home) === name);
}
function show(p) {
  const culture = CULTURES[p.culture] || CULTURES[Object.keys(CULTURES)[0]];
  const there = whoIsAt(p.name);
  const caps = PLACES.filter(q => q.kind === "capital" && q.name !== p.name);
  const trav = caps.map(c => [c.name, days(p.name, c.name, mode, season)])
    .filter(r => r[1] !== null).sort((a, b) => a[1] - b[1]);
  const near = PLACES.filter(q => q.name !== p.name && q.kind !== "hamlet")
    .map(q => [q, days(p.name, q.name, mode, season)])
    .filter(r => r[1] !== null && r[1] <= 6).sort((a, b) => a[1] - b[1]).slice(0, 8);

  const cultLabel = culture ? culture.label : "unknown";
  document.getElementById("panel").innerHTML = `
    <h2>${p.name}</h2>
    <div class="kind">${p.kind}${p.isolated ? " · ISOLATED (no land route)" : ""}</div>
    <section>
      <div class="row"><span>State</span><span>${STATE_LABELS[p.state] || "unclaimed"}</span></div>
      <div class="row"><span>Culture</span><span>${cultLabel}</span></div>
      <div class="row"><span>Grid</span><span>${p.x}, ${p.y}</span></div>
      ${p.kind === "capital" ? `<div class="row"><span>Role</span><span>seat of the state</span></div>` : ""}
    </section>
    <section>
      <h3>Who is here</h3>
      ${there.length ? there.map(c => `<div class="who"><div class="n">${c.name}</div>
        <div class="r">${c.role}</div></div>`).join("") : `<p class="empty">Nobody recorded. A good place to put someone.</p>`}
    </section>
    <section>
      <h3>Travel from here <span style="color:#5d6a78">(${mode}, ${season})</span></h3>
      <div class="travel">
      ${trav.map(([n, d]) => `<div class="row"><span>${n}</span><span>${d.toFixed(1)} d</span></div>`).join("")}
      </div>
    </section>
    <section>
      <h3>Within six days</h3>
      ${near.length ? near.map(([q, d]) => `<span class="chip"><b>${q.name}</b> ${q.kind} · ${d.toFixed(1)}d</span>`).join("") : `<p class="empty">Nothing close. This is frontier.</p>`}
    </section>
    <section>
      <h3>What they wear here</h3>
      ${culture ? `<div class="row"><span>formal</span><span>${culture.attire.formal}</span></div>
      <div class="row"><span>travel</span><span>${culture.attire.travel}</span></div>
      <div class="row"><span>war</span><span>${culture.attire.war}</span></div>
      <div class="row"><span>weapons</span><span>${culture.weapons.join(", ")}</span></div>` : ""}
    </section>`;
}

// ---- legend
const leg = document.getElementById("legend");
leg.innerHTML = [
  ["#1b2b3a", "sea"], [",", "plain"], ["#3f5c3a", "forest"], ["#4a5a4a", "marsh"],
  ["#5a5754", "mountain"], ["#8a8070", "pass"], ["#2f6f8f", "river"], ["#5aa0b5", "ford"],
].map(([c, l]) => `<div><i style="background:${TERRAIN_COLOR[c] || c}"></i>${l}</div>`).join("");

resize();
const first = PLACES.find(p => p.kind === "capital");
if (first) { selected = first; show(first); }
</script></body></html>"""


def main():
    mp = json.loads((WORLD / "map.json").read_text(encoding="utf-8"))
    places = json.loads((WORLD / "places.json").read_text(encoding="utf-8"))["places"]
    routes = json.loads((WORLD / "routes.json").read_text(encoding="utf-8"))["routes"]
    cultures = json.loads((WORLD / "cultures.json").read_text(encoding="utf-8"))["applied"]
    chars = {}
    for f in CHARS.glob("*.json"):
        if f.name == "relations.json":
            continue
        c = json.loads(f.read_text(encoding="utf-8"))
        chars[c["id"]] = {k: c.get(k) for k in ("name", "role", "where", "home", "culture")}

    # attach a culture to each place by ownership, so the panel can describe clothing
    state_to_culture = {}
    for cid, c in cultures.items():
        state_to_culture[c.get("state")] = cid
    for p in places:
        p["culture"] = state_to_culture.get(p.get("state"))

    # route paths are the map's roads; keep them, drop nothing else
    slim = [{"a": r["a"], "b": r["b"], "leagues": r["leagues"], "kind": r["kind"],
             "path": r["path"]} for r in routes]

    story = json.loads((ROOT / "story" / "story.json").read_text(encoding="utf-8"))
    html = PAGE
    for key, val in {
        "__TITLE__": story["title"],
        "__W__": str(mp["width"]), "__H__": str(mp["height"]),
        "__CELL__": str(mp["cell_km"]),
        "__KM_W__": str(mp["width"] * mp["cell_km"]),
        "__KM_H__": str(mp["height"] * mp["cell_km"]),
        "__SEED__": str(mp["seed"]),
        "__MAP__": json.dumps({"width": mp["width"], "height": mp["height"],
                               "terrain": mp["terrain"], "owner": mp["owner"],
                               "contested": mp["contested"]}),
        "__PLACES__": json.dumps(places, ensure_ascii=False),
        "__ROUTES__": json.dumps(slim),
        "__CHARS__": json.dumps(chars, ensure_ascii=False),
        "__CULTURES__": json.dumps(cultures, ensure_ascii=False),
        "__STATE_LABELS__": json.dumps(STATE_LABELS, ensure_ascii=False),
        "__TERRAIN_COLOR__": json.dumps(TERRAIN_COLOR),
        "__STATE_COLOR__": json.dumps(STATE_COLOR),
        "__KIND_STYLE__": json.dumps(KIND_STYLE),
    }.items():
        html = html.replace(key, val)

    out = WORLD / "map.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({len(html) // 1024} KB)")
    print(f"  {len(places)} places, {len(slim)} routes, {len(chars)} characters, "
          f"{len(cultures)} cultures")


if __name__ == "__main__":
    main()
