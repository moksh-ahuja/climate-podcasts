# Above Normal

**India's climate research, in depth. A pipeline that turns long reports into podcasts, on its own and for free.**

![Above Normal cover](cover.jpg)

**Listen:** [start with this episode](https://github.com/moksh-ahuja/climate-podcasts/releases/download/distributed-solar-performance-pm-kusum-india/distributed-solar-performance-pm-kusum-india-1.mp3), on why ten solar plants built under one scheme earn so differently (18 minutes) · [Spotify](https://open.spotify.com/show/0AvcRjckk2Y5jMAZwRJln4) · [all episodes](https://moksh-ahuja.github.io/climate-podcasts/) · [RSS feed](https://moksh-ahuja.github.io/climate-podcasts/feed.xml)

## The problem

Think tanks publish careful, detailed work on energy, water and climate as long PDFs, and most people who would care about it never get through them. Summaries are easy to make, but they drop what makes the work worth reading: the numbers, the technical terms and the reasoning between them.

Above Normal watches for new reports from the [Council on Energy, Environment and Water](https://www.ceew.in) (CEEW) and turns each one into a single long episode, as long as the report needs. It is named after the phrase in every Indian weather forecast. Two hosts argue it through at length: Naina, who has read the report, and Kabir, who has not. The figures stay in. No one has to press a button, and nothing in it costs money.

## How it works

```mermaid
flowchart TD
    A[Look for reports every four hours] --> B{Licence allows adaptation?}
    B -- no --> X[Skip it, and say why]
    B -- yes --> C[Read the whole PDF, charts included.<br/>List the evidence with page numbers]
    C --> D[Plan one episode: its argument, in parts that do not overlap]
    D --> E[Write the next part,<br/>with everything before it at hand]
    E --> F[A second model reviews it<br/>as a demanding listener]
    F --> G[Rewrite with the PDF at hand]
    G --> H{Fact-check}
    H -- mistakes found --> I[Rewrite those lines]
    I --> H
    H -- still wrong after four rewrites --> Y[Not published. Start afresh another day]
    H -- passed, parts left --> E
    H -- all parts passed --> N{Read the whole script:<br/>is anything said twice?}
    N -- yes --> O[Cut it, and check the facts again]
    O --> N
    N -- no --> J[Record both voices in one conversation]
    J --> K{Listen back:<br/>was every line said?}
    K -- no --> J
    K -- yes --> M[Release the episode to Spotify<br/>and other podcast apps]
```

It runs on GitHub Actions. The scripts and voices come from Gemini's free tier, the audio sits in GitHub Releases, and the feed is a static file on GitHub Pages. There is no server and no database: the state is a JSON file in this repository.

## Choices worth explaining

- **The argument comes before the script.** Asked for a podcast, a model writes a chain of hooks. So the pipeline first works out what the report argues, step by step, and each part of the episode has to stand on the one before.
- **One report, one episode.** The first report came out as three episodes, each of which had to make sense alone. So each introduced the study again, and a listener who played all three heard the same things more than once. Now every finding belongs to exactly one part of one conversation, each part is written with the earlier ones at hand, and the finished script is read once more only to find what is said twice.
- **The fact-check is two checks.** Code looks for every spoken figure in the PDF's own text, because a model will vouch for a number that is not there. A model then compares each claim with the report, because code cannot tell whether a correct number is attached to the wrong place.
- **The free tier shapes the design.** Models are often overloaded and allowances run out in the middle of an episode. Every step is saved, so the next run picks up where the last one stopped. Only the best free models write, check and speak, and the show waits a day rather than use a weaker one. An episode is recorded in as few requests as possible, all by one voice model, even if that takes days.
- **Feedback is a text file.** [`listener-notes.md`](listener-notes.md) holds what real listeners said, and every script is reviewed against it.

## What it still gets wrong

- **The fact-check misses things.** Given an earlier script with three known faults, the current version caught two. It missed a figure that had been stretched to say more than it could. Treat an episode as a way into a report, never as a source to quote.
- **Leaving something out is harder to catch than getting it wrong.** One script compared a strong solar plant with a weak one and never said that the strong one had 20% more panels. Every sentence was true. The check now looks for this, but it cannot be complete.
- **The hosts have opinions, and those are not the report's.** They are written for the show. The episode notes say so.
- **The first report had human help.** Its scripts were read against the PDF, and some lines were corrected by hand, before release. Later ones go out without that.
- **It is at the mercy of free services.** An episode can take several days, and if Google changes its free tier, the models have to be replaced.
- **One source so far.** A new one needs its own small class in `ceewcast/sources.py`.

## Who made it

Built by [Moksh Ahuja](https://github.com/moksh-ahuja) with Claude Code: the idea, the requirements, the editorial bar and the listening are human, and most of the code was written by AI under that direction.

Independent, AI-generated and non-commercial. CEEW has not made, reviewed or endorsed it. Only reports whose PDF carries a Creative Commons licence that allows adaptation are used, and every episode credits and links its report.

---

# Running it yourself

## Set it up (once)

1. Keep this repository **public**. Free GitHub Pages needs that, and Spotify has to be able to download the audio.
2. Create a Gemini key at https://aistudio.google.com/apikey, in a project with billing off, so it cannot charge you. Save it under Settings > Secrets and variables > Actions as `CLIMATE_PODCASTS`.
3. Under Settings > Pages, set Source to **GitHub Actions**.
4. Under Settings > Environments, open `clock` (or create it), tick **Wait timer**, enter 240 and save. This is what starts the next run on time.
5. Put a contact address in `config.yaml` under `show: email`. It is public. Spotify sends its verification code there.
6. Run it once: Actions > Podcast > Run workflow.
7. When the first episode is out, go to https://creators.spotify.com, choose Add a new show > Find an existing show, and paste `https://OWNER.github.io/REPOSITORY/feed.xml`. Spotify checks the feed by itself from then on.

## What a run does

1. Reads CEEW's sitemap and publications page. Anything unseen goes to the front of the queue. On the first run, everything already published becomes the backlog, which is off unless `backlog: true` is set in `config.yaml`. Older reports listed there under `first` are made before anything else, in that order, and those under `wanted` after any new ones.
2. Downloads the PDF and checks its licence. The writing model reads it whole and lists the evidence before any script is written.
3. Plans one episode in parts, and gives every piece of evidence to exactly one of them. Writes each part from its list as a conversation between Naina, who has read the report, and Kabir, who has not. A second model then reviews it as a demanding listener, and it is rewritten to answer that review. Then it checks it twice: code looks up every figure in the PDF's text, and a second model call compares each claim with the report. Mistakes are rewritten and checked again. When all parts have passed, the whole script is read once more for anything said twice, and whatever is cut is checked again.
4. Voices the finished script with Google's Indian English voices, both hosts in one conversation, listens back to catch skipped lines, and stores the audio in a GitHub release.
5. Saves progress to `state.json` and `library/`, and publishes the feed. If a free allowance runs out, the next run carries on from there, without duplicates.

A script that still has a false or unsupported claim, or still repeats itself, after four rewrites is never published. It is tried again on the next two days, then once a week, and other reports go ahead of it from then on. 
## When something needs you

You do not have to watch it. When a person is needed, the show opens an issue here that says what happened and what to do, and GitHub emails it to you. The issue closes by itself once the problem has gone. It covers a refused key, models that Google has withdrawn, a source site that cannot be read for two days, a report that failed three times or was left out, no episode for ten days, and a workflow that did not finish. Small troubles, such as an overloaded model, are waited out in silence. One issue asks for nothing: "Still being made" tells you, after four days, that an episode is waiting for free allowances and has not broken.

Keep GitHub's emails on for this repository: Watch > All activity, or at least Participating and @mentions.

## Turn the schedule on or off

The schedule is the `schedule:` block in `.github/workflows/podcast.yml`. If it is missing, add this under `on:`, and remove it to stop:

```
  schedule:
    - cron: "23 1,5,9,13,17,21 * * *"     # UTC. Six chances a day, as free models are often overloaded
```

GitHub's schedules are not dependable: runs can start half a day late, or never. So the show also keeps its own clock. Each run leaves a `Next run` behind, which waits four hours in the `clock` environment and then starts the show again. `watch.yml` is a third chance: it looks every hour whether a turn was missed. To stop everything, disable all three workflows in the Actions tab.

## Reading a run yourself

Open the Actions tab and click the latest Podcast run. The summary says what happened, and the log of "Make podcasts" shows each model's answers.

| You see | Do this |
|---|---|
| `503`, or "overloaded" | Nothing. The next run carries on. |
| "free allowances are used up" | Nothing. Google's resets at midnight Pacific time. |
| "refused the key" | Create a new key and replace the secret. |
| "withdrawn" or "trying ..." | Google retired a model. The next in the list is used if there is one, and when all have gone, a current one stands in. Put good current names in `config.yaml`. |
| "asked for proof of being human" | The source site turned the run away. It is tried again every four hours. |
| "attempt 3" or `failed` | It is tried again weekly. To retry now, run the workflow with the report's address. |
| Nothing new is ever found | CEEW may have changed its site. Fix `discover` or `resolve` in `ceewcast/sources.py`. |

`lab` is the main branch, and the show runs from it. `trial` holds experiments only, and `main` is unused.

## Change things

- `config.yaml`: show name, older reports you want, publication types, reports per run, length of the parts, models, voices.
- `listener-notes.md`: what listeners liked and did not. Every script is reviewed against it before recording, so this is the easiest way to change the show.
- `ceewcast/prompts.py`: how the show sounds. Edit the EDITORIAL and EXAMPLE text.
- `ceewcast/speech.py`: pronunciation. Add names to `SAY` as you hear them go wrong.
- Another voice service: `narrate` in `ceewcast/audio.py` is the only part that knows about voices.
- A new source: add a class with `discover`, `resolve` and `download` to `ceewcast/sources.py`.

## Other commands

```
python -m ceewcast make URL --no-publish   # leave the MP3s in work/
python -m ceewcast status                  # what is published, failed or skipped
python -m pytest tests                     # needs pip install pytest
```
`make` and `run` read `GEMINI_API_KEY` from the environment.  Install the rest with `pip install -r requirements.txt`.
