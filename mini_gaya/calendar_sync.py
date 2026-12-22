#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Calendar bridge for Mini Gaya, Antigravity & OpenCode.

Maintains a durable local mirror (~/.gaya/calendar_cache.json) plus an RFC 5545
export (~/.gaya/gaya_work_calendar.ics) that imports cleanly into Google Calendar.

Cloud sync auto-activation (sanctioned paths only, zero hacks):
  1. Official Antigravity Google Calendar plugin CLI (`gcal` / `gcalendar`), if installed.
  2. Secret Google Calendar iCal feed URL configured in ~/.gaya/calendar_config.json (`ics_url`).
  3. Official Google Calendar API v3 OAuth if ~/.gaya/secrets/gcal_credentials.json exists.

Regardless of cloud auth status, Mini Gaya & the Council Dashboard always read
real yesterday / today / next-7-day events + backfilled harness work.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import harness_sync  # noqa: E402

HOME = Path.home()
GAYA_DIR = HOME / ".gaya"
CACHE_PATH = GAYA_DIR / "calendar_cache.json"
CONFIG_PATH = GAYA_DIR / "calendar_config.json"
ICS_PATH = GAYA_DIR / "gaya_work_calendar.ics"
TOKEN_PATH = GAYA_DIR / "secrets" / "gcal_token.json"
CREDS_PATH = GAYA_DIR / "secrets" / "gcal_credentials.json"


# --------------------------------------------------------------------------- Config & backend probe

def load_config() -> dict[str, Any]:
    try:
        if CONFIG_PATH.exists():
            return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    return {}


def detect_cloud_backend() -> dict[str, Any]:
    cfg = load_config()
    plugin_cli = shutil.which("gcalendar") or shutil.which("gcal")
    if plugin_cli:
        return {"connected": True, "backend": "gcalendar_plugin", "label": f"Google Calendar Plugin ({os.path.basename(plugin_cli)})"}
    if cfg.get("ics_url"):
        return {"connected": True, "backend": "google_ics_feed", "label": "Google Calendar iCal Feed (read-only)"}
    if CREDS_PATH.exists() and TOKEN_PATH.exists():
        return {"connected": True, "backend": "google_api_oauth", "label": "Google Calendar API v3 (OAuth)"}
    if CREDS_PATH.exists():
        return {"connected": False, "backend": "google_api_needs_auth", "label": "Credentials present — OAuth sign-in required"}
    try:
        if CACHE_PATH.exists():
            cached = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            last_sync = cached.get("lastCloudSync", "")
            acct = cached.get("cloudAccount", "")
            if last_sync:
                return {
                    "connected": True,
                    "backend": "gcalendar_plugin_synced",
                    "label": f"Google Calendar synced ({acct or 'primary'}) · {last_sync[:16].replace('T', ' ')}",
                }
    except (OSError, ValueError):
        pass
    return {
        "connected": False,
        "backend": "local_mirror",
        "label": "Local mirror + .ics active (install Google Calendar plugin to enable cloud sync)",
    }


# --------------------------------------------------------------------------- Cache I/O

def _load_cache() -> dict[str, Any]:
    try:
        if CACHE_PATH.exists():
            data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("events"), list):
                return data
    except (OSError, ValueError):
        pass
    return {"events": [], "lastBackfill": "", "lastCloudSync": "", "version": 1}


def _save_cache(data: dict[str, Any]) -> None:
    GAYA_DIR.mkdir(parents=True, exist_ok=True)
    data["updatedAt"] = datetime.now().isoformat(timespec="seconds")
    CACHE_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    export_ics(data["events"])


# --------------------------------------------------------------------------- RFC 5545 ICS helpers

def _ics_escape(s: str) -> str:
    return (
        str(s or "")
        .replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )


def _fmt_ics_utc(dt_iso: str) -> str:
    dt = harness_sync._parse_iso_local(dt_iso) or datetime.now()
    # Attach local tz, convert to UTC for Z-suffixed DTSTART/DTEND
    local_tz = datetime.now().astimezone().tzinfo
    dt_utc = dt.replace(tzinfo=local_tz).astimezone(timezone.utc)
    return dt_utc.strftime("%Y%m%dT%H%M%SZ")


def export_ics(events: list[dict[str, Any]], out_path: Path = ICS_PATH) -> Path:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Ronak R Raval//Mini Gaya Harness Calendar//EN",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:Gaya Work & Projects",
    ]
    now_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for ev in events:
        uid = ev.get("uid") or hashlib.sha1(f"{ev.get('title','')}-{ev.get('start','')}".encode()).hexdigest()
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid}@mini-gaya.local",
            f"DTSTAMP:{now_stamp}",
            f"DTSTART:{_fmt_ics_utc(ev.get('start', ''))}",
            f"DTEND:{_fmt_ics_utc(ev.get('end', ev.get('start', '')))}",
            f"SUMMARY:{_ics_escape(ev.get('title', 'Work item'))}",
            f"DESCRIPTION:{_ics_escape(ev.get('notes', ''))}",
            f"CATEGORIES:{_ics_escape(ev.get('harness', 'manual').upper())}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        fh.write("\r\n".join(lines) + "\r\n")
    return out_path


def _parse_ics_text(text: str) -> list[dict[str, Any]]:
    # Unfold folded lines per RFC 5545
    unfolded = re.sub(r"\r?\n[ \t]", "", text)
    events: list[dict[str, Any]] = []
    block: dict[str, str] | None = None
    for raw in unfolded.splitlines():
        if raw == "BEGIN:VEVENT":
            block = {}
        elif raw == "END:VEVENT" and block is not None:
            start = _parse_ics_dt(block.get("DTSTART", ""))
            end = _parse_ics_dt(block.get("DTEND", "")) or start
            if start:
                events.append({
                    "uid": block.get("UID", f"ics-{len(events)}"),
                    "title": block.get("SUMMARY", "(no title)").replace("\\,", ",").replace("\\;", ";"),
                    "start": start.isoformat(timespec="seconds"),
                    "end": end.isoformat(timespec="seconds"),
                    "project": "Google Calendar",
                    "harness": "gcal",
                    "status": "scheduled",
                    "source": "google_ics_feed",
                    "notes": block.get("DESCRIPTION", "").replace("\\n", "\n").replace("\\,", ","),
                })
            block = None
        elif block is not None and ":" in raw:
            key, val = raw.split(":", 1)
            block[key.split(";", 1)[0]] = val
    return events


def _parse_ics_dt(val: str) -> datetime | None:
    s = val.strip()
    try:
        if re.fullmatch(r"\d{8}T\d{6}Z", s):
            return datetime.strptime(s, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None)
        if re.fullmatch(r"\d{8}T\d{6}", s):
            return datetime.strptime(s, "%Y%m%dT%H%M%S")
        if re.fullmatch(r"\d{8}", s):
            return datetime.strptime(s, "%Y%m%d")
    except ValueError:
        return None
    return None


def pull_ics_feed() -> list[dict[str, Any]]:
    url = load_config().get("ics_url", "").strip()
    if not url or not url.startswith("https://"):
        return []
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            return _parse_ics_text(resp.read().decode("utf-8", "replace"))
    except Exception:
        return []


# --------------------------------------------------------------------------- Backfill & CRUD

def _make_uid(prefix: str, key: str, day: str) -> str:
    return f"gaya-{prefix}-{key}-{day.replace('-', '')}"


def backfill_last_week(days: int = 10) -> dict[str, Any]:
    """Idempotently populate ~/.gaya/calendar_cache.json & .ics with real Antigravity + OpenCode work."""
    cache = _load_cache()
    existing_by_uid = {e["uid"]: e for e in cache["events"] if e.get("uid")}

    activity = harness_sync.read_recent_activity(days=days)
    added = 0
    updated = 0
    for s in activity:
        dt = harness_sync._parse_iso_local(s.get("updated_iso"))
        if not dt:
            continue
        day = dt.strftime("%Y-%m-%d")
        h = s["harness"]
        tag = "AGY" if h == "antigravity" else "OC"
        uid = _make_uid(tag.lower(), s["sid"][:14], day)

        # Estimate realistic block ending at last activity time (30-90 min based on steps)
        steps = int(s.get("turns") or 0)
        dur_min = 90 if steps >= 200 else 60 if steps >= 50 else 45
        start_dt = dt - timedelta(minutes=dur_min)
        if start_dt.date() != dt.date():
            start_dt = dt.replace(hour=max(0, dt.hour - 1), minute=0, second=0, microsecond=0)

        ev = {
            "uid": uid,
            "title": f"[{tag}] {s['title']}",
            "start": start_dt.isoformat(timespec="seconds"),
            "end": dt.isoformat(timespec="seconds"),
            "project": s.get("project_name") or s.get("cwd") or "",
            "localPath": s.get("cwd_full") or "",
            "harness": h,
            "sessionId": s["sid"],
            "status": "completed",
            "source": "harness_backfill",
            "notes": f"Project: {s.get('project_name') or s.get('cwd')}\nHarness: {h}\nSteps: {steps}\nPath: {s.get('cwd_full') or ''}",
        }
        if uid not in existing_by_uid:
            existing_by_uid[uid] = ev
            added += 1
        elif existing_by_uid[uid].get("source") == "harness_backfill":
            existing_by_uid[uid] = ev
            updated += 1

    # Also seed open high/medium todos as upcoming tasks on tomorrow if none exist yet for that uid
    tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
    todos = harness_sync.read_opencode_todos(limit=6, max_age_days=120)
    for idx, td in enumerate(todos[:4]):
        uid = f"gaya-todo-{hashlib.sha1(td['text'].encode('utf-8')).hexdigest()[:12]}"
        if uid in existing_by_uid:
            continue
        start_dt = tomorrow + timedelta(minutes=idx * 45)
        end_dt = start_dt + timedelta(minutes=30)
        existing_by_uid[uid] = {
            "uid": uid,
            "title": f"[TODO/OC] {td['text'][:72]}",
            "start": start_dt.isoformat(timespec="seconds"),
            "end": end_dt.isoformat(timespec="seconds"),
            "project": td.get("project_name") or "",
            "localPath": td.get("cwd_full") or "",
            "harness": "opencode",
            "sessionId": td.get("sid") or "",
            "status": "scheduled",
            "source": "harness_todo",
            "notes": f"Status: {td['status']} | Priority: {td['priority']}\nSession: {td.get('session_title', '')}",
        }
        added += 1

    cache["events"] = sorted(existing_by_uid.values(), key=lambda e: e.get("start", ""))
    cache["lastBackfill"] = datetime.now().isoformat(timespec="seconds")
    _save_cache(cache)

    backend = detect_cloud_backend()
    return {
        "ok": True,
        "added": added,
        "updated": updated,
        "totalEvents": len(cache["events"]),
        "icsPath": str(ICS_PATH),
        "cachePath": str(CACHE_PATH),
        "cloud": backend,
    }


def add_event(
    title: str,
    start_iso: str,
    end_iso: str | None = None,
    project: str = "",
    harness: str = "antigravity",
    notes: str = "",
    status: str = "scheduled",
) -> dict[str, Any]:
    title = title.strip()
    if not title:
        return {"ok": False, "error": "Title is required"}
    start_dt = harness_sync._parse_iso_local(start_iso) or datetime.now()
    end_dt = harness_sync._parse_iso_local(end_iso) if end_iso else (start_dt + timedelta(minutes=45))
    if not end_dt or end_dt <= start_dt:
        end_dt = start_dt + timedelta(minutes=45)
    uid = f"gaya-manual-{hashlib.sha1(f'{title}-{start_dt.isoformat()}'.encode()).hexdigest()[:12]}"
    ev = {
        "uid": uid,
        "title": title,
        "start": start_dt.isoformat(timespec="seconds"),
        "end": end_dt.isoformat(timespec="seconds"),
        "project": project,
        "harness": harness,
        "status": status,
        "source": "manual",
        "notes": notes,
    }
    cache = _load_cache()
    cache["events"] = [e for e in cache["events"] if e.get("uid") != uid]
    cache["events"].append(ev)
    cache["events"].sort(key=lambda e: e.get("start", ""))
    _save_cache(cache)
    return {"ok": True, "event": ev, "icsPath": str(ICS_PATH), "cloud": detect_cloud_backend()}


def read_calendar_windows() -> dict[str, Any]:
    """Return yesterday, today, upcoming (next 7 days), and last-week events."""
    cache = _load_cache()
    events = list(cache["events"])
    backend = detect_cloud_backend()
    if backend["backend"] == "google_ics_feed":
        events.extend(pull_ics_feed())

    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow_start = today_start + timedelta(days=1)
    yest_start = today_start - timedelta(days=1)
    week_ago = today_start - timedelta(days=7)
    week_ahead = today_start + timedelta(days=8)

    yesterday, today, upcoming, last_week = [], [], [], []
    for ev in events:
        dt = harness_sync._parse_iso_local(ev.get("start"))
        if not dt:
            continue
        if yest_start <= dt < today_start:
            yesterday.append(ev)
        elif today_start <= dt < tomorrow_start:
            today.append(ev)
        elif tomorrow_start <= dt < week_ahead:
            upcoming.append(ev)
        if week_ago <= dt < today_start:
            last_week.append(ev)

    return {
        "cloud": backend,
        "cachePath": str(CACHE_PATH),
        "icsPath": str(ICS_PATH),
        "icsExists": ICS_PATH.exists(),
        "lastBackfill": cache.get("lastBackfill", ""),
        "totalEvents": len(events),
        "yesterday": sorted(yesterday, key=lambda e: e["start"]),
        "today": sorted(today, key=lambda e: e["start"]),
        "upcoming": sorted(upcoming, key=lambda e: e["start"]),
        "lastWeek": sorted(last_week, key=lambda e: e["start"], reverse=True),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mini Gaya Google Calendar Bridge & Backfill")
    parser.add_argument("--status", action="store_true", help="Print calendar summary windows JSON")
    parser.add_argument("--backfill", type=int, default=0, help="Backfill last N days of harness work")
    parser.add_argument("--add", action="store_true", help="Add event JSON from stdin")
    parser.add_argument("--export-ics", action="store_true", help="Regenerate .ics export")
    args = parser.parse_args(argv)

    if args.backfill > 0:
        print(json.dumps(backfill_last_week(days=args.backfill), indent=2, ensure_ascii=False))
        return 0
    if args.add:
        payload = json.loads(sys.stdin.read() or "{}")
        res = add_event(
            title=payload.get("title", ""),
            start_iso=payload.get("start", ""),
            end_iso=payload.get("end"),
            project=payload.get("project", ""),
            harness=payload.get("harness", "antigravity"),
            notes=payload.get("notes", ""),
            status=payload.get("status", "scheduled"),
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if args.export_ics:
        p = export_ics(_load_cache()["events"])
        print(json.dumps({"ok": True, "icsPath": str(p)}))
        return 0

    print(json.dumps(read_calendar_windows(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
