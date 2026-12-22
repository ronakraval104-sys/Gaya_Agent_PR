#!/usr/bin/env python3
"""Objective stats for bake-off outputs. Subjective scoring stays human/agent."""
import re, sys, glob, statistics, collections, pathlib

CLICHES = [
    "heart hammered", "frantic bird", "physical weight", "shame was", "like swallowing a star",
    "shiver down", "blood ran cold", "breath caught", "world dissolved", "white noise",
    "eyes widened", "jaw tightened", "clenched his fists", "cold as ice", "voice like gravel",
    "deafening", "time seemed to slow", "a single tear", "burning with determination",
    "couldn't help but", "let out a breath", "released a breath he didn't know",
]

def strip_header(t):
    if t.startswith("---"):
        parts = t.split("---", 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return t.strip()

def stats(path):
    raw = pathlib.Path(path).read_text(encoding="utf-8")
    prose = strip_header(raw)
    prose = re.sub(r"<!--.*?-->", "", prose, flags=re.S).strip()
    words = re.findall(r"[A-Za-z']+", prose)
    n = len(words)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose) if s.strip()]
    slens = [len(re.findall(r"[A-Za-z']+", s)) for s in sents] or [0]
    paras = [p for p in prose.split("\n\n") if p.strip()]
    plens = [len(re.findall(r"[A-Za-z']+", p)) for p in paras] or [0]
    quotes = re.findall(r'"[^"\n]{2,}"|“[^”\n]{2,}”', prose)
    qwords = sum(len(re.findall(r"[A-Za-z']+", q)) for q in quotes)
    advs = len([w for w in words if w.lower().endswith("ly") and len(w) > 4])
    uniq = len(set(w.lower() for w in words))
    # repeated 5-grams
    grams = collections.Counter(tuple(w.lower() for w in words[i:i+5]) for i in range(max(0, n-5)))
    repeats = [(" ".join(g), c) for g, c in grams.most_common(6) if c > 1]
    low = prose.lower()
    cliche_hits = [c for c in CLICHES if c in low]
    sensory = len(re.findall(r"\b(smell|scent|stench|taste|bitter|sweet|salty|sour|heat|scald|cold|freeze|ache|throb|sting|burn|whisper|rasp|creak|clatter|thud|echo|grit|dust|damp|iron|herb|ozone)\w*\b", low))
    return {
        "file": pathlib.Path(path).name,
        "words": n,
        "sentences": len(sents),
        "avg_sent_len": round(statistics.mean(slens), 1),
        "sent_sd": round(statistics.pstdev(slens), 1),
        "paragraphs": len(paras),
        "avg_para_words": round(statistics.mean(plens), 1),
        "dialogue_lines": len(quotes),
        "dialogue_word_pct": round(100 * qwords / max(1, n), 1),
        "adverb_pct": round(100 * advs / max(1, n), 1),
        "lexical_diversity": round(100 * uniq / max(1, n), 1),
        "sensory_per_1k": round(1000 * sensory / max(1, n), 1),
        "cliche_hits": len(cliche_hits),
        "cliches": cliche_hits,
        "top_5gram_repeats": repeats,
    }

def main():
    files = sys.argv[1:] or sorted(glob.glob("out/*_final.md")) + sorted(glob.glob("out/*.md"))
    seen = set()
    rows = []
    for f in files:
        if f in seen: continue
        seen.add(f)
        try: rows.append(stats(f))
        except Exception as e: print(f, "ERR", e)
    if not rows: return
    keys = ["words","sentences","avg_sent_len","sent_sd","paragraphs","avg_para_words",
            "dialogue_lines","dialogue_word_pct","adverb_pct","lexical_diversity",
            "sensory_per_1k","cliche_hits"]
    w = max(len(r["file"]) for r in rows) + 2
    print("file".ljust(w) + "".join(k[:11].rjust(13) for k in keys))
    for r in rows:
        print(r["file"].ljust(w) + "".join(str(r[k]).rjust(13) for k in keys))
    print()
    for r in rows:
        print(f"{r['file']}: cliches={r['cliches']}")
        print(f"{r['file']}: repeats={r['top_5gram_repeats']}")

if __name__ == "__main__":
    main()
