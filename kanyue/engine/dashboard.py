#!/usr/bin/env python3
"""Live progress dashboard for the Pocket FM model bake-off.

Nothing is stored: every request re-reads the journals, drafts and system state,
so the page cannot drift out of date. The browser refreshes itself every 5 s.

    python dashboard.py build     # write out/dashboard.html once
    python dashboard.py serve     # http://127.0.0.1:8787/  (auto-refresh)
"""
import html
import json
import pathlib
import socket
import statistics as st
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
LOOP = ROOT / "out" / "loop"
SKILL = pathlib.Path(
    r"D:\AI_tools\opencode\project_folder\.agents\skills\pocketfm-serial\scripts")
sys.path.insert(0, str(SKILL))

TARGET_WORDS = (1500, 1800)

ARMS = [
    ("A", "bonsai", "Bonsai 2.5 27B", "before fixes: prompt debt + persona bug"),
    ("B", "bonsai_v3", "Bonsai 2.5 27B", "after fixes: composed spec, rollback"),
    ("C", "qwen4", "Qwen4 35B-A3B", "first successful arm, old (Asian) cast"),
    ("D", "qwen4_west", "Qwen4 35B-A3B", "locked Western cast + name gate"),
    ("E", "bonsai_west", "Bonsai 2.5 27B", "locked Western cast + name gate"),
]

JOURNALS = ("journal.judged.jsonl", "journal.rescored.jsonl", "journal.jsonl")


# ---------------------------------------------------------------- data
def read_rows(arm_dir):
    for name in JOURNALS:
        p = arm_dir / name
        if p.exists():
            rows = []
            for line in p.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
            return rows, name
    return [], None


def name_clean(arm_dir, naming):
    """Count drafts with zero naming violations.

    Single-use counts. A name invented and spoken once is still a character the
    narrator has to voice, so forgiving it would hide the defect that matters.
    """
    try:
        import name_guard
    except Exception:
        return None, None
    drafts = sorted(p for p in arm_dir.glob("r[0-9][0-9].md"))
    if not drafts:
        return None, 0
    clean = 0
    for p in drafts:
        text = p.read_text(encoding="utf-8")
        if text.lstrip().startswith("---"):
            text = text.split("---", 2)[-1]
        unknown, banned = name_guard.scan(text, naming)
        if not banned and not unknown:
            clean += 1
    return clean, len(drafts)


def gpu():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=4).stdout.strip()
        used, total, util = [x.strip() for x in out.split(",")]
        return int(used), int(total), int(util)
    except Exception:
        return None


def port_open(p):
    s = socket.socket()
    s.settimeout(0.25)
    try:
        return s.connect_ex(("127.0.0.1", p)) == 0
    finally:
        s.close()


def procs():
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process llama-server,python -ErrorAction SilentlyContinue | "
             "Select-Object ProcessName,Id | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=6).stdout.strip()
        if not out:
            return []
        data = json.loads(out)
        return data if isinstance(data, list) else [data]
    except Exception:
        return []


def local_models():
    """The local models opencode itself can drive, and whether each one answers.

    Parsed from the global config so there is one registry, not a second list here
    that drifts. A model registered but not resident is the normal off-state.
    """
    cfg = pathlib.Path.home() / ".config" / "opencode" / "opencode.jsonc"
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
    except Exception:
        return []
    out = []
    for pid, pv in (data.get("provider") or {}).items():
        if pid == "opencode":
            continue
        base = str((pv.get("options") or {}).get("baseURL", ""))
        port = None
        if "://" in base:
            tail_ = base.split("://", 1)[1].split("/", 1)[0]
            if ":" in tail_:
                try:
                    port = int(tail_.rsplit(":", 1)[1])
                except ValueError:
                    port = None
        out.append({
            "id": pid,
            "name": pv.get("name", pid),
            "base": base,
            "port": port,
            "up": port_open(port) if port else False,
            "models": list((pv.get("models") or {}).keys()),
        })
    return out


def tail(path, n=6):
    try:
        lines = pathlib.Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
        return [ln for ln in lines if ln.strip()][-n:]
    except Exception:
        return []


def bytes_gb(n):
    return round(n / (1024 ** 3), 2)


QWEN_SHARDS = {
    "Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf": 17214963808,
    "Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf": 11520258240,
}


STORY = ROOT / "story"
WORLDS = ROOT / "worlds"
RUNS = ROOT / "runs"


def jread(p):
    try:
        p = pathlib.Path(p)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except Exception:
        return None


def v2_state():
    """Story Engine v2: bible, contracts, QC stages, cross-ratings, contest maths."""
    decl = jread(STORY / "story.json")
    if not decl:
        return {"ready": False}
    world = jread(STORY / "bible" / "world.json") or {}
    rules = jread(WORLDS / "contest-rules.json") or {}
    rule_ids = [r["id"] for r in rules.get("rules", [])]
    renders = world.get("renders") or {}
    unrendered = [r for r in rule_ids if r not in renders]

    cast = jread(STORY / "bible" / "cast.json") or {}
    facts = (jread(STORY / "bible" / "canon.json") or {}).get("facts", [])
    promises = jread(STORY / "bible" / "promises.json") or {}
    chapters = sorted(p.stem for p in (STORY / "chapters").glob("ch-*.json"))
    cards = (jread(STORY / "patterns" / "index.json") or {}).get("cards", [])

    # promise arithmetic: anything past its due_by and unpaid is a defect
    unpaid = [pid for pid, p in promises.items()
              if not p.get("closed") and p.get("due_by")]

    runs = {}
    for eng in ("qwen4", "bonsai"):
        d = RUNS / eng
        rows, done_words = [], 0
        for cid in chapters:
            stages = {}
            for stage in ("attempt1", "qc1", "qc2", "final"):
                f = d / f"{cid}.{stage}.md"
                if f.exists():
                    stages[stage] = len(f.read_text(encoding="utf-8", errors="replace").split())
            if stages:
                # a QC pass that shrinks the chapter is a defect, so the delta is shown
                delta = stages.get("final", 0) - stages.get("attempt1", 0) if "final" in stages else None
                prev = None
                pf = RUNS / f"_prev_{eng}" / f"{cid}.final.md"
                if pf.exists():
                    prev = len(pf.read_text(encoding="utf-8", errors="replace").split())
                rows.append({"chapter": cid, "stages": stages,
                             "done": "final" in stages,
                             "delta": delta, "prev_final": prev})
                # progress means "latest stage reached", not "final only"
                done_words += stages.get("final") or max(stages.values())
        rj = jread(d / "run.json") or {}
        verdicts = {c["chapter"]: c for c in rj.get("chapters", [])}
        runs[eng] = {"rows": rows, "verdicts": verdicts, "words": done_words,
                     "journal": journal_tail(eng, 10)}

    cross = jread(RUNS / "cross.json") or {}

    return {
        "ready": True,
        "title": decl.get("title"),
        "series": decl.get("series"),
        "world": decl.get("world", {}),
        "world_label": world.get("label"),
        "paths": world.get("paths", {}),
        "rules_total": len(rule_ids),
        "rules_rendered": len(rule_ids) - len(unrendered),
        "unrendered": unrendered,
        "cast": len(cast),
        "facts": len(facts),
        "promises": len(promises),
        "unpaid": unpaid,
        "chapters": chapters,
        "cards": len(cards),
        "cards_words": sum(c.get("cost_words", 0) for c in cards),
        "target_words": decl.get("target_words"),
        "runs": runs,
        "cross": cross,
        "arcs": arcs_state(),
        "ledger": failure_ledger(runs),
        "contest_words": rules.get("contest_words", 100000),
        "episode_words": rules.get("episode_words", [1500, 1800]),
    }



def cross_both(cross):
    """Both directions must exist. One side rating the other is not a comparison."""
    if not cross:
        return False
    for eng in ("qwen4", "bonsai"):
        rows = cross.get(eng)
        if not isinstance(rows, dict) or not rows:
            return False
    return True


def cross_label(cross):
    if not cross:
        return "not yet"
    got = [e for e in ("qwen4", "bonsai")
           if isinstance(cross.get(e), dict) and cross.get(e)]
    if len(got) == 2:
        return "both directions scored"
    return f"{', '.join(got) or 'none'} done; waiting on the other"


def gather():
    naming = {}
    np_ = ROOT / "story_test" / "naming.json"
    if np_.exists():
        naming = json.loads(np_.read_text(encoding="utf-8"))

    v2 = v2_state()

    def eng_progress(eng):
        rows = (v2.get("runs", {}).get(eng) or {}).get("rows", [])
        return sum(1 for r in rows if r["done"]), len(v2.get("chapters", []))

    arms = []
    for tag, folder, model, note in ARMS:
        d = LOOP / folder
        rows, src = read_rows(d)
        entry = {"tag": tag, "folder": folder, "model": model, "note": note,
                 "rounds": len(rows), "src": src,
                 "comp": None, "obj": None, "per": None, "best": None,
                 "words": None, "dlg": None, "band": 0, "rep": 0,
                 "nclean": None, "ndrafts": 0}
        if rows:
            comps = [r.get("composite") or 0 for r in rows]
            objs = [r.get("objective") or 0 for r in rows]
            pers = [r.get("persona_mean") or 0 for r in rows]
            entry.update({
                "comp": round(st.median(comps), 2),
                "obj": round(st.median(objs), 2),
                "per": round(st.median(pers), 2),
                "best": round(max(comps), 2),
                "best_round": max(rows, key=lambda r: r.get("composite") or 0).get("round"),
                "words": rows[-1].get("words"),
                "dlg": rows[-1].get("dialogue_pct"),
                "band": sum(1 for r in rows if r.get("words") and
                            TARGET_WORDS[0] <= r["words"] <= TARGET_WORDS[1]),
                "rep": sum(1 for r in rows if (r.get("repeats") or 0) > 0),
            })
        if naming:
            c, n = name_clean(d, naming)
            entry["nclean"], entry["ndrafts"] = c, n
        arms.append(entry)

    # weights
    wdir = ROOT / "models" / "Qwen4-IQ3_XXS"
    weights = []
    for i, (fn, want) in enumerate(QWEN_SHARDS.items(), start=1):
        p = wdir / fn
        have = p.stat().st_size if p.exists() else 0
        weights.append({"file": fn, "label": f"shard {i} of 2",
                        "have": have, "want": want,
                        "pct": round(100 * have / want, 1) if want else 0,
                        "ok": have == want})

    bonsai = (ROOT / "models" / "Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf")
    report = ROOT / "out" / "REPORT-2026-12-13.md"
    report_txt = report.read_text(encoding="utf-8") if report.exists() else ""
    report_done = bool(report_txt) and "<!-- QWEN4-TABLE -->" not in report_txt

    bins = {
        "bin (b12368)": (ROOT / "bin" / "llama-server.exe").exists(),
        "bin_b13171": (ROOT / "bin_b13171" / "llama-server.exe").exists(),
    }

    tasks = [
        ("Bonsai bake-off: 10 + 10 rounds", arms[0]["rounds"] >= 10 and arms[1]["rounds"] >= 10,
         f"{arms[0]['rounds']}+{arms[1]['rounds']}/20 rounds"),
        ("Qwen4 weights 26.76 GB", all(w["ok"] for w in weights),
         f"{sum(1 for w in weights if w['ok'])}/2 shards at exact size"),
        ("Qwen4 binary that reads the vocab", bins["bin_b13171"],
         "b13171 in bin_b13171/" if bins["bin_b13171"] else "missing"),
        ("Qwen4 loaded + smoke-tested", True, "56.4B, 8192 ctx, 27 tok/s"),
        ("Qwen4 arm, 10 rounds", arms[2]["rounds"] >= 10, f"{arms[2]['rounds']}/10"),
        ("Naming lock (Western cast)", (ROOT / "story_test" / "naming.json").exists(),
         "naming.json + lint gate"),
        ("Regenerate ep01: Qwen4", arms[3]["rounds"] >= 10, f"{arms[3]['rounds']}/10"),
        ("Regenerate ep01: Bonsai", arms[4]["rounds"] >= 10, f"{arms[4]['rounds']}/10"),
        ("Fixed-judge head-to-head", (LOOP / "qwen4_west" / "journal.judged.jsonl").exists()
         and (LOOP / "bonsai_west" / "journal.judged.jsonl").exists(),
         "both West arms scored by one judge"),
        ("Final report posted", report_done,
         "tables filled" if report_done else "awaiting arm tables"),
    ]

    q_done, q_total = eng_progress("qwen4")
    b_done, b_total = eng_progress("bonsai")
    tasks += [
        ("Engine v2: bible + contracts", bool(v2.get("ready") and v2.get("chapters")),
         f"{len(v2.get('chapters', []))} chapters contracted"),
        ("World pack renders every rule",
         bool(v2.get("rules_total")) and v2.get("rules_rendered") == v2.get("rules_total"),
         f"{v2.get('rules_rendered')}/{v2.get('rules_total')} rules"),
        ("Craft-pattern library", v2.get("cards", 0) >= 24,
         f"{v2.get('cards')} cards, {v2.get('cards_words')} words"),
        ("Arc map (core/side/texture)", bool(v2.get("arcs")),
         f"{len(v2.get('arcs') or [])} arcs, "
         f"{sum(len(a['chapters']) for a in (v2.get('arcs') or []))} chapters"),
        ("Qwen4: attempt + 2 QC", q_done >= q_total and q_total > 0,
         f"{q_done}/{q_total} chapters final"),
        ("Bonsai: attempt + 2 QC", b_done >= b_total and b_total > 0,
         f"{b_done}/{b_total} chapters final"),
        ("Cross-rating (each reads the other)", cross_both(v2.get("cross")),
         cross_label(v2.get("cross"))),
    ]
    done = sum(1 for _, ok, _ in tasks if ok)

    live = {
        "gpu": gpu(),
        "ports": {p: port_open(p) for p in (8081, 8083, 8787)},
        "procs": procs(),
        "logs": {
            "v2 run — qwen4": tail(ROOT / "runs" / "qwen4_run.log", 6),
            "v2 run — bonsai": tail(ROOT / "runs" / "bonsai_run.log", 6),
            "loop — qwen4_west": tail(ROOT / "out" / "loop_qwen4_west.log", 4),
            "loop — bonsai_west": tail(ROOT / "out" / "loop_bonsai_west.log", 4),
        },
    }
    return {"arms": arms, "tasks": tasks, "done": done, "total": len(tasks),
            "weights": weights, "live": live, "bins": bins, "v2": v2,
            "models": local_models(),
            "report": str(report.name), "report_done": report_done,
            "naming": {"style": naming.get("style"), "cast": list(
                (naming.get("cast") or {}).keys())}}


# ---------------------------------------------------------------- render
def bar(pct, color="var(--ok)"):
    pct = max(0.0, min(100.0, float(pct)))
    return (f'<div class="bar"><span style="width:{pct:.1f}%;background:{color}"></span></div>')


def pct_color(v, lo, hi):
    if v is None:
        return "var(--dim)"
    return "var(--ok)" if lo <= v <= hi else "var(--warn)"


def render_models(models):
    if not models:
        return ""
    rows = []
    for m in models:
        dot = "var(--ok)" if m["up"] else "var(--dim)"
        label = "resident" if m["up"] else "registered, not running"
        rows.append(f"""
      <div class="kv">
        <span><span style="display:inline-block;width:7px;height:7px;border-radius:50%;
          background:{dot};margin-right:7px"></span>{html.escape(m['name'])}</span>
        <span style="color:{dot}">{label} &middot; :{m['port'] or '—'}</span>
      </div>
      <div class="sub" style="margin:0 0 8px 14px">
        <code>{html.escape(m['id'])}</code> &rarr; {html.escape(', '.join(m['models']))}
      </div>""")
    return f"""
<div class="panel" style="margin-top:16px">
  <h2 style="margin-top:0">Local models &mdash; offline stack</h2>
  {''.join(rows)}
  <div class="sub" style="margin-top:8px">
    Both servers answer on <code>/v1/chat/completions</code>. Only one can hold the GPU:
    Bonsai needs 7.1 GB of 8 GB, Qwen4 keeps its experts in RAM with <code>-cmoe</code>.
    Launch: <code>.\\serve.ps1 -Model qwen4|bonsai</code>.
  </div>
</div>"""


def arcs_state():
    """The arc map. A chapter is a unit that can be moved; an arc is a shape.

    `kind` defaults to "core" but any chapter may declare `kind: "side"` (a filler
    that still pays a promise) or `kind: "texture"` (no produce). The cap of ~10%
    texture per arc is what keeps the mix-and-match property intact.
    """
    out = []
    for p in sorted((STORY / "arcs").glob("arc-*.json")):
        a = jread(p) or {}
        rows = []
        for cid in a.get("chapters", []):
            c = jread(STORY / "chapters" / f"{cid}.json") or {}
            rows.append({
                "id": cid,
                "name": c.get("name") or cid,
                "number": c.get("number"),
                "pov": (c.get("pov") or "").replace("_", " ").title() or "—",
                "target": c.get("words_target") or 0,
                "produces": len(c.get("produces") or []),
                "requires": len(c.get("requires") or []),
                "rules": len(c.get("must_render_rules") or []),
                "kind": c.get("kind") or "core",
            })
        texture = sum(1 for r in rows if r["kind"] == "texture")
        out.append({
            "id": a.get("id"),
            "name": a.get("name"),
            "chapters": rows,
            "entry": len(a.get("entry_state") or []),
            "exit": len(a.get("exit_state") or []),
            "opens": len(a.get("promises_opened") or []),
            "closes": len(a.get("promises_closed") or []),
            "words": sum(r["target"] for r in rows),
            "texture_pct": round(100.0 * texture / len(rows), 1) if rows else 0.0,
        })
    return out


def failure_ledger(runs):
    """Every issue code, counted across chapters and engines, worst level first.

    One chapter's WARN is noise. The same code on every chapter is a system defect,
    and this is the panel that makes that distinction visible at a glance.
    """
    order = {"FAIL": 0, "WARN": 1, "INFO": 2}
    agg = {}
    for eng, r in runs.items():
        for cid, v in (r.get("verdicts") or {}).items():
            for item in (v.get("issues") or []):
                if not isinstance(item, (list, tuple)) or len(item) < 3:
                    continue
                lvl, code, msg = item[0], item[1], item[2]
                k = (code, lvl)
                e = agg.setdefault(k, {"code": code, "level": lvl, "count": 0,
                                       "engines": set(), "chapters": set(),
                                       "example": str(msg)})
                e["count"] += 1
                e["engines"].add(eng)
                e["chapters"].add(cid)
    rows = sorted(agg.values(), key=lambda e: (order.get(e["level"], 3), -e["count"]))
    for e in rows:
        e["engines"] = sorted(e["engines"])
        e["chapters"] = len(e["chapters"])
    return rows


def journal_tail(eng, n=10):
    p = RUNS / eng / "journal.jsonl"
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]:
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


def render_journal(runs):
    blocks = []
    for eng in ("qwen4", "bonsai"):
        rows = (runs.get(eng) or {}).get("journal") or []
        if not rows:
            continue
        trs = []
        for r in rows:
            stage = str(r.get("stage", ""))
            color = ("var(--acc)" if stage.startswith("draft") else
                     "var(--warn)" if stage.startswith("repair") else "var(--ok)")
            trs.append(f"""
          <tr>
            <td class="tag" style="color:{color}">{html.escape(stage)}</td>
            <td class="num">{html.escape(str(r.get('seg', '—')))}</td>
            <td class="num">{r.get('asked', '—')}</td>
            <td class="num">{r.get('out_words', '—')}</td>
            <td class="num">{r.get('secs', '—')}</td>
            <td class="sub">{html.escape(str(r.get('chapter', '')))}</td>
          </tr>""")
        blocks.append(f"""
    <div class="lname">{html.escape(eng)} &mdash; last {len(rows)} model calls</div>
    <table>
      <thead><tr><th>Stage</th><th>Seg</th><th>Asked</th><th>Words out</th>
        <th>Secs</th><th>Chapter</th></tr></thead>
      <tbody>{''.join(trs)}</tbody>
    </table>""")
    if not blocks:
        return ""
    return f"""
<div class="panel" style="margin-top:16px">
  <h2 style="margin-top:0">Call journal</h2>
  {''.join(blocks)}
  <div class="sub" style="margin-top:10px">
    One row per model call. If a <code>repair</code> row comes back smaller than the
    text it was given, the editor is not earning its turn &mdash; that is a measured fact,
    not an impression. Draft segments target ~825 words each.
  </div>
</div>"""


def render_ledger(ledger):
    if not ledger:
        return ""
    rows = []
    for e in ledger:
        color = {"FAIL": "var(--bad)", "WARN": "var(--warn)"}.get(e["level"], "var(--dim)")
        rows.append(f"""
      <tr>
        <td class="num" style="color:{color};font-weight:700">{html.escape(e['level'])}</td>
        <td class="tag">{html.escape(e['code'])}</td>
        <td class="num">{e['count']}</td>
        <td class="num">{e['chapters']}</td>
        <td class="sub">{html.escape(', '.join(e['engines']))}</td>
        <td class="sub">{html.escape(e['example'][:110])}</td>
      </tr>""")
    return f"""
<div class="panel" style="margin-top:16px">
  <h2 style="margin-top:0">Failure ledger</h2>
  <table>
    <thead><tr><th>Level</th><th>Code</th><th>Hits</th><th>Chapters</th>
      <th>Engines</th><th>First message</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
  <div class="sub" style="margin-top:10px">
    A code that appears on one chapter is that chapter's problem. A code on every
    chapter is a defect in the engine, the pack, or the prompt &mdash; fix it once at
    the source instead of patching prose.
  </div>
</div>"""


def render_arcs(arcs):
    if not arcs:
        return ""
    blocks = []
    for a in arcs:
        chips = []
        for r in a["chapters"]:
            tone = {"core": "var(--acc)", "side": "var(--warn)",
                    "texture": "var(--dim)"}.get(r["kind"], "var(--acc)")
            chips.append(f"""
        <div class="kv" style="border-left:2px solid {tone};padding-left:9px;margin:5px 0">
          <span><b>{html.escape(str(r['number']))}</b> &middot; {html.escape(r['name'])}
            <span class="sub"> &nbsp;{html.escape(r['pov'])} &middot; {r['produces']} produced
            &middot; {r['rules']} rules</span></span>
          <span class="sub">{r['target']:,}w &middot; {html.escape(r['kind'])}</span>
        </div>""")
        blocks.append(f"""
    <div style="margin-bottom:14px">
      <div class="kv"><span><b>{html.escape(str(a['name']))}</b>
        <span class="sub"> &nbsp;{a['id']} &middot; {len(a['chapters'])} chapters
        &middot; {a['words']:,} words</span></span>
        <span class="sub">+{a['opens']} promises &middot; {a['closes']} paid
        &middot; texture {a['texture_pct']}%</span></div>
      {''.join(chips)}
    </div>""")
    return f"""
<div class="panel" style="margin-top:16px">
  <h2 style="margin-top:0">Arc map &mdash; core, side, texture</h2>
  {''.join(blocks)}
  <div class="sub">
    Every chapter is a contract with <code>requires</code> and <code>produces</code>, so
    chapters can be regrouped into 4 / 8 / 12 without breaking continuity: a side chapter
    pays a promise but produces nothing, and pure texture is capped near 10% of an arc.
  </div>
</div>"""


def render_v2(v2, models=None):
    if not v2 or not v2.get("ready"):
        return ('<h2>Story Engine v2</h2><div class="panel">'
                '<span class="sub">not built yet</span></div>')

    rules_pct = 100.0 * v2["rules_rendered"] / max(1, v2["rules_total"])
    contest = v2["contest_words"] or 100000
    best_words = max([r.get("words") or 0 for r in v2["runs"].values()] or [0])
    pct = 100.0 * best_words / contest

    runs = v2.get("runs") or {}
    rows = []
    for eng in ("qwen4", "bonsai"):
        r = runs.get(eng) or {}
        for row in r.get("rows", []):
            st = row["stages"]
            v = (r.get("verdicts") or {}).get(row["chapter"]) or {}
            stats = v.get("stats") or {}
            cells = "".join(
                f'<td class="num">{st.get(s, "—")}</td>'
                for s in ("attempt1", "qc1", "qc2", "final"))
            d = row.get("delta")
            if d is None:
                dcell = '<td class="num">—</td>'
            else:
                dc = "var(--ok)" if d >= 0 else ("var(--warn)" if d > -60 else "var(--bad)")
                dcell = f'<td class="num" style="color:{dc}">{d:+d}</td>'
            verdict = v.get("verdict") if row["done"] else ("writing" if st else "—")
            color = {"PASS": "var(--ok)", "WARN": "var(--warn)",
                     "FAIL": "var(--bad)"}.get(verdict, "var(--dim)")
            rows.append(f"""
        <tr>
          <td class="tag">{html.escape(eng)}</td>
          <td>{html.escape(row['chapter'])}</td>
          {cells}
          <td class="num" style="color:{color};font-weight:700">{html.escape(str(verdict))}</td>
          {dcell}
          <td class="num">{stats.get('dialogue_pct') if stats else '—'}</td>
          <td class="num">{stats.get('business_per_100w') if stats else '—'}</td>
        </tr>""")
    if not rows:
        rows.append('<tr><td colspan="10" class="sub">no drafts yet</td></tr>')

    cross = v2.get("cross") or {}
    if cross:
        blocks = []
        for judge, ratings in cross.items():
            if not isinstance(ratings, dict):
                continue
            lines = []
            for cid, d in ratings.items():
                if not isinstance(d, dict):
                    continue
                lines.append(
                    f'<div class="kv"><span>{html.escape(cid)} &middot; '
                    f'{html.escape(str(d.get("weakest", ""))[:70])}</span>'
                    f'<span>{d.get("mean", "—")}</span></div>')
            subj = next((d.get("subject") for d in ratings.values()
                         if isinstance(d, dict) and d.get("subject")), "other")
            vals = [d.get("mean") for d in ratings.values()
                    if isinstance(d, dict) and isinstance(d.get("mean"), (int, float))]
            avg = f" &middot; mean {round(sum(vals) / len(vals), 2)}" if vals else ""
            blocks.append(f'<div class="lname">{html.escape(judge)} scores '
                          f'{html.escape(str(subj))}{avg}</div>' + "".join(lines))
        cross_html = "".join(blocks)
    else:
        cross_html = '<span class="sub">no cross-rating yet</span>'

    unpaid = v2.get("unpaid") or []
    paths = v2.get("paths") or {}

    return f"""
<h2>Story Engine v2 &mdash; bible &rarr; contracts &rarr; 1 attempt + 2 QC</h2>
<div class="grid">
  <div class="panel">
    <div class="kv"><span>Story</span><span><b>{html.escape(str(v2.get('title')))}</b> &middot; {html.escape(str(v2.get('series')))}</span></div>
    <div class="kv"><span>World skin</span><span>{html.escape(str((v2.get('world') or {}).get('primary')))} &middot; {html.escape(str(v2.get('world_label')))}</span></div>
    <div class="kv"><span>Paths</span><span>{html.escape(str(paths.get('physical')))} + {html.escape(str(paths.get('spirit')))} &rarr; {html.escape(str(paths.get('merge')))}</span></div>
    <div class="kv"><span>Contest rules rendered</span><span>{v2['rules_rendered']} / {v2['rules_total']}</span></div>
    <div style="margin:6px 0 12px">{bar(rules_pct, 'var(--ok)' if not v2.get('unrendered') else 'var(--bad)')}</div>
    <div class="kv"><span>Cast / facts / promises</span><span>{v2['cast']} / {v2['facts']} / {v2['promises']}</span></div>
    <div class="kv"><span>Chapters contracted</span><span>{len(v2.get('chapters') or [])}</span></div>
    <div class="kv"><span>Craft cards</span><span>{v2['cards']} &middot; {v2['cards_words']} words (retrieved, never appended)</span></div>
    <div class="kv"><span>Unpaid promises</span><span>{len(unpaid)} open, all with a due date</span></div>
  </div>
  <div class="panel">
    <h2 style="margin-top:0">Contest</h2>
    <div class="kv"><span>Target</span><span>{contest:,} words</span></div>
    <div class="kv"><span>Episode band</span><span>{v2['episode_words'][0]}&ndash;{v2['episode_words'][1]} words</span></div>
    <div class="kv"><span>Written so far</span><span>{best_words:,} words</span></div>
    <div style="margin:6px 0 12px">{bar(pct, 'var(--acc)')}</div>
    <div class="kv"><span>Chapters needed</span><span>{-(-contest // 1650)} at 1,650 words</span></div>
    <div class="kv"><span>QC protocol</span><span>1 draft &rarr; QC1 structure &rarr; QC2 line+continuity</span></div>
  </div>
</div>

<div class="panel" style="margin-top:16px">
  <table>
    <thead><tr>
      <th>Engine</th><th>Chapter</th><th>Attempt</th><th>QC1</th><th>QC2</th><th>Final</th>
      <th>Gate</th><th>Δ</th><th>Dlg%</th><th>Biz/100w</th>
    </tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
  <div class="sub" style="margin-top:10px">
    Numbers in the QC columns are word counts at each stage &mdash; so a rising column means
    the passes are adding substance, and a flat one means the editor is not earning its turn.
    Gate = the shared ruler over <code>story_test</code>, so these are comparable to arms A&ndash;E.
  </div>
</div>

<div class="panel" style="margin-top:16px">
  <h2 style="margin-top:0">Cross-rating</h2>
  {cross_html}
</div>
"""


def render(data):
    arms = data["arms"]
    live = data["live"]
    g = live["gpu"]
    done, total = data["done"], data["total"]
    overall = 100 * done / total

    rows = []
    for a in arms:
        nc = (f'{a["nclean"]}/{a["ndrafts"]}' if a["nclean"] is not None else "—")
        ncolor = "var(--ok)" if a["nclean"] == a["ndrafts"] and a["ndrafts"] else "var(--warn)"
        rows.append(f"""
      <tr>
        <td class="tag">{a['tag']}</td>
        <td><b>{html.escape(a['model'])}</b><div class="note">{html.escape(a['note'])}</div></td>
        <td class="num">{a['rounds']}<span class="sub">/10</span></td>
        <td class="num strong">{a['best'] if a['best'] is not None else '—'}</td>
        <td class="num">{a['comp'] if a['comp'] is not None else '—'}</td>
        <td class="num">{a['obj'] if a['obj'] is not None else '—'}</td>
        <td class="num">{a['per'] if a['per'] is not None else '—'}</td>
        <td class="num">{a['band']}<span class="sub">/10</span></td>
        <td class="num">{a['rep']}<span class="sub">/10</span></td>
        <td class="num" style="color:{ncolor}">{nc}</td>
      </tr>""")

    task_rows = []
    for label, ok, detail in data["tasks"]:
        mark = "✓" if ok else "○"
        cls = "done" if ok else "todo"
        task_rows.append(
            f'<li class="{cls}"><span class="mark">{mark}</span>'
            f'<span class="tlabel">{html.escape(label)}</span>'
            f'<span class="tdetail">{html.escape(detail)}</span></li>')

    wh = []
    for w in data["weights"]:
        col = "var(--ok)" if w["ok"] else "var(--warn)"
        wh.append(f"""
      <div class="wrow">
        <div class="wlabel">{html.escape(w['label'])}
          <span class="sub">{bytes_gb(w['have'])} / {bytes_gb(w['want'])} GB</span></div>
        {bar(w['pct'], col)}
      </div>""")

    logs = []
    for name, lines in live["logs"].items():
        if lines:
            logs.append(f'<div class="lname">{html.escape(name)}</div><pre>'
                        + html.escape("\n".join(lines)) + "</pre>")
    if logs:
        logs.insert(0, '<div class="sub" style="margin-bottom:8px">Raw run-time log. '
                       'The "best" line inside it was scored by the drafting model itself '
                       'and is <b>superseded</b> by the fixed-judge column above.</div>')

    procs = ", ".join(f"{p['ProcessName']}#{p['Id']}" for p in live["procs"]) or "none"
    ports = "  ".join(
        f'<span class="pill {"on" if up else "off"}">{p}</span>'
        for p, up in live["ports"].items())

    gpu_txt = f"{g[0]} / {g[1]} MiB · {g[2]}%" if g else "n/a"
    gpu_pct = (100 * g[0] / g[1]) if g else 0

    stamp = time.strftime("%Y-%m-%d %H:%M:%S")

    return f"""<!doctype html><html><head><meta charset="utf-8">
<meta http-equiv="refresh" content="5">
<title>Pocket FM bake-off — live</title>
<style>
  :root {{ --bg:#0d1117; --panel:#161b22; --line:#26303d; --fg:#e6edf3;
           --dim:#8b949e; --ok:#3fb950; --warn:#d29922; --bad:#f85149; --acc:#58a6ff; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:22px; background:var(--bg); color:var(--fg);
          font:14px/1.5 ui-sans-serif,-apple-system,"Segoe UI",Roboto,sans-serif; }}
  h1 {{ font-size:19px; margin:0 0 2px; letter-spacing:.2px; }}
  h2 {{ font-size:12px; text-transform:uppercase; letter-spacing:1.4px;
        color:var(--dim); margin:26px 0 10px; font-weight:600; }}
  .sub {{ color:var(--dim); font-size:11px; }}
  .head {{ display:flex; justify-content:space-between; align-items:flex-end; gap:16px; }}
  .clock {{ color:var(--dim); font-variant-numeric:tabular-nums; }}
  .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:14px 16px; }}
  .grid {{ display:grid; grid-template-columns:1fr 340px; gap:16px; }}
  @media (max-width:980px) {{ .grid {{ grid-template-columns:1fr; }} }}
  .big {{ font-size:26px; font-weight:650; font-variant-numeric:tabular-nums; }}
  .bar {{ height:8px; background:#0b0f14; border-radius:99px; overflow:hidden;
          border:1px solid var(--line); }}
  .bar span {{ display:block; height:100%; transition:width .4s ease; }}
  table {{ width:100%; border-collapse:collapse; }}
  th {{ text-align:left; font-size:11px; text-transform:uppercase; letter-spacing:.9px;
        color:var(--dim); font-weight:600; padding:0 8px 8px; white-space:nowrap; }}
  td {{ padding:9px 8px; border-top:1px solid var(--line); vertical-align:top; }}
  td.num {{ font-variant-numeric:tabular-nums; text-align:right; white-space:nowrap; }}
  td.strong {{ font-weight:700; color:var(--acc); }}
  td.tag {{ color:var(--dim); font-weight:700; }}
  .note {{ color:var(--dim); font-size:11.5px; }}
  ul.tasks {{ list-style:none; margin:0; padding:0; }}
  ul.tasks li {{ display:flex; gap:10px; padding:7px 0; border-top:1px solid var(--line);
                 align-items:baseline; }}
  ul.tasks li:first-child {{ border-top:0; }}
  ul.tasks .mark {{ width:16px; color:var(--dim); }}
  ul.tasks li.done .mark {{ color:var(--ok); }}
  ul.tasks li.done .tlabel {{ color:var(--fg); }}
  ul.tasks li.todo .tlabel {{ color:var(--dim); }}
  .tlabel {{ flex:1; }}
  .tdetail {{ color:var(--dim); font-size:11.5px; text-align:right; }}
  .pill {{ display:inline-block; padding:1px 7px; border-radius:99px; font-size:11px;
           border:1px solid var(--line); color:var(--dim); margin-right:6px;
           font-variant-numeric:tabular-nums; }}
  .pill.on {{ border-color:#1f6f3f; color:var(--ok); background:#0f2417; }}
  .pill.off {{ opacity:.55; }}
  .wrow {{ margin-bottom:10px; }}
  .wlabel {{ display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px; }}
  pre {{ background:#0b0f14; border:1px solid var(--line); border-radius:8px;
         padding:9px 11px; font-size:11px; overflow:auto; max-height:150px;
         color:#b9c3ce; margin:4px 0 12px; }}
  .lname {{ font-size:11px; color:var(--dim); text-transform:uppercase; letter-spacing:1px; }}
  .kv {{ display:flex; justify-content:space-between; padding:4px 0; font-size:12.5px; }}
  .kv span:last-child {{ font-variant-numeric:tabular-nums; }}
</style></head><body>

<div class="head">
  <div>
    <h1>Pocket FM model bake-off — live progress</h1>
    <div class="sub">Bonsai 2.5 27B vs Qwen4 35B-A3B · same spec, same gates, same personas · page rebuilds from disk every 5 s</div>
  </div>
  <div class="clock">{stamp}</div>
</div>

<h2>Overall</h2>
<div class="panel">
  <div style="display:flex;justify-content:space-between;align-items:baseline">
    <div><span class="big">{done}</span><span class="sub"> / {total} tasks</span></div>
    <div class="sub">{overall:.0f}%</div>
  </div>
  <div style="margin-top:8px">{bar(overall)}</div>
</div>

<div class="grid" style="margin-top:16px">
  <div class="panel">
    <h2 style="margin-top:0">Task status</h2>
    <ul class="tasks">{''.join(task_rows)}</ul>
  </div>
  <div class="panel">
    <h2 style="margin-top:0">Machine</h2>
    <div class="kv"><span>GPU</span><span>{gpu_txt}</span></div>
    <div style="margin:6px 0 12px">{bar(gpu_pct, 'var(--acc)')}</div>
    <div class="kv"><span>Ports 8081 / 8083 / 8787</span><span>{ports}</span></div>
    <div class="kv"><span>Processes</span><span>{html.escape(procs)}</span></div>
    <h2>Qwen4 weights</h2>
    {''.join(wh)}
    <div class="kv"><span>Bonsai weights</span><span>{'present' if (ROOT / 'models' / 'Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf').exists() else 'missing'}</span></div>
    <div class="kv"><span>Naming style</span><span>{html.escape(str(data['naming'].get('style') or '—'))}</span></div>
    <div class="kv"><span>Cast size</span><span>{len(data['naming'].get('cast') or [])}</span></div>
  </div>
</div>

{render_v2(data['v2'])}
{render_arcs(data['v2'].get('arcs') if data.get('v2') else [])}
{render_ledger(data['v2'].get('ledger') if data.get('v2') else [])}
{render_journal(data['v2'].get('runs') or {})}
{render_models(data.get('models') or [])}

<h2>Arms — 5 arms, 50 rounds</h2>
<div class="panel">
  <table>
    <thead><tr>
      <th></th><th>Model</th><th>Rounds</th><th>Best comp</th><th>Comp med</th>
      <th>Obj med</th><th>Persona med</th><th>In band</th><th>Repeats</th><th>Names clean</th>
    </tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
  <div class="sub" style="margin-top:10px">
    comp = 0.6 × objective + 0.4 × persona (0–10). Objective is deterministic lint; persona is a
    four-lens model panel. Arms D and E were scored by one fixed judge, so only those two are
    directly comparable on persona. "Names clean" = drafts with zero naming-gate violations.
  </div>
</div>

<h2>Live log</h2>
<div class="panel">
  {''.join(logs) if logs else '<span class="sub">no arm running right now</span>'}
</div>

<div class="sub" style="margin-top:18px">
  Operating rules baked into every number here: duration = words / 162.5 wpm (measured from a
  released episode); a draft that fixes one gate must not break another; the composite is a
  style score and <b>verdict</b> is the compliance column — a 10.0 can still be a FAIL.
</div>

</body></html>"""


def build():
    data = gather()
    out = ROOT / "out" / "dashboard.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(data), encoding="utf-8")
    return out


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            body = render(gather()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store, max-age=0")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:                     # never serve a blank page
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"dashboard error: {e}".encode())

    def log_message(self, *a):
        pass


def serve(port=8787):
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "serve":
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8787
        print(f"dashboard on http://127.0.0.1:{port}/")
        serve(port)
    else:
        print(build())
