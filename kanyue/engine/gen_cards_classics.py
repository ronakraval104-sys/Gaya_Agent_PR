"""Scene cards interrogated out of four public-domain strategy books.

WHY THIS FILE EXISTS
    A chapter is remembered for its mechanism, not its plot. Each of the four sources
    below teaches a different FAMILY of mechanism, and a serial needs all four or every
    chapter starts to feel like the same chapter:

        Mahabharata    -> vow        obligation, public cost, the refusal that binds
        Chanakya Niti  -> leverage   the price of help, buying people, patience
        Art of War     -> position   ground, logistics, winning before the fight
        The Prince     -> power      what a ruler must be seen to do, and who pays

    These are SHAPES, never retellings. No passage is quoted and no plot is reused; the
    seventh question of the protocol is the test -- what survives the transplant to a
    Western feudal setting is the mechanism, what does not was local costume.

THE SEVEN QUESTIONS (applied to every card before it was written down)
    1 want      who wants what, right now, in one clause
    2 cost      what it costs IN THIS SCENE, not eventually
    3 witness   who is present, and how being seen raises the price
    4 turn      where else it could have gone, and why it did not
    5 promise   what it opens, and how far away the payment is
    6 last line what job the final line does
    7 transplant what breaks when moved to the story's world

    Compress to <=110 words or it was a plot, not a mechanism. `fails_when` is required:
    a mechanism without its failure condition is a tic.

    python gen_cards_classics.py     # writes cards, then rebuilds the index from disk
"""
import pathlib

CARDS = pathlib.Path(__file__).resolve().parent.parent / "data" / "story" / "patterns" / "cards"

# (id, family, tags, use_when, provenance, body)
DECK = [
    # ============================ MAHABHARATA: VOW ============================
    ("vow-over-protest", "vow",
     ["obligation", "witnesses", "cost", "promise"],
     "when a promise must be made too early and too publicly",
     "Mahabharata, Sanskrit epic, Vyasa tradition; public domain (pre-1900)",
     """Somebody makes a vow while the people who love him beg him not to.

Shape: the provocation -> the wiser party argues for delay -> the vow is spoken in full,
in public, before the argument finishes -> one beat of the listeners not answering.

The vow is now a fact the plot can press against. Its power is that nobody, including
its maker, can withdraw it without becoming someone else.

Fails when the provocation is trivial: the listener must think the vow was a mistake and
also that it was unavoidable."""),

    ("vow-stake-not-his", "vow",
     ["stakes", "shame", "witnesses", "pressure"],
     "when the hero must lose something it was never his right to risk",
     "Mahabharata, dice hall sequence; public domain (pre-1900)",
     """A man stakes what belongs to another, in front of witnesses, and cannot stop.

Shape: the game is already losing -> he reaches for a thing he holds in trust -> the
steward's objection is overruled by rank -> the object changes hands.

His shame is not the loss. It is that the loser will have to explain it to the person
who owned it.

Fails when the object is trivia. It has to be something the hero was trusted with."""),

    ("vow-refusal-is-law", "vow",
     ["authority", "threat", "public-failure", "tension"],
     "when an angry refusal has to become a rule everyone obeys",
     "Mahabharata, the assembly refusal; public domain (pre-1900)",
     """A refusal spoken in anger is taken literally by people with power to enforce it.

Shape: the demand -> the refusal, in one short sentence -> the room's stillness -> a
third party restates the refusal as law and thanks him for it.

He did not mean it as policy. He cannot now say so without looking weak.

Fails when the refuser has no standing: a servant's anger is not law, it is an incident."""),

    ("vow-boon-with-crack", "vow",
     ["object", "mystery", "promise", "information"],
     "when a gift has to be useful now and dangerous later",
     "Mahabharata, boon-granting convention; public domain (pre-1900)",
     """A gift is granted with one condition the giver explains and one he does not.

Shape: the gift is offered -> the stated condition is accepted gladly -> the unstated
condition is shown once, in passing, in a physical detail -> nobody asks.

The hero now owns an advantage with a hinge in it.

Fails when the hidden condition is never paid off, or when it is explained in the same
chapter. The dread is the interest on it."""),

    ("vow-disguise-costs", "vow",
     ["identity", "shame", "social", "depth"],
     "when the hero must act below his rank to keep an obligation",
     "Mahabharata, year of concealment; public domain (pre-1900)",
     """The hero serves in a lesser role to keep a promise, and is treated as the role.

Shape: the obligation is restated in one clause -> he takes the low station -> somebody
of his old rank humiliates him casually, without recognition -> he does the work.

The cost is not the humiliation. It is that he is beginning to be good at the lesser
role.

Fails when he is recognised early: concealment only bites while it holds."""),

    ("vow-debt-of-blood", "vow",
     ["obligation", "relationships", "cost", "pressure"],
     "when a rescued life must become a claim",
     "Mahabharata, life-debt convention; public domain (pre-1900)",
     """A life is saved, and the saved person is now owed something they cannot refuse.

Shape: the rescue, played fast and physical -> the saved man's thanks -> the rescuer
names what the thanks entitles him to -> the saved man's face.

The debt is a weapon that damages the wielder's standing each time he uses it.

Fails when the debt is called in immediately; it needs a chapter or two to mature."""),

    ("vow-elders-silence", "vow",
     ["authority", "corrupt-judge", "witnesses", "social"],
     "when a senior figure's inaction has to be the real antagonist",
     "Mahabharata, the elder's silence; public domain (pre-1900)",
     """The person who could stop the wrong thing says nothing, and the silence is permission.

Shape: the wrong is proposed -> the room looks to the senior figure -> he studies the
table -> the wrong proceeds, and he corrects a minor detail on the way out.

The senior figure is not complicit in words, which is exactly what makes him useful to
the plot later.

Fails when he is absent. The power of the beat is that he was there."""),

    ("vow-exile-chosen", "vow",
     ["cost", "pacing", "stakes", "promise"],
     "when the hero must accept a smaller stage and the promise must grow",
     "Mahabharata, exile books; public domain (pre-1900)",
     """He accepts banishment or demotion to keep a promise, and the promise gets harder
in the smaller place.

Shape: the sentence is passed -> he accepts without argument -> the new place is shown
through one work detail -> the promise's due date arrives in the pack with him.

Reduced circumstance raises the price of every later choice.

Fails when the exile is comfortable. It has to cost access."""),

    ("vow-etiquette-as-threat", "vow",
     ["social", "threat", "tension", "witnesses"],
     "when the insult must be answered without a single rude word",
     "Mahabharata, courteous declaration of war; public domain (pre-1900)",
     """The insult is answered with correct etiquette, and the etiquette is the threat.

Shape: the insult, casual and public -> the hero is scrupulously polite -> he gives the
offender a gift that is also a statement -> the room understands before the offender does.

Fails when the politeness is read as weakness by everyone, including the narrator.
One witness has to understand."""),

    ("vow-wronged-ally-collects", "vow",
     ["betrayal", "pressure", "relationships", "cost"],
     "when someone wronged offstage must arrive and name the price",
     "Mahabharata, alliance and grievance; public domain (pre-1900)",
     """An ally who was wronged before the story opens arrives to collect at the worst hour.

Shape: ordinary business -> the arrival, announced by a servant -> the grievance stated
in plain words, with a date -> the hero's answer has to be given in front of others.

The old wrong is more expensive now because the hero needs the alliance.

Fails when the grievance is new: it must predate the hero's current need."""),

    ("vow-contest-hidden-condition", "vow",
     ["deadline", "mystery", "public-failure", "stakes"],
     "for a trial chapter where the rules are the antagonist",
     "Mahabharata, the archery contest; public domain (pre-1900)",
     """A contest is won by satisfying a condition nobody announced.

Shape: the contest is described as a feat of strength -> the strongest fail -> the hero
notices what the object is actually for -> he does the small correct thing -> the judges
disagree aloud.

Fails when the hero simply has more power. The mechanism is attention, not force."""),

    ("vow-counsel-ignored-well", "vow",
     ["authority", "tension", "depth", "pacing"],
     "when the hero must be wrong for a reason the listener respects",
     "Mahabharata, counsel scenes; public domain (pre-1900)",
     """The advisor is right, the hero ignores him, and the hero's reason is good.

Shape: the advice, in two sentences -> the hero's counter-reason, which is about duty or
shame rather than tactics -> the advisor accepts and stays -> the chapter ends before the
consequence.

Fails when the hero ignores advice out of pride alone: that is stupidity, not tragedy."""),

    # ============================ CHANAKYA NITI: LEVERAGE ============================
    ("lev-help-with-price", "leverage",
     ["cost", "relationships", "betrayal", "pressure"],
     "when an ally's help must be free now and expensive later",
     "Chanakya Niti, aphoristic tradition attributed to Kautilya; public domain (pre-1900)",
     """Help arrives quickly and generously, and the price is named later, at a worse time.

Shape: the hero is stuck -> the helper solves it in one act -> the helper refuses payment
-> two scenes later he asks for something the hero cannot refuse.

Fails when the price is named in the same scene: the mechanism is the delay."""),

    ("lev-buy-with-kindness", "leverage",
     ["relationships", "social", "depth", "information"],
     "when a servant, guard or clerk has to become an asset",
     "Chanakya Niti, on acquiring servants; public domain (pre-1900)",
     """A person is bought with a remembered kindness, not with coin, and knows it is a
purchase.

Shape: somebody small is treated well in a way that costs the hero something -> the
person says nothing -> later, information arrives unasked -> the hero asks what it costs
and is told: nothing, yet.

Fails when the kindness is performed for an audience. It has to be seen by one person."""),

    ("lev-letter-for-wrong-reader", "leverage",
     ["information", "betrayal", "tension", "mystery"],
     "when the hero must move a secret by appearing to leak it",
     "Chanakya Niti, on division among rivals; public domain (pre-1900)",
     """A message is written to be read by the wrong party, and its true recipient does
nothing visible.

Shape: the letter is written and left where it will be found -> the rival reads it -> the
rival acts on it and damages his own position -> the true recipient's only act is to
extinguish a candle.

Fails when the letter's content is too clever. It must be plausible as a mistake."""),

    ("lev-information-toll", "leverage",
     ["information", "cost", "betrayal", "pacing"],
     "when knowledge has to be expensive every time it is bought",
     "Chanakya Niti, on spies and informants; public domain (pre-1900)",
     """Each piece of information costs a small betrayal, and the hero pays them serially.

Shape: the first fact is cheap -> the second costs a promise to someone he dislikes ->
the third costs a name -> the hero weighs whether he still wants to know.

Fails when one big payment buys everything: the erosion is the point."""),

    ("lev-patience-forces-move", "leverage",
     ["pacing", "pressure", "deadline", "tension"],
     "for a chapter with no fight that still has to tighten",
     "Chanakya Niti, on waiting out the stronger party; public domain (pre-1900)",
     """The stronger rival must move first, and the chapter is the waiting that forces it.

Shape: the standoff -> the rival's small provocations, each refused -> the rival's supply
or patience runs down, shown in a work detail -> he moves badly -> the hero answers once.

Fails when the hero also does something. His discipline is the action."""),

    ("lev-keep-rival-poor", "leverage",
     ["threat", "authority", "cost", "tension"],
     "when the hero has the power to destroy a rival and must not use it",
     "Chanakya Niti, on the defeated; public domain (pre-1900)",
     """The rival is left exactly enough to remain a problem, on purpose.

Shape: the hero wins -> his captains want the rival finished -> he grants a narrow
survival and explains it in one line to one person -> the captains' silence.

Fails when the reason is mercy. It has to be arithmetic the listener can follow."""),

    ("lev-spy-known-and-used", "leverage",
     ["information", "betrayal", "witnesses", "authority"],
     "when the hero knows who reports on him and keeps them",
     "Chanakya Niti, on known informers; public domain (pre-1900)",
     """The informer inside the household is identified, and fed.

Shape: the hero notices one detail that exposes the informer -> he does not act -> he
says a true thing in the informer's hearing, expecting repetition -> the rival acts on
the true thing and is wrong to.

Fails when the informer is exposed: keeping him is the whole move."""),

    ("lev-gift-binds", "leverage",
     ["social", "obligation", "witnesses", "pressure"],
     "when a gift must be a chain",
     "Chanakya Niti, on gifts and obligation; public domain (pre-1900)",
     """A gift is given publicly, large enough that refusing it would be an insult.

Shape: the gift is presented before witnesses -> the receiver's hesitation -> he accepts
-> the giver's small nod, which is the receipt.

Fails when the gift is small. It must be more than the receiver can easily repay."""),

    ("lev-divide-the-pair", "leverage",
     ["betrayal", "relationships", "tension", "stakes"],
     "when two allies must stop being allies without a fight",
     "Chanakya Niti, on breaking alliances; public domain (pre-1900)",
     """Two allies are split by giving one of them exactly what both wanted.

Shape: the shared want is established -> the hero offers it to the lesser of the two ->
the lesser accepts privately -> the greater learns of it from a third party -> the
partnership is over, and nobody has lied.

Fails when the offer is a trick: it has to be real for the mechanism to be damning."""),

    ("lev-rumour-clock", "leverage",
     ["pacing", "information", "deadline", "escalation"],
     "when a chapter needs a clock that is not a countdown",
     "Chanakya Niti, on rumour and reputation; public domain (pre-1900)",
     """A false story is planted, and its spread through the house is the chapter's clock.

Shape: the seed, spoken to one person -> each scene shows the story one step further out,
by a detail (a look, a repeated phrase) -> it reaches someone who can act on it -> it
arrives back at the hero, changed.

Fails when the hero explains the plan to the listener first. Let the spread be the reveal."""),

    ("lev-punishment-chosen", "leverage",
     ["authority", "cost", "public-failure", "shame"],
     "when mercy has to be worse than punishment",
     "Chanakya Niti, on punishment and its forms; public domain (pre-1900)",
     """Mercy is granted in a form that costs the offender more than a beating would.

Shape: the offence and the expected sentence -> the hero grants a smaller sentence with a
condition attached -> the offender thanks him publicly -> the condition is shown to be
unbearable, later.

Fails when the condition is secret from the offender. He has to accept it knowingly."""),

    # ============================ ART OF WAR: POSITION ============================
    ("pos-lost-before-start", "position",
     ["pacing", "pressure", "stakes", "authority"],
     "when a contest must be decided by preparation, not by the contest",
     "The Art of War, Sun Tzu; public domain (Giles translation, 1910)",
     """The trial is decided by who chose the ground and the terms, before anyone competes.

Shape: the terms are read aloud -> the hero notices a term that pre-decides the outcome
-> he argues it and is overruled by procedure -> the contest then runs exactly as the
term implied.

Fails when the unfair term is hidden from the listener. It has to be visible and still
unavoidable."""),

    ("pos-ground-no-retreat", "position",
     ["pressure", "stakes", "tension", "pacing"],
     "when the hero must commit so completely that retreat is gone",
     "The Art of War, on death ground; public domain (Giles, 1910)",
     """A position is taken from which retreat is impossible, and the impossibility is the
plan.

Shape: the option to withdraw is closed by the hero's own action -> his people realise ->
one of them objects and is answered in one line -> the enemy, who could have waited, is
forced to move.

Fails when the danger is only stated. The closed door has to be physical."""),

    ("pos-empty-gate", "position",
     ["mystery", "threat", "tension", "information"],
     "when a weakness must be shown and must be a trap",
     "The Art of War, on appearing weak; public domain (Giles, 1910)",
     """An obvious weakness is left open, and the rival must decide whether it is a trap.

Shape: the gap is shown twice, casually -> the rival's scouts report it -> the rival's
council argues -> he commits, and the chapter ends before contact.

Fails when the hero explains the trap in the same chapter. The rival's decision is the
climax."""),

    ("pos-supply-not-glory", "position",
     ["concrete", "pacing", "cost", "pressure"],
     "when the tension has to come from logistics and no one may fight",
     "The Art of War, on provisioning; public domain (Giles, 1910)",
     """The chapter's danger is a number: days of grain, cords of wood, horseshoes.

Shape: a work detail establishes the store -> a clerk's figure is wrong -> the hero
recounts in his own way -> the two numbers disagree -> he decides what to cut and it is a
person.

Fails when someone rides in with a rescue. The shortage must be paid."""),

    ("pos-alliance-of-enemies", "position",
     ["relationships", "betrayal", "tension", "pressure"],
     "when two characters who hate each other must act as one",
     "The Art of War, on alliances; public domain (Giles, 1910)",
     """Two parties who despise each other are forced into one movement by a third threat.

Shape: the shared threat is shown -> each states a condition the other cannot accept ->
a third party makes both conditions irrelevant -> they move together and speak once.

Fails when they become friends. The alliance must stay hateful and still work."""),

    ("pos-feint-costs-real", "position",
     ["cost", "information", "stakes", "tension"],
     "when a deception has to be paid for with something real",
     "The Art of War, on deception; public domain (Giles, 1910)",
     """The hero spends a genuine asset to make a false move look true.

Shape: the asset is established as valuable -> he gives it up where the rival can see ->
the rival repositions -> the hero's real move uses the gap -> the loss is counted at the
end, not the gain.

Fails when the sacrifice is recovered later in the same chapter. A cost that is refunded
was never a cost."""),

    ("pos-know-the-judge", "position",
     ["authority", "corrupt-judge", "information", "social"],
     "when an arbiter's habit is the lever",
     "The Art of War, on knowing the opponent; public domain (Giles, 1910)",
     """The judge's habit, not his price, is what the hero studies and uses.

Shape: the habit is shown twice, harmlessly -> the hero prepares his case to the habit ->
the judge rules in the shape of his own preference -> someone accuses the hero of bribery
and is wrong.

Fails when the judge is simply corrupt. The mechanism is predictability."""),

    ("pos-season-forces-hand", "position",
     ["deadline", "pressure", "concrete", "pacing"],
     "when the clock must be weather rather than a countdown",
     "The Art of War, on seasons and terrain; public domain (Giles, 1910)",
     """A change in season or footing forces the rival's hand before the hero acts.

Shape: the season is established as a fact of work -> the rival's plan needs fair ground
-> the ground changes -> the rival must either act now or lose the year -> he acts now.

Fails when the weather is a surprise. It has to be forecast and ignored."""),

    ("pos-long-road", "position",
     ["deadline", "cost", "stakes", "pacing"],
     "when safety and speed cannot both be had",
     "The Art of War, on routes; public domain (Giles, 1910)",
     """The safe route costs time the hero does not have, and the fast route is held.

Shape: two routes named with their prices -> the hero sends something precious by the
safe road -> he takes the fast one himself -> one of the two arrives wrong.

Fails when the route choice is obvious. Both must be defensible."""),

    ("pos-five-errors", "position",
     ["depth", "authority", "tension", "pacing"],
     "when the hero must reason on the page without a monologue",
     "The Art of War, on the five errors; public domain (Giles, 1910)",
     """The hero lists the ways he can lose, out loud, to one person, and picks the least bad.

Shape: the list, short and numbered in speech -> the listener disputes one -> the hero
concedes it and rules it out anyway -> he issues one order and the scene ends.

Fails when the reasoning is correct and untested. Later the ruling has to be shown wrong
or expensive."""),

    ("pos-win-without-contact", "position",
     ["information", "threat", "stakes", "pacing"],
     "when the rival must be beaten by being aimed at the wrong thing",
     "The Art of War, on attacking what the enemy must defend; public domain (Giles, 1910)",
     """The rival is defeated by being made to look at a threat the hero does not intend.

Shape: the false threat is made real enough to be guarded -> the rival's strength is
committed to it -> the hero's real target is taken with almost no force -> the rival
learns it from a servant before the hero has left.

Fails when the switch is invisible. One committed force must be shown, plainly."""),

    # ============================ THE PRINCE: POWER ============================
    ("pow-patron-must-punish", "power",
     ["authority", "public-failure", "cost", "witnesses"],
     "when a superior must be seen to act, and someone must be spent",
     "The Prince, Machiavelli (1513); public domain",
     """The lord must be seen to punish, so a subordinate is spent to spare the lord's name.

Shape: the failure is public -> the lord's position requires a culprit -> the obvious
culprit is useful to him -> a lesser man is chosen -> the lesser man understands why and
says nothing.

Fails when the scapegoat is guilty of the actual thing. The mechanism needs innocence
that cannot be proved."""),

    ("pow-mercy-refused", "power",
     ["social", "threat", "shame", "witnesses"],
     "when an offer of mercy must harden the enemy",
     "The Prince, on mercy and its reputation; public domain",
     """A mercy offered in public is refused in public, and the refusal binds both parties.

Shape: the offer, made where it will be repeated -> the rival's refusal, with a reason ->
the witnesses' reaction -> the hero's single sentence, which sounds like relief and is
not.

Fails when the refusal is private. Publicity is the mechanism."""),

    ("pow-disarm-called-peace", "power",
     ["authority", "threat", "betrayal", "social"],
     "when a new power must remove the old guard without a battle",
     "The Prince, on disarming subjects; public domain",
     """The new power removes the old guard's weapons and calls it peace.

Shape: an incident gives a reason -> the order is issued as a safety measure -> one man
objects and is thanked -> the weapons are collected by clerks, with a count read aloud.

The humiliating detail is clerical, not violent.

Fails when the removal is dramatic. Paperwork is more frightening."""),

    ("pow-borrowed-strength", "power",
     ["cost", "relationships", "pressure", "stakes"],
     "when the hero's power belongs to somebody else",
     "The Prince, on auxiliaries and mercenaries; public domain",
     """The hero's strength is borrowed, and the lender names his price at the moment of use.

Shape: the borrowed force wins the scene -> the lender arrives to be thanked -> the thanks
is refused and replaced by a bill -> the hero pays it in front of the people who will
respect him less for it.

Fails when the price is money alone. It has to cost standing or a principle."""),

    ("pow-advisor-dangerous", "power",
     ["information", "betrayal", "authority", "tension"],
     "when the cleverest person in the room must become a liability",
     "The Prince, on counsellors; public domain",
     """The advisor is right too often, in public, and that is the danger he is in.

Shape: the advisor wins an argument the hero wanted to lose gracefully -> a third party
compliments the advisor, not the hero -> the hero's courtesy does not change -> the
chapter ends on the advisor being given a task away from court.

Fails when the advisor is disloyal. Loyalty makes it worse."""),

    ("pow-fortify-or-flatter", "power",
     ["pacing", "authority", "threat", "cost"],
     "when the rival must choose between two defences and pick wrong",
     "The Prince, on fortresses and goodwill; public domain",
     """The rival chooses between walls and friends, and the chapter shows the choice costing.

Shape: the threat is described -> the rival's council splits into two arguments -> he
funds one and neglects the other -> the neglected thing is shown failing in a small way
before the lemma lands.

Fails when both options are equal. One must be cheaper and therefore chosen."""),

    ("pow-half-measure-pays", "power",
     ["cost", "escalation", "tension", "stakes"],
     "when hesitation must be shown to be the most expensive option",
     "The Prince, on doing necessary injury at once; public domain",
     """A half measure is taken to avoid a hard decision, and the price is shown immediately.

Shape: the hard option is named -> a softer option is chosen on a reasonable argument ->
the softer option leaves the problem half-alive -> the half-alive problem costs more in
the next scene, in a countable way.

Fails when the soft option was simply stupid. It must be defensible at the time."""),

    ("pow-priced-fear-or-love", "power",
     ["authority", "social", "pressure", "depth"],
     "when the hero must choose what to be to the people under him, on the page",
     "The Prince, on fear and love; public domain",
     """The hero chooses which currency to hold over the people he commands, and both are
priced in the scene.

Shape: a discipline problem -> love is tried and fails visibly -> fear is used and works
-> the working of it costs him one specific person's ease.

Fails when fear is free. It always has an invoice."""),

    ("pow-inherit-the-mess", "power",
     ["obligation", "promise", "authority", "cost"],
     "when the hero must own a predecessor's promise",
     "The Prince, on inheriting a state's obligations; public domain",
     """The hero inherits a promise he did not make and cannot repudiate.

Shape: the promise is produced as a document -> the hero's objection is procedural -> the
old retainers' faces answer it better than any argument -> he keeps the promise aloud and
hates it.

Fails when the promise is convenient. It must be harmful and still binding."""),

    ("pow-public-gesture", "power",
     ["social", "witnesses", "authority", "audio"],
     "when a small act has to be performed for its audience, not its object",
     "The Prince, on the appearance of virtue; public domain",
     """A small public act is done for the watchers, and the object of it is not the point.

Shape: the act, small and grating -> the intended audience is shown noticing -> the person
helped is confused by the fuss -> the hero's courtesy to that person afterwards is
precise and cold.

Fails when the audience is absent or the kindness is sincere. The mechanism is the gap."""),
]


def main():
    CARDS.mkdir(parents=True, exist_ok=True)
    written = 0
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
        written += 1
        print(f"  {cid:30} {family:9} {words:3d}w{flag}")

    print(f"\nwrote {written} scene cards")
    import rebuild_index

    rebuild_index.main()


if __name__ == "__main__":
    main()
