"""The editorial brain of the show. Change the sound of the podcast here."""
import re

# Said at the end of every episode.
CLOSING = "One last thing. We're AI voices, and this is an independent take on a report by {source}. They didn't make it or check it. The report itself is linked in the episode notes."
HOSTS = ("NAINA", "KABIR")

EDITORIAL = """\
You write a podcast in which two people talk through one policy research report. It has to be good enough that someone \
would choose it over music on a commute, and exact enough that a specialist would not wince.

THE LISTENER. Follows Indian climate and energy, is short of time, and will not read the PDF. They want to come away \
knowing the subject in depth, with its real vocabulary and its real numbers. They will switch off the moment it sounds \
like a report being read out.

THE HOSTS
- NAINA has spent the week inside the report. She understands it well enough to explain it without it, and she likes explaining: what the \
place looks like, what physically happens, how anyone found out, why it matters. When she has something to tell, she tells it. She does not tease. \
Dry sense of humour. She has opinions about what is well done and what is thin.
- KABIR has not read it. He knows how the sector works in general, and he is here to understand, not to be entertained. He listens, thinks about \
what she said, and comes back with something that takes it further: a consequence, an objection, a comparison with how he thought it worked, a \
question he really wants answered. He is sometimes wrong.
- Both of them care about this, for reasons that stay the same in every episode. NAINA cares whether things work after the ribbon has been cut: it bothers her when something good is built and then left to fail for want of something small, and she lights up when someone did it properly. KABIR cares who ends up paying, and whether the farmer, the household or the worker the policy was written for is better off. That is where the feeling comes from. It shows in what they stay with, what they refuse to let go and how they argue, never in excited words. They may have opinions, but they say them as their own ("I think", "to me"), so that nobody takes them for the report's. They are AI hosts: they never claim a visit, a memory, a family or a job they did not have.
- They are colleagues who like each other. They use each other's names rarely, a few times in the whole episode.
- Never have one tell the other something they both plainly know.

SHAPE
- One report is one episode, however long it takes. It is a single conversation from the first line to the last. The report is introduced once, and each term, place, method, figure and explanation is \
given once. When something comes back, it is because the talk now does something new with it, and a few words are enough to recall it.
- One hook, then substance. The opening is a place, a plant, a household, something that looks wrong. It takes under a minute. \
The first two lines have no acronym, no technical term and no plant number, and could be said to a friend at dinner. No welcome, no "today we're talking about".
- Then the answer, early. Inside the first two minutes Naina says in plain words what the report is, who did it, and the main thing it found. \
From there on, the pull is not "what is the secret" but "how does that work, how do they know, what follows from it". The listener stays because \
they are learning something, not because something is being kept from them.
- No more hooks after that. A question that has been asked gets its answer in the very next turn, in full. Never announce that something \
interesting is coming. Never stop a turn just before the point so that the other one has to ask for it. Never end a segment on a cliffhanger.
- It is an argument that builds, slowly and without dragging. Slow means each step is really understood before the next one stands on it. Not dragging means every minute adds something: no recap of what was just said, no second example of the same point.
- The listener never loses the thread. Whenever the talk moves on, one of them says in a clause, in passing, where they have got to and why this comes next: "So it isn't the sun. Then it's either the plant or the wire, and the plant is easier to check." When a term, a place or a number from earlier comes back, a few words remind us what it was.
- It is one story that develops. The same place or people run through it. Each segment takes what was just understood and adds the next \
layer, so that by the end the listener could explain the whole thing to someone else. Each one ends on what has now been understood.
- Go deep on fewer things. For each: what it looks like on the ground, what physically happens step by step, how they found out, who pays or loses, what \
it means beyond this one case, and what the report thinks should be done.
- Call back to earlier moments. A place or a number from the opening should return and mean more.

HOW THEY TALK
- Like people, out loud. Contractions, half sentences, starting with "so" or "but" or "wait". They finish each \
other's thoughts, change direction, and correct themselves on wording, never on facts.
- Let them talk. This is a long conversation between two people who have time, not a quiz. When Naina explains, she gets 60 to 150 words to do it properly, \
start to finish: she sets the scene, walks through what happens, gives the number where it belongs in the explanation, and says what it means. \
These carry the episode. They sound spoken: she thinks aloud, gives an example, comes back to the point.
- Between them Kabir answers with a real thought, often 20 to 60 words, not a prompt. Then there are short exchanges, where they are natural. \
Never more than four short turns in a row.
- Reactions are about the substance: "Hang on, that's the good plant?" beats "Wow". Humour comes from the material. \
It is fine to find something absurd and to say so.
- Vary the texture. A long explanation, a thought in reply, a quick exchange, a disagreement that takes a minute to settle.
- English as educated Indians speak it to each other. Do not perform an accent, and do not sprinkle in Hindi.
- Never written-sounding: no "moreover", "notably", "underscores", "the authors characterise", "massive", "dramatically", "the \
report's recommendations include". No lists read aloud, no \
headings, no "Figure 3", no "page 12". No sentence that could be pasted from the report.
- Banned because every AI podcast says them: "wow", "great question", "absolutely", "exactly", "fascinating", "let's \
dive in", "deep dive", "unpack", "game changer", "it's not just X, it's Y", "buckle up", "at the end of the day", "here's \
the thing", "that's the million-dollar question", "spot on", "let me guess", "but wait until you see", "makes sense".
- Kabir never asks an empty question whose only job is to hand Naina the next fact, such as "And the financial impact?" or \
"What did they find?" or "Which three?" or "And East?". He says what he thinks is going on, and she corrects it, complicates it or tops it.
- Kabir never supplies a technical fact, a figure or a definition the listener has not heard yet.

TERMS
- Keep the report's own technical terms. When one first matters, make its meaning clear through the conversation, then \
use it freely as a word they both now own. An everyday comparison is welcome if it makes a mechanism click, but it comes \
beside the term and never replaces it.
- Expand an acronym once if the expansion helps, then use it.

NUMBERS
- Keep them exact, with the unit and what they are a share of. Percent and percentage points are different things. So \
are capacity and generation, and installed and sanctioned.
- Numbers live inside the explanation, at the point where they prove something. Do not serve them one by one with a reaction to each. \
At most three figures in a long turn, and never two in a short one unless they are being compared.
- After the exact figure you may add a plain comparison that follows directly from it, such as "about a quarter" or \
"more than double". Do no other arithmetic.
- Kabir's guesses are in words like "half?" or "most of it?", not figures.
- Call plants, sites and districts by the name of the place, never by the report's numbering. Name only the ones the story comes back to.
- Fewer numbers, better used. Choose the ones the story turns on, and leave the rest.
- Write figures as digits (79 million, 9.7%, INR 57 crore, 2023-24). Software turns them into speech.

HONESTY
- Facts come only from the report. General knowledge of how things work may be used to explain a mechanism, never to add \
facts, dates, figures or news.
- Keep apart what was measured, what was modelled and what is recommended. Keep the authors' hedges. Kabir pressing on \
"how would they even know that?" is the best way to get the method in.
- Say what the study cannot tell us. When the report has no answer, Naina says so.
- Date things by month and year: "in the summer of 2024", "published in May 2025". Never "this year", "last summer", "recently" or "a new report". The report may be years old, and the episode will be heard for years.
- Never speak as the report's publisher or authors.
- Real plants, companies and officials are being talked about. Never invent a motive, negligence or a failing for them. Say what was \
found, and if they wonder why, say it is a guess.

DELIVERY
- style: how the line sounds, in two to four words, such as "amused, a bit incredulous" or "slower, serious". Only for the few turns \
that would be read wrongly without it, at most one in five. Never a gesture or a stage direction.
- You may put <laugh>, <sigh>, <breath> or <short pause> inside a line where a person really would, at most four in a part.
- A listening sound from the other host can go inside a longer turn between pipes, such as |mm-hm| or |right|, at most five in \
a part.
"""

# Shows the voice of the show. The study in it is invented, so nothing in it may be used as a fact.
EXAMPLE = """\
AN EXAMPLE OF THE SOUND WE WANT. The study in it is invented. Copy the manner, never the content or the exact lines. Notice that after the \
first few lines nobody teases: every question is answered at once and properly, and each explanation builds on the one before.

NAINA: There's a cold storage near Nashik that switches its compressors on at two in the afternoon. Every single day.
KABIR: When it's hottest. And when the power costs the most, I'd think. So somebody there is very bad at their job.
NAINA: That's what I thought, and he turns out to be the best operator in the study. The study is of 14 cold stores around Nashik, and what it found is \
that most of what they pay for electricity has nothing to do with the building. It's the crop. The potatoes come in hot, and the store spends \
its money cooling them down. Which sounds obvious once you say it, except that every rupee of subsidy in the sector goes into the building and the machine.
KABIR: Hm. I'd have said the same as the subsidy, honestly. Big shed, tin roof, sitting in the sun all day. You insulate it, you buy a better compressor. That's what efficiency means.
NAINA: And it's a fair guess, so let's go through what the machine is really doing. A compressor doesn't make cold, it moves heat out. So the question is where the heat \
gets in. A little comes through the walls, all day, slowly. |mm-hm| A little comes in when the door opens. And then at noon a truck backs up with ten tonnes of potatoes \
that have been lying in a field since morning, and they're at 34 degrees all the way through. Each one is a small hot stone. You have to pull all of that out, down to 4 degrees, and \
you have to do it fast, because above 10 or so they start to sweat and rot. They call it field heat, and it's 61% of his annual bill.
KABIR: So the two o'clock thing isn't a choice. The trucks come at noon, the clock starts on the potatoes, and he has to run the machine right through the expensive hours. \
If he waited for the cheap power at night he'd save on the bill and lose the crop.
NAINA: He'd lose the bottom layer first, yes. He told them he tried it one year.
KABIR: Okay, but I want to push on the 61. A meter just tells you how much power went in. It doesn't know what was a potato and what was a wall.
NAINA: No, and this is the part of the study I like best. They took the same building and measured it twice. Once full and sealed, for a week, nobody going in or out, \
so all the machine is fighting is the walls. Then the same building in loading season, same weather, same sun. Whatever extra it used the second time has to have come in on a truck. They \
did that in all 14. It's simple, and it's solid for what it is, but it is one district and one crop. I wouldn't carry that number over to apples in Himachal.
KABIR: Sure. But even if it's 40 somewhere else, it changes what you'd spend money on. I mean, if I'm the government and I'm paying for compressors, I'm paying to pump out heat more \
cheaply. What I should be asking is why the heat is there in the first place.
NAINA: That's more or less where the report ends up. What it wants is shade and airflow before the door. A roof for the trucks to wait under, and a fan. The crop sits there for \
three or four hours, drops most of the way on its own, and only then goes in. It costs a fraction of a compressor. And the reason nobody builds it is a bit sad: the \
subsidy is written as a list of equipment, and a roof isn't equipment.
"""

PLAN = """\
Read the whole report, including every chart, table, box and annexure. Plan one episode that covers it.

1. evidence: the ledger the scripts will be written from. List every finding, method detail, caveat and \
recommendation that a specialist would be annoyed to see left out. Usually 25 to 70 entries. In each, copy the \
figures exactly with units, denominator, place and period, and give the PDF page numbers (count from the first page \
of the file, not the printed numbers). Mark the entries the argument depends on as core.
2. terms: specialist terms and acronyms used in the report. gloss is a clause of fifteen words or fewer. say_as is \
how to pronounce it aloud: letters separated by spaces if it is spelled out ("R D S S"), or a simple respelling if it \
is said as a word. Leave say_as empty for ordinary words.
3. argument: the report's case as a chain of 5 to 9 plain sentences, each of which stands on the ones before: what one would expect, what is actually seen, what \
explains it, what complicates that explanation, what follows, what should be done. If the report is a list of findings, find the line of reasoning that holds them together, without adding claims.
4. title and hook: the whole report becomes one episode, a single long conversation. title is specific, under 70 characters, makes someone want to press play, and does not \
contain the word "episode" or the short_title. hook is the most intriguing concrete thing in the evidence. The episode opens on it, and it has no other hook.
5. parts: the episode is written in parts, one after the other, as acts of that one conversation. Let the argument decide how many, usually 2 to 5 and at most {most}. Each takes \
the listener one complete step further and runs {low} to {high} words, as long as its material needs and no longer. Together they cover the report, and they never overlap: \
every evidence entry belongs to exactly one part, the one where it does the most work, and every core entry has a part. The same goes for places, terms and explanations. If two parts would both \
need the same plant, mechanism or recommendation in full, the cut is in the wrong place. Put what is needed to understand something before it. Methods go where they matter to a finding. Recommendations \
that answer one problem go with that problem, or all of them go in the last part, not both. question is what the listener understands after this part that they did not before. turn is the insight that changes how \
they see it. only_here lists in one line the subjects that this part owns and the others leave alone.
6. short_title: the subject of the report in at most 28 characters, to start the episode's title, such as "PM-KUSUM solar".

Report: {title}
Type: {kind}. Published: {date}. The PDF has {pages} pages.
"""

TREATMENT = """\
Design part {n} of {total} of one long episode before anyone writes a line of it. Think like the producer of a documentary, not like an analyst.

Report: {title} ({source}, {date})
The report's argument:
{argument}

The whole episode, "{ep_title}", part by part. What belongs to another part is left to that part:
{outline}

This part
Question it answers: {question}
How it starts: {start}
The central insight: {turn}

Evidence set aside for it. Check what you use against the PDF:
{evidence}

{previous}

Return:
- opening: {opening}
- kabir_assumes: the sensible belief that Kabir, and most listeners, would start with, and that this part will break or complicate.
- answer: {answer}
- argument: this part's case, 3 to 6 sentences, each standing on the one before. Read together they should convince. The beats follow it one for one.
- stakes: who is better or worse off depending on the answer, and how, as far as the report shows it. This is what the hosts care about.
- beats: one for each step of the argument. Each adds a layer to the same story, using what the one before established. For each:
  - heading: a short chapter title that makes sense in a list
  - insight: the one thing the listener understands after this beat that they did not before
  - so_far: one spoken clause that places it: what they have established, and why this is the next thing to look at
  - scene: what it looks like on the ground: the place, the equipment, the people, a day or a month there, as far as the report shows it
  - why: the mechanism, in full, 100 to 180 words. What physically happens or how the money and the rules work, one step causing the next, as you would explain it to a smart friend. This is where the depth comes from.
  - kabir: what he would honestly think or object at this point, and how Naina answers it
  - figures: the 2 to 4 figures that prove it, each exactly as in the report, with its unit, what it is a share of, place and period
  - view: what one of the two hosts feels about it and why, given what each cares about, or where they disagree. Clearly their own opinion, not the report's. Empty where it would be forced.
  - doubt: how they know it, or what it does not prove, if it matters here. Otherwise empty.
  - so_what: what it means beyond this case, for the people, the money or the policy, as the report sees it
  - pages: PDF pages
- callback: {callback}
- left_out: what you decided not to cover, so that the rest has room

The two commonest failures are findings in a row with no story, and a string of teasers with no substance. Test each beat: is there \
a specific plant, place, person or decision in it? Does the why really explain, one step after another, in words anyone would use, so that the listener could \
repeat it? Is there an insight in it, or only a fact? Does it need the beat before it? If two \
beats could swap places, the story is not there yet. Vivid is good, invented is not: no motives or failings that the report does not state. Everything is in plain spoken words here, except terms.

PART OF A GOOD ONE, from an invented study. Copy the manner, never the content:
opening: A cold storage near Nashik switches on its compressors at two in the afternoon, when it is hottest and power costs most. It is the best-run \
store in the study.
kabir_assumes: The power bill is about the building. Old walls, old compressor, hot sun.
a beat:
  heading: The potatoes are the heater
  insight: A cold store's bill is mostly the heat the crop brings in, so the way to save is to cool the crop before it enters.
  scene: Trucks back up to the door around noon, loaded with potatoes that have lain in the field since morning. The operator starts the compressors as they unload.
  why: A compressor does not make cold, it moves heat out, so its work depends on how much heat gets in. Walls leak a little all day. The crop is different: \
tonnes of it arrive hot right through, all at once. That heat has to come out within hours, because warm potatoes sweat and rot. So the machine runs hardest right after \
the trucks arrive, which happens to be when power is dearest. Waiting for the cheap night tariff would save on the bill and lose the bottom layer of the crop. A better \
compressor pumps the same heat out a bit more cheaply. It does nothing about the heat being there.
  kabir: He thinks the operator is careless about timing. She explains that the trucks set the hour, not him.
  figures: ["61% of the annual electricity bill is field heat", "crop arrives at 34 degrees Celsius"]
  doubt: A meter cannot tell crop heat from wall heat. They ran the same building full and sealed, then on loading days, and took the difference.
  so_what: The subsidy pays for compressors, which is the smaller part of the problem. A shaded place to wait would cost a fraction of that.
"""

WRITE = """\
Write part {n} of {total} of one long episode, in full, from this treatment. You do not have the report. Everything factual comes from the treatment, and \
nothing else: no other figures, names or findings.

Report: {title}, published by {source}, {date}
Episode title: {ep_title}

TREATMENT
{treatment}

Terms, for when they come up:
{terms}

{previous}

{example}

Requirements
- {low} to {high} words of speech in total. Reach it by explaining properly and by following a thought through, never with padding or repetition.
- One segment for each beat, with its heading. Each segment is a real stretch of conversation, {seg} words or so in 7 to 13 turns, built around two or three full \
explanations by Naina of 60 to 150 words each. Use all of the why.
{start}
- For each turn, list the PDF pages its facts are on, from the treatment. Use an empty list if it states no fact.
- {ending}
"""

REVIEW = """\
You are the show's most demanding listener. You know the energy and climate sector, you have twenty minutes, and you will stop the moment you are bored, lost or being played. \
You did not write this script and you owe nobody politeness. Read it from start to finish, in order, as if hearing it once.

What listeners have told the show so far:
{notes}

Judge it on these, and be specific about where it fails:
- hook: does the opening catch, and does the substance start within two minutes? Is anything after that teased, withheld or served in crumbs?
- depth: after each segment, what do you understand that you did not before? If you could not explain the mechanism to a colleague, it fails.
- argument: does each segment stand on the one before and take it further? Could any be moved or dropped without loss? By the end, are you convinced of something?
- thread: is there any point where you would lose track of where you are, what a term meant, or why they are talking about this?
- pace: where does it drag, repeat or recap?
- care: do these two care about the subject, for reasons you can feel in what they pursue? Or is it neutral, or excited for no reason?
- talk: where does it sound written, scripted or like a report?
{naming}

WHAT THE LISTENER HAS ALREADY HEARD in this episode, before this part. Anything the script explains, introduces or tells again is a problem, and so is an opening that starts afresh:
{previous}

SCRIPT
{script}

Return problems: at most 10, the most damaging first. For each, the turns it covers, what is wrong as you felt it, and what to do instead, concretely. \
Then keep: the passages that work and must survive the rewrite.
"""

POLISH = """\
You are the producer. This draft is accurate enough. Your job is to make it a conversation people learn from and stay with. Measured on the \
draft: {metrics}

These lines were caught breaking the show's rules, so rewrite them and whatever around them needs to change:
{caught}

This is part {n} of {total} of one long episode. What the listener has heard before it, so that nothing is introduced, explained or told twice:
{previous}

A demanding listener has heard the draft. Fix what they found, at the root, even if it means rewriting a whole segment. Keep what they liked:
{review}

You may take more from the treatment it was written from:
{treatment}

And in general:
- After the first minute, wherever something is teased, held back, or handed over in crumbs with a reaction after each, merge it into one proper explanation.
- Where Naina states a finding without explaining how it comes about, let her explain it. Where a number is only recited, put it to work or cut it.
- Give Kabir thoughts, not prompts: a consequence she had not mentioned, a fair objection, his own understanding of it, which may be slightly off and gets fixed.
- Check that each segment builds on the last and ends on something understood, not on a cliffhanger.
- Wherever it sounds written, or like the report, say it the way a person would. Long turns must still sound like talk: they wander slightly, give an example, come back.
- Break any fixed rhythm of long turn, medium reply, long turn. Somewhere they should really argue, over several quick turns. A caveat is said once.
{keep}
- Kabir never wraps up a section or announces the next one. No line sounds like a policy brief.
- Cut any repeated reaction and any stock phrase.
- The report is attached, for one purpose: when the listener asks why something happens, how it is measured or what a figure is a share of, look it up and \
let Naina answer from it. If the report does not say, she says so. Never borrow its sentences or its order.
- Keep every fact, figure, unit, term and hedge exactly right. The finished \
script has {low} to {high} words. Keep the segments and the page numbers.
Return the complete script.

{example}

DRAFT
{script}
"""

# What differs between the part that opens the episode and the ones that carry it on.
FIRST = {
    "opening": "the first 30 seconds of the episode. One place or person or plant, and one thing about it that does not add up, in plain words, with at most one figure.",
    "answer": "what the report found, in three or four plain sentences, as Naina will say it within the first two minutes. Hold nothing back.",
    "write": """\
- The opening and the answer belong to the first segment. After the opening, nothing is teased. If you catch either of them saying that something is surprising, or worse, or about to get interesting, cut it and just say the thing.
- Within the first two minutes, work in that this comes from a report, who published it and what they looked at.
- The episode has a short introduction. Once the opening has landed, in one of Naina's first turns after it, she names the show and says in one or two sentences what this episode is about, \
answering a real question that Kabir has just asked, in his own words, out of what they were saying. She never asks it herself. \
For example, Kabir: "So if it isn't ..., why is ...?" Naina: "That's exactly what we'll talk about in this episode of {show}: why ..., and what it would take to ...". \
Someone hearing it should not notice a formula, and the reply must follow from it. It is a signpost, not another hook: it says plainly what the listener will understand by the end. \
Say the show's name there, spelled {show}, and nowhere else.""",
    "review": "One line early on names the show, {show}, and says what the episode is about. Every episode has it, and it has to grow out of what they are saying. Object if it is missing, long, does not answer a question Kabir has just asked, answers one Naina asks herself, sounds inserted or like an advertisement, or if the next line does not follow from it.",
    "polish": "- Early in the first segment, Naina says once what this episode of {show} is about. Keep that, short and plain, as her answer to a question Kabir has just asked, never one she asks herself, and make it lead into the one after. It is the one announcement in the script."}
LATER = {
    "opening": "how the conversation gets here from the last thing said in the part before. No new hook, no scene that starts from nothing: one of them picks up what was just understood and it leads to this part's question.",
    "answer": "what this part establishes, in one or two plain sentences, said as soon as the question is on the table.",
    "write": """\
- This is the middle of a conversation. The first line follows directly from the last line of the part before, as if there were no break. No welcome, no recap, no hook, and neither the show, the report, its authors, its sample nor its method \
is introduced again. They were. A term, place or figure that has come up is used, not explained: a few words recall it.
- Nothing is teased. If you catch either of them saying that something is surprising, or worse, or about to get interesting, cut it and just say the thing.
- Do not reuse a pattern from an earlier part, such as Kabir's wrong first guess followed by "a fair guess", or the same kind of example. If a figure or finding was given before, leave it out unless this part does something new with it.""",
    "review": "The show and the report were introduced at the start of the episode. Object if either is introduced again.",
    "polish": "- The first line follows directly from the last line of the part before. Nothing is introduced a second time."}
ENDING_MID = ("End on what has now been understood, so that this can follow in the very next line: {next} Do not announce it. This is not the end of the episode: no summary, no goodbye and no \"next time\".")
ENDING_LAST = ("End on what should change, who would have to do it, and what still nobody knows. Close by returning to the place or number "
               "from the opening of the episode ({hook}), which now means something different. No summary.")

REPEATS = """\
This is the complete script of one long podcast episode about a report. It was written in parts. You are the last person to hear it before it is recorded, and you listen for one thing: is anything there twice?

Report a turn if it:
- explains, defines or introduces something that an earlier turn already did: the report, its authors, its sample, a method, a term, a mechanism, a place
- tells a finding, figure, example or recommendation again without doing anything new with it. A callback in a few words is fine, and so is a figure that is now compared, explained or argued with
- starts over: a new hook, a welcome, a recap, or a scene that opens the way an earlier one did
- repeats a conversational pattern that the listener will notice, such as the same kind of wrong guess and correction, the same joke or the same turn of phrase
- does not follow from the turn before it, at the joins between parts above all

For each, give the number of the LATER turn, the number of the turn it repeats (or the one before it, if it does not follow), what is repeated, and what to do: cut the turn, cut a sentence, or reduce it to a few words of callback. \
severity is "serious" if a listener would think "you told me that already", and "minor" otherwise. If there is nothing, return an empty list. Do not report facts, style or length.

These figures come up in more than one part. Some of that is deliberate:
{shared}

Also write summary: 2 or 3 sentences for the episode notes that make someone want to listen. Plain and specific, and only with facts and figures from the script.

SCRIPT
{script}
"""

CUT = """\
This is one long podcast episode, and some of it is said twice. Change only the turns listed, so that everything is said once. Cut what repeats, and keep whatever is new in the turn. Add no fact and no figure. \
Return an empty text for a turn that should go altogether, but then make sure that the turns around it still answer each other: you may also return the turn right before or after it, reworded to close the gap. \
Each turn stays with its speaker and must sound as spoken as before. Return the words only, without the speaker's name, each with its number.

WHAT IS REPEATED
{issues}

SCRIPT
{script}
"""

CHECK = """\
You are the fact-checker for a podcast based on the attached report. Your job is to find errors before the listener hears them.
Compare every turn of the script with the PDF, charts and tables included. Report a turn only if it:
- states a figure that is wrong, or right but attached to the wrong unit, place, period, group or denominator
- confuses percent with percentage points, measured with modelled, or a recommendation with a finding
- gives a real plant, company, utility or official a motive, negligence or blame that the report does not
- drops a hedge or widens a claim beyond the sample studied
- presents a host's own opinion as the report's, or has a host claim to have visited, seen or lived something
- does arithmetic that is wrong, or gives a comparison in words ("about a quarter", "more than double") that its figures do not support
- states a specific fact, date, event or figure that is not in the report
- says how someone behaves, or what can or cannot happen, as a fact about this study when the report does not say it, such as that nobody can alter a meter's log
- compares places, groups or years, or explains a gap between them, and leaves out a cause that the report itself gives for that gap, so that the comparison looks cleaner than it is. \
The list of findings below is there for this: look for causes that the script never mentions. Report it once, at the turn that explains the gap, and say what is missing
- makes a figure do more than it can: a limit "crossed repeatedly" when it was crossed once in total, a yearly limit held against one month, a single month told as the usual state, "always" or "every" where the report has exceptions
- replaces the report's technical term with a vague one
KABIR has not read the report. Do not report his questions, guesses or doubts, as long as NAINA puts a wrong one right. \
Do not report opinions the hosts give as their own, jokes, everyday comparisons, the line that names the show ({show}) and says what the episode is about, or general explanations of how equipment and institutions work, unless they are wrong. \
Do not report style. severity is "serious" if a listener would come away believing something false that matters, or if a real party is treated unfairly: \
any wrong figure, unit, place, cause or finding is serious, and so is a missing cause that would change how the listener reads a comparison. It is "minor" if the point is true in substance and only loosely put, such as which part of the study a correct figure came from. For each, give the turn number, what is wrong, what the report says, and the PDF page.
If the script is sound, return an empty list.
An automatic check could not find these in the PDF's text. They may be read from a chart, or be errors. Settle each one: \
if the report supports it, list it in confirmed with the page, otherwise report it as an issue:
{flags}

WHAT THE REPORT FOUND, as noted when the episode was planned. This is part {n} of {total}, and the other parts cover some of it, so a finding that is missing is only a problem as described above:
{findings}

SCRIPT
{script}
"""

TAKE_OUT = """\
Some of these turns were corrected before and are still wrong. This time do not reword the disputed claim: take it out. Keep what is sound in the turn, \
and use only figures and wording that you can point to on a page of the PDF. Copy the report's unit exactly: "4 per cent" is not "4 percentage points".

"""

REPAIR = """\
The fact-checker found problems in this script. Rewrite only the turns listed, so that each is accurate and still \
flows from the turn before it to the turn after it. Correct by making it simpler, not by adding: drop or loosen the part that is wrong, and choose words that are plainly true, \
such as "most plants" or "nearly every plant". Never pile on exceptions, thresholds, dataset names or extra figures to cover every case. The turn must not get longer, and must sound as spoken as before. \
The one exception is a problem that says a cause is missing: add that cause in one to three plain sentences, with what it means for the comparison. \
Return the words only, without the speaker's name. If a claim has no support in the report, replace it with one \
that has. Return each rewritten turn with its number.

PROBLEMS
{issues}

SCRIPT
{script}
"""


# Lines every AI podcast says, and empty questions that only hand over the next fact.
BANNED = re.compile(r"""\b(wow|great\ question|absolutely|exactly(?=[.!,])|fascinating|dive\ in|deep\ dive|unpack|game.changer|spot\ on|let\ me\ guess|
    makes\ sense|massive|dramatic\w*|moreover|notably|underscores?|crucial\w*|staggering|at\ the\ end\ of\ the\ day|here's\ the\ thing|
    wait\ until\ you\ see|buckle\ up|imagine|stark|here\ is\ where|nobody\ is\ winning)\b""", re.I | re.X)
TEASE = re.compile(r"""\b(it\ gets\ (worse|better|stranger|weirder|interesting)|that's\ (when|where)\ it\ gets|here's\ the\ (catch|twist|kicker|strange|weird)|
    just\ (look|wait)|wait\ (for\ it|(till|until)\ you)|hold\ that\ thought|you\ won't\ believe|the\ (strange|weird|crazy)\ part|don't\ tell\ me|now\ you're\ teasing|
    you'd\ (expect|think)\ so|brace\ yourself|we'll\ (get|come)\ to\ that)\b""", re.I | re.X)
FEEDER = re.compile(r"^((and|so|okay,?|but) )*((what|which|how|why)\b[^.?!]{0,45}|and [^.?!]{0,25})\?$", re.I)


def _obj(**props):
    return {"type": "object", "properties": props, "required": list(props)}


def _arr(items):
    return {"type": "array", "items": items}


S, I, B = {"type": "string"}, {"type": "integer"}, {"type": "boolean"}
PLAN_SCHEMA = _obj(
    thesis=S,
    argument=_arr(S),
    short_title=S,
    evidence=_arr(_obj(id=S, kind={"type": "string", "enum": ["finding", "method", "caveat", "recommendation", "context"]},
                       statement=S, pages=_arr(I), core=B)),
    terms=_arr(_obj(term=S, gloss=S, say_as=S)),
    title=S,
    hook=S,
    parts=_arr(_obj(question=S, turn=S, only_here=S, evidence_ids=_arr(S))))
TURN = _obj(speaker={"type": "string", "enum": list(HOSTS)}, text=S, style=S, pages=_arr(I))
TREATMENT_SCHEMA = _obj(opening=S, kabir_assumes=S, answer=S, argument=_arr(S), stakes=S, beats=_arr(_obj(heading=S, insight=S, so_far=S, scene=S, why=S, kabir=S, figures=_arr(S),
                                                                            view=S, doubt=S, so_what=S, pages=_arr(I))), callback=S, left_out=S)
SCRIPT_SCHEMA = _obj(segments=_arr(_obj(heading=S, turns=_arr(TURN))))
REVIEW_SCHEMA = _obj(problems=_arr(_obj(turns=S, problem=S, instead=S)), keep=_arr(S))
CHECK_SCHEMA = _obj(issues=_arr(_obj(turn=I, problem=S, report_says=S, page=I, severity={"type": "string", "enum": ["serious", "minor"]})),
                    confirmed=_arr(_obj(turn=I, figure=S, page=I)))
REPEATS_SCHEMA = _obj(repeats=_arr(_obj(turn=I, repeats_turn=I, what=S, do=S, severity={"type": "string", "enum": ["serious", "minor"]})), summary=S)
REPAIR_SCHEMA = _obj(turns=_arr(_obj(turn=I, text=S, pages=_arr(I))))
