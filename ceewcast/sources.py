"""Where reports come from. Add a class with discover() and resolve() to add a source."""
from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

USER_AGENT = "report-podcast/1.0 (personal, non-commercial)"
MONTHS = "January February March April May June July August September October November December".split()


class SiteBlocked(Exception):
    """The site is down or turns automatic readers away. Nothing is wrong with the report, so try again later."""


@dataclass
class Report:
    key: str
    url: str
    title: str
    kind: str
    date: str          # "2026-12" or ""
    pdf_url: str       # "" when the publication has no PDF on the source's own site
    authors: str = ""

    def as_dict(self):
        return asdict(self)


class Ceew:
    name = "CEEW"
    base = "https://www.ceew.in"
    crawl_delay = 10   # requested by the site's robots.txt

    def __init__(self):
        self.http = requests.Session()
        self.http.headers["User-Agent"] = USER_AGENT
        self._last = 0.0
        self.sleep = time.sleep

    def _get(self, url, **kw):
        wait = self.crawl_delay - (time.monotonic() - self._last)
        if self._last and wait > 0:
            time.sleep(wait)
        for attempt in range(3):
            try:
                r = self.http.get(url, timeout=60, **kw)
                challenged = r.headers.get("cf-mitigated") or b"<title>Just a moment" in r.content[:2000]
                if r.status_code < 500 and r.status_code not in (403, 429) and not challenged:
                    break
                problem = "asked for proof of being human" if challenged else f"answered {r.status_code}"
            except requests.RequestException as e:
                problem = type(e).__name__
            print(f"  {url}: {problem}", flush=True)
            if attempt == 2:
                self._last = time.monotonic()
                raise SiteBlocked(f"{url}: {problem}")
            self.sleep(self.crawl_delay * 3 * (attempt + 1))
        self._last = time.monotonic()
        r.raise_for_status()
        return r

    @staticmethod
    def key(url):
        """Stable id for a publication: its path without the /publications/ part."""
        path = unquote(urlparse(url).path).strip("/")
        m = re.fullmatch(r"(?:(\w+)/)?publications/([^/]+)", path)
        if not m or m.group(2) == "page":
            return None
        slug = re.sub(r"[^a-z0-9]+", "-", m.group(2).lower()).strip("-")
        return f"{m.group(1)}-{slug}" if m.group(1) else slug

    def discover(self):
        """{key: url}, newest first. Uses the sitemap plus the first listing page;
        the site's robots.txt asks crawlers not to walk the paginated listing."""
        found = {}
        listing = BeautifulSoup(self._get(self.base + "/publications").content, "html.parser")
        for a in listing.find_all("a", href=True):
            url = urljoin(self.base, a["href"]).split("?")[0].split("#")[0]
            if urlparse(url).netloc.endswith("ceew.in") and (k := self.key(url)):
                found.setdefault(k, url)
        on_listing = len(found)
        rows = []
        for i, node in enumerate(ET.fromstring(self._get(self.base + "/sitemap.xml").content)):
            row = {c.tag.split("}")[-1]: (c.text or "").strip() for c in node}
            rows.append((row.get("lastmod", "")[:4], i, row.get("loc", "")))
        locs = [url for _, _, url in sorted(rows, reverse=True)]
        # The sitemap runs roughly oldest to newest, but some very old pages were added last; the year each was
        # last changed sorts those to the back.
        for url in locs:
            if k := self.key(url):
                found.setdefault(k, url)
        if on_listing < 5 or len(found) < 100:
            raise RuntimeError(f"CEEW's site looks different: {on_listing} publications on the listing page, "
                               f"{len(found)} in total. Detection needs a look.")
        return found

    def resolve(self, key, url):
        report = parse_publication(key, url, self._get(url).content)
        if not report.kind:                # never take a page that cannot be read for a type that is not wanted
            raise RuntimeError(f"the publication page has no type on it, so CEEW may have changed its design: {url}")
        return report

    def download(self, report, path: Path):
        r = self._get(report.pdf_url)
        if not r.content.startswith(b"%PDF"):
            raise RuntimeError(f"Not a PDF: {report.pdf_url}")
        tmp = path.with_suffix(".part")
        tmp.write_bytes(r.content)
        tmp.replace(path)


SOURCES = {"ceew": Ceew}


def parse_publication(key, url, html):
    """Reads a publication page. CEEW has two page designs, before and after about 2024."""
    page = BeautifulSoup(html, "html.parser")

    def text(selector):
        e = page.select_one(selector)
        return re.sub(r"\s+", " ", e.get_text(" ", strip=True)) if e else ""

    title = text(".upper .field-name-field-tittle") or text("h1.pubdtl-head")
    subtitle = text(".upper .field-name-field-subtittle") or text("h2.pubdtl-subhead")
    if not title:
        og = page.find("meta", property="og:title")
        title = og["content"].strip() if og else key
    if subtitle:
        title += (" " if title[-1] in "?!:" else ": ") + subtitle
    kind = text(".upper .report") or text(".sharetextcls em")
    m = re.search(rf"({'|'.join(MONTHS)}),?\s+(\d{{4}})", text(".upper .date") or text(".sharetextcls p.f14"))
    date = f"{m.group(2)}-{MONTHS.index(m.group(1)) + 1:02}" if m else ""

    pdfs = []
    for a in page.find_all("a", href=re.compile(r"\.pdf($|\?)", re.I)):
        link = urljoin(url, a["href"])
        label = a.get_text(" ", strip=True).lower()
        if urlparse(link).netloc.endswith("ceew.in") and "download" in label:
            pdfs.append((0 if label in ("download study", "download report", "download pdf") else 1, len(pdfs), link))
    return Report(key, url, title, kind.lower(), date, min(pdfs)[2] if pdfs else "", text(".upper .field-name-field-authors-") or text(".sharetextcls p.f14 strong"))
