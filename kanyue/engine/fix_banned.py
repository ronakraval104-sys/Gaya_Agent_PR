import json
import pathlib

p = pathlib.Path("story_test/strategy.json")
s = json.loads(p.read_text(encoding="utf-8"))
drop = {"cool", "minute"}
s["banned_terms"] = [t for t in s["banned_terms"] if t.lower() not in drop]
s.setdefault("hard_rules", [])
s["hard_rules"].append(
    "cool and minute were removed from banned_terms: both are ordinary English "
    "(a cool stone, a minute later) and the gate was flagging legitimate prose."
)
p.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
print("banned now:", s["banned_terms"])
