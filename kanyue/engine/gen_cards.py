"""Generate the pattern-card library.

Structure only. No published work is named, quoted or paraphrased — each card
describes a SHAPE, which is what makes the library both legal and compressible.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "data"
CARDS = ROOT / "story" / "patterns" / "cards"

# id, family, tags, use_when, body
DECK = [
    # ---------------------------------------------------------------- hook-open
    ("hook-failed-trial", "hook-open", ["underdog", "public-failure", "question"],
     "opening a serial; the hero's lack must be established inside 90 seconds",
     """Open on the failure, not the attempt. The listener needs one question they cannot
answer yet: why did this one fail?

Shape: crowd assembled → the act → the verdict spoken aloud by someone with authority →
the hero's hands, still warm from trying.

Do not explain the system in the first paragraph. Let the verdict do it.""", 105),

    ("hook-cold-open-action", "hook-open", ["momentum", "no-setup", "sensory"],
     "episode 2 onward; when the previous cliffhanger needs an immediate landing",
     """Start mid-motion with a body doing something. No establishing shot, no weather, no
summary of what happened last time.

Shape: verb → object → consequence → the first line of dialogue.

A listener joining cold must still understand the physical situation in one sentence. If
they need the previous episode, the open has failed.""", 95),

    ("hook-number", "hook-open", ["deadline", "stakes", "countdown"],
     "when the chapter has a clock and the clock is the tension",
     """Put a number in the first three lines and make the number unfair.

Shape: the number → what it counts → who set it → what happens at zero.

Numbers are free tension in audio: a listener can hold "eleven days" in their head for
ten minutes. They cannot hold a paragraph of world history.""", 92),

    ("hook-crowd-verdict", "hook-open", ["shame", "witnesses", "social"],
     "public humiliation beats; establishing a House's opinion of the hero",
     """Let the crowd say who the hero is before the hero speaks. Shame in audio is
loudest when it is other people's voices, not the narrator's adjectives.

Shape: two or three short lines of overheard judgement → the hero hears them → the hero
does not defend himself yet.

Withhold the defence. It is worth a later chapter.""", 88),

    ("hook-cheap-stakes", "hook-open", ["grounding", "object", "promise"],
     "opening an arc where the real stakes arrive later",
     """Open on something small and physical that will be expensive by the end: a chipped
blade, a debt of three marks, a borrowed coat.

Shape: the object is used casually → it is given a price → the price is already a problem.

A cheap object that gains value is a promise the listener can feel without being told
there is a plot.""", 90),

    ("hook-last-line-first", "hook-open", ["structure", "echo", "pacing", "tension"],
     "second drafts; when the chapter's ending is stronger than its opening",
     """If the last line is the best line, move its promise to the front and let the
chapter earn it.

Shape: a fragment of the ending, stripped of context → the chapter plays out → the full
line lands with different meaning.

The fragment must be true when first read and truer when repeated. If it only works once,
it is a trick, not a shape.""", 96),

    # ---------------------------------------------------------------- escalation
    ("escalation-cost-per-win", "escalation", ["cost", "progression", "pacing"],
     "middle of any arc; whenever the hero gains something",
     """Every gain must be paid on the page in the same chapter. Not later, not implied.

Shape: the win → the bill arrives → the hero pays something he cannot earn back.

Rotate what is paid: coin, then blood, then an ally's trust, then a truth about himself.
A hero who keeps paying coin is not escalating; he is shopping.""", 88),

    ("escalation-ally-to-antagonist", "escalation", ["betrayal", "relationships"],
     "when the cast feels static and everyone is still loyal in chapter six",
     """Promote one ally to antagonist per arc, and give the listener a reason to agree
with the ally.

Shape: the ally is right about something the hero cannot admit → the ally acts on it →
both are damaged.

A betrayer who was correct is remembered. A betrayer who was simply evil is furniture.""", 96),

    ("escalation-narrowing-room", "escalation", ["pressure", "space"],
     "chase, siege, trial or negotiation; when the hero can still walk away",
     """Shrink the available space each beat. Remove an exit, not a health bar.

Shape: four ways out → three → two → the last one is a door the hero must break.

Physical exits are legible in audio: a door, a wall, a river, a crowd. Abstract pressure
is not.""", 85),

    ("escalation-timer", "escalation", ["deadline", "tension"],
     "to stop a chapter from becoming a conversation",
     """Give the scene a deadline the characters can name and the narrator never repeats.

Shape: deadline set → one obstacle → the obstacle costs most of the remaining time → the
solution arrives late enough to hurt.

Name the deadline once. Repeating it each paragraph turns tension into nagging.""", 86),

    # ---------------------------------------------------------------- cliffhanger
    ("cliff-unanswered-question", "cliffhanger", ["retention", "question", "tension"],
     "default episode ending; the safest close that still forces a next play",
     """End on a question the listener can answer wrongly. Not a mystery — a decision.

Shape: a choice is offered → the hero's hand moves → cut before the outcome.

The listener finishes the gesture in their own head, which is why they press play again:
they want to be right, or to be shown they were wrong.""", 92),

    ("cliff-arrival", "cliffhanger", ["threat", "cut"],
     "ending an act on an incoming force",
     """Cut on arrival, never on approach. The door opens; do not describe who walks
through.

Shape: preparation → a sound at the boundary → one line of dialogue from the newcomer →
end.

Arrival works once per arc. Twice and the listener learns the trick and stops leaning
in.""", 84),

    ("cliff-betrayal-revealed-half", "cliffhanger", ["betrayal", "information"],
     "when the betrayal must land but the motive must stay",
     """Reveal the act, withhold the reason. The listener can see the knife and not the
hand that guided it.

Shape: proof of the act → the accused says nothing → a third party reacts in a way that
does not fit → end.

Withhold motive, never fact. A cliffhanger built on missing information feels like a
cheat; one built on missing explanation feels like a story.""", 97),

    ("cliff-cost-announced", "cliffhanger", ["sacrifice", "dread"],
     "ending an arc where the hero has just won something",
     """Let the price be announced by an enemy who is pleased. The win becomes a debt the
listener now expects.

Shape: victory → an antagonist says the number out loud → the hero understands before the
listener does → end on his face, not his thought.

Ending a win on dread is how a serial survives its own success.""", 92),

    # ---------------------------------------------------------------- char-intro
    ("intro-three-beats", "char-intro", ["introduction", "voice", "depth", "concrete"],
     "first appearance of any named character",
     """Three beats, in this order: what they are doing with their hands, what they want in
this room, and one line of speech that costs them something.

Shape: hands → want → speech.

Skip appearance entirely on first meeting. A listener builds a face from a voice and a
habit faster than from a description of a jaw.""", 90),

    ("intro-hands-first", "char-intro", ["audio", "concrete", "silence"],
     "when a character must be memorable in one paragraph",
     """Introduce by work, not by wardrobe. A person doing a task badly or well tells the
listener their whole relationship to the world.

Shape: a task → a mistake or a mastery → an object's reaction (a blade rings, glass
sweats, a rope holds).

Hands are sayable. Bone structure is not.""", 86),

    ("intro-contradiction", "char-intro", ["depth", "tension"],
     "secondary cast who must feel like they have a life outside the plot",
     """Give every secondary character one contradiction between their rank and their
habit.

Shape: the title → the habit that breaks it → the hero notices and says nothing.

The Warden who mends his own boots. The heir who feeds the dogs first. Contradiction is
characterisation that survives being summarised later.""", 88),

    # ---------------------------------------------------------------- conflict
    ("conflict-public-duel", "conflict", ["the-lists", "stakes", "witnesses"],
     "settling a dispute where the loser pays something real",
     """A duel needs a purse, a witness and a rule that can be broken. Without all three it
is a fight, not a scene.

Shape: the terms are spoken aloud → the first exchange reveals an asymmetry → someone
breaks a rule → the crowd's reaction decides the winner.

Let the crowd decide. It makes the outcome social, which is cheaper to narrate and
crueller to lose.""", 97),

    ("conflict-debt-called", "conflict", ["economy", "pressure"],
     "when a quiet chapter needs teeth",
     """Have someone call in a debt at the worst possible hour, for a small amount.

Shape: a normal morning → the creditor arrives → the sum is trivial and unpayable →
the price is not money.

Small debts are more frightening than large ones because the hero has no excuse.""", 92),

    ("conflict-auction", "conflict", ["masked-auction", "information"],
     "mid-arc; when the hero must obtain something without being seen",
     """An auction scene runs on who cannot afford to be recognised.

Shape: the lot is described by its effect, not its name → two bidders refuse to look at
each other → the price becomes a threat → the winner is the one who leaves first.

Masks make dialogue honest, because nobody can be held to it.""", 94),

    ("conflict-tribunal", "conflict", ["authority", "corrupt-judge"],
     "the Collegium trial; any scene where the hero is judged by people who owe someone",
     """A tribunal is won on procedure, not truth. Give the hero one fact and no standing.

Shape: the charge → the rule that makes the fact inadmissible → the hero breaks procedure
deliberately → the judge must choose between the rule and the room.

The room is the weapon. Judges fear witnesses more than they fear being wrong.""", 96),

    # ---------------------------------------------------------------- reveal
    ("reveal-timing-late", "reveal", ["secret", "pacing"],
     "any secret the hero is carrying",
     """Deliver the reveal one beat after the listener has already guessed it. Later reads
as withholding; earlier reads as noise.

Shape: the evidence is complete → the hero still says nothing → someone else says it →
the hero's body answers.

The gap between the listener's guess and the confirmation is where tension actually
lives.""", 90),

    ("reveal-witness-advantage", "reveal", ["power", "information"],
     "when the hero must win a scene he should lose",
     """Give the hero one piece of information nobody in the room knows he has, and let him
spend it as a threat instead of a weapon.

Shape: the antagonist presses → the hero says one true, small thing → the antagonist
recalculates → the hero leaves with less than he came for.

Spending information should cost the advantage. Otherwise it becomes a habit.""", 97),

    ("reveal-wrong-person", "reveal", ["identity", "mask"],
     "when a secret must survive the chapter",
     """Let the wrong person be exposed, and let the hero watch it happen.

Shape: the accusation → the wrong party's defence fails → the hero could speak and does
not → the cost of silence is named.

This is the cheapest way to make a secret feel heavy without spending it.""", 88),
]


def main():
    CARDS.mkdir(parents=True, exist_ok=True)
    index = []
    for cid, family, tags, use_when, body, cost in DECK:
        body = "\n".join(line.strip() for line in body.strip().splitlines())
        text = (
            "---\n"
            f"id: {cid}\n"
            f"family: {family}\n"
            f"tags: [{', '.join(tags)}]\n"
            f'use_when: "{use_when}"\n'
            f"cost_words: {cost}\n"
            "---\n\n"
            f"{body}\n"
        )
        (CARDS / f"{cid}.md").write_text(text, encoding="utf-8")
        index.append({"id": cid, "family": family, "tags": tags,
                      "cost_words": cost, "path": f"cards/{cid}.md"})

    # The index is NOT written here. rebuild_index.py owns it and derives from every
    # card on disk -- otherwise a second generator (gen_endings.py) gets orphaned and
    # its cards never become retrievable.
    import rebuild_index

    print(f"wrote {len(index)} cards; rebuilding index from disk")
    if rebuild_index.main() != 0:
        print("index rebuild reported problems -- cards are on disk but the index is stale")


if __name__ == "__main__":
    main()
