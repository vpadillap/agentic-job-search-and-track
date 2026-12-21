"""Glassdoor's salaries of one company: the first step of a posting's salary research.

Two kinds of call, both logged out, paced, and with the cool-down of the other Glassdoor
salary pages (`glassdoor.SalaryPages`):

1. `titles`: find the company (its id is remembered), open its salaries in the profile's
   country, and list the job titles its people reported, with how many reports each has. When
   there are more than one page of them, the list is also filtered by a word of the job.
   The filter misses titles that do have the word, so it never decides alone that there are
   no reports. Several companies with the name: the agent chooses, the reader
   never guesses.
2. `reports`: open one of those titles and return its reports one by one (pay, years of
   experience, city, date), with an evidence draft per experience band.

Figures come only from the page's own data. A visitor sees them blurred on the page; no
account is used.
"""
from __future__ import annotations

import html as htmllib
import json
import random
import re
import statistics
import time
import unicodedata
import urllib.parse
from collections.abc import Callable
from datetime import date, timedelta

from .. import normalize
from ..errors import JobTrackerError
from ..paths import Paths
from . import glassdoor

SITE = glassdoor.SITE
MAX_AGE_DAYS = 548               # the project's limit for salary evidence (18 months)
FEW_REPORTS = 4                  # below this, a band's range is its lowest and highest pay
PERIODS = {"MONTHLY": "month", "ANNUAL": "year"}
EXPERIENCE = {"LESS_THAN_ONE": "less than 1 year", "ONE_TO_THREE": "1-3 years",
              "FOUR_TO_SIX": "4-6 years", "SEVEN_TO_NINE": "7-9 years",
              "TEN_TO_FOURTEEN": "10-14 years", "ABOVE_FIFTEEN": "15+ years"}
FLIGHT = re.compile(r"<script[^>]*>self\.__next_f\.push\((\[.*?\])\)</script>", re.S)
JOB_URL = re.compile(r"^https://www\.glassdoor\.com/Salary/[^/?#]+-EJI_IE(?P<id>\d+)\.[^/?#]+"
                     r"_IN(?P<country>\d+)\.htm$")


# ── addresses ─────────────────────────────────────────────────────────────

def _slug(name: str) -> str:
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-") or "company"


def search_url(company: str) -> str:
    return f"{SITE}/Search/results.htm?" + urllib.parse.urlencode({"keyword": company})


def titles_url(name: str, employer: int, country: dict, word: str | None = None) -> str:
    """The company's salaries in the country, all or filtered by a word of the job title."""
    slug, place = _slug(name), "-".join(p.capitalize() for p in country["place"].split("-"))
    start = len(slug) + 1
    return (f"{SITE}/Salary/{slug}-{place}-Salaries-EI_IE{employer}.0,{len(slug)}"
            f"_IL.{start},{start + len(place)}_IN{country['id']}.htm"
            + ("?" + urllib.parse.urlencode({"filter.jobTitleFTS": word}) if word else ""))


# ── pages ─────────────────────────────────────────────────────────────────

def _flight(page: str) -> str:
    """The page's own data, as the text its scripts carry."""
    parts = []
    for block in FLIGHT.findall(page):
        try:
            item = json.loads(block)
        except ValueError:
            continue
        if isinstance(item, list) and len(item) > 1 and isinstance(item[1], str):
            parts.append(item[1])
    return "".join(parts)


def _object(text: str, start: str) -> dict | None:
    """The JSON object that begins with `start`."""
    at = text.find(start)
    if at < 0:
        return None
    try:
        found, _ = json.JSONDecoder().raw_decode(text[at + start.index("{"):])
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def parse_companies(page: str) -> list[dict]:
    """The companies a search lists: id, name, and how many reviews and salaries each has."""
    found: dict[int, dict] = {}
    for card in page.split('data-test="company-card"')[1:]:
        employer = re.search(r"-EI_IE(\d+)\.", card)
        name = re.search(r'employerName[^"]*">([^<]+)<', card)
        if not employer or not name:
            continue
        counts = {label: count for count, label in re.findall(
            r"companyCount[^>]*>([^<]+)</span><span>(\w+)</span>", card)}
        found.setdefault(int(employer[1]), {
            "employer": int(employer[1]), "name": htmllib.unescape(name[1]).strip(),
            "reviews": counts.get("reviews"), "salaries": counts.get("salaries")})
    return list(found.values())


def _percentile(stats: dict | None, ident: str) -> int | None:
    for item in (stats or {}).get("percentiles") or []:
        if item.get("ident") == ident and isinstance(item.get("value"), int | float):
            return round(item["value"])
    return None


def parse_titles(page: str, employer: int, country: dict) -> tuple[list[dict], int] | None:
    """The reported job titles of a company's salary page and how many there are in all, or
    None when the page is not the one asked for (another company or country)."""
    data = _flight(page)
    listing = _object(data, '{"jobTitleCount":')
    if listing is None or f'"employerId":{employer},' not in data:
        return None
    place = str((listing.get("queryLocation") or {}).get("name") or "")
    if _slug(place).casefold() != country["place"].casefold():
        return None
    links = [(htmllib.unescape(title).strip(), htmllib.unescape(link)) for link, title in
             re.findall(r'<a[^>]*href="(/Salary/[^"]+-EJI_[^"]+)"[^>]*><h3[^>]*>([^<]+)</h3>',
                        page)]
    found = []
    for index, item in enumerate(listing.get("results") or []):
        title = str((item.get("jobTitle") or {}).get("text") or "").strip()
        link = links[index][1] if index < len(links) and links[index][0] == title else None
        pay = item.get("basePayStatistics")
        found.append({
            "title": title, "reports": item.get("salaryCount"),
            "latest": str(item.get("mostRecent") or "")[:10] or None,
            "currency": (item.get("currency") or {}).get("code"),
            "base_pay": {"low": _percentile(pay, "P25"), "median": _percentile(pay, "P50"),
                         "high": _percentile(pay, "P75")},
            "job_url": SITE + link if link else None})
    return found, int(listing.get("jobTitleCount") or len(found))


def parse_reports(page: str) -> dict | None:
    """The reports of one job title: {"currency", "reports"}; None when unreadable."""
    records = _object(_flight(page), '"individualSalariesForGoc":{')
    if records is None:
        return None
    reports = []
    for item in records.get("results") or []:
        pay = item.get("payForPayPeriod") or {}
        low, high = pay.get("totalPayAnonymityMinAmount"), pay.get("totalPayAnonymityMaxAmount")
        if not isinstance(low, int | float) or not isinstance(high, int | float):
            base = pay.get("basePayAmount")
            if not isinstance(base, int | float):
                continue
            low = high = base
        period = PERIODS.get(str(pay.get("payPeriod")))
        when = str(item.get("reviewDate") or "")[:10]
        if period is None or low <= 0 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", when):
            continue
        divide = 12 if period == "year" else 1
        years = str(item.get("yearsOfExperience") or "")
        reports.append({
            "title": item.get("jobTitle"), "amount_min": round(low / divide),
            "amount_max": round(high / divide),
            "experience": EXPERIENCE.get(years, years.lower().replace("_", " ") or None),
            "city": (item.get("city") or {}).get("name"), "date": when})
    return {"currency": str((records.get("currency") or {}).get("code") or ""),
            "reports": reports}


# ── evidence ──────────────────────────────────────────────────────────────

def _evidence(reports: list[dict], band: str, title: str, company: str, currency: str,
              url: str, country: str) -> dict:
    middles = sorted((r["amount_min"] + r["amount_max"]) / 2 for r in reports)
    if len(reports) < FEW_REPORTS:
        low = min(r["amount_min"] for r in reports)
        high = max(r["amount_max"] for r in reports)
        kind = "lowest to highest"
    else:
        quarters = statistics.quantiles(middles, n=4, method="inclusive")
        low, high, kind = round(quarters[0]), round(quarters[2]), "middle half"
    count = len(reports)
    return {
        "scope": "company", "source": "Glassdoor", "url": url,
        "summary": f"{title} at {company}, {band}: {count} report{'s' if count != 1 else ''}, "
                   f"{kind} {low}-{high}, median {round(statistics.median(middles))} "
                   f"{currency} per month (total pay)",
        "amount_min": low, "amount_max": high, "currency": currency, "period": "month",
        "sample_size": count, "observed_on": max(r["date"] for r in reports),
        "country": country}


def drafts(found: dict, title: str, company: str, url: str, country: str, today: date) -> dict:
    """The reports no older than 18 months, and one evidence draft per experience band."""
    since = (today - timedelta(days=MAX_AGE_DAYS)).isoformat()
    recent = [r for r in found["reports"] if since <= r["date"] <= today.isoformat()]
    bands: dict[str, list[dict]] = {}
    for report in recent:
        bands.setdefault(report["experience"] or "experience not stated", []).append(report)
    make = lambda reports, band: _evidence(  # noqa: E731
        reports, band, title, company, found["currency"], url, country)
    evidence = {band: make(reports, band) for band, reports in bands.items()}
    if len(bands) > 1:
        evidence["all experience"] = make(recent, "all experience")
    weak = {band: [text for text, is_so in (
        (f"only {len(reports)} report{'s' if len(reports) != 1 else ''}", len(reports) < 3),
        ("wide range", evidence[band]["amount_max"] > 2 * evidence[band]["amount_min"])) if is_so]
        for band, reports in [*bands.items(), *([("all experience", recent)]
                                                if len(bands) > 1 else [])]}
    return {"warnings": {band: texts for band, texts in weak.items() if texts},
            "reports": found["reports"], "too_old": len(found["reports"]) - len(recent),
            "evidence_by_experience": evidence}


# ── the reader ────────────────────────────────────────────────────────────

def salary(paths: Paths, words: str | list[str], company: str, *,
           employer: int | None = None, job_url: str | None = None,
           search_url_given: str | None = None,
           fetcher: glassdoor.FetcherFactory | None = None, today: date | None = None,
           clock: Callable[[], float] = time.time,
           sleep: Callable[[float], None] = time.sleep,
           rand: Callable[[], float] = random.random) -> dict:
    """The company's reported titles, or the reports of one title when `job_url` (from an
    earlier answer) is given. With more than one page of titles, those matching the first
    of up to three `words` that finds any come first, then the most reported."""
    words = glassdoor._titles(words)
    company = " ".join((company or "").split())
    key = normalize.company_key(company)
    if not key:
        raise JobTrackerError("invalid_company", "give the company's name with --company")
    match = JOB_URL.match(job_url) if job_url else None
    if job_url and not match:
        raise JobTrackerError("invalid_job_url", "--job-url takes a 'job_url' that an earlier "
                              "answer for this company listed")
    pages = glassdoor.SalaryPages(paths, search_url_given, fetcher or glassdoor.ScraplingFetcher,
                                  clock, sleep, rand)
    if match and int(match["country"]) != pages.country["id"]:
        raise JobTrackerError("invalid_job_url", "--job-url is for another country")
    cooling = pages.cooling(job_url or search_url(company))
    if cooling:
        return {**cooling, "tried": []}
    today = today or date.today()
    tried: list[dict] = []
    try:
        if job_url:
            _, page = pages.load(job_url)
            found = parse_reports(page)
            if found is None or not found["currency"]:
                return {"data": False, "url": job_url, "tried": [job_url],
                        "reason": "the page has no readable reports: it may have changed"}
            result = drafts(found, words[0], company, job_url, pages.code or "", today)
            return {"data": bool(result["evidence_by_experience"]), "url": job_url,
                    "tried": [job_url], **result,
                    **({} if result["evidence_by_experience"] else
                       {"reason": "every report is older than 18 months"})}

        known = glassdoor._settings(paths).get("employers") or {}
        name = company
        if employer is None and key in known:
            employer, name = known[key]["employer"], known[key]["name"]
        if employer is None:
            url = search_url(company)
            _, page = pages.load(url)
            listed = parse_companies(page)
            tried.append({"url": url, "companies": len(listed)})
            same = [c for c in listed if normalize.company_key(c["name"]) == key]
            if len(same) != 1:
                return {"data": False, "url": url, "tried": tried, "choose_company": listed[:8],
                        "reason": "several companies could be this one: choose with --employer"
                        if listed else "Glassdoor lists no company with this name"}
            employer, name = same[0]["employer"], same[0]["name"]
        titles: list[dict] = []
        most_reported: list[dict] = []
        total = 0
        readable = False
        for word in (None, *words):
            url = titles_url(name, employer, pages.country, word)
            _, page = pages.load(url)
            answer = parse_titles(page, employer, pages.country)
            tried.append({"title": word, "url": url,
                          "titles": None if answer is None else answer[1]})
            if answer is None:
                if word is None:
                    break                      # not this company's page: no word will help
                continue
            readable = True
            if word is None:
                pages.remember_employer(key, employer, name)
                most_reported, total = answer
                if total <= len(most_reported):
                    break                      # every title is already listed
            elif answer[0]:
                titles = answer[0]
                break
        shown = {t["job_url"] or t["title"] for t in titles}
        titles = titles + [t for t in most_reported if (t["job_url"] or t["title"]) not in shown]
        return {"data": bool(titles), "company": {"employer": employer, "name": name},
                "titles": titles, "titles_in_country": total, "tried": tried,
                **({} if titles else {"reason": "no reports of this company in this country"
                                      if readable else "the company's salary page could not be "
                                      "read for this country"})}
    except glassdoor.SalaryRefused as refused:
        return {**refused.result, "tried": tried}
    finally:
        pages.close()
