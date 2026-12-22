"""The ending library -- twelve ways a chapter can stop.

Retention is a judged criterion on Pocket FM, and in a serial the only thing that
buys the next episode is the last line. So endings are the highest-leverage cards in
the library and they are authored, not extracted.

Every card is a SHAPE. No published work is named, quoted or paraphrased -- that is
what keeps the library legal and small enough to retrieve inside a 2,600-word pack.
Each card carries `fails_when`, because a mechanism without its failure condition is
just a tic.

    python gen_endings.py          # writes story/patterns/cards/end-*.md
    python rebuild_index.py        # derives index.json from every card on disk
"""
import pathlib

CARDS = pathlib.Path(__file__).resolve().parent.parent / "data" / "story" / "patterns" / "cards"

DECK = [
    ("end-cost-named",
     ["cliff", "cost", "dread", "audio"],
     "a win has to be paid for out loud, so the listener feels the ledger",
     """The last line names the price, and names it as a fact rather than a threat.

Shape: the win lands -> a beat of quiet -> one sentence that converts the win into a debt.

"You will not sleep for three nights," Rusk said. "That is the cheap part."

Fails when the cost was announced before the win: the line then repeats the chapter
instead of turning it."""),

    ("end-question-refused",
     ["cliff", "information", "tension"],
     "when the answer must wait and stalling has to feel like an action",
     """The hero is asked the one question the listener is asking, and refuses to answer.

Shape: the question -> three beats of him not answering -> the refusal played as a
physical act (a door closed, a cup filled), never as blank silence on the page.

The refusal must cost something: a trust, a chance, an ally's patience.

Fails when the refusal is coy. A refusal has to be a decision the listener can
already reason about."""),

    ("end-appointment",
     ["cliff", "deadline", "momentum"],
     "chapters that need a floor under the next episode",
     """A time and a place are fixed before the chapter ends, and neither can be avoided.

Shape: the bargain struck -> the hour named -> the hero's answer given as preparation,
not as a word.

"Dawn, at the trial stone. Bring the cup."

Fails when the appointment is escapable: if he could simply not go, it is a
suggestion, not a cliff."""),

    ("end-image-contradicts",
     ["cliff", "irony", "image"],
     "when the meaning should arrive without any character stating it",
     """The final image contradicts the sentence just before it, and the contradiction is
never explained.

Shape: someone says the reassuring thing -> the last line shows the object or situation
that proves otherwise.

"It will hold," he said. Behind him, the mortar ran.

Fails when the narrator explains the irony; the listener has to do that work, and that
work is what makes them stay."""),

    ("end-witness-reacts",
     ["cliff", "witnesses", "social"],
     "public chapters, especially after a humiliation",
     """Cut away from the hero to somebody watching.

Shape: the event -> the hero's own reaction withheld -> one witness's reaction given in
physical detail and no explanation.

A steward sets down a tray he was carrying. The Elder's hand stops mid-gesture.

Fails when the witness is a stranger. A reaction only matters from someone with
something to lose."""),

    ("end-door-opens",
     ["cliff", "arrival", "escalation"],
     "escalation, when the next chapter opens with a new force",
     """Someone arrives who changes the arithmetic, and the chapter ends on their first
action rather than their name.

Shape: ordinary business -> a step or a knock at the threshold -> one physical action by
the newcomer -> stop.

Fails when the arrival costs nothing. An arrival with no price attached is a cameo."""),

    ("end-promise-broken",
     ["cliff", "character", "shame"],
     "when the hero's word has to become worthless, on the page",
     """The hero breaks a promise aloud, in front of the person it was made to.

Shape: the promise recalled in one clause -> the situation that forbids keeping it -> the
breaking, in his own words.

"I said I would come back for you," Callum said. "I am not coming back."

Fails when the plot forced the break so completely that he had no choice. Then it is not
a broken promise, it is weather."""),

    ("end-wrong-person-hears",
     ["cliff", "information", "betrayal"],
     "when a secret has to move without the hero knowing it moved",
     """The chapter ends with a secret landing in an ear that will use it.

Shape: the hero says the thing in confidence -> one clause of the listener's stillness ->
the reveal that the listener was not who they seemed.

Fails when the eavesdropper is random. It has to be someone whose interests the listener
already has reason to serve."""),

    ("end-object-misplaced",
     ["cliff", "mystery", "concrete"],
     "quiet chapters that still need a hook",
     """An object is where it cannot be, and nobody comments on it.

Shape: the object is established early in its normal place -> the final beat puts it
somewhere impossible -> the hero notices, and the chapter stops on the noticing.

The cup on the wrong side of the door. The harness oiled, though nobody has touched it.

Fails when the narrator names the implication. The object has to be allowed to be an
object first."""),

    ("end-count-wrong",
     ["cliff", "information", "character"],
     "chapters whose hero is a counter, a measurer, a craftsman",
     """The hero finishes a count and the total is wrong, and the chapter ends before he does
anything about it.

Shape: the count is established as his habit -> he completes it -> one beat of stillness ->
the number, wrong.

Forty-one witnesses. He had counted forty-two on the stairs.

Fails when the discrepancy is explained in the same beat. The dread is the interval, not
the answer."""),

    ("end-agrees-too-fast",
     ["cliff", "threat", "reversal"],
     "when the antagonist must become frightening without doing anything",
     """The rival concedes instantly and completely, and the concession is the threat.

Shape: the demand is made in public -> the expected resistance does not come -> the rival
grants it and adds one small condition that costs everything.

Fails when the concession is sincere and the story treats it as a win. The listener has
to feel the trap before the hero does."""),

    ("end-silence-after-name",
     ["cliff", "social", "shame"],
     "when a name carries weight the hero does not yet understand",
     """A name is spoken aloud and the room answers with nothing.

Shape: someone says the name -> the expected response does not come -> the chapter ends
inside that absence, on one physical detail from the hero.

Nobody moved. The chalk dust settled on his knuckles.

Fails when the narrator explains why the name matters. The silence is only frightening
while it is unexplained."""),
]


def main():
    CARDS.mkdir(parents=True, exist_ok=True)
    written = 0
    for cid, tags, use_when, body in DECK:
        body = body.strip()
        words = len(body.split())
        if words > 130:
            print(f"  WARN {cid}: {words} words -- over the 130 budget for one card")
        fm = "\n".join([
            "---",
            f"id: {cid}",
            "family: ending",
            f"tags: [{', '.join(tags)}]",
            f'use_when: "{use_when}"',
            f"cost_words: {words}",
            "---",
            "",
        ])
        p = CARDS / f"{cid}.md"
        p.write_text(fm + body + "\n", encoding="utf-8")
        written += 1
        print(f"  {cid:26} {words:3d}w  {use_when[:52]}")
    print(f"\nwrote {written} ending cards -> {CARDS}")


if __name__ == "__main__":
    main()
