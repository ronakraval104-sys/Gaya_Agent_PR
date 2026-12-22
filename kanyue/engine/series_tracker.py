#!/usr/bin/env python3
"""Kanyue Series Continuity Tracker for 500–3,000 episode audio novels & drama series.

Tracks every character's location, alive/dead status, faction, inventory, relationships,
knowledge (`true_at`), open promises with aging alerts, and arc rollups in a single
durable ledger: `data/series/world_state.json`.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
LEDGER_PATH = DATA / "series" / "world_state.json"
DEFAULT_ARC_SIZE = 50
STALE_PROMISE_EPS = 20


def load_ledger(path: Path = LEDGER_PATH) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "series": {
            "title": "Untitled Series",
            "profile": "audio_novel",
            "planned_episodes": 1000,
            "arc_size": DEFAULT_ARC_SIZE,
            "current_episode": 0,
            "current_day": 1,
        },
        "places": {},
        "characters": {},
        "promises": [],
        "events": [],
        "updated_at": "",
    }


def save_ledger(ledger: dict[str, Any], path: Path = LEDGER_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    ledger["updated_at"] = datetime.now().isoformat(timespec="seconds")
    path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def bootstrap_from_existing_world(path: Path = LEDGER_PATH) -> dict[str, Any]:
    """Seed the 3,000-episode world_state.json from existing co-Writer data/world + data/chars."""
    ledger = load_ledger(path)

    story_json = DATA / "story" / "story.json"
    if story_json.exists():
        s = json.loads(story_json.read_text(encoding="utf-8"))
        ledger["series"]["title"] = s.get("title") or ledger["series"]["title"]
        ledger["series"]["profile"] = "audio_novel"

    places_json = DATA / "world" / "places.json"
    if places_json.exists():
        raw_places = json.loads(places_json.read_text(encoding="utf-8"))
        items = raw_places if isinstance(raw_places, list) else raw_places.get("places", list(raw_places.values()))
        for pl in items:
            if not isinstance(pl, dict):
                continue
            pid = str(pl.get("id") or pl.get("slug") or pl.get("name") or "").strip()
            if not pid:
                continue
            ledger["places"][pid] = {
                "id": pid,
                "name": pl.get("name") or pid,
                "kind": pl.get("kind") or pl.get("type") or "settlement",
                "region": pl.get("region") or pl.get("culture") or "Core Realm",
                "x": pl.get("x", 0.5),
                "y": pl.get("y", 0.5),
                "summary": pl.get("summary") or pl.get("description") or "",
            }

    chars_dir = DATA / "chars"
    default_places = list(ledger["places"].keys())
    if chars_dir.exists():
        idx = 0
        for cf in sorted(chars_dir.glob("*.json")):
            try:
                ch = json.loads(cf.read_text(encoding="utf-8"))
            except Exception:
                continue
            cid = str(ch.get("id") or cf.stem)
            where = ch.get("location") or ch.get("where") or (default_places[idx % len(default_places)] if default_places else "unknown")
            ledger["characters"][cid] = {
                "id": cid,
                "name": ch.get("name") or cf.stem.replace("_", " ").title(),
                "role": ch.get("role") or "cast",
                "faction": ch.get("faction") or ch.get("culture") or "unaligned",
                "status": ch.get("status") or "alive",
                "location": where,
                "last_seen_ep": int(ch.get("last_seen_ep") or 1),
                "knowledge": list(ch.get("knows") or ch.get("knowledge") or [])[:12],
                "inventory": list(ch.get("inventory") or ch.get("items") or [])[:12],
                "relationships": ch.get("relationships") if isinstance(ch.get("relationships"), dict) else {},
                "summary": str(ch.get("summary") or ch.get("bio") or ch.get("description") or "")[:240],
            }
            idx += 1

    if not ledger["characters"] and default_places:
        ledger["characters"]["protagonist"] = {
            "id": "protagonist",
            "name": "Lead Protagonist",
            "role": "lead",
            "faction": "Core",
            "status": "alive",
            "location": default_places[0],
            "last_seen_ep": 1,
            "knowledge": [],
            "inventory": [],
            "relationships": {},
            "summary": "Primary POV character.",
        }

    save_ledger(ledger, path)
    return ledger


def audit_continuity(ledger: dict[str, Any]) -> dict[str, Any]:
    """Run hard continuity checks suitable for 500–3,000 episode series."""
    cur_ep = int(ledger.get("series", {}).get("current_episode", 0))
    arc_size = int(ledger.get("series", {}).get("arc_size", DEFAULT_ARC_SIZE))
    places = ledger.get("places", {})
    chars = ledger.get("characters", {})
    promises = ledger.get("promises", [])

    issues: list[dict[str, str]] = []
    by_location: dict[str, list[str]] = {}
    dead_count = 0

    for cid, c in chars.items():
        st = str(c.get("status", "alive")).lower()
        loc = str(c.get("location", "unknown"))
        if st == "dead":
            dead_count += 1
        by_location.setdefault(loc, []).append(c.get("name", cid))
        if loc != "unknown" and places and loc not in places:
            issues.append({"kind": "UNKNOWN_LOCATION", "detail": f"{c.get('name', cid)} stationed at undefined place '{loc}'"})
        last_ep = int(c.get("last_seen_ep", 0))
        if st == "alive" and cur_ep > 0 and (cur_ep - last_ep) > arc_size:
            issues.append({"kind": "FORGOTTEN_CHARACTER", "detail": f"{c.get('name', cid)} last appeared Ep {last_ep} ({cur_ep - last_ep} eps ago)"})

    stale_promises = []
    for pr in promises:
        if pr.get("resolved"):
            continue
        opened = int(pr.get("opened_ep", 0))
        age = max(0, cur_ep - opened)
        if age >= STALE_PROMISE_EPS:
            stale_promises.append({"id": pr.get("id"), "thread": pr.get("text", ""), "age_eps": age})
            issues.append({"kind": "STALE_PROMISE", "detail": f"Promise '{pr.get('text', '')[:60]}' unresolved for {age} episodes"})

    return {
        "series": ledger.get("series", {}),
        "total_places": len(places),
        "total_characters": len(chars),
        "alive_characters": len(chars) - dead_count,
        "dead_characters": dead_count,
        "open_promises": sum(1 for pr in promises if not pr.get("resolved")),
        "stale_promises": len(stale_promises),
        "current_arc": (cur_ep // max(1, arc_size)) + 1 if cur_ep > 0 else 1,
        "population_by_location": {k: len(v) for k, v in sorted(by_location.items())},
        "issues": issues,
        "ok": len(issues) == 0,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Kanyue 500–3,000 episode continuity ledger")
    ap.add_argument("cmd", choices=["bootstrap", "audit", "move", "promise"], nargs="?", default="audit")
    ap.add_argument("--char", help="Character ID")
    ap.add_argument("--to", help="Destination place ID")
    ap.add_argument("--ep", type=int, help="Episode number")
    ap.add_argument("--text", help="Promise text")
    args = ap.parse_args()

    if args.cmd == "bootstrap":
        ledger = bootstrap_from_existing_world()
        print(json.dumps(audit_continuity(ledger), indent=2))
    elif args.cmd == "move":
        ledger = load_ledger()
        if not args.char or args.char not in ledger["characters"]:
            raise SystemExit(f"Unknown character: {args.char}")
        if args.to and args.to not in ledger["places"]:
            raise SystemExit(f"Unknown place: {args.to}")
        old = ledger["characters"][args.char]["location"]
        ledger["characters"][args.char]["location"] = args.to
        if args.ep:
            ledger["characters"][args.char]["last_seen_ep"] = args.ep
            ledger["series"]["current_episode"] = max(ledger["series"]["current_episode"], args.ep)
        ledger["events"].append({"ep": args.ep or ledger["series"]["current_episode"], "type": "move", "char": args.char, "from": old, "to": args.to})
        save_ledger(ledger)
        print(json.dumps({"moved": args.char, "from": old, "to": args.to}, indent=2))
    elif args.cmd == "promise":
        ledger = load_ledger()
        pid = f"p-{len(ledger['promises']) + 1:04d}"
        ledger["promises"].append({"id": pid, "text": args.text or "Untitled thread", "opened_ep": args.ep or ledger["series"]["current_episode"], "resolved": False})
        save_ledger(ledger)
        print(json.dumps({"added_promise": pid}, indent=2))
    else:
        ledger = load_ledger()
        print(json.dumps(audit_continuity(ledger), indent=2))


if __name__ == "__main__":
    main()
