"""Daily brief + to-do checklist + calendar preview — unified for Antigravity & OpenCode.

Reads:
  Done      : Antigravity + OpenCode sessions active yesterday or earlier today,
              plus completed calendar entries and git commits in active repos.
  To do     : sessions waiting for your reply, OpenCode pending/in-progress todos,
              and scheduled Calendar tasks for today / upcoming 7 days.
  Calendar  : ~/.gaya/calendar_cache.json (+ Google Calendar plugin / iCal feed when connected).
"""
import json
import os
import re
import subprocess
import time
from datetime import datetime, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import calendar_sync
import harness_sync

HOME = os.path.expanduser("~")
GDIR = os.path.join(HOME, ".gaya")
JDIR = GDIR if os.path.exists(GDIR) else os.path.join(HOME, ".gaya")
TODO = os.path.join(JDIR, "todo.json")
REPOS = [
    r"d:\Ai_Tools\antigravity_ai",
    r"d:\Ai_Tools\Open_code\co-Writer",
]


def _window():
    """Yesterday 00:00 -> today 00:00 before noon, else today 00:00 -> now."""
    now = datetime.now()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if now.hour < 12:
        return today - timedelta(days=1), today, "yesterday"
    return today, now + timedelta(minutes=1), "earlier today"


def _git(repo, *args):
    if not os.path.isdir(os.path.join(repo, ".git")):
        return ""
    try:
        r = subprocess.run(
            ["git", "-C", repo, *args],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return r.stdout.strip()
    except Exception:
        return ""


def _fmt_ev_when(iso):
    dt = harness_sync._parse_iso_local(iso)
    if not dt:
        return ""
    today = datetime.now().date()
    if dt.date() == today:
        return "Today " + dt.strftime("%H:%M")
    if dt.date() == today + timedelta(days=1):
        return "Tomorrow " + dt.strftime("%H:%M")
    if dt.date() == today - timedelta(days=1):
        return "Yesterday " + dt.strftime("%H:%M")
    return dt.strftime("%a %d %b %H:%M")


def gather(sessions_now=(), include_yesterday_fallback=True):
    start, end, label = _window()
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yest_start = today_start - timedelta(days=1)

    done = []
    seen_titles = set()
    recent = harness_sync.read_sessions_between(start, end)
    # If morning/today is empty, also show yesterday so the user never sees a blank slate
    if not recent and include_yesterday_fallback and label != "yesterday":
        recent = harness_sync.read_sessions_between(yest_start, today_start)
        if recent:
            label = "yesterday"

    for s in recent[:6]:
        tag = "AGY" if s["harness"] == "antigravity" else "OC"
        t = s["title"]
        seen_titles.add(t.lower())
        proj = s.get("project_name") or s.get("cwd") or ""
        sub = f"[{tag}] {proj}" + (f" · {s['turns']} steps" if s.get("turns") else "")
        done.append((t, sub))

    # Pull completed calendar events in window
    cal = calendar_sync.read_calendar_windows()
    cal_done_pool = cal["yesterday"] if label == "yesterday" else cal["today"]
    for ev in cal_done_pool:
        if ev.get("status") != "completed":
            continue
        clean = re.sub(r"^\[(?:AGY|OC)\]\s*", "", ev.get("title", "")).strip()
        if clean.lower() in seen_titles:
            continue
        seen_titles.add(clean.lower())
        done.append((clean, _fmt_ev_when(ev.get("start", ""))))

    # Git commits in active repos
    for repo in REPOS:
        commits = [c for c in _git(repo, "log", "--since", start.isoformat(), "--until", end.isoformat(), "--pretty=%s").splitlines() if c]
        if commits:
            rname = os.path.basename(repo.rstrip("\\/"))
            done.append((f"{len(commits)} commit{'s' if len(commits) != 1 else ''} in {rname}", commits[0][:56]))

    # TO DO list: waiting sessions + today's scheduled calendar items + OpenCode open todos
    todo = []
    for r in sessions_now:
        if r.get("status") == "waiting":
            todo.append({
                "id": "reply:" + str(r.get("sid", r.get("id", ""))),
                "text": "Reply to \"%s\"" % str(r.get("title", "session"))[:44],
                "sid": r.get("sid", ""),
                "harness": r.get("harness", "antigravity"),
                "cwd_full": r.get("cwd_full", ""),
            })

    for ev in cal["today"]:
        if ev.get("status") == "scheduled":
            todo.append({
                "id": "cal:" + ev["uid"],
                "text": f"{ev['title']} ({_fmt_ev_when(ev['start'])})",
                "harness": ev.get("harness", "manual"),
                "sid": ev.get("sessionId", ""),
                "cwd_full": ev.get("localPath", ""),
            })

    for td in harness_sync.read_opencode_todos(limit=6, max_age_days=120):
        todo.append({
            "id": td["id"],
            "text": f"[OC] {td['text'][:62]}",
            "harness": "opencode",
            "sid": td.get("sid", ""),
            "cwd_full": td.get("cwd_full", ""),
        })

    # Upcoming 7 days (excluding today)
    upcoming = [
        {
            "uid": ev.get("uid", ""),
            "title": ev.get("title", ""),
            "when": _fmt_ev_when(ev.get("start", "")),
            "project": ev.get("project", ""),
            "harness": ev.get("harness", ""),
            "status": ev.get("status", "scheduled"),
        }
        for ev in cal["upcoming"][:6]
        if ev.get("status") == "scheduled"
    ]

    return {
        "label": label,
        "done": done[:8],
        "todo": todo[:8],
        "upcoming": upcoming,
        "yesterdayCount": len(cal["yesterday"]),
        "lastWeekCount": len(cal["lastWeek"]),
        "calendarCloud": cal["cloud"],
        "icsPath": cal["icsPath"],
    }


def load_ticks():
    try:
        d = json.load(open(TODO, encoding="utf-8"))
    except Exception:
        d = {}
    return d.get("ticks", {})


def tick(item_id, on):
    ticks = load_ticks()
    if on:
        ticks[item_id] = time.time()
    else:
        ticks.pop(item_id, None)
    cutoff = time.time() - 7 * 86400
    ticks = {k: v for k, v in ticks.items() if v > cutoff}
    os.makedirs(JDIR, exist_ok=True)
    json.dump({"ticks": ticks}, open(TODO, "w", encoding="utf-8"), indent=1)


class TodayView(QWidget):
    """Done list + tickable to-do list + upcoming Calendar events."""

    def __init__(self, on_jump=None, on_sync=None, compact=False):
        super().__init__()
        self.on_jump = on_jump
        self.on_sync = on_sync
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(5)
        self.compact = compact

    def fill(self, data):
        while self.lay.count():
            it = self.lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                while it.layout().count():
                    w = it.layout().takeAt(0).widget()
                    if w:
                        w.deleteLater()
        ticks = load_ticks()

        # Header + sync controls
        top_row = QHBoxLayout()
        h = QLabel("DONE %s" % data["label"].upper(), objectName="muted")
        h.setStyleSheet("letter-spacing: 1px; color:#8fd3ff;")
        top_row.addWidget(h, 1)
        if not self.compact:
            sync_b = QPushButton("↻ Sync Calendar")
            sync_b.setCursor(Qt.PointingHandCursor)
            sync_b.clicked.connect(self._sync_cal)
            top_row.addWidget(sync_b)
            ics_b = QPushButton("📅 .ics")
            ics_b.setToolTip("Open exported Google Calendar .ics file")
            ics_b.setCursor(Qt.PointingHandCursor)
            ics_b.clicked.connect(lambda: os.startfile(data["icsPath"]) if data.get("icsPath") and os.path.exists(data["icsPath"]) else None)
            top_row.addWidget(ics_b)
        self.lay.addLayout(top_row)

        if not data["done"]:
            self.lay.addWidget(QLabel("Nothing logged yet.", objectName="muted"))
        for title, sub in data["done"]:
            l = QLabel("✓  %s   <span style='color:#8c9098'>%s</span>"
                       % (title.replace("&", "&amp;").replace("<", "&lt;"), sub.replace("<", "&lt;")))
            l.setTextFormat(Qt.RichText)
            l.setWordWrap(True)
            self.lay.addWidget(l)

        h2 = QLabel("TO DO (TODAY & HARNESS BACKLOG)", objectName="muted")
        h2.setStyleSheet("letter-spacing: 1px; color:#ffb020; margin-top:6px;")
        self.lay.addWidget(h2)
        if not data["todo"]:
            self.lay.addWidget(QLabel("All clear, R0n.", objectName="muted"))
        for item in data["todo"]:
            row = QHBoxLayout()
            b = QPushButton(("☑  " if item["id"] in ticks else "☐  ") + item["text"])
            b.setCheckable(True)
            b.setChecked(item["id"] in ticks)
            b.setStyleSheet("text-align:left; padding:5px 10px;" +
                            ("color:#6a6e76; text-decoration: line-through;" if item["id"] in ticks else ""))
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda on, item=item, b=b: self._tick(item, b, on))
            row.addWidget(b, 1)
            if item.get("sid") and self.on_jump:
                j = QPushButton("Open")
                j.setCursor(Qt.PointingHandCursor)
                j.clicked.connect(lambda _=False, it=item: self.on_jump(it))
                row.addWidget(j)
            self.lay.addLayout(row)

        upcoming = data.get("upcoming") or []
        if upcoming and not self.compact:
            h3 = QLabel("NEXT 7 DAYS · CALENDAR", objectName="muted")
            h3.setStyleSheet("letter-spacing: 1px; color:#7ce38b; margin-top:6px;")
            self.lay.addWidget(h3)
            for ev in upcoming[:4]:
                lbl = QLabel("◷  %s   <span style='color:#8c9098'>%s</span>"
                             % (ev["title"].replace("&", "&amp;").replace("<", "&lt;"), ev["when"]))
                lbl.setTextFormat(Qt.RichText)
                self.lay.addWidget(lbl)

        cloud = data.get("calendarCloud") or {}
        if not self.compact:
            stat = QLabel(
                "Calendar: %s · %d events in last 7 days"
                % (cloud.get("label", "local mirror"), data.get("lastWeekCount", 0)),
                objectName="muted",
            )
            stat.setStyleSheet("color:#6f7782; font-size:8pt; margin-top:4px;")
            stat.setWordWrap(True)
            self.lay.addWidget(stat)

    def _sync_cal(self):
        try:
            calendar_sync.backfill_last_week(days=10)
            if self.on_sync:
                self.on_sync()
            else:
                self.fill(gather())
        except Exception:
            pass

    def _tick(self, item, b, on):
        tick(item["id"], on)
        b.setText(("☑  " if on else "☐  ") + item["text"])
        b.setStyleSheet("text-align:left; padding:5px 10px;" +
                        ("color:#6a6e76; text-decoration: line-through;" if on else ""))
