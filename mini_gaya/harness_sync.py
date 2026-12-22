#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unified read-only indexer & prompt dispatcher for Antigravity + OpenCode.

Reads BOTH local harnesses without modifying their databases:
  - Antigravity : ~/.gemini/antigravity/conversation_summaries.db (+ brain transcripts)
  - OpenCode    : ~/.local/share/opencode/opencode.db (session_v2, project, todo)

Dispatches prompts straight into either harness:
  - Antigravity : documented ConversationService HTTP+JSON when ANTIGRAVITY_LS_ADDRESS
                  & ANTIGRAVITY_CSRF_TOKEN are present, else clipboard + IDE window focus
  - OpenCode    : bundled opencode-cli.exe run (--session / cwd), or OpenCode.exe focus
"""
from __future__ import annotations

import argparse
import ctypes
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

HOME = Path.home()
GAYA_DIR = HOME / ".gaya"
AGY_ROOT = HOME / ".gemini" / "antigravity"
AGY_DB = AGY_ROOT / "conversation_summaries.db"
AGY_PRESENCE = AGY_ROOT / "presence"
AGY_BRAIN = AGY_ROOT / "brain"

OC_DB = HOME / ".local" / "share" / "opencode" / "opencode.db"
OC_CLI_CANDIDATES = [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "@opencode-aidesktop" / "resources" / "opencode-cli.exe",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "opencode" / "opencode-cli.exe",
]
OC_EXE_CANDIDATES = [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "@opencode-aidesktop" / "OpenCode.exe",
]
AGY_EXE_CANDIDATES = [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "antigravity" / "Antigravity.exe",
]

DISPATCH_LOG = GAYA_DIR / "logs" / "dispatch.log"
PROJECTS_CONFIG = GAYA_DIR / "projects.json"

CORE_PROJECTS = [
    {
        "id": "council-of-gaya",
        "name": "Council of Gaya",
        "codename": "COUNCIL-OPERATOR-OS",
        "category": "core",
        "harness": "antigravity",
        "localPath": r"d:\Ai_Tools\antigravity_ai\council_of_gaya",
        "port": "http://localhost:4200",
        "repoUrl": "https://github.com/ronakraval104-sys/Gaya_Agent_PR",
        "description": "Executive multi-agent command OS and live harness cockpit on port 4200.",
    },
    {
        "id": "mini-gaya",
        "name": "Mini Gaya",
        "codename": "DESKTOP-VOICE-PET",
        "category": "core",
        "harness": "antigravity",
        "localPath": r"d:\Ai_Tools\antigravity_ai\mini_gaya",
        "port": "http://127.0.0.1:8767",
        "repoUrl": "https://github.com/ronakraval104-sys/Gaya_Agent_PR/tree/master/mini_gaya",
        "description": "Floating desktop companion & voice engine linked to Antigravity, OpenCode, and Calendar.",
    },
]

SKIP_WORKSPACE_SUBSTRINGS = (
    "test_game",
)


def _create_no_window() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _parse_iso_local(raw: str | None) -> datetime | None:
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        # Handle Go/RFC3339 fractional nanoseconds (>6 digits)
        m = re.match(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:?\d{2})?$", s)
        if m:
            date_p, time_p, frac, tz_p = m.groups()
            frac6 = (frac or "")[:6].ljust(6, "0") if frac else "000000"
            iso = f"{date_p}T{time_p}.{frac6}"
            if tz_p in (None, ""):
                return datetime.fromisoformat(iso)
            if tz_p == "Z":
                tz_p = "+00:00"
            elif re.match(r"^[+-]\d{4}$", tz_p):
                tz_p = f"{tz_p[:3]}:{tz_p[3:]}"
            dt = datetime.fromisoformat(iso + tz_p)
            return dt.astimezone().replace(tzinfo=None)
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            return dt.astimezone().replace(tzinfo=None)
        return dt
    except ValueError:
        return None


def _ms_to_local(ms: int | float | None) -> datetime | None:
    if not ms:
        return None
    try:
        sec = float(ms) / 1000.0 if float(ms) > 1e11 else float(ms)
        return datetime.fromtimestamp(sec, tz=timezone.utc).astimezone().replace(tzinfo=None)
    except (ValueError, OSError, OverflowError):
        return None


def _decode_workspace_uris(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        items = json.loads(raw)
        if not isinstance(items, list):
            return []
    except ValueError:
        return []
    out: list[str] = []
    for u in items:
        if not isinstance(u, str):
            continue
        p = urllib.parse.unquote(u)
        if p.lower().startswith("file:///"):
            p = p[8:]
        elif p.lower().startswith("file://"):
            p = p[7:]
        p = os.path.normpath(p)
        if p and p not in out:
            out.append(p)
    return out


def _pick_primary_workspace(paths: list[str]) -> str:
    if not paths:
        return ""
    for p in paths:
        low = p.lower()
        if any(skip in low for skip in SKIP_WORKSPACE_SUBSTRINGS):
            continue
        return p
    return paths[0]


def _norm_path(p: str | None) -> str:
    if not p:
        return ""
    return os.path.normpath(p).replace("\\", "/").rstrip("/").lower()


def _project_label_from_path(p: str) -> str:
    if not p:
        return "General"
    norm = os.path.normpath(p).rstrip("\\/")
    base = os.path.basename(norm) or norm
    # Friendly labels for known workspaces
    aliases = {
        "antigravity_ai": "Gaya / Antigravity Hub",
        "rajatji_taxcarp": "MWC Group (Rajatji)",
        "maximus_infinity": "Maximus Infinity",
        "local_3d_studio": "Local 3D Studio",
        "visual_rise": "Visual Rise",
        "kuntalji": "Kuntalji",
        "co-writer": "co-Writer",
        "god_sim_v20.05.26": "GOD Sim / Maya & Local AI",
        "project_folder": "OpenCode Sandbox & CorridorKey2",
        "sku": "SKU",
        "vastu": "Vastu",
        "parul_uni": "Parul University",
        "maximus_studios": "Maximus Studios",
        "game_mods": "Game Mods",
        "vistara": "Vistara 3D (Kushal Dixit)",
        "verve tea estate": "Verve Tea Estate",
        "rossi": "Home / General",
    }
    return aliases.get(base.lower(), base.replace("_", " "))


def _tail_jsonl(path: Path, max_bytes: int = 40_000) -> list[dict[str, Any]]:
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - max_bytes))
            lines = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    out = []
    for ln in lines:
        if not ln.startswith("{"):
            continue
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


def _open_ro_sqlite(db_path: Path) -> sqlite3.Connection | None:
    if not db_path.exists():
        return None
    try:
        return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=2.0)
    except sqlite3.Error:
        return None


# --------------------------------------------------------------------------- Antigravity reader

def read_antigravity_sessions(limit: int = 40, window_s: int | None = None, include_subagents: bool = False) -> list[dict[str, Any]]:
    conn = _open_ro_sqlite(AGY_DB)
    if conn is None:
        return []
    rows: list[dict[str, Any]] = []
    now = time.time()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT conversation_id, title, preview, step_count, last_modified_time,
                   status, workspace_uris, project_id, parent_conversation_id, nesting_depth, killed
            FROM conversation_summaries
            ORDER BY last_modified_time DESC
            LIMIT ?
            """,
            (max(limit, 80),),
        )
        for (cid, title, preview, step_count, lmt, status_str, uris, proj_id, parent_id, depth, killed) in cur.fetchall():
            if not include_subagents and (parent_id or (depth and depth > 0)):
                continue
            dt = _parse_iso_local(lmt)
            mt = dt.timestamp() if dt else now
            idle_s = max(0.0, now - mt)
            if window_s is not None and idle_s > window_s:
                continue

            workspaces = _decode_workspace_uris(uris)
            primary_ws = _pick_primary_workspace(workspaces)
            lock_file = AGY_PRESENCE / f"{cid}.lock"
            is_live = lock_file.exists() and not bool(killed)

            prompt = ""
            tool = ""
            status = "idle"
            tpath = AGY_BRAIN / cid / ".system_generated" / "logs" / "transcript.jsonl"
            if tpath.exists():
                for d in _tail_jsonl(tpath)[-12:]:
                    dtype = d.get("type")
                    if dtype == "USER_INPUT" and d.get("content"):
                        prompt = str(d["content"]).strip()
                    elif dtype == "PLANNER_RESPONSE" and isinstance(d.get("tool_calls"), list) and d["tool_calls"]:
                        tc0 = d["tool_calls"][0]
                        if isinstance(tc0, dict):
                            tool = str(tc0.get("name") or "")
                            if tool == "ask_question" and idle_s < 1800:
                                status = "waiting"

            raw_status = str(status_str or "")
            if is_live:
                if status != "waiting":
                    status = "working" if "RUNNING" in raw_status or idle_s < 30 else "waiting"
            elif idle_s < 3 * 3600:
                status = "idle"
            else:
                status = "closed"

            clean_title = (title or "").strip() or (preview or "").strip()[:48] or f"Session {cid[:8]}"
            rows.append({
                "id": cid[:8],
                "sid": cid,
                "harness": "antigravity",
                "title": clean_title,
                "live": is_live,
                "pid": None,
                "status": status,
                "tool": tool,
                "idle_s": idle_s,
                "reply": (preview or "").strip(),
                "reply_full": (preview or "").strip(),
                "prompt": prompt.replace("\n", " ")[:120],
                "prompt_full": prompt[:400],
                "cwd": os.path.basename(primary_ws.rstrip("\\/")) if primary_ws else "antigravity_ai",
                "cwd_full": primary_ws or str(r_default_agy()),
                "project_id": proj_id or "",
                "project_name": _project_label_from_path(primary_ws),
                "entry": "antigravity",
                "turns": int(step_count or 0),
                "mt": mt,
                "updated_iso": dt.isoformat(timespec="seconds") if dt else "",
            })
            if len(rows) >= limit:
                break
    except sqlite3.Error:
        pass
    finally:
        conn.close()
    return rows


def r_default_agy() -> Path:
    return Path(r"d:\Ai_Tools\antigravity_ai")


# --------------------------------------------------------------------------- OpenCode reader

def _oc_has_table(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()
    return row is not None


def read_opencode_projects() -> list[dict[str, Any]]:
    conn = _open_ro_sqlite(OC_DB)
    if conn is None or not _oc_has_table(conn, "project"):
        return []
    out: list[dict[str, Any]] = []
    try:
        for (pid, worktree, name, t_upd, t_active, t_arch) in conn.execute(
            "SELECT id, worktree, name, time_updated, time_active, time_archived FROM project"
        ).fetchall():
            if t_arch:
                continue
            dt = _ms_to_local(t_active or t_upd)
            norm_wt = os.path.normpath(worktree) if worktree else ""
            out.append({
                "id": pid,
                "name": (name or "").strip() or _project_label_from_path(norm_wt),
                "localPath": norm_wt,
                "mt": dt.timestamp() if dt else 0.0,
                "updated_iso": dt.isoformat(timespec="seconds") if dt else "",
            })
    except sqlite3.Error:
        pass
    finally:
        conn.close()
    return out


def read_opencode_sessions(limit: int = 40, window_s: int | None = None, include_subagents: bool = False) -> list[dict[str, Any]]:
    conn = _open_ro_sqlite(OC_DB)
    if conn is None:
        return []
    table = "session_v2" if _oc_has_table(conn, "session_v2") else ("session" if _oc_has_table(conn, "session") else None)
    if not table:
        conn.close()
        return []
    rows: list[dict[str, Any]] = []
    now = time.time()
    try:
        if table == "session_v2":
            sql = """
                SELECT id, project_id, parent_id, title, directory, time_created, time_updated,
                       time_archived, time_busy, time_idle, agent, model
                FROM session_v2
                ORDER BY time_updated DESC
                LIMIT ?
            """
        else:
            sql = """
                SELECT id, project_id, parent_id, title, directory, time_created, time_updated,
                       time_archived, NULL, NULL, agent, model
                FROM session
                ORDER BY time_updated DESC
                LIMIT ?
            """
        for (sid, proj_id, parent_id, title, directory, t_cre, t_upd, t_arch, t_busy, t_idle, agent, model) in conn.execute(
            sql, (max(limit, 80),)
        ).fetchall():
            if t_arch:
                continue
            if not include_subagents and parent_id:
                continue
            dt = _ms_to_local(t_upd or t_cre)
            mt = dt.timestamp() if dt else now
            idle_s = max(0.0, now - mt)
            if window_s is not None and idle_s > window_s:
                continue
            norm_dir = os.path.normpath(directory) if directory else ""
            is_live = bool(t_busy and (not t_idle or t_busy > t_idle) and idle_s < 1800)
            if is_live:
                status = "working"
            elif idle_s < 3 * 3600:
                status = "idle"
            else:
                status = "closed"
            rows.append({
                "id": sid[:12],
                "sid": sid,
                "harness": "opencode",
                "title": (title or "").strip() or f"OpenCode {sid[:8]}",
                "live": is_live,
                "pid": None,
                "status": status,
                "tool": str(agent or ""),
                "idle_s": idle_s,
                "reply": "",
                "reply_full": "",
                "prompt": f"OpenCode · {model}" if model else "OpenCode session",
                "prompt_full": "",
                "cwd": os.path.basename(norm_dir.rstrip("\\/")) if norm_dir else "opencode",
                "cwd_full": norm_dir,
                "project_id": proj_id or "",
                "project_name": _project_label_from_path(norm_dir),
                "entry": "opencode",
                "turns": 0,
                "mt": mt,
                "updated_iso": dt.isoformat(timespec="seconds") if dt else "",
            })
            if len(rows) >= limit:
                break
    except sqlite3.Error:
        pass
    finally:
        conn.close()
    return rows


def read_opencode_todos(limit: int = 20, max_age_days: int | None = 90) -> list[dict[str, Any]]:
    conn = _open_ro_sqlite(OC_DB)
    if conn is None or not _oc_has_table(conn, "todo"):
        return []
    out: list[dict[str, Any]] = []
    sess_table = "session_v2" if _oc_has_table(conn, "session_v2") else "session"
    cutoff_ms = 0
    if max_age_days is not None:
        cutoff_ms = int((datetime.now() - timedelta(days=max_age_days)).timestamp() * 1000)
    try:
        sql = f"""
            SELECT t.session_id, t.content, t.status, t.priority, t.time_updated, s.title, s.directory
            FROM todo t
            LEFT JOIN {sess_table} s ON t.session_id = s.id
            WHERE t.status IN ('pending', 'in_progress') AND t.time_updated >= ?
            ORDER BY CASE t.status WHEN 'in_progress' THEN 0 ELSE 1 END,
                     CASE t.priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,
                     t.time_updated DESC
            LIMIT ?
        """
        for (sid, content, status, priority, t_upd, s_title, s_dir) in conn.execute(sql, (cutoff_ms, limit)).fetchall():
            dt = _ms_to_local(t_upd)
            norm_dir = os.path.normpath(s_dir) if s_dir else ""
            out.append({
                "id": f"oc-todo:{sid[:10]}:{abs(hash(content)) % 100000}",
                "harness": "opencode",
                "sid": sid,
                "status": status,
                "priority": priority or "medium",
                "text": str(content or "").strip(),
                "session_title": (s_title or "").strip(),
                "project_name": _project_label_from_path(norm_dir),
                "cwd_full": norm_dir,
                "updated_iso": dt.isoformat(timespec="seconds") if dt else "",
            })
    except sqlite3.Error:
        pass
    finally:
        conn.close()
    return out


# --------------------------------------------------------------------------- Unified views

def read_all_sessions(window_s: int | None = None, limit: int = 24) -> list[dict[str, Any]]:
    agy_cap = max(1, (limit * 2) // 3)
    oc_cap = max(1, limit - agy_cap)
    agy = read_antigravity_sessions(limit=limit, window_s=window_s)
    oc = read_opencode_sessions(limit=limit, window_s=window_s)
    picked = agy[:agy_cap] + oc[:oc_cap]
    if len(picked) < limit:
        seen = {r["sid"] for r in picked}
        rest = [r for r in (agy + oc) if r["sid"] not in seen]
        picked.extend(rest[: limit - len(picked)])
    picked.sort(key=lambda r: (0 if r.get("status") == "waiting" else 1 if r.get("live") else 2, -(r.get("mt") or 0)))
    return picked[:limit]


def read_sessions_between(start: datetime, end: datetime) -> list[dict[str, Any]]:
    """Return top-level Antigravity + OpenCode sessions active in [start, end)."""
    s_ts, e_ts = start.timestamp(), end.timestamp()
    out = []
    for r in read_antigravity_sessions(limit=80) + read_opencode_sessions(limit=80):
        mt = r.get("mt") or 0
        if s_ts <= mt < e_ts:
            out.append(r)
    out.sort(key=lambda r: -(r.get("mt") or 0))
    return out


def read_recent_activity(days: int = 10) -> list[dict[str, Any]]:
    """All top-level Antigravity + OpenCode sessions active in the last `days` days."""
    end = datetime.now() + timedelta(minutes=5)
    start = (datetime.now() - timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
    return read_sessions_between(start, end)


def _load_extra_projects() -> list[dict[str, Any]]:
    if not PROJECTS_CONFIG.exists():
        return []
    try:
        data = json.loads(PROJECTS_CONFIG.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else data.get("projects", [])
    except (OSError, ValueError):
        return []


def discover_projects() -> list[dict[str, Any]]:
    """Merge Core + Antigravity workspaces + OpenCode projects + ~/.gaya/projects.json."""
    by_path: dict[str, dict[str, Any]] = {}

    def ensure(path: str, name: str, harness: str, meta: dict[str, Any] | None = None) -> dict[str, Any]:
        key = _norm_path(path) or name.lower()
        if key not in by_path:
            slug = re.sub(r"[^a-z0-9]+", "-", (name or key).lower()).strip("-")[:40] or "project"
            by_path[key] = {
                "id": (meta or {}).get("id") or slug,
                "name": name,
                "codename": (meta or {}).get("codename") or slug.upper(),
                "category": (meta or {}).get("category") or ("core" if meta else "workspace"),
                "harness": harness,
                "harnesses": [harness],
                "localPath": os.path.normpath(path) if path else "",
                "description": (meta or {}).get("description") or f"Synced {harness} workspace.",
                "port": (meta or {}).get("port"),
                "repoUrl": (meta or {}).get("repoUrl"),
                "sessionCount": 0,
                "openTodos": 0,
                "latestSessionId": "",
                "latestSessionTitle": "",
                "latestHarness": harness,
                "lastActiveMt": 0.0,
                "lastActiveIso": "",
                "status": "idle",
            }
        else:
            p = by_path[key]
            if harness not in p["harnesses"]:
                p["harnesses"].append(harness)
                p["harness"] = "both"
            if meta:
                for k in ("id", "codename", "category", "description", "port", "repoUrl"):
                    if meta.get(k):
                        p[k] = meta[k]
        return by_path[key]

    for cp in CORE_PROJECTS + _load_extra_projects():
        if cp.get("localPath"):
            ensure(cp["localPath"], cp.get("name") or _project_label_from_path(cp["localPath"]), cp.get("harness", "antigravity"), cp)

    for op in read_opencode_projects():
        if op["localPath"]:
            p = ensure(op["localPath"], op["name"], "opencode")
            if op["mt"] > p["lastActiveMt"]:
                p["lastActiveMt"] = op["mt"]
                p["lastActiveIso"] = op["updated_iso"]

    for s in read_antigravity_sessions(limit=60) + read_opencode_sessions(limit=60):
        ws = s.get("cwd_full") or ""
        if not ws:
            continue
        p = ensure(ws, s.get("project_name") or _project_label_from_path(ws), s["harness"])
        p["sessionCount"] += 1
        if (s.get("mt") or 0) > p["lastActiveMt"]:
            p["lastActiveMt"] = s.get("mt") or 0
            p["lastActiveIso"] = s.get("updated_iso") or ""
            p["latestSessionId"] = s.get("sid") or ""
            p["latestSessionTitle"] = s.get("title") or ""
            p["latestHarness"] = s["harness"]
        if s.get("live"):
            p["status"] = "live"
        elif s.get("idle_s", 1e9) < 24 * 3600 and p["status"] != "live":
            p["status"] = "active"

    for td in read_opencode_todos(limit=80, max_age_days=120):
        key = _norm_path(td.get("cwd_full"))
        if key in by_path:
            by_path[key]["openTodos"] += 1

    # Also auto-classify status for core items
    projects = list(by_path.values())
    projects.sort(key=lambda p: (0 if p["category"] == "core" else 1, 0 if p["status"] == "live" else 1, -p["lastActiveMt"]))
    return projects


# --------------------------------------------------------------------------- Dispatchers

def _log_dispatch(line: str) -> None:
    try:
        DISPATCH_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(DISPATCH_LOG, "a", encoding="utf-8") as fh:
            fh.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {line}\n")
    except OSError:
        pass


def find_opencode_cli() -> str | None:
    import shutil
    found = shutil.which("opencode")
    if found:
        return found
    for c in OC_CLI_CANDIDATES:
        if c.exists():
            return str(c)
    return None


def find_opencode_exe() -> str | None:
    for c in OC_EXE_CANDIDATES:
        if c.exists():
            return str(c)
    return None


def find_antigravity_exe() -> str | None:
    for c in AGY_EXE_CANDIDATES:
        if c.exists():
            return str(c)
    return None


def _set_clipboard(text: str) -> bool:
    if os.name != "nt":
        return False
    k, u = ctypes.windll.kernel32, ctypes.windll.user32
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u.SetClipboardData.restype = ctypes.c_void_p
    u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    data = text.encode("utf-16-le") + b"\x00\x00"
    for _ in range(8):
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(0x0042, len(data))
        p = k.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        k.GlobalUnlock(h)
        u.SetClipboardData(13, h)
        return True
    finally:
        u.CloseClipboard()


def _focus_window_matching(keywords: tuple[str, ...]) -> bool:
    if os.name != "nt":
        return False
    u = ctypes.windll.user32
    from ctypes import wintypes
    picked: list[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _):
        if u.IsWindowVisible(hwnd):
            n = u.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(hwnd, buf, n + 1)
                tl = buf.value.lower()
                if any(k in tl for k in keywords) and "council of gaya" not in tl:
                    picked.append(hwnd)
        return True

    u.EnumWindows(cb, 0)
    if not picked:
        return False
    hwnd = picked[0]
    u.ShowWindow(hwnd, 9 if u.IsIconic(hwnd) else 5)
    u.keybd_event(0x12, 0, 0, 0)
    u.keybd_event(0x12, 0, 2, 0)
    u.SetForegroundWindow(hwnd)
    return True


def dispatch_antigravity(
    prompt: str,
    project_path: str = "",
    session_id: str | None = None,
    title: str | None = None,
    submit: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Dispatch a prompt into Antigravity using ConversationService API or clipboard+focus fallback."""
    text = prompt.strip()
    if not text:
        return {"ok": False, "harness": "antigravity", "error": "Empty prompt"}

    ls_addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip()
    csrf = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip()
    proj_id = os.environ.get("ANTIGRAVITY_PROJECT_ID", "").strip()

    if dry_run:
        return {
            "ok": True,
            "harness": "antigravity",
            "method": "conversation_service" if (ls_addr and csrf) else "clipboard_focus",
            "dryRun": True,
            "projectPath": project_path,
            "sessionId": session_id,
            "title": title,
        }

    # 1. Documented local ConversationService API (creates a live conversation with the prompt)
    if ls_addr and csrf and submit and not session_id:
        url = f"http://{ls_addr}/product.v1.ConversationService/CreateConversation"
        body: dict[str, Any] = {
            "title": (title or _project_label_from_path(project_path) or "Dashboard Task")[:80],
            "model": "flash",
            "tags": ["gaya-dashboard"],
            "prompt": [{"text": text}],
        }
        if proj_id and (not project_path or "antigravity_ai" in project_path.lower()):
            body["projectId"] = proj_id
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Connect-Protocol-Version": "1",
                "x-antigravity-csrf-token": csrf,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            cid = (data.get("conversation") or {}).get("id", "")
            _log_dispatch(f"AGY CreateConversation ok cid={cid} title={body['title']!r}")
            return {
                "ok": True,
                "harness": "antigravity",
                "method": "conversation_service",
                "conversationId": cid,
                "message": f"Started Antigravity conversation {cid[:8]}",
            }
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            _log_dispatch(f"AGY CreateConversation failed: {exc}")

    # 2. Fallback: copy prompt to clipboard and focus Antigravity IDE window (launching if needed)
    copied = _set_clipboard(text)
    focused = _focus_window_matching(("antigravity",))
    if not focused:
        exe = find_antigravity_exe()
        if exe:
            args = [exe] + ([project_path] if project_path and os.path.isdir(project_path) else [])
            try:
                subprocess.Popen(args, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
                focused = True
            except OSError:
                pass
    _log_dispatch(f"AGY clipboard_focus copied={copied} focused={focused} project={project_path!r}")
    return {
        "ok": bool(copied or focused),
        "harness": "antigravity",
        "method": "clipboard_focus",
        "copied": copied,
        "focused": focused,
        "message": (
            "Prompt copied & Antigravity focused — press Ctrl+V, Enter to send."
            if copied
            else "Antigravity focused — paste your prompt to send."
        ),
    }


def dispatch_opencode(
    prompt: str,
    directory: str = "",
    session_id: str | None = None,
    title: str | None = None,
    submit: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Dispatch a prompt into OpenCode via bundled opencode-cli.exe run, or clipboard+focus for drafts."""
    text = prompt.strip()
    if not text:
        return {"ok": False, "harness": "opencode", "error": "Empty prompt"}

    cli = find_opencode_cli()
    cwd = directory if directory and os.path.isdir(directory) else r"D:\Ai_Tools\Open_code"
    if not os.path.isdir(cwd):
        cwd = str(HOME)

    if dry_run:
        return {
            "ok": True,
            "harness": "opencode",
            "method": "opencode_cli" if (cli and submit) else "clipboard_focus",
            "cliPath": cli or "",
            "cwd": cwd,
            "sessionId": session_id,
            "dryRun": True,
        }

    if cli and submit:
        cmd = [cli, "run"]
        if session_id and session_id.startswith("ses_"):
            cmd += ["--session", session_id]
        elif title:
            cmd += ["--title", title[:80]]
        cmd += ["--format", "json", text]
        try:
            DISPATCH_LOG.parent.mkdir(parents=True, exist_ok=True)
            log_fh = open(DISPATCH_LOG, "a", encoding="utf-8")
            log_fh.write(f"\n--- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} OC dispatch cwd={cwd} sid={session_id or 'new'} ---\n")
            log_fh.flush()
            env = {k: v for k, v in os.environ.items() if k != "ELECTRON_RUN_AS_NODE"}
            proc = subprocess.Popen(
                cmd,
                cwd=cwd,
                env=env,
                stdout=log_fh,
                stderr=log_fh,
                stdin=subprocess.DEVNULL,
                creationflags=_create_no_window() | getattr(subprocess, "DETACHED_PROCESS", 0),
            )
            return {
                "ok": True,
                "harness": "opencode",
                "method": "opencode_cli",
                "pid": proc.pid,
                "cwd": cwd,
                "sessionId": session_id,
                "message": f"Dispatched to OpenCode CLI (PID {proc.pid}) in {os.path.basename(cwd)}. Log: ~/.gaya/logs/dispatch.log",
            }
        except OSError as exc:
            _log_dispatch(f"OC cli dispatch failed: {exc}")

    copied = _set_clipboard(text)
    focused = _focus_window_matching(("opencode",))
    if not focused:
        exe = find_opencode_exe()
        if exe:
            try:
                subprocess.Popen([exe], cwd=cwd, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
                focused = True
            except OSError:
                pass
    _log_dispatch(f"OC clipboard_focus copied={copied} focused={focused} cwd={cwd!r}")
    return {
        "ok": bool(copied or focused),
        "harness": "opencode",
        "method": "clipboard_focus",
        "copied": copied,
        "focused": focused,
        "message": (
            "Prompt copied & OpenCode focused — press Ctrl+V to paste."
            if copied
            else "OpenCode focused."
        ),
    }


def dispatch(
    harness: str,
    prompt: str,
    project_path: str = "",
    session_id: str | None = None,
    title: str | None = None,
    submit: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    h = (harness or "").lower().strip()
    if h in ("opencode", "oc", "opencore", "open_code"):
        return dispatch_opencode(prompt, directory=project_path, session_id=session_id, title=title, submit=submit, dry_run=dry_run)
    return dispatch_antigravity(prompt, project_path=project_path, session_id=session_id, title=title, submit=submit, dry_run=dry_run)


# --------------------------------------------------------------------------- CLI

def _build_snapshot() -> dict[str, Any]:
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yest_start = today_start - timedelta(days=1)
    return {
        "generatedAt": now.isoformat(timespec="seconds"),
        "sources": {
            "antigravityDb": str(AGY_DB),
            "antigravityExists": AGY_DB.exists(),
            "opencodeDb": str(OC_DB),
            "opencodeExists": OC_DB.exists(),
            "opencodeCli": find_opencode_cli() or "",
        },
        "projects": discover_projects(),
        "sessions": read_all_sessions(limit=20),
        "yesterdayDone": read_sessions_between(yest_start, today_start)[:12],
        "todayDone": read_sessions_between(today_start, now + timedelta(minutes=1))[:12],
        "openTodos": read_opencode_todos(limit=15, max_age_days=120),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Unified Antigravity + OpenCode harness sync & dispatcher")
    parser.add_argument("--summary", action="store_true", help="Print full snapshot JSON")
    parser.add_argument("--projects", action="store_true", help="Print discovered projects JSON")
    parser.add_argument("--sessions", action="store_true", help="Print recent unified sessions JSON")
    parser.add_argument("--recent-days", type=int, default=0, help="Print activity for the last N days")
    parser.add_argument("--dispatch", action="store_true", help="Read dispatch JSON from stdin")
    parser.add_argument("--dry-run", action="store_true", help="Dry-run dispatch without spawning or focusing")
    args = parser.parse_args(argv)

    if args.dispatch:
        raw = sys.stdin.read()
        try:
            payload = json.loads(raw or "{}")
        except ValueError as exc:
            print(json.dumps({"ok": False, "error": f"Invalid JSON stdin: {exc}"}))
            return 1
        res = dispatch(
            harness=payload.get("harness", "antigravity"),
            prompt=payload.get("prompt", ""),
            project_path=payload.get("projectPath", ""),
            session_id=payload.get("sessionId") or None,
            title=payload.get("title") or None,
            submit=bool(payload.get("submit", True)),
            dry_run=bool(args.dry_run or payload.get("dryRun", False)),
        )
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1

    if args.projects:
        print(json.dumps(discover_projects(), ensure_ascii=False, indent=2))
        return 0
    if args.sessions:
        print(json.dumps(read_all_sessions(limit=24), ensure_ascii=False, indent=2))
        return 0
    if args.recent_days > 0:
        print(json.dumps(read_recent_activity(args.recent_days), ensure_ascii=False, indent=2))
        return 0

    print(json.dumps(_build_snapshot(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
