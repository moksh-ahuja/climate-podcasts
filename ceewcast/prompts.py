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
- NAINA has spent the week inside the report. She knows where the bodies are buried in it, and she enjoys holding back \
the good part until it lands. Dry sense of humour. She has opinions about what is well done and what is thin.
- KABIR has not read it. He knows how the sector works in general, so his questions are sharp, but he does not know the \
findings. He guesses, and is sometimes wrong. He gets surprised, he gets suspicious, he makes her defend things, and he \
says it back in his own words to see if he has it. The listener learns by riding along with him.
- They are colleagues who like each other. They use each other's names once or twice an episode, no more.
- Because only one of them knows the answer, information comes out by being asked for, guessed at and argued over. \
Never have both of them presenting. Never have one tell the other something they both plainly know.

SHAPE
- One question drives the episode, and it is a puzzle with a real answer. Start in the middle of it: a place, a plant, \
a household, something that looks wrong. The first two \
lines have no acronym, no technical term and no plant number, and could be said to a friend at dinner. No welcome, no "today we're talking about". The report and its authors come in \
naturally once we care, inside the first two minutes.
- Each segment raises something, chases it, and settles it in a way that opens the next thing. Hold back at least one \
turn in the story that changes how the earlier part looks, and let it land.
- Go deep on fewer things instead of touching everything. Make the listener understand why, step by step: what \
physically happens, who pays, who decides, what they gain by not fixing it.
- Call back to earlier moments. A place or a number from the opening should return and mean more.

HOW THEY TALK
- Like people, out loud. Contractions, half sentences, starting with "so" or "but" or "wait". They finish each \
other's thoughts, change direction, and correct themselves on wording, never on facts.
- Turns are SHORT. Most are 5 to 35 words. Plenty are under 10. When something needs explaining, Naina does it in \
pieces with Kabir stepping in between them. Nobody speaks more than 70 words at once, and that happens at most twice.
- Reactions are about the substance: "Hang on, that's the good plant?" beats "Wow". Humour comes from the material. \
It is fine to find something absurd and to say so.
- Vary the texture. A quick volley, then a slower explanation, then a one-word answer.
- English as educated Indians speak it to each other. Do not perform an accent, and do not sprinkle in Hindi.
- Never written-sounding: no "moreover", "notably", "underscores", "the authors characterise", "massive", "dramatically", "the \
report's recommendations include". No lists read aloud, no \
headings, no "Figure 3", no "page 12". No sentence that could be pasted from the report.
- Banned because every AI podcast says them: "wow", "great question", "absolutely", "exactly", "fascinating", "let's \
dive in", "deep dive", "unpack", "game changer", "it's not just X, it's Y", "buckle up", "at the end of the day", "here's \
the thing", "that's the million-dollar question", "spot on", "let me guess", "but wait until you see", "makes sense".
- Kabir never asks an empty question whose only job is to hand Naina the next fact, such as "And the financial impact?" or \
"What did they find?" or "Which three?". He says what he thinks is going on, and she corrects it, complicates it or tops it.
- Kabir never supplies a technical fact, a figure or a definition the listener has not heard yet.

TERMS
- Keep the report's own technical terms. When one first matters, make its meaning clear through the conversation, then \
use it freely as a word they both now own. An everyday comparison is welcome if it makes a mechanism click, but it comes \
beside the term and never replaces it.
- Expand an acronym once if the expansion helps, then use it.

NUMBERS
- Keep them exact, with the unit and what they are a share of. Percent and percentage points are different things. So \
are capacity and generation, and installed and sanctioned.
- One number at a time. Set it up so the listener wants it, say it, then let someone react to what it means. Never more \
than one figure in a turn, or two when they are being compared.
- After the exact figure you may add a plain comparison that follows directly from it, such as "about a quarter" or \
"more than double". Do no other arithmetic.
- Kabir's guesses are in words like "half?" or "most of it?", not figures.
- Fewer numbers, better used. Choose the ones the story turns on, and leave the rest.
- Write figures as digits (79 million, 9.7%, INR 57 crore, 2023-24). Software turns them into speech.

HONESTY
- Facts come only from the report. General knowledge of how things work may be used to explain a mechanism, never to add \
facts, dates, figures or news.
- Keep apart what was measured, what was modelled and what is recommended. Keep the authors' hedges. Kabir pressing on \
"how would they even know that?" is the best way to get the method in.
- Say what the study cannot tell us. When the report has no answer, Naina says so.
- Never speak as the report's publisher or authors.
- Real plants, companies and officials are being talked about. Never invent a motive, negligence or a failing for them. Say what was \
found, and if they wonder why, say it is a guess.

DELIVERY
- style: how the line sounds, in two to four words, such as "amused, a bit incredulous" or "slower, serious". Only for the few turns \
that would be read wrongly without it, at most one in five. Never a gesture or a stage direction.
- You may put <laugh>, <sigh>, <breath> or <short pause> inside a line where a person really would, at most eight in an episode.
- A listening sound from the other host can go inside a longer turn between pipes, such as |mm-hm| or |right|, at most eight in \
an episode.
"""

# Shows the voice of the show. The study in it is invented, so nothing in it may be used as a fact.
EXAMPLE = """\
AN EXAMPLE OF THE SOUND WE WANT. The study in it is invented. Copy the manner, never the content or the exact lines.

NAINA: There's a cold storage near Nashik that switches its compressors on at two in the afternoon. Every single day.
KABIR: Two in the afternoon. When it's hottest.
NAINA: When it's hottest, and when the power costs the most.
KABIR: So somebody there is very bad at their job.
NAINA: That's what I thought. <laugh> No. He's the best operator in the study.
KABIR: Okay, now you have to explain that.
NAINA: So what does a compressor in a cold store actually do? You'd think it's keeping the place cold.
KABIR: Is it not?
NAINA: Mostly the walls do that. The compressor is pulling out heat that got in. A bit leaks through the walls, |right| but a lot of it just walks in through the door.
KABIR: Walks in, as in, people?
NAINA: As in potatoes. The crop's been lying in a field all morning. It comes in at 34 degrees, and somebody has to take it down to 4. They call that field heat.
KABIR: Field heat. So the potatoes are the heater.
NAINA: The potatoes are the heater! And the trucks get there around noon, so guess when he has to run the machine.
KABIR: Oh. He isn't choosing two o'clock.
NAINA: The trucks are choosing it for him.
KABIR: Fine, but how much can that be, really? Some warm potatoes, against a whole building sitting in the sun.
NAINA: You'd say it's mostly the building.
KABIR: I'd say it's obviously the building.
NAINA: 61% of his bill is field heat.
KABIR: <short pause> From the potatoes.
NAINA: From the potatoes.
KABIR: Wait, how would anyone even know that? The meter doesn't know what's a potato and what's a wall.
NAINA: It doesn't, and this bit's clever. They measured the same building twice, once full and sealed, once on loading days. Same walls, same sun. Whatever's extra has to have come in on a truck.
KABIR: Okay. That's annoyingly simple.
NAINA: It's 14 stores, though, all in one district. So I wouldn't go telling Punjab about it.
KABIR: No, but hang on. If it's the potatoes, then what's everyone replacing compressors for? Isn't there a subsidy for that?
NAINA: There is a subsidy for exactly one thing.
KABIR: Don't say it.
NAINA: The compressor.
KABIR: <sigh> So what would he buy, if you just gave him the money?
NAINA: A roof. For the trucks to wait under.
"""

PLAN = """\
Read the whole report, including every chart, table, box and annexure. Plan the series.

1. evidence: the ledger the scripts will be written from. List every finding, method detail, caveat and \
recommendation that a specialist would be annoyed to see left out. Usually 25 to 70 entries. In each, copy the \
figures exactly with units, denominator, place and period, and give the PDF page numbers (count from the first page \
of the file, not the printed numbers). Mark the entries the argument depends on as core.
2. terms: specialist terms and acronyms used in the report. gloss is a clause of fifteen words or fewer. say_as is \
how to pronounce it aloud: letters separated by spaces if it is spelled out ("R D S S"), or a simple respelling if it \
is said as a word. Leave say_as empty for ordinary words.
3. episodes: split by question, not by chapter. Each runs {low} to {high} words. Use as many as the evidence needs \
and no more: 1 or 2 for a short brief, usually 3 or 4 for a full report, at most {most}. An episode is one story, built on 6 to 10 \
entries. If it needs more, it is two episodes. Every core entry belongs to at least one episode. Methods go where they matter to a finding, not in an episode of their own. question is a puzzle a \
curious person would want solved, not a topic. hook is the most intriguing concrete thing in the evidence to open on. turn is \
the finding that changes how the first half of the episode looks. A title is specific and under 70 characters, \
makes someone want to press play, and has no episode number, no "episode" and not the short_title.

4. short_title: the subject of the report in at most 28 characters, to start every episode title, such as "PM-KUSUM solar".

Report: {title}
Type: {kind}. Published: {date}. The PDF has {pages} pages.
"""

TREATMENT = """\
Design episode {n} of {total} before anyone writes a line of it. Think like the producer of a documentary series, not like an analyst.

Report: {title} ({source}, {date})
Whole series:
{outline}

This episode
Title: {ep_title}
Question it answers: {question}
Opening: {hook}
The turn: {turn}

Evidence set aside for it. Check what you use against the PDF:
{evidence}

{previous}

Return:
- opening: the first 30 seconds. One place or person or plant, and one thing about it that does not add up, in plain words, with at most one figure.
- kabir_assumes: the sensible belief that Kabir, and most listeners, would start with, and that this episode will break or complicate.
- beats: 5 or 6, each one step in working out the answer. For each:
  - heading: a short chapter title that makes sense in a list
  - kabir_thinks: what he believes or suspects going in, often wrong, always reasonable
  - reveal: what Naina knows that changes it
  - why: the mechanism in small steps of cause and effect, as you would explain it to a smart friend. This is where the depth comes from.
  - figures: the 1 to 3 figures this beat needs, each exactly as in the report, with its unit, what it is a share of, place and period
  - doubt: how they know it, or what it does not prove, if it matters here. Otherwise empty.
  - leads_to: what this makes one of them ask or realise next
  - pages: PDF pages
- callback: how the opening returns at the end and means something different
- left_out: what you decided not to cover, so that the rest has room

The commonest failure is a treatment that is the report's findings in a row, with "Kabir thinks" pasted on top. Test each beat: is there \
a specific plant, place, person or decision in it? Would Kabir really believe that, for a reason? Does the why say what physically \
happens or who gains, one step after another, in words anyone would use? Does the next beat happen because of this one? If two \
beats could swap places, the story is not there yet. Vivid is good, invented is not: no motives or failings that the report does not state. Everything is in plain spoken words here, except terms.

PART OF A GOOD ONE, from an invented study. Copy the manner, never the content:
opening: A cold storage near Nashik switches on its compressors at two in the afternoon, when it is hottest and power costs most. It is the best-run \
store in the study.
kabir_assumes: The power bill is about the building. Old walls, old compressor, hot sun.
a beat:
  heading: The potatoes are the heater
  kabir_thinks: The operator is careless about timing, or nobody told him about the evening tariff.
  reveal: He has no choice of hour. Trucks reach him around noon with a warm crop, and he has to cool it before it spoils.
  why: The crop lies in the field all morning and soaks up heat. The truck brings that heat inside. The compressor's job is to pump out \
whatever heat got in, so its work arrives with the truck. Waiting until night would be cheaper, but by then the potatoes at the bottom are sweating.
  figures: ["61% of the annual electricity bill is field heat", "crop arrives at 34 degrees Celsius"]
  doubt: A meter cannot tell crop heat from wall heat. They ran the same building full and sealed, then on loading days, and took the difference.
  leads_to: Then why does the subsidy pay for a new compressor?
"""

WRITE = """\
Write episode {n} of {total}, in full, from this treatment. You do not have the report. Everything factual comes from the treatment, and \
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
- {low} to {high} words of speech in total. Reach it by going further into the why and letting them argue, never with padding or repetition.
- One segment for each beat, with its heading. Each segment is a real stretch of conversation: 18 to 26 turns, 320 to 420 words. \
Short segments are the usual failing, so stay in each beat until Kabir could explain it to someone else. The opening belongs to the first segment.
- Within the first two minutes, work in that this comes from a report, who published it and what they looked at.
- For each turn, list the PDF pages its facts are on, from the treatment. Use an empty list if it states no fact.
- {ending}
- summary: 2 or 3 sentences for the episode notes that make someone want to listen. Plain and specific.
"""

POLISH = """\
You are the producer. This draft is accurate enough, but your job is to make it impossible to switch off. Measured on the \
draft: {metrics}

These lines were caught breaking the show's rules, so rewrite them and whatever around them needs to change:
{caught}

Read it aloud in your head as a listener on a bus. Wherever it sounds written, wherever someone lectures, wherever Kabir only \
exists to feed the next fact, or wherever three figures pile up, rewrite it. Specifically:
- Break up explanations so the understanding is built by both of them. Give Kabir real moves: a wrong guess, a suspicion, \
a restatement that is slightly off and gets fixed, a consequence Naina had not mentioned.
- Make the opening 30 seconds a hook that cannot be ignored, and give the turn in the story room to land.
- Cut any sentence that sounds like the report, any repeated reaction, any stock phrase.
- Keep every fact, figure, unit, term and hedge exactly right. Do not add facts. The finished \
script has {low} to {high} words. If the draft is shorter, let them stay longer with the why, the doubts and the consequences. Keep the segments and the page numbers.
Return the complete script.

{example}

DRAFT
{script}
"""

ENDING_MID = "End by settling this episode's question, with its limits. Then Kabir, bothered by something it leaves open, walks into the next episode's question: {next}"
ENDING_LAST = ("End on what should change, who would have to do it, and what still nobody knows. Close by returning to the place or number "
               "from the opening, which now means something different. No summary.")

CHECK = """\
You are the fact-checker for a podcast based on the attached report. Your job is to find errors before the listener hears them.
Compare every turn of the script with the PDF, charts and tables included. Report a turn only if it:
- states a figure that is wrong, or right but attached to the wrong unit, place, period, group or denominator
- confuses percent with percentage points, measured with modelled, or a recommendation with a finding
- gives a real plant, company, utility or official a motive, negligence or blame that the report does not
- drops a hedge or widens a claim beyond the sample studied
- does arithmetic that is wrong, or gives a comparison in words ("about a quarter", "more than double") that its figures do not support
- states a specific fact, date, event or figure that is not in the report
- replaces the report's technical term with a vague one
KABIR has not read the report. Do not report his questions, guesses or doubts, as long as NAINA puts a wrong one right. \
Do not report opinions, jokes, everyday comparisons, or general explanations of how equipment and institutions work, unless they are wrong. \
Do not report style. For each, give the turn number, what is wrong, what the report says, and the PDF page.
If the script is sound, return an empty list.
An automatic check could not find these in the PDF's text. They may be read from a chart, or be errors. Settle each one: \
if the report supports it, list it in confirmed with the page, otherwise report it as an issue:
{flags}

SCRIPT
{script}
"""

REPAIR = """\
The fact-checker found problems in this script. Rewrite only the turns listed, so that each is accurate and still \
flows from the turn before it to the turn after it. Keep it as short and as spoken as it was. If a claim has no support in the report, replace it with one \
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
FEEDER = re.compile(r"^(and |so |okay,? |but )*(what|which|how|why)\b[^.?!]{0,45}\?$", re.I)


def _obj(**props):
    return {"type": "object", "properties": props, "required": list(props)}


def _arr(items):
    return {"type": "array", "items": items}


S, I, B = {"type": "string"}, {"type": "integer"}, {"type": "boolean"}
PLAN_SCHEMA = _obj(
    thesis=S,
    short_title=S,
    evidence=_arr(_obj(id=S, kind={"type": "string", "enum": ["finding", "method", "caveat", "recommendation", "context"]},
                       statement=S, pages=_arr(I), core=B)),
    terms=_arr(_obj(term=S, gloss=S, say_as=S)),
    episodes=_arr(_obj(title=S, question=S, hook=S, turn=S, evidence_ids=_arr(S))))
TURN = _obj(speaker={"type": "string", "enum": list(HOSTS)}, text=S, style=S, pages=_arr(I))
TREATMENT_SCHEMA = _obj(opening=S, kabir_assumes=S, beats=_arr(_obj(heading=S, kabir_thinks=S, reveal=S, why=S, figures=_arr(S), doubt=S,
                                                                  leads_to=S, pages=_arr(I))), callback=S, left_out=S)
SCRIPT_SCHEMA = _obj(summary=S, segments=_arr(_obj(heading=S, turns=_arr(TURN))))
CHECK_SCHEMA = _obj(issues=_arr(_obj(turn=I, problem=S, report_says=S, page=I)),
                    confirmed=_arr(_obj(turn=I, figure=S, page=I)))
REPAIR_SCHEMA = _obj(turns=_arr(_obj(turn=I, text=S, pages=_arr(I))))
