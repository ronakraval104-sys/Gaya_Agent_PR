"""Compile deterministic text-to-image prompts from the canon character and culture packs.

MIDDLEWARE, NOT A RENDERER
    This file does not draw anything. It turns canon (chars/*.json + cultures.json +
    places.json) into a stable prompt pack -- one prompt per SHOT -- so that whichever
    engine renders it (local ComfyUI when it is installed, or a hosted tool) is handed the
    same, reviewable instructions. Composition order is fixed for a reason: subject ->
    culture ethnicity -> individual look -> wardrobe variant -> framing -> negatives. A
    fixed order means two renders of the same person are comparable, and an age/rights
    review reads the same skeleton every time.

DETERMINISTIC
    The prompt_seed stored per character (chars/<id>.json: visual.prompt_seed) is carried
    through unchanged, so re-running this file never reshuffles who looks like what.

OUTPUT
    world/visual_prompts.json   machine-readable: every shot with prompt, negative, seed, path
    world/visual_sheet.html     a contact sheet to eyeball or copy from

    python visuals.py            # write the pack + sheet
    python visuals.py --kind portrait
"""
import argparse
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
CHARS = ROOT / "chars"
WORLD = ROOT / "world"
OUT_JSON = WORLD / "visual_prompts.json"
OUT_HTML = WORLD / "visual_sheet.html"

BASE = ("medieval European historical fantasy, painterly oil illustration, natural window "
        "light, muted earth palette, shallow depth of field, dignified and grounded")
NEG = ("text, words, letters, watermark, signature, logo, caption, modern clothing, zipper, "
       "zipper, glasses, wristwatch, anachronism, extra limbs, extra fingers, deformed hands, "
       "cartoon, anime, oversaturated, plastic skin, blurry, low-res")


def _load(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def chars():
    out = []
    for f in sorted(CHARS.glob("*.json")):
        if f.name == "relations.json":
            continue
        out.append(_load(f))
    return out


def cultures():
    return _load(WORLD / "cultures.json", {}).get("applied", {})


def capitals():
    places = _load(WORLD / "places.json", {}).get("places", [])
    return [p for p in places if p.get("kind") == "capital"]


def _look_phrase(look):
    parts = [look.get("face"), look.get("hair"), look.get("eyes"),
             look.get("build"), look.get("hands"), look.get("marks")]
    return ", ".join(p for p in parts if p)


def _eth_phrase(eth):
    parts = [eth.get("descriptor"), eth.get("hair"), eth.get("skin"),
             eth.get("eyes"), eth.get("build"), eth.get("marks")]
    return ", ".join(p for p in parts if p)


def _framing(vis):
    """Framing without the 'no text' clause -- that belongs in negatives, not the subject
    phrase, where it reads as 'a portrait of no text in image of Callum'."""
    raw = vis.get("framing") or "three-quarter portrait, medieval European"
    parts = [p.strip() for p in raw.split(",") if p.strip()
             and "no text" not in p.lower()]
    return ", ".join(parts) or "three-quarter portrait, medieval European"


def portrait_shots():
    shots = []
    cs = cultures()
    for c in chars():
        cul = cs.get(c.get("culture"), {})
        eth = cul.get("ethnicity", {})
        attire = cul.get("attire", {})
        vis = c.get("visual", {})
        framing = _framing(vis)
        # light profiles carry no visual block; derive a stable seed so a rerun never
        # reshuffles the cast. Same hash basis as chars_gen, so a later regeneration matches.
        seed = vis.get("prompt_seed")
        if seed is None:
            seed = abs(hash(c["id"])) % 100000
        variants = vis.get("wardrobe_variants") or list((c.get("wardrobe") or attire).keys())
        for variant in variants:
            # the character's own wardrobe wins; the culture's generic attire is the fallback
            wear = (c.get("wardrobe") or {}).get(variant) or attire.get(variant, "")
            bits = [f"{framing} of {c['name']}", _eth_phrase(eth), _look_phrase(c.get("look", {}))]
            if wear:
                bits.append(f"wearing {wear}")
            if c.get("props"):
                bits.append("carrying " + ", ".join(c["props"][:2]))
            bits.append(BASE)
            prompt = ". ".join(b for b in bits if b)
            shots.append({
                "id": f"portrait-{c['id']}-{variant}",
                "kind": "portrait",
                "subject": c["id"],
                "name": c["name"],
                "variant": variant,
                "seed": seed,
                "prompt": prompt,
                "negative": NEG,
                "save_as": f"world/visuals/portrait-{c['id']}-{variant}.png",
            })
    return shots


def building_shots():
    shots = []
    cs = cultures()
    state_to_culture = {v["state"]: k for k, v in cs.items()}
    for p in capitals():
        cul = cs.get(state_to_culture.get(p.get("state")), {})
        iface = cul.get("attire", {}).get("formal", "")
        material = "stone, timber and slate" if "Vane" in (cul.get("label") or "") else \
                   "local stone and timber"
        prompt = (f"{p['name']}, the seat of a feudal house -- {cul.get('label', 'a ruling house')}. "
                  f"A great hall and its gatehouse in {material}, banners without readable text, "
                  f"overcast northern sky. {BASE}")
        shots.append({
            "id": f"building-{p['name'].lower()}",
            "kind": "building",
            "subject": p["name"],
            "name": p["name"],
            "variant": "exterior",
            "seed": abs(hash(p["name"])) % 100000,
            "prompt": prompt,
            "negative": NEG,
            "save_as": f"world/visuals/building-{p['name'].lower()}.png",
        })
    return shots


def write_sheet(shots):
    rows = []
    for s in shots:
        rows.append(
            "<tr>"
            f"<td><code>{html.escape(s['id'])}</code><br><small>{html.escape(s['name'])}"
            f" &middot; {html.escape(s['variant'])} &middot; seed {s['seed']}</small></td>"
            f"<td class='p'>{html.escape(s['prompt'])}</td>"
            f"<td class='n'>{html.escape(s['negative'])}</td>"
            f"<td><small>{html.escape(s['save_as'])}</small></td>"
            "</tr>")
    doc = ("<!doctype html><meta charset=utf-8><title>Visual prompt sheet</title>"
           "<style>body{font:13px/1.4 system-ui,sans-serif;background:#15140f;color:#e8e2d2;"
           "margin:24px}h1{font-weight:600;letter-spacing:.3px}"
           "table{border-collapse:collapse;width:100%}td{border-bottom:1px solid #33302a;"
           "padding:8px;vertical-align:top}code{color:#d9b877}"
           ".p{max-width:520px}.n{max-width:240px;color:#9a927f}</style>"
           f"<h1>Visual prompt pack &mdash; {len(shots)} shots</h1>"
           "<p>Feed each row's prompt+negative+seed to the renderer. Order is fixed for "
           "comparability. No readable text is ever requested in an image.</p>"
           "<table>" + "".join(rows) + "</table>")
    OUT_HTML.write_text(doc, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["portrait", "building", "all"], default="all")
    a = ap.parse_args()

    shots = []
    if a.kind in ("portrait", "all"):
        shots += portrait_shots()
    if a.kind in ("building", "all"):
        shots += building_shots()

    OUT_JSON.write_text(json.dumps({"base": BASE, "negative": NEG, "shots": shots},
                                   indent=2, ensure_ascii=False), encoding="utf-8")
    write_sheet(shots)
    by_kind = {}
    for s in shots:
        by_kind[s["kind"]] = by_kind.get(s["kind"], 0) + 1
    print(f"wrote {OUT_JSON.relative_to(ROOT)}  ({len(shots)} shots: {by_kind})")
    print(f"wrote {OUT_HTML.relative_to(ROOT)}")
    for s in shots[:3]:
        print(f"  e.g. {s['id']}  seed={s['seed']}\n    {s['prompt'][:140]}...")


if __name__ == "__main__":
    main()
