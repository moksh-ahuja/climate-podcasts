"""Puts episodes where podcast apps can find them: audio on GitHub Releases, and an RSS feed on GitHub Pages."""
from __future__ import annotations

import html
import os
import re
import shutil
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import requests

NOTICE = "Independent, AI-generated adaptation. The figures and findings are the report's; the opinions and comparisons are the show's own. Not made, reviewed or endorsed by {source}. Any errors are ours, not theirs."
LICENCE_URL = "https://creativecommons.org/licenses/by-nc/4.0/"

# Podcast apps keep the old picture if its address stays the same: when cover.jpg changes, change this name too.
COVER = "cover-5.jpg"


def licence_allows_adaptation(pages):
    """True only if the report itself carries a Creative Commons licence that permits adaptations."""
    # PDFs break these words across lines and with odd hyphens, so compare letters only.
    text = re.sub(r"[^a-z]", "", " ".join(pages[:8] + pages[-4:]).lower())
    m = re.search(r"creativecommonsattribution.{0,60}|ccbync|ccbysa|ccby", text)
    return bool(m) and not re.search(r"noderiv|ccbyncnd|ccbynd|licen[cs]esby(nc)?nd", text)


class Releases:
    """One GitHub release per report, holding its audio files."""

    def __init__(self, repo, token):
        self.api = f"https://api.github.com/repos/{repo}"
        self.repo, self.http = repo, requests.Session()
        self.http.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})

    def _ok(self, r):
        if not r.ok:
            raise RuntimeError(f"GitHub returned {r.status_code}: {r.text[:300]}")
        return r.json()

    def upload(self, tag, title, notes, path: Path):
        """Returns the file's public address. Safe to repeat: a file that is already there is reused."""
        r = self.http.get(f"{self.api}/releases/tags/{tag}", timeout=60)
        release = self._ok(r) if r.status_code != 404 else self._ok(self.http.post(
            f"{self.api}/releases", timeout=60, json={"tag_name": tag, "name": title, "body": notes, "make_latest": "false"}))
        for asset in release["assets"]:
            if asset["name"] == path.name:
                if asset["state"] == "uploaded" and asset["size"] == path.stat().st_size:
                    return asset["browser_download_url"]
                self.http.delete(asset["url"], timeout=60)       # left half-finished by an interrupted run
        with open(path, "rb") as f:
            asset = self._ok(self.http.post(release["upload_url"].split("{")[0], params={"name": path.name}, data=f, timeout=900,
                                            headers={"Content-Type": "audio/mpeg", "Content-Length": str(path.stat().st_size)}))
        return asset["browser_download_url"]


def clock(s):
    s = int(s)
    return f"{s // 3600}:{s % 3600 // 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


def notes(source, report, summary, chapters, pages):
    """Episode description. Spotify turns (1:23) into a link to that moment."""
    e = html.escape
    out = [f"<p>{e(summary)}</p>"]
    out += [f"<p>({clock(0 if i == 0 else t)}) - {e(h)}</p>" for i, (t, h) in enumerate(chapters)]
    out.append(f"<p>Based on: <a href=\"{e(report['url'])}\">{e(report['title'])}</a>, by {e(report['authors'] or source)}. {source}, {e(report['date'])}. "
               f"Adapted under <a href=\"{LICENCE_URL}\">CC BY-NC 4.0</a>. Facts are from PDF pages {', '.join(map(str, pages))}.</p>")
    out.append(f"<p>{NOTICE.format(source=source)}</p>")
    return "".join(out)


def feed(show, site, episodes):
    """RSS for every published episode. episodes: dicts saved by the pipeline."""
    q, t = quoteattr, escape
    image = f"{site}/{COVER}"
    owner = f"<itunes:owner><itunes:name>{t(show['author'])}</itunes:name><itunes:email>{t(show['email'])}</itunes:email></itunes:owner>" if show.get("email") else ""
    items = []
    for e in sorted(episodes, key=lambda e: (e["published"], e["number"]), reverse=True):
        chapters = "".join(f"<psc:chapter start={q(chapter_time(0 if i == 0 else s))} title={q(h)}/>" for i, (s, h) in enumerate(e["chapters"]))
        season = f"<itunes:season>{e['season']}</itunes:season>\n" if e.get("season") else ""
        items.append(f"""<item>
<title>{t(e['title'])}</title>
<guid isPermaLink="false">{t(e['guid'])}</guid>
<pubDate>{format_datetime(datetime.fromisoformat(e['published']))}</pubDate>
<link>{t(e['link'])}</link>
<description>{t(e['notes'])}</description>
<enclosure url={q(e['audio'])} length="{e['bytes']}" type="audio/mpeg"/>
<itunes:duration>{int(e['seconds'])}</itunes:duration>
{season}<itunes:episode>{e['number']}</itunes:episode>
<itunes:episodeType>full</itunes:episodeType>
<itunes:explicit>false</itunes:explicit>
<psc:chapters version="1.1">{chapters}</psc:chapters>
</item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:psc="http://podlove.org/simple-chapters">
<channel>
<title>{t(show['title'])}</title>
<link>{t(site)}/</link>
<atom:link href={q(site + '/feed.xml')} rel="self" type="application/rss+xml"/>
<description>{t(show['description'])}</description>
<language>en-in</language>
<itunes:author>{t(show['author'])}</itunes:author>
<itunes:image href={q(image)}/>
<itunes:category text="Science"><itunes:category text="Earth Sciences"/></itunes:category>
<itunes:explicit>false</itunes:explicit>
<itunes:type>episodic</itunes:type>
{owner}
{chr(10).join(items)}
</channel>
</rss>
"""


def chapter_time(s):
    return f"{int(s) // 3600:02}:{int(s) % 3600 // 60:02}:{int(s) % 60:02}"


def write_site(folder: Path, show, site, episodes):
    """Everything GitHub Pages serves."""
    folder.mkdir(exist_ok=True)
    (folder / "feed.xml").write_text(feed(show, site, episodes), encoding="utf-8")
    for name in ("cover.jpg", "cover-2.jpg", "cover-3.jpg", "cover-4.jpg", COVER):      # apps may still ask for an older name
        shutil.copy("cover.jpg", folder / name)
    rows = "".join(f"<li><a href={quoteattr(e['audio'])}>{escape(e['title'])}</a></li>" for e in sorted(episodes, key=lambda e: (e["published"], e["number"]), reverse=True))
    (folder / "index.html").write_text(f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>{escape(show['title'])}</title>"
        f"<body style='font:18px/1.5 system-ui;max-width:42rem;margin:3rem auto;padding:0 1rem'><h1>{escape(show['title'])}</h1><p>{escape(show['description'])}</p>"
        + (f"<p><a href={quoteattr(show['spotify'])}>Listen on Spotify</a></p>" if show.get("spotify") else "") +
        f"<p>Feed for podcast apps: <a href=feed.xml>{escape(site)}/feed.xml</a></p><ul>{rows}</ul></html>", encoding="utf-8")


def verify(site, episodes, title, tries=10, http=requests, sleep=time.sleep):
    """After publishing: are the public feed and cover up to date, and can the newest audio be downloaded? Returns 1 if not."""
    want = {e["guid"] for e in episodes}
    for left in reversed(range(tries)):
        try:
            r = http.get(f"{site}/feed.xml", params={"check": int(time.time())}, timeout=60)
            r.raise_for_status()
            root = ET.fromstring(r.content)
            have, name = {g.text for g in root.iter("guid")}, root.findtext("channel/title")
            broken = [e["audio"] for e in sorted(episodes, key=lambda e: e["published"])[-8:]
                      if int(http.head(e["audio"], allow_redirects=True, timeout=60).headers.get("Content-Length", 0)) != e["bytes"]]
            cover = http.head(f"{site}/{COVER}", params={"check": int(time.time())}, timeout=60)
            if not cover.ok or int(cover.headers.get("Content-Length", 0)) != Path("cover.jpg").stat().st_size:
                broken.append(COVER)
            if have == want and name == title and not broken:
                print(f"The public feed is fine: {name}, {len(have)} episodes, cover {COVER}")
                return 0
            problem = f"feed is called {name!r} and has {len(have)} of {len(want)} episodes, not reachable or out of date: {broken}"
        except (requests.RequestException, ET.ParseError) as e:
            problem = f"{type(e).__name__}: {e}"
        print(problem, flush=True)
        if left:
            sleep(30)
    return 1


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def from_environment():
    repo = os.environ["GITHUB_REPOSITORY"]
    owner, name = repo.split("/")
    return Releases(repo, os.environ["GITHUB_TOKEN"]), f"https://{owner.lower()}.github.io/{name}"
