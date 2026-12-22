"""Argument cards from European and Asian public-domain literature.

The four strategy books gave mechanism FAMILIES (vow, leverage, position, power). These
sources give something the strategy books cannot: what it FEELS like to be trapped by
law, custom, prophecy or household arithmetic. That is the texture of a feudal chapter.

LICENCE DISCIPLINE
    Every source below is public domain. No passage is quoted, no plot is retold. Each
    entry records the mechanism, the shape and the failure condition -- the seventh
    question of the protocol -- so a rights question has a straight answer: these are
    observations, and the observation is the asset.

    Comics and manga are NOT in this file. They are copyrighted, and the honest use of
    them is technique-only, which is what gen_cards_pacing.py does.

RETRIEVABILITY
    A card whose tags nothing in story_engine.select_cards maps to can never be selected.
    Every card here carries at least one tag from the live rule map, and rebuild_index
    reports orphans so this cannot rot silently.

    python gen_cards_world.py      # writes cards, then rebuilds the index from disk
"""
import pathlib

CARDS = pathlib.Path(__file__).resolve().parent.parent / "data" / "story" / "patterns" / "cards"

# (id, family, tags, use_when, provenance, body)
DECK = [
    # ======================= EUROPEAN: EPIC AND SAGA =======================
    ("eur-delay-at-the-door", "passage",
     ["pacing", "pressure", "deadline", "frustration"],
     "when the goal is visible and cannot be reached this chapter",
     "The Odyssey, Homer, 8th c. BCE; public domain",
     """The destination is in sight, and custom forbids arriving.

Shape: the walls are shown close -> a host's obligation is invoked, politely -> the hero
must spend time he does not have -> the spending is shown in a concrete courtesy.

Fails when the obstacle is arbitrary. The rule has to be one the hero would also enforce."""),

    ("eur-false-name", "passage",
     ["identity", "mystery", "cost", "information"],
     "when a lie told to escape must be paid for later",
     "The Odyssey, the name given in the cave; Homer; public domain",
     """The hero gives a false name to a stranger, and it costs him at a distance.

Shape: the false name is offered lightly -> it is accepted and repeated -> later a curse,
a contract or a summons arrives addressed to the false name -> he must answer to it.

Fails when the alias is never used against him. An alias is a debt, not a joke."""),

    ("eur-crew-wont-obey", "passage",
     ["authority", "cost", "pressure", "relationships"],
     "when the hero's own people cause the disaster",
     "The Odyssey, the bag and the cattle; Homer; public domain",
     """His people disobey while he sleeps, and the cost lands on everyone.

Shape: the order is given and doubted -> he sleeps, exhausted -> the doubt is acted on off
the page -> the consequence arrives as weather or loss, not as argument.

Fails when the disobedience is mutiny with a grievance. It has to be ordinary impatience."""),

    ("eur-hall-boast", "passage",
     ["witnesses", "stakes", "public-failure", "pride"],
     "when a public boast has to become a contract",
     "Beowulf, Old English epic, c. 1000; public domain",
     """A boast is made in a hall, before witnesses, and the price is named with it.

Shape: the hall, the mead, the listeners -> the boast with a specific number -> the
queen's or elder's reply, which converts it into an obligation -> the silence when the
feast ends.

Fails when nobody remembers the boast. The witnesses are the mechanism."""),

    ("eur-bare-hand-victory", "passage",
     ["concrete", "tension", "cleverness", "stakes"],
     "when the fight must be won by refusing the expected method",
     "Beowulf, the grip; public domain",
     """The fight is won by discarding the weapon everyone agrees is required.

Shape: the weapon is established as the answer -> it fails against this enemy -> the hero
takes hold with his hands, which costs him -> a witness must be present to describe it.

Fails when the hero simply has more strength. The point is the method, not the muscle."""),

    ("eur-settlement-that-feeds", "passage",
     ["authority", "betrayal", "legal", "pressure"],
     "when a legal truce must make the feud worse",
     "Njal's Saga, Icelandic saga, 13th c.; public domain",
     """A settlement is agreed, paid and recorded, and the feud continues anyway.

Shape: the terms are read aloud -> the payment is made in public -> a technicality is
noticed by one party -> the technicality is used, correctly, to reopen the matter.

Fails when the party acts in bad faith obviously. The cruelty is that the law is on their
side."""),

    ("eur-house-becomes-battlefield", "passage",
     ["concrete", "pressure", "cost", "sacrifice"],
     "when the hero must defend where he lives",
     "Njal's Saga, the burning; public domain",
     """The home becomes the field, and defending it means choosing who is inside.

Shape: the approach is seen early -> the household is counted -> the hero makes one
decision about the threshold -> the fire does the rest, off the page, described only by
sound and heat.

Fails when the hero escapes cleverly. The cost has to be a person or a place."""),

    ("eur-burial-refused", "passage",
     ["authority", "obligation", "cost", "public-failure"],
     "when duty to the dead must override the ruler",
     "Antigone, Sophocles, 5th c. BCE; public domain",
     """A ruler forbids an obligation, and the hero performs it knowing the sentence.

Shape: the decree is read -> the obligation is stated in one plain sentence -> a confidant
offers a safe alternative -> the hero refuses it, and names the penalty she expects.

Fails when the hero is defiant without arithmetic. She has already priced it."""),

    ("eur-sibling-refuses", "passage",
     ["relationships", "coward", "depth", "shame"],
     "when the moral centre of the chapter is a refusal to help",
     "Antigone, the sister's answer; Sophocles; public domain",
     """One person refuses to help, and their reasoning is sound and unanswerable.

Shape: the request -> the refusal, argued on consequence -> the requester's contempt ->
the refuser left alone with the household accounts.

Fails when the refuser is a villain. They must be the reader's own cowardice."""),

    ("eur-question-not-stopped", "passage",
     ["information", "mystery", "tension", "authority"],
     "when the hero must demand the answer he will regret",
     "Oedipus Rex, Sophocles, 5th c. BCE; public domain",
     """The hero keeps asking after being warned, and the asking is the action.

Shape: the first answer is partial -> a witness begs him to stop -> he applies his
authority as a tool -> the answer arrives from a third person, not the one who warned.

Fails when the truth is withheld by plot convenience. Every informant must have a reason
to speak or to refuse."""),

    ("eur-help-at-a-price", "passage",
     ["betrayal", "cost", "relationships", "cleverness"],
     "when help is given by someone who intends to be paid strangely",
     "Medea, Euripides, 5th c. BCE; public domain",
     """Help is offered freely to a stranger, and the price is chosen by the helper.

Shape: the stranger is desperate -> the helper's terms sound modest -> the terms are
performed literally -> the literal performance is unbearable.

Fails when the price is cruelty for its own sake. It must be the letter of an agreement."""),

    ("eur-play-within", "passage",
     ["information", "witnesses", "tension", "social"],
     "when a suspicion has to be tested in public without an accusation",
     "Hamlet, the performance; Shakespeare; public domain",
     """A public performance is staged to watch one person's face.

Shape: the suspicion is stated to one ally -> the performance is arranged as an
entertainment, with an audience as cover -> the play mirrors the suspected act -> the
reaction is caught by the wrong witness first.

Fails when the suspect reacts obviously and is not warned by anyone."""),

    ("eur-prophecy-hinged", "passage",
     ["mystery", "promise", "tension", "authority"],
     "when a prediction must be true and ruinous",
     "Macbeth, the prophecies; Shakespeare; public domain",
     """A prediction is literal, reassuring, and lethal because of what it excludes.

Shape: the promise is made with a condition -> the hero acts on the plain reading -> he
removes every threat except the one the wording allowed -> the wording is shown to have
been exact all along.

Fails when the prophecy is vague. Precision is the weapon."""),

    ("eur-guest-right", "passage",
     ["social", "betrayal", "pressure", "concrete"],
     "when hospitality itself is the vulnerability",
     "Macbeth, the guest under the roof; Shakespeare; public domain",
     """The duty owed to a guest becomes the hole in the defence.

Shape: the guest is received with ceremony -> the household's rules of safety are
explained by a servant -> one rule is what makes the attack possible -> the ceremony is
performed anyway.

Fails when the breach is by an outsider. It has to be the host's own rule."""),

    ("eur-charm-at-worst-moment", "passage",
     ["social", "threat", "witnesses", "tension"],
     "when a character must be charming at the moment of maximum offence",
     "Richard III, the wooing over the coffin; Shakespeare; public domain",
     """Charm is deployed at the exact moment it should be impossible, in front of witnesses.

Shape: the offence is fresh and public -> he approaches the offended party with courtesy
-> he offers a reason that flatters them -> a bystander's disbelief is the scene's clock.

Fails when the charm works completely. One person must remain unconvinced."""),

    ("eur-crown-refused", "passage",
     ["authority", "witnesses", "social", "tension"],
     "when an offer must be refused to test the room",
     "Julius Caesar, the offered crown; Shakespeare; public domain",
     """A thing is offered in public and refused in public, and the refusal is the campaign.

Shape: the offer is made three times, each louder -> the refusal is performed for the
crowd, not the offerer -> the crowd's response is read and misread by both sides.

Fails when the refusal is sincere. The mechanism needs performance."""),

    ("eur-rearguard-sacrifice", "passage",
     ["sacrifice", "cost", "stakes", "pacing"],
     "when a small force must be spent so a message can travel",
     "The Song of Roland, 12th c.; public domain",
     """The rear guard is committed, and the commitment is the message.

Shape: the decision is made by someone who will not fight -> the force is named, with
names -> the fight is shown briefly and out of order -> the message arrives before the
outcome does.

Fails when the sacrifice is anonymous. Two of the names must have been met."""),

    ("eur-horn-too-late", "passage",
     ["pride", "deadline", "cost", "public-failure"],
     "when pride postpones the call for help past usefulness",
     "The Song of Roland, the horn; public domain",
     """Help is available and is not called for until it cannot arrive in time.

Shape: the means of calling is offered -> a companion argues for it, twice -> the hero
refuses for honour -> he calls when he judges it honourable enough, and the timing is
wrong by one scene.

Fails when the delay is stupidity. His honour has to be defensible at the time."""),

    ("eur-mask-sustained", "passage",
     ["identity", "social", "mystery", "pressure"],
     "when a false identity must be maintained by good manners",
     "The Faerie Queene, Spenser, 1590; public domain",
     """A false identity survives only because everyone owes it courtesy.

Shape: the disguise is assumed -> a test that would expose it is deflected by protocol ->
a person who suspects is silenced by rank -> one small physical habit is noticed and
filed away.

Fails when the disguise is maintained by luck. Manners must do the work."""),

    ("eur-contract-term", "passage",
     ["promise", "cost", "mystery", "dread"],
     "when a bargain's wording must be exactly fatal",
     "Doctor Faustus, Marlowe, 1592; public domain",
     """A bargain is struck with a term that is plain, exact, and read past.

Shape: the term is spoken clearly and casually -> the benefits are shown for several
scenes -> a clerk-like character re-reads it aloud -> everyone hears it and nobody stops.

Fails when the term is hidden. The victim must have heard it."""),

    ("eur-staged-temptation", "passage",
     ["betrayal", "relationships", "social", "tension"],
     "when a suspicion must be tested by staging the thing feared",
     "The Decameron, Boccaccio, 14th c.; public domain",
     """The suspicious party stages the betrayal to prove it cannot happen, and the staging
creates it.

Shape: the plan is explained with confidence -> the innocent party is placed in the
situation -> the situation behaves like a real one -> the observer sees exactly what they
arranged to see.

Fails when the trick is discovered early. The trap needs time to work."""),

    ("eur-third-wish-literal", "passage",
     ["promise", "humour", "cost", "concrete"],
     "when a granted thing must be used literally",
     "Grimm's household tales, 1812; public domain",
     """A granted thing is spent on the smallest possible want, and the spending is final.

Shape: the grant is established with a limit -> the small want is spoken in temper -> it
is granted exactly -> the good use of the grant is now impossible.

Fails when the wisher is greedy. Petty temper is funnier and worse."""),

    # ======================= ASIAN: CHRONICLE AND COURT =======================
    ("asi-oath-in-the-garden", "passage",
     ["obligation", "promise", "witnesses", "relationships"],
     "when a bond must outlive the reason for it",
     "Romance of the Three Kingdoms, 14th c.; public domain (Brewitt-Taylor, 1925)",
     """Three parties swear a bond publicly, and the bond keeps operating after its logic dies.

Shape: the bond is sworn with specifics -> its purpose is achieved -> a later scene shows
one party invoking the bond against his own interest -> the others are bound by it too.

Fails when the oath is vague. The specifics are the cage."""),

    ("asi-empty-fort", "passage",
     ["mystery", "threat", "information", "pacing"],
     "when a defence must be made of appearance only",
     "Romance of the Three Kingdoms, the opened gate; 14th c.; public domain",
     """A gate is opened and music played, and the enemy's own caution supplies the army.

Shape: the weakness is total and shown to the reader -> a calm performance is staged ->
the enemy's scouts report a contradiction -> the enemy withdraws, and his reason is stated
in council, not on the field.

Fails when the enemy is stupid. His retreat must be the prudent choice."""),

    ("asi-straw-arrows", "passage",
     ["cleverness", "information", "concrete", "pacing"],
     "when an asset must be taken from the enemy without a fight",
     "Romance of the Three Kingdoms, borrowed arrows; 14th c.; public domain",
     """A shortage is solved by making the enemy supply the material.

Shape: the shortage is counted -> the plan is explained to one doubter -> the operation is
a feint in bad conditions -> the enemy's own defence fills the hero's boats.

Fails when the hero is merely lucky. The enemy must be acting correctly."""),

    ("asi-seven-releases", "passage",
     ["authority", "relationships", "cost", "mercy"],
     "when a rival must be beaten into loyalty rather than defeat",
     "Romance of the Three Kingdoms, the released captain; 14th c.; public domain",
     """A captured rival is released, repeatedly, until the loyalty is real.

Shape: the first capture and release -> the rival returns to fight, correctly -> the
second release costs something visible -> the third time, the rival chooses, and the
choosing is shown as arithmetic as well as feeling.

Fails when the releases are free. Each must cost men or time."""),

    ("asi-forced-complicity", "passage",
     ["betrayal", "pressure", "shame", "stakes"],
     "when a man must be made unable to go home",
     "Water Margin, the framed captain; 14th c.; public domain",
     """A recruit is made complicit in a crime so that returning is impossible.

Shape: the man refuses an offer -> a small, plausible compromise is arranged -> the
compromise is made to look like the crime -> his own household is shown the evidence
before he can explain.

Fails when the frame is clumsy. He must be unable to disprove it."""),

    ("asi-bribe-refused-loudly", "passage",
     ["corrupt-judge", "social", "witnesses", "betrayal"],
     "when a refusal must be performed for an audience",
     "Water Margin, the honest clerk; 14th c.; public domain",
     """A bribe is refused in public and taken in private, and the two acts are both shown.

Shape: the public refusal, loud, with dignity -> a private meeting in an ordinary place ->
the same money, renamed -> the case is decided by procedure that looks clean.

Fails when the official is simply corrupt from the start. The performance is the point."""),

    ("asi-test-disguised-as-enemy", "passage",
     ["mystery", "pacing", "authority", "tension"],
     "when the obstacle must be a test of resolve, not of strength",
     "Journey to the West, 16th c.; public domain",
     """The obstacle is staged by the hero's own side to test whether he will continue.

Shape: the obstacle behaves like an enemy -> it never quite kills -> a detail is wrong
(the same face, the same courtesy) -> the reveal comes after the hero has passed, and
costs him a piece of trust.

Fails when the test is announced. The hero must not know."""),

    ("asi-strong-ally-constrained", "passage",
     ["authority", "relationships", "threat", "pressure"],
     "when the most powerful ally must be kept on a leash",
     "Journey to the West, the bound disciple; 16th c.; public domain",
     """The strongest ally is bound by an external rule that only one person can invoke.

Shape: the ally's power is shown once -> the rule is shown as a physical object or phrase
-> the ally tests it and is corrected -> the holder of the rule is present but weak, and
that imbalance is the tension.

Fails when the ally is loyal by temperament. The leash is what makes him safe."""),

    ("asi-losing-lord-loyalty", "passage",
     ["obligation", "relationships", "cost", "sacrifice"],
     "when loyalty must be kept to a lord who cannot win",
     "Romance of the Three Kingdoms, the sealed pass; 14th c.; public domain",
     """An ally serves a doomed lord out of bookkeeping, not sentiment, and says so.

Shape: the hopeless position is laid out by a third party -> the ally states what he owes
and to whom, in plain accounting -> he acts against his interest -> the cost is immediate
and personal.

Fails when the loyalty is mystical. It has to be a debt he can compute."""),

    ("asi-ledger-of-ruin", "passage",
     ["economy", "concrete", "cost", "pacing"],
     "when a decline must be shown in numbers nobody reads",
     "Dream of the Red Chamber, 18th c.; public domain",
     """The ruin is visible in an account book that everyone treats as beneath them.

Shape: a clerk's total is presented -> a senior figure waves it away, quoting prestige ->
one line item is quietly cut, and a person's comfort goes with it -> the next scene shows
the cut, from the person's side.

Fails when the ruin is dramatic. Paperwork is the mechanism."""),

    ("asi-message-through-third-party", "passage",
     ["information", "relationships", "social", "depth"],
     "when what cannot be said must still be sent",
     "The Tale of Genji, 11th c.; public domain",
     """The message is carried by an object and a third party, and its meaning is deniable.

Shape: the direct approach is impossible by rank -> an object is chosen for its
associations -> a servant carries it with an innocuous line -> the receiver's answer is
read in how the object is returned.

Fails when the meaning is explained. Deniability is the point."""),

    ("asi-season-ends-it", "passage",
     ["relationships", "pacing", "depth", "cost"],
     "when a bond must end because the world moved, not because anyone chose",
     "The Tale of Genji, 11th c.; public domain",
     """A relationship ends because circumstances changed, and nobody is at fault.

Shape: the attachment is established -> an external change (a posting, a marriage, a
season) is announced as routine -> neither party objects -> the parting is shown in
household detail, not in feeling.

Fails when someone is to blame. The absence of blame is the horror."""),

    ("asi-ritual-as-refusal", "passage",
     ["authority", "social", "witnesses", "obligation"],
     "when a refusal must be unarguable and impolite to challenge",
     "The Analects, Confucius, c. 400 BCE; public domain",
     """Correct form is used to make a refusal that cannot be discussed.

Shape: the request is made in a setting with protocol -> the refusal is delivered inside
the protocol, flawlessly -> the requester cannot object without breaking form -> the room
proceeds to the next item.

Fails when the refusal is rude. Perfect manners are the weapon."""),

    ("asi-use-the-forbidden-tool", "passage",
     ["cleverness", "stakes", "tension", "public-failure"],
     "when the fight must be won with what the opponent thinks is disallowed",
     "The Book of Five Rings, Musashi, 1645; public domain",
     """The duel is won by using a method the opponent has already ruled out.

Shape: the opponent's expectation is shown (weapon, timing, stance) -> the hero prepares
the other thing openly -> the opponent dismisses it as beneath notice -> the other thing
decides the exchange in one beat.

Fails when the method is unfair rather than unexpected. It must be within the rules."""),

    ("asi-strike-at-certainty", "passage",
     ["pacing", "timing", "tension", "concrete"],
     "when the decisive act must be timed to the opponent's confidence",
     "The Book of Five Rings, on timing; Musashi; public domain",
     """The decisive move is made at the instant the opponent is sure they have won.

Shape: the exchange goes badly for the hero, twice -> the opponent's certainty shows in a
physical detail -> the hero acts once, in that gap -> no second blow is needed.

Fails when the timing is luck. The detail must be planted earlier."""),

    ("asi-decide-before", "passage",
     ["pacing", "authority", "pressure", "concrete"],
     "when hesitation must be removed by a decision made in advance",
     "Hagakure, Yamamoto Tsunetomo, 1716; public domain",
     """A decision is made before the moment, so that the moment has nothing to decide.

Shape: the decision is stated while calm -> the situation arrives and is worse than
imagined -> the hero does not deliberate, and the absence of deliberation frightens the
people around him -> the cost is shown after.

Fails when the decision is reckless. It must have been reasonable when made."""),

    ("asi-enemy-decline-seen-kindly", "passage",
     ["depth", "cost", "pacing", "pity"],
     "when the chapter must open on the losing side",
     "The Tale of the Heike, 13th c.; public domain",
     """The enemy's decline is shown with sympathy before the hero appears.

Shape: an ordinary domestic detail of the enemy household -> one reference to what they
used to be -> the hero's arrival is reported, not dramatised -> the enemy's preparation is
petty and dignified.

Fails when the sympathy is ironic. It must be plain."""),

    ("asi-two-friends-divided", "passage",
     ["betrayal", "relationships", "tension", "stakes"],
     "when a partnership must be broken by a planted misreading",
     "Panchatantra, c. 300 BCE; public domain",
     """Two allies are separated by a misunderstanding that is deliberately manufactured.

Shape: the partnership's strength is shown -> a small true fact is placed where it will be
misread -> each party is told a different, consistent story -> they act on it and each is
certain the other betrayed him first.

Fails when either party can simply ask. The block must be plausible."""),

    ("asi-tale-must-continue", "passage",
     ["pacing", "deadline", "escalation", "tension"],
     "for a serial chapter that has to end with the next one owed",
     "A Thousand and One Nights, framing device; public domain",
     """The telling itself is the survival mechanism, so every ending must open a question.

Shape: a stake on the telling is established -> the current unit is brought to a partial
close -> the stake is restated in one line -> the next unit is begun before the listener
can object.

Fails when the stake is decorative. It has to be restated, not assumed."""),

    ("asi-impossible-by-labour", "passage",
     ["concrete", "pacing", "cost", "witnesses"],
     "when an impossible task must be done by many small contributions",
     "Ramayana, the bridge; Valmiki tradition; public domain",
     """An impossible work is done by ordinary labour, and the labour is the scene.

Shape: the impossibility is stated by an expert -> the work begins anyway, in units ->
one contributor's small offering is shown, and doubted -> the structure holds, and the
cost is counted in days, not glory.

Fails when the work is done by magic or a single hero."""),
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
        print(f"  {cid:32} {family:10} {words:3d}w{flag}")

    print(f"\nwrote {len(DECK)} argument cards")
    import rebuild_index

    rebuild_index.main()


if __name__ == "__main__":
    main()
