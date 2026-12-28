"""The editorial brain of the show. Change the sound of the podcast here."""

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
a household, a number that looks wrong. No welcome, no "today we're talking about". The report and its authors come in \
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
- Never written-sounding: no "moreover", "notably", "underscores", "the authors characterise". No lists read aloud, no \
headings, no "Figure 3", no "page 12". No sentence that could be pasted from the report.
- Banned because every AI podcast says them: "wow", "great question", "absolutely", "exactly", "fascinating", "let's \
dive in", "deep dive", "unpack", "game changer", "it's not just X, it's Y", "buckle up", "at the end of the day", "here's \
the thing", "that's the million-dollar question".

TERMS
- Keep the report's own technical terms. When one first matters, make its meaning clear through the conversation, then \
use it freely as a word they both now own. An everyday comparison is welcome if it makes a mechanism click, but it comes \
beside the term and never replaces it.
- Expand an acronym once if the expansion helps, then use it.

NUMBERS
- Keep them exact, with the unit and what they are a share of. Percent and percentage points are different things. So \
are capacity and generation, and installed and sanctioned.
- One number at a time. Set it up so the listener wants it, say it, then let someone react to what it means. Never two \
or three figures strung together in a sentence unless they are being compared.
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

DELIVERY
- style: how the line is said, in two to five words, such as "amused, a bit incredulous" or "slower, serious". Leave it \
empty for most turns.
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
NAINA: So what does a compressor actually do in a cold store? It's not keeping things cold. The walls do that. It's pulling out the heat that leaks in, |right| plus whatever heat walks in through the door.
KABIR: Walks in, as in, on the potatoes.
NAINA: On the potatoes! They call it field heat. A truck comes in at noon, the crop's sitting at 34 degrees, and all of that has to go somewhere.
KABIR: So he isn't choosing two o'clock. The trucks are choosing it for him.
NAINA: The trucks are choosing it. And that turns out to be 61% of his bill.
KABIR: Sixty-one. From the trucks?
NAINA: From field heat. Not from the building, not from the old compressor everyone wants to replace.
KABIR: Wait, but isn't the subsidy for the compressor?
NAINA: <short pause> The subsidy is for the compressor.
KABIR: Oh no.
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
and no more: 1 or 2 for a short brief, usually 2 to 4 for a full report, at most {most}. Every core entry belongs to \
at least one episode. Methods go where they matter to a finding, not in an episode of their own. question is a puzzle a \
curious person would want solved, not a topic. hook is the most intriguing concrete thing in the evidence to open on. turn is \
the finding that changes how the first half of the episode looks. A title is specific and under 70 characters, \
makes someone want to press play, and has no episode number, no "episode" and not the short_title.

4. short_title: the subject of the report in at most 28 characters, to start every episode title, such as "PM-KUSUM solar".

Report: {title}
Type: {kind}. Published: {date}. The PDF has {pages} pages.
"""

WRITE = """\
Write episode {n} of {total}, in full.

Report: {title} ({source}, {date})
Whole series:
{outline}

This episode
Title: {ep_title}
Question it answers: {question}
Opening: {hook}
The turn: {turn}

Evidence to draw on. The core items must come through, in conversation, not as a list. Use the others only where they help. Check each against the PDF as you go:
{evidence}

Terms:
{terms}

{previous}

{example}

Requirements
- {low} to {high} words of speech in total. Reach it by going further into the why, never with padding or repetition.
- 5 or 6 segments of 300 to 480 words each, each with a short heading for the chapter list.
- For each turn, list the PDF pages its facts are on (counting from the first page of the file). Use an empty list if it states no fact.
- {ending}
- summary: 2 or 3 sentences for the episode notes that make someone want to listen.
"""

POLISH = """\
You are the producer. This draft is accurate enough, but your job is to make it impossible to switch off. Measured on the \
draft: {metrics}

Read it aloud in your head as a listener on a bus. Wherever it sounds written, wherever someone lectures, wherever Kabir only \
exists to feed the next fact, or wherever three figures pile up, rewrite it. Specifically:
- Break up explanations so the understanding is built by both of them. Give Kabir real moves: a wrong guess, a suspicion, \
a restatement that is slightly off and gets fixed, a consequence Naina had not mentioned.
- Make the opening 30 seconds a hook that cannot be ignored, and give the turn in the story room to land.
- Cut any sentence that sounds like the report, any repeated reaction, any stock phrase.
- Keep every fact, figure, unit, term and hedge exactly right. Do not add facts. Keep the length between {low} and {high} words, \
and keep the segments and the page numbers.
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
SCRIPT_SCHEMA = _obj(summary=S, segments=_arr(_obj(heading=S, turns=_arr(TURN))))
CHECK_SCHEMA = _obj(issues=_arr(_obj(turn=I, problem=S, report_says=S, page=I)),
                    confirmed=_arr(_obj(turn=I, figure=S, page=I)))
REPAIR_SCHEMA = _obj(turns=_arr(_obj(turn=I, text=S, pages=_arr(I))))
