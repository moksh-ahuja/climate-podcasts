# Green Flag

Finds new CEEW reports, turns each into a fact-checked two-voice podcast, and publishes it to a feed that Spotify and other podcast apps read. Runs entirely on GitHub, with your own free keys, and costs nothing. No other computer or account is involved.

Independent and AI-generated. Not made, reviewed or endorsed by CEEW. Non-commercial. Only reports whose PDF carries a Creative Commons licence that allows adaptation are used, and every episode credits and links its report.

## Set it up (once)

1. Keep this repository **public**. Free GitHub Pages needs that, and Spotify has to be able to download the audio.
2. Create a Gemini key at https://aistudio.google.com/apikey, in a project with billing off, so it cannot charge you. Save it under Settings > Secrets and variables > Actions as `CLIMATE_PODCASTS`.
3. Under Settings > Pages, set Source to **GitHub Actions**.
4. Put a contact address in `config.yaml` under `show: email`. It is public. Spotify sends its verification code there.
5. Run it once: Actions > Podcast > Run workflow.
6. When the first episode is out, go to https://creators.spotify.com, choose Add a new show > Find an existing show, and paste `https://OWNER.github.io/REPOSITORY/feed.xml`. Spotify checks the feed by itself from then on.

## What a run does

1. Reads CEEW's sitemap and publications page. Anything unseen goes to the front of the queue. On the first run, everything already published becomes the backlog, which is off unless `backlog: true` is set in `config.yaml`. Older reports listed there under `first` are made before anything else, in that order, and those under `wanted` after any new ones.
2. Downloads the PDF and checks its licence. The writing model reads it whole and lists the evidence before any script is written.
3. Writes each episode from that list as a conversation between Naina, who has read the report, and Kabir, who has not. A second model then reviews it as a demanding listener, and it is rewritten to answer that review. Then it checks it twice: code looks up every figure in the PDF's text, and a second model call compares each claim with the report. Mistakes are rewritten and checked again.
4. Once every episode of the report has passed, voices them with Google's Indian English voices, both hosts in one conversation, listens back to catch skipped lines, and stores the audio in a GitHub release.
5. Saves progress to `state.json` and `library/`, and publishes the feed. A report's episodes all appear in the feed together, once the last one is ready. If a free allowance runs out, the next run carries on from there, without duplicates.

A script that still has a false or unsupported claim after two rewrites is never published. It is written afresh on the next days, three times, and then once a week. Other reports carry on meanwhile. GitHub emails you only when a run achieves nothing because something is broken, such as a refused key.

## Turn the schedule on or off

The schedule is the `schedule:` block in `.github/workflows/podcast.yml`. If it is missing, add this under `on:`, and remove it to stop:

```
  schedule:
    - cron: "23 1,5,9,13,17,21 * * *"     # UTC. Six chances a day, as free models are often overloaded
```

## When something goes wrong

Open the Actions tab and click the latest Podcast run. The summary says what happened, and the log of "Make podcasts" shows each model's answers.

| You see | Do this |
|---|---|
| `503`, or "overloaded" | Nothing. The next run carries on. |
| "free allowances are used up" | Nothing. Google's resets at midnight Pacific time. |
| "refused the key" | Create a new key and replace the secret. |
| "is not available to this key" | The model was retired. Put a current name in `config.yaml`. |
| "attempt 3" or `failed` | It is tried again weekly. To retry now, run the workflow with the report's address. |
| Nothing new is ever found | CEEW may have changed its site. Fix `discover` or `resolve` in `ceewcast/sources.py`. |

`lab` is the main branch, and the show runs from it. `trial` holds experiments only, and `main` is unused.

## Change things

- `config.yaml`: show name, older reports you want, publication types, reports per run, episode length, models, voices.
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
