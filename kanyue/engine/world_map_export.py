#!/usr/bin/env python3
"""Generate a self-contained interactive HTML world map showing every region, route,
and every character stationed in each area (for 500–3,000 episode series).

Zero external CDN dependencies — opens cleanly offline in any browser.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
OUT_HTML = DATA / "world" / "kanyue_world_map.html"

import sys
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import series_tracker  # noqa: E402


def _normalize_coords(places: dict[str, dict[str, Any]]) -> dict[str, tuple[float, float]]:
    if not places:
        return {}
    xs = [float(p.get("x", 0.5)) for p in places.values()]
    ys = [float(p.get("y", 0.5)) for p in places.values()]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx = (max_x - min_x) or 1.0
    dy = (max_y - min_y) or 1.0
    out: dict[str, tuple[float, float]] = {}
    for i, (pid, p) in enumerate(places.items()):
        if max_x == min_x and max_y == min_y:
            # Spread cleanly in a circle when places lack coords
            import math
            ang = 2.0 * math.pi * i / max(1, len(places))
            out[pid] = (50.0 + 34.0 * math.cos(ang), 50.0 + 32.0 * math.sin(ang))
        else:
            nx = 10.0 + 80.0 * ((float(p.get("x", 0.5)) - min_x) / dx)
            ny = 12.0 + 76.0 * ((float(p.get("y", 0.5)) - min_y) / dy)
            out[pid] = (round(nx, 2), round(ny, 2))
    return out


def build_map_html(ledger: dict[str, Any] | None = None, out_path: Path = OUT_HTML) -> Path:
    if ledger is None:
        ledger = series_tracker.load_ledger()
        if not ledger.get("places"):
            ledger = series_tracker.bootstrap_from_existing_world()

    places = ledger.get("places", {})
    chars = ledger.get("characters", {})
    coords = _normalize_coords(places)

    routes_out: list[dict[str, str]] = []
    routes_file = DATA / "world" / "routes.json"
    if routes_file.exists():
        try:
            rj = json.loads(routes_file.read_text(encoding="utf-8"))
            items = rj if isinstance(rj, list) else rj.get("routes", list(rj.values()) if isinstance(rj, dict) else [])
            for r in items[:80]:
                if isinstance(r, dict):
                    a = str(r.get("from") or r.get("a") or "")
                    b = str(r.get("to") or r.get("b") or "")
                    if a in coords and b in coords:
                        routes_out.append({"from": a, "to": b})
        except Exception:
            pass

    payload = {
        "series": ledger.get("series", {}),
        "places": [
            {**p, "nx": coords[pid][0], "ny": coords[pid][1]}
            for pid, p in places.items()
        ],
        "characters": list(chars.values()),
        "routes": routes_out,
        "audit": series_tracker.audit_continuity(ledger),
    }

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Kanyue — Interactive World & Character Map</title>
<style>
  :root {{
    --bg: #07090f; --panel: #0e1320; --border: rgba(212,175,55,0.28);
    --gold: #ffd73c; --violet: #a855f7; --text: #edf1f7; --muted: #93a0b8;
    --ok: #34d399; --warn: #fbbf24; --dead: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: system-ui, -apple-system, Segoe UI, sans-serif; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }}
  header {{ padding: 12px 18px; border-bottom: 1px solid var(--border); background: #0a0e18; display: flex; align-items: center; justify-content: space-between; gap: 12px; }}
  header h1 {{ margin: 0; font-size: 16px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--gold); }}
  .stats {{ font-family: ui-monospace, monospace; font-size: 12px; color: var(--muted); display: flex; gap: 14px; }}
  .main {{ flex: 1; display: grid; grid-template-columns: 1fr 340px; min-height: 0; }}
  .map-wrap {{ position: relative; background: radial-gradient(circle at 50% 45%, #131b30 0%, #07090f 75%); overflow: hidden; }}
  svg.map {{ width: 100%; height: 100%; display: block; }}
  .route {{ stroke: rgba(212,175,55,0.22); stroke-width: 0.35; stroke-dasharray: 1 0.8; }}
  .pin {{ cursor: pointer; }}
  .pin circle.dot {{ fill: #182238; stroke: var(--gold); stroke-width: 0.55; transition: transform .15s ease; }}
  .pin:hover circle.dot, .pin.active circle.dot {{ fill: var(--gold); }}
  .pin text.lbl {{ fill: var(--text); font-size: 2.0px; font-weight: 600; text-anchor: middle; pointer-events: none; }}
  .pin text.cnt {{ fill: var(--bg); font-size: 1.7px; font-weight: 700; text-anchor: middle; pointer-events: none; }}
  aside {{ border-left: 1px solid var(--border); background: var(--panel); display: flex; flex-direction: column; min-height: 0; }}
  .controls {{ padding: 12px; border-bottom: 1px solid var(--border); display: flex; flex-direction: column; gap: 8px; }}
  input, select {{ width: 100%; background: #080c15; color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 7px 10px; font-size: 13px; }}
  .detail {{ flex: 1; overflow-y: auto; padding: 14px; }}
  .card {{ background: #090d16; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 10px 12px; margin-bottom: 10px; }}
  .card h3 {{ margin: 0 0 4px; font-size: 14px; color: var(--gold); }}
  .meta {{ font-size: 12px; color: var(--muted); }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 11px; margin-right: 6px; border: 1px solid currentColor; }}
  .alive {{ color: var(--ok); }} .dead {{ color: var(--dead); }} .missing {{ color: var(--warn); }}
</style>
</head>
<body>
<header>
  <h1>📜 Kanyue · World & Character Map</h1>
  <div class="stats" id="stats"></div>
</header>
<div class="main">
  <div class="map-wrap"><svg class="map" id="map" viewBox="0 0 100 100"></svg></div>
  <aside>
    <div class="controls">
      <input id="search" placeholder="Search character or location…" />
      <select id="statusFilter">
        <option value="all">All characters</option>
        <option value="alive">Alive only</option>
        <option value="dead">Dead / fallen</option>
        <option value="missing">Missing</option>
      </select>
    </div>
    <div class="detail" id="detail"></div>
  </aside>
</div>
<script>
const DATA = {json.dumps(payload, ensure_ascii=False)};
const svg = document.getElementById('map');
const detail = document.getElementById('detail');
const stats = document.getElementById('stats');
const search = document.getElementById('search');
const statusFilter = document.getElementById('statusFilter');
let activePlace = null;

function esc(s) {{ return String(s || '').replace(/[&<>]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;'}}[c])); }}

function render() {{
  const q = search.value.trim().toLowerCase();
  const st = statusFilter.value;
  const visibleChars = DATA.characters.filter(c => {{
    if (st !== 'all' && String(c.status||'alive').toLowerCase() !== st) return false;
    if (!q) return true;
    return (c.name||'').toLowerCase().includes(q) || (c.location||'').toLowerCase().includes(q) || (c.faction||'').toLowerCase().includes(q);
  }});
  const byPlace = {{}};
  for (const c of visibleChars) {{
    (byPlace[c.location] = byPlace[c.location] || []).push(c);
  }}
  stats.innerHTML = `<span>${{DATA.places.length}} locations</span><span>${{DATA.characters.length}} characters</span><span>Ep ${{DATA.series.current_episode||0}} / ${{DATA.series.planned_episodes||1000}}</span><span>${{DATA.audit.issues.length}} continuity alerts</span>`;

  const pmap = Object.fromEntries(DATA.places.map(p => [p.id, p]));
  let out = '';
  for (const r of DATA.routes) {{
    const a = pmap[r.from], b = pmap[r.to];
    if (!a || !b) continue;
    out += `<line class="route" x1="${{a.nx}}" y1="${{a.ny}}" x2="${{b.nx}}" y2="${{b.ny}}" />`;
  }}
  for (const p of DATA.places) {{
    const pop = (byPlace[p.id] || []).length;
    const isAct = activePlace === p.id ? 'active' : '';
    const rad = Math.min(3.4, 1.55 + pop * 0.25);
    out += `<g class="pin ${{isAct}}" data-id="${{esc(p.id)}}" transform="translate(${{p.nx}}, ${{p.ny}})">
      <circle class="dot" r="${{rad}}" />
      ${{pop > 0 ? `<text class="cnt" y="0.6">${{pop}}</text>` : ''}}
      <text class="lbl" y="${{rad + 2.3}}">${{esc(p.name)}}</text>
    </g>`;
  }}
  svg.innerHTML = out;
  svg.querySelectorAll('.pin').forEach(el => el.addEventListener('click', () => {{
    activePlace = activePlace === el.dataset.id ? null : el.dataset.id;
    render();
  }}));

  let side = '';
  if (activePlace && pmap[activePlace]) {{
    const p = pmap[activePlace];
    const list = byPlace[p.id] || [];
    side += `<div class="card"><h3>${{esc(p.name)}}</h3><div class="meta">${{esc(p.region)}} · ${{esc(p.kind)}} · ${{list.length}} here</div><p class="meta">${{esc(p.summary)}}</p></div>`;
    for (const c of list) side += charCard(c);
  }} else {{
    for (const c of visibleChars) side += charCard(c);
    if (!visibleChars.length) side = '<div class="meta">No matching characters.</div>';
  }}
  detail.innerHTML = side;
}}

function charCard(c) {{
  const s = String(c.status || 'alive').toLowerCase();
  const cls = s === 'dead' ? 'dead' : s === 'missing' ? 'missing' : 'alive';
  return `<div class="card">
    <h3>${{esc(c.name)}}</h3>
    <div><span class="badge ${{cls}}">${{esc(s)}}</span><span class="meta">${{esc(c.faction)}} · @ ${{esc(c.location)}}</span></div>
    <div class="meta" style="margin-top:4px">Last seen Ep ${{c.last_seen_ep||1}} · ${{esc(c.role)}}</div>
    ${{c.summary ? `<div class="meta" style="margin-top:6px">${{esc(c.summary)}}</div>` : ''}}
  </div>`;
}}

search.addEventListener('input', render);
statusFilter.addEventListener('change', render);
render();
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    p = build_map_html()
    print(f"WORLD_MAP_WRITTEN: {p}")
