"""Pacing and withholding cards, distilled from serial-comic and manga panel craft.

LICENCE DISCIPLINE
    Comics and manga are copyrighted. Nothing here quotes a panel, a caption or a line, and
    no plot is retold. What is recorded is the TECHNIQUE -- the rhythm a page uses to make a
    reader wait -- restated as an instruction a prose drafter can follow. A technique is not
    a text; the shape is the asset, and the shape is ours to write.

WHY PANEL CRAFT AT ALL
    A prose chapter has no panels, so the panel names are the wrong tool. But the underlying
    problem is identical: how do you make someone keep reading, and how do you make them
    wait for the thing they want. Manga solved that problem with brutal economy -- silence,
    negative space, the cut on motion, the reaction before the line. Those translate.

RETRIEVABILITY
    Every card carries `pacing`, which maps to the live rule r_no_shortcuts, plus at least
    one more live tag. rebuild_index reports orphans, so a dead tag cannot rot silently.

    python gen_cards_pacing.py      # writes cards, then rebuilds the index from disk
"""
import pathlib

CARDS = pathlib.Path(__file__).resolve().parent.parent / "data" / "story" / "patterns" / "cards"

# (id, family, tags, use_when, provenance, body)
DECK = [
    ("pac-silent-beat", "pacing",
     ["pacing", "concrete", "pressure"],
     "when the chapter must slow down right after a reversal so the blow can land",
     "Serial-comic panel rhythm, technique only; no text or art reproduced",
     """A beat runs with no dialogue and no interiority -- only bodies doing something.

Shape: the reversal lands -> the next paragraph is pure physical action, one person moving
through a room -> no one speaks, and the POV does not explain -> the silence is broken by
the first line of the following scene, not this one.

Fails when the silence is filled with reflection. The quiet is the point, not the thinking."""),

    ("pac-withhold-face", "pacing",
     ["pacing", "relationships", "information"],
     "when an emotional hit must be felt through someone else's reaction, not the victim's face",
     "Serial-comic reaction framing, technique only; no text or art reproduced",
     """The person who is hurt is never described. The reaction is read off a witness.

Shape: the wounding line is spoken -> cut to a third person in the room -> their body does
one small thing (a hand stops, a cup is set down too carefully) -> the victim's response is
left off the page entirely.

Fails when the POV narrates the victim's feeling. The withheld face is the mechanism."""),

    ("pac-decompression", "pacing",
     ["pacing", "concrete", "pressure"],
     "when one instant must feel enormous -- a duel, a decision, a door opening",
     "Serial-comic decompression, technique only; no text or art reproduced",
     """A single action is stretched across many small movements, and the stretching is the drama.

Shape: name the action (a blade clears the sheath) -> break it into five to seven distinct
micro-movements -> each micro-movement gets its own sentence -> time the last one to the
chapter's turn.

Fails when the dilation has nothing at stake. Slow time only pays off over a real threat."""),

    ("pac-splash-image", "pacing",
     ["pacing", "concrete", "audio"],
     "when a reveal needs a full stop before its consequences are allowed to move",
     "Serial-comic full-page reveal, technique only; no text or art reproduced",
     """One image is given a whole beat of stillness, then the scene cuts hard away.

Shape: the reveal is stated in one long, quiet sentence, no dialogue -> the following line
is short and concrete, a single detail of the image -> cut on the next paragraph to a
different place or time -> the consequence is shown, never explained.

Fails when the image is described for its own beauty. The stop must buy dread, not scenery."""),

    ("pac-cut-on-motion", "pacing",
     ["pacing", "pressure", "dread"],
     "when the cliffhanger must be a motion interrupted, not a question posed",
     "Serial-comic chapter-break on action, technique only; no text or art reproduced",
     """The unit ends mid-verb, and the next one begins after the motion has resolved.

Shape: the decisive movement begins -> the sentence ends before the movement completes ->
the next scene opens already past it, on its aftermath -> the gap is filled later, in
dialogue, by someone who saw.

Fails when the cut hides the outcome to cheat. The outcome must be real and already happened."""),

    ("pac-negative-space", "pacing",
     ["pacing", "dread", "information"],
     "when a death, a betrayal or a violence is too large to show directly",
     "Serial-comic negative space / off-panel event, technique only; no text or art reproduced",
     """The event is skipped. Only its traces are shown, and the traces are the scene.

Shape: the moment before is played in full -> the event is cut -> the next scene opens on
its physical residue (a knocked chair, a coat left, a door ajar) -> a witness names what
happened in one flat sentence.

Fails when the residue is explained before it is seen. Let the reader assemble it first."""),

    ("pac-anticipation-beat", "pacing",
     ["pacing", "pressure", "dread"],
     "when dread must be built before a confrontation the reader can already see coming",
     "Serial-comic establishing beat, technique only; no text or art reproduced",
     """A short, ordinary detail is placed just before the big beat, and its placement is the omen.

Shape: two sentences of mundane business (a lamp trimmed, a horse watered) -> one detail is
slightly wrong and left unremarked -> the confrontation begins -> the wrong detail pays off
inside it.

Fails when the omen is flagged. If the prose points at it, it stops being dread."""),

    ("pac-hold-the-answer", "pacing",
     ["pacing", "information", "pressure"],
     "when a reveal must be split across chapters without feeling like a cheat",
     "Serial-comic cliffhanger withholding, technique only; no text or art reproduced",
     """The question is asked and the answer is eaten by an interruption, not by evasion.

Shape: the question lands plainly -> before the answer, a mundane intrusion arrives (a
knock, a summons, a horse in the yard) -> the scene ends on the intrusion -> the asker's
frustration is shown, so the reader feels owed, not cheated.

Fails when the character simply refuses to answer. The interruption must be out of their hands."""),

    ("pac-reaction-first", "pacing",
     ["pacing", "social", "witnesses"],
     "when a line needs weight without a dialogue tag telling the reader how to feel",
     "Serial-comic reaction-before-speech, technique only; no text or art reproduced",
     """A listener's physical response is shown before the line that causes it is delivered.

Shape: the listener's body reacts (goes still, sets down a tool) -> only then the speaker's
words arrive -> the words are ordinary, which makes the reaction land -> no one explains
why it stung.

Fails when the reaction is described as an emotion. Show the body, not the feeling."""),

    ("pac-two-track-cut", "pacing",
     ["pacing", "pressure", "social"],
     "when two things must happen at once and the reader must feel the race between them",
     "Serial-comic cross-cutting, technique only; no text or art reproduced",
     """Two scenes alternate in short blocks, and each cut tightens the clock.

Shape: establish both places in one block each -> alternate every two to three paragraphs
-> each return to a place shows it further along and worse -> converge the tracks in the
same beat, so the collision is the chapter's turn.

Fails when the tracks never touch. The cut has to promise a meeting it then delivers."""),

    ("pac-silence-as-answer", "pacing",
     ["pacing", "relationships", "authority"],
     "when a refusal or a grief cannot be spoken and must be shown as a non-action",
     "Serial-comic silent reply, technique only; no text or art reproduced",
     """The question is asked, and the reply is a described silence, not a line.

Shape: the question is put directly -> the answer is a physical non-action, described in
detail (a hand stays flat on the table) -> a second party fills the silence with the wrong
words -> the asker understands and does not press.

Fails when the silence is interpreted for the reader. Let the body answer and stop."""),

    ("pac-callback-frame", "pacing",
     ["pacing", "cost", "obligation"],
     "when the chapter needs shape and its ending needs weight from its opening",
     "Serial-comic mirrored opening and closing image, technique only; no text or art reproduced",
     """The chapter opens and closes on the same concrete image, changed by what happened between.

Shape: open on a specific object or place, described plainly -> the chapter turns it -> the
final paragraph returns to it, and one detail is different because of the cost paid -> the
last line is that changed detail, not a summary.

Fails when the return is decorative. The change must be the price the chapter charged."""),
]


def main():
    CARDS.mkdir(parents=True, exist_ok=True)
    for cid, family, tags, use_when, prov, body in DECK:
        body = "\n".join(line.strip() for line in body.strip().splitlines())
        words = len(body.split())
        flag = "  WARN over 110w" if words > 110 else ""
        fm = "\n".join([
            "---",
            f"id: {cid}",
            f"family: {family}",
            f"tags: [{', '.join(tags)}]",
            f'use_when: "{use_when}"',
            f'provenance: "{prov}"',
            "cost_words: " + str(words),
            "---",
            "",
        ])
        (CARDS / f"{cid}.md").write_text(fm + body + "\n", encoding="utf-8")
        print(f"  {cid:26} {family:8} {words:3d}w{flag}")

    print(f"\nwrote {len(DECK)} pacing cards")
    import rebuild_index

    rebuild_index.main()


if __name__ == "__main__":
    main()
