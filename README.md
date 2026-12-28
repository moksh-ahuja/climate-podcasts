# Climate reports podcast

Finds new CEEW reports, turns each into a fact-checked two-voice podcast, and publishes it to a feed that Spotify and other podcast apps read. Runs once a day on GitHub Actions and costs nothing.

Independent and AI-generated. Not made, reviewed or endorsed by CEEW. Non-commercial. Only reports whose PDF carries a Creative Commons licence that allows adaptation are used, and every episode credits and links its report.

## Set it up (once)

1. Keep this repository **public**. Free GitHub Pages needs that, and Spotify has to be able to download the audio.
2. Create a Gemini key at https://aistudio.google.com/apikey, in a project with billing off, so it cannot charge you. Save it under Settings > Secrets and variables > Actions as `GEMINI_API_KEY`.
3. Under Settings > Pages, set Source to **GitHub Actions**.
4. Put a contact address in `config.yaml` under `show: email`. It is public. Spotify sends its verification code there.
5. Run it once: Actions > Podcast > Run workflow.
6. When the first episode is out, go to https://creators.spotify.com, choose Add a new show > Find an existing show, and paste `https://OWNER.github.io/REPOSITORY/feed.xml`. Spotify checks the feed by itself from then on.

## What a run does

1. Reads CEEW's sitemap and publications page. Anything unseen goes to the front of the queue. On the first run, everything already published becomes the backlog, newest first, back to the year in `config.yaml`.
2. Downloads the PDF and checks its licence. Gemini reads it whole, charts included, and lists the evidence before any script is written.
3. Writes each episode from that list, then checks it twice: code looks up every figure in the PDF's text, and a second Gemini call compares each claim with the report. Mistakes are rewritten and checked again.
4. Once every episode of the report has passed, voices them with Kokoro on GitHub's machine and stores the audio in a GitHub release.
5. Saves progress to `state.json` and `library/`, and publishes the feed. If a free allowance runs out, the next run carries on from there, without duplicates.

A script that still has an unsupported claim after two rewrites is never published. It is written afresh on the next days, three times, and then once a week. Other reports carry on meanwhile. GitHub emails you only when a run achieves nothing because something is broken, such as a refused key.

## Change things

- `config.yaml`: show name, publication types, how far back, reports per run, episode length, voices.
- `ceewcast/prompts.py`: how the show sounds. Edit the EDITORIAL text.
- `ceewcast/speech.py`: pronunciation. Add names to `IPA` as you hear them go wrong.
- A new source: add a class with `discover`, `resolve` and `download` to `ceewcast/sources.py`.

## Other commands

```
python -m ceewcast make URL --no-publish   # leave the MP3s in work/
python -m ceewcast status                  # what is published, failed or skipped
python -m pytest tests                     # needs pip install pytest
```
`make` and `run` read `GEMINI_API_KEY` from the environment. ffmpeg must be installed.
