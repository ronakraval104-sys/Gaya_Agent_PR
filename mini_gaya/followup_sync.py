#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Automated weekday follow-up scheduler for active projects & proposals.

Protocol:
  - Proposals / quotations : follow-up every 48 hours (next weekday if Sat/Sun)
  - Running projects       : follow-up every weekday (Mon-Fri)
  - User overrides         : ~/.gaya/followup_rules.json (interval_days / paused / type)
  - Conflict avoidance     : never overlaps existing busy events in calendar_cache.json
                             (or passed Google Calendar JSON via --busy-json)
  - Weekdays only          : Monday-Friday (10:00-18:30 local); Sat/Sun are OFF / Research only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import calendar_sync  # noqa: E402
import harness_sync  # noqa: E402

RULES_PATH = Path.home() / ".gaya" / "followup_rules.json"
PROPOSAL_KEYWORDS = ("quot", "proposal", "pitch", "bid", "estimate", "offer", "rfp", "tender", "pricing")
WORK_START = dtime(10, 0)
WORK_END = dtime(18, 30)
SLOT_MINUTES = 30


def _default_rules() -> dict[str, Any]:
    return {
        "defaults": {
            "proposal_interval_hours": 48,
            "running_interval_hours": 24,
            "weekdays_only": True,
            "weekend_policy": "off_or_research",
            "work_start": "10:00",
            "work_end": "18:30",
            "slot_minutes": 30,
            "active_lookback_hours": 48,
            "horizon_days": 7,
        },
        "projects": {},
    }


def load_rules() -> dict[str, Any]:
    if RULES_PATH.exists():
        try:
            data = json.loads(RULES_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                base = _default_rules()
                base["defaults"].update(data.get("defaults") or {})
                base["projects"] = data.get("projects") or {}
                return base
        except (OSError, ValueError):
            pass
    rules = _default_rules()
    save_rules(rules)
    return rules


def save_rules(rules: dict[str, Any]) -> None:
    RULES_PATH.parent.mkdir(parents=True, exist_ok=True)
    RULES_PATH.write_text(json.dumps(rules, indent=2, ensure_ascii=False), encoding="utf-8")


def classify_project(title: str, name: str) -> str:
    blob = f"{title} {name}".lower()
    return "proposal" if any(k in blob for k in PROPOSAL_KEYWORDS) else "running"


def discover_active_projects(lookback_hours: int = 48) -> list[dict[str, Any]]:
    now = datetime.now()
    cutoff = now - timedelta(hours=lookback_hours)
    recent = harness_sync.read_sessions_between(cutoff, now + timedelta(minutes=5))
    rules = load_rules()
    overrides = rules.get("projects") or {}

    by_name: dict[str, dict[str, Any]] = {}
    for s in recent:
        name = s.get("project_name") or s.get("cwd") or "Project"
        auto_kind = classify_project(s.get("title", ""), name)
        if name not in by_name:
            ov = overrides.get(name) or {}
            kind = ov.get("type") or auto_kind
            interval_h = int(
                ov.get("interval_hours")
                or (rules["defaults"]["proposal_interval_hours"] if kind == "proposal" else rules["defaults"]["running_interval_hours"])
            )
            by_name[name] = {
                "project": name,
                "harness": s["harness"],
                "localPath": s.get("cwd_full", ""),
                "lastTitle": s.get("title", ""),
                "lastActive": s.get("updated_iso", ""),
                "type": kind,
                "interval_hours": max(24, interval_h),
                "paused": bool(ov.get("paused", False)),
            }
        elif auto_kind == "proposal" and not (overrides.get(name) or {}).get("type"):
            by_name[name]["type"] = "proposal"
            by_name[name]["interval_hours"] = int(
                (overrides.get(name) or {}).get("interval_hours") or rules["defaults"]["proposal_interval_hours"]
            )

    # Persist newly discovered projects into followup_rules.json so user can easily adjust intervals
    changed = False
    for name, info in by_name.items():
        if name not in rules["projects"]:
            rules["projects"][name] = {
                "type": info["type"],
                "interval_hours": info["interval_hours"],
                "paused": False,
                "last_active": info["lastActive"],
                "harness": info["harness"],
                "note": "Increase interval_hours or set paused=true to reduce follow-ups.",
            }
            changed = True
        else:
            rules["projects"][name]["last_active"] = info["lastActive"]
            changed = True
    if changed:
        save_rules(rules)

    return sorted(by_name.values(), key=lambda p: (0 if p["type"] == "proposal" else 1, p["project"].lower()))


def _busy_intervals_from_events(events: list[dict[str, Any]]) -> list[tuple[datetime, datetime]]:
    out: list[tuple[datetime, datetime]] = []
    for ev in events:
        if ev.get("source") == "auto_followup":
            continue
        st_raw = ev.get("start")
        en_raw = ev.get("end")
        if isinstance(st_raw, dict):
            st_raw = st_raw.get("dateTime") or st_raw.get("date")
        if isinstance(en_raw, dict):
            en_raw = en_raw.get("dateTime") or en_raw.get("date")
        st = harness_sync._parse_iso_local(str(st_raw)[:19] if st_raw else "")
        en = harness_sync._parse_iso_local(str(en_raw)[:19] if en_raw else "")
        if st and en and en > st:
            out.append((st, en))
    return out


def _next_weekday(d: date) -> date:
    while d.weekday() >= 5:  # 5=Sat, 6=Sun
        d += timedelta(days=1)
    return d


def _find_free_slot(
    day: date,
    busy: list[tuple[datetime, datetime]],
    slot_minutes: int = SLOT_MINUTES,
    work_start: dtime = WORK_START,
    work_end: dtime = WORK_END,
) -> tuple[datetime, datetime] | None:
    cand = datetime.combine(day, work_start)
    limit = datetime.combine(day, work_end)
    step = timedelta(minutes=slot_minutes)
    while cand + step <= limit:
        end = cand + step
        if not any(cand < b_end and end > b_start for b_start, b_end in busy):
            return cand, end
        cand += timedelta(minutes=15)
    return None


def plan_followups(busy_events: list[dict[str, Any]] | None = None, start_date: date | None = None, horizon_days: int = 7) -> list[dict[str, Any]]:
    rules = load_rules()
    projects = [p for p in discover_active_projects(int(rules["defaults"]["active_lookback_hours"])) if not p["paused"]]

    cache = calendar_sync._load_cache()
    base_events = busy_events if busy_events is not None else cache.get("events", [])
    busy = _busy_intervals_from_events(base_events)

    first_day = _next_weekday(start_date or datetime.now().date())
    last_day = first_day + timedelta(days=horizon_days)

    planned: list[dict[str, Any]] = []
    for p in projects:
        step_days = max(1, round(p["interval_hours"] / 24))
        cur = first_day
        while cur <= last_day:
            if cur.weekday() >= 5:
                cur = _next_weekday(cur)
                if cur > last_day:
                    break
            slot = _find_free_slot(cur, busy, int(rules["defaults"]["slot_minutes"]))
            if slot is None:
                cur += timedelta(days=1)
                continue
            st, en = slot
            # Reserve this slot so subsequent projects never overlap it
            busy.append((st, en))
            tag = "PROPOSAL/48h" if p["type"] == "proposal" else "FOLLOW-UP"
            h_tag = "AGY" if p["harness"] == "antigravity" else "OC"
            title = f"[{tag}] {p['project']}"
            pname = p["project"]
            uid = f"gaya-fu-{hashlib.sha1(f'{pname}-{cur.isoformat()}'.encode()).hexdigest()[:12]}"
            planned.append({
                "uid": uid,
                "title": title,
                "start": st.isoformat(timespec="seconds"),
                "end": en.isoformat(timespec="seconds"),
                "project": p["project"],
                "localPath": p["localPath"],
                "harness": p["harness"],
                "status": "scheduled",
                "source": "auto_followup",
                "notes": (
                    f"Auto Follow-Up ({p['type']} · every {p['interval_hours']}h, Mon-Fri only)\n"
                    f"Harness: {h_tag} ({p['harness']})\n"
                    f"Last Session: {p['lastTitle']}\n"
                    f"Path: {p['localPath']}\n"
                    f"Adjust interval or pause in ~/.gaya/followup_rules.json"
                ),
            })
            cur += timedelta(days=step_days)
            if cur.weekday() >= 5:
                cur = _next_weekday(cur)
    return sorted(planned, key=lambda e: e["start"])


def apply_to_cache(planned: list[dict[str, Any]]) -> dict[str, Any]:
    cache = calendar_sync._load_cache()
    # Replace prior auto_followup entries cleanly so rescheduling never duplicates
    kept = [e for e in cache.get("events", []) if e.get("source") != "auto_followup"]
    cache["events"] = sorted(kept + planned, key=lambda e: e.get("start", ""))
    calendar_sync._save_cache(cache)
    return {"ok": True, "count": len(planned), "cachePath": str(calendar_sync.CACHE_PATH), "icsPath": str(calendar_sync.ICS_PATH)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Weekday conflict-free follow-up scheduler")
    parser.add_argument("--plan", action="store_true", help="Print planned follow-up events JSON")
    parser.add_argument("--apply", action="store_true", help="Write planned follow-ups to calendar_cache.json & .ics")
    parser.add_argument("--busy-json", type=str, default="", help="Path to Google Calendar events JSON for conflict checks")
    parser.add_argument("--days", type=int, default=7, help="Planning horizon in days")
    args = parser.parse_args()

    busy_events = None
    if args.busy_json:
        busy_events = json.loads(Path(args.busy_json).read_text(encoding="utf-8-sig"))

    planned = plan_followups(busy_events=busy_events, horizon_days=args.days)
    if args.apply:
        apply_to_cache(planned)
    print(json.dumps({"ok": True, "rulesPath": str(RULES_PATH), "count": len(planned), "events": planned}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
