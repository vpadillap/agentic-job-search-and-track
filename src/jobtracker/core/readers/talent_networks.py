"""Talent networks: the reading part of each talent network's provider file.

Talent networks are companies that find IT people (mostly in Latin America) and place
them with client companies in other countries, for example FullStack, Jobsity, Howdy,
or Talently. Each one is its own provider (`providers/<key>.md`), so the user can turn
each on or off, or remove it. Each publishes its open jobs in its own way, so this
module knows each company and reads it through its public source: its own public data
(FullStack, Jobsity, Talently, BEON.tech), its careers page and the posting's
structured data (Howdy), or the public data of the job board it uses (Lever, Ashby,
Teamtailor, Greenhouse, Workable). No account, no sign-in, standard library only.

A company's list is read once per run and kept in the capture folder; every title of
the run is matched against the kept list. A company that does not answer, answers with
a server error, or keeps asking to slow down pauses (a cool-down, never a closure); one
whose answer is not what the reader expects is closed for the run, as the site may have
changed.
"""
from __future__ import annotations

import email.utils
import html
import json
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from .. import db, providers
from ..errors import JobTrackerError
from ..paths import Paths
from . import common
from .glassdoor import plain_text

USER_AGENT = "jobtracker (local job-search assistant; public job data)"
MAX_PAGES = 20                     # pages of one company's list, at most
REMOTE_WORDS = ("remote", "remoto", "remota", "fully remote", "telecommute")
WORLD_WORDS = ("worldwide", "anywhere", "global", "work from anywhere")


@dataclass(frozen=True)
class Company:
    key: str          # its provider id (providers/<key>.md)
    name: str
    kind: str         # how its jobs are read (see READERS below)
    source: str = ""  # the board name or address the kind needs


COMPANIES = (
    Company("fullstack", "FullStack", "fullstack"),
    Company("jobsity", "Jobsity", "jobsity"),
    Company("howdy", "Howdy", "howdy"),
    Company("talently", "Talently", "talently"),
    Company("beon", "BEON.tech", "beon"),
    Company("coderio", "Coderio", "lever", "coderio"),
    Company("bluecoding", "Blue Coding", "lever", "bluecoding"),
    Company("silverdev", "Silver.dev", "ashby", "silver"),
    Company("devsavant", "DevSavant", "ashby", "devsavant"),
    Company("ioet", "ioet", "teamtailor", "https://ioet.na.teamtailor.com"),
    Company("vairix", "VAIRIX", "teamtailor", "https://careers.vairix.com"),
    Company("wizeline", "Wizeline", "greenhouse", "wizeline"),
    Company("azumo", "Azumo", "workable", "azumo"),
)
BY_KEY = {company.key: company for company in COMPANIES}

FULLSTACK_API = "https://api-v1.fullstack.com/api/job-postings"
JOBSITY_API = "https://newcareers-api.jobsity.com/graphql"
JOBSITY_QUERY = ('{ openings(filters:{isClosed:{eq:false}}, pagination:{limit:300}, '
                 'sort:"publishedAt:desc") { title slug description publishedAt '
                 'countries { country } bulletLists { name bullets { show description } } } }')
HOWDY = "https://www.howdylatam.com"
TALENTLY = "https://talently.tech/trabajos"
BEON_API = "https://beon.tech/api/jobs?page=0&pageSize=100&order=desc"

# (status, body[, Retry-After]); the third item is optional. `data` makes it a POST.
Getter = Callable[..., tuple]


def http_get(url: str, data: bytes | None = None) -> tuple[int, str, str | None]:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json, text/html, */*"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
            return response.status, response.read().decode("utf-8", "replace"), None
    except urllib.error.HTTPError as error:
        return (error.code, error.read().decode("utf-8", "replace"),
                error.headers.get("Retry-After"))


class CompanyProblem(Exception):
    """The company's list could not be read. `pause`: it did not answer or answered with
    a server error, so a cool-down and the same run goes on; otherwise its answer is not
    what the reader expects (the site may have changed)."""

    def __init__(self, detail: str, pause: bool = False) -> None:
        super().__init__(detail)
        self.detail, self.pause = detail, pause


# ── small helpers ─────────────────────────────────────────────────────────

def _clean(text: object) -> str:
    return " ".join(str(text or "").split())


def _day(value: object) -> str | None:
    """An ISO date from an ISO stamp, a millisecond epoch, or an RFC 822 date."""
    if isinstance(value, int | float) and not isinstance(value, bool) and value > 0:
        seconds = value / 1000 if value > 10**11 else value
        return datetime.fromtimestamp(seconds, UTC).date().isoformat()
    text = str(value or "").strip()
    if re.match(r"\d{4}-\d{2}-\d{2}", text):
        return text[:10]
    if text:
        try:
            return email.utils.parsedate_to_datetime(text).date().isoformat()
        except (TypeError, ValueError, IndexError):
            return None
    return None


def _html_text(value: object) -> str:
    return plain_text(html.unescape(str(value or "")))


def _blocks_text(blocks: object) -> str:
    """Plain text of rich-text blocks ([{type, children: [{text}]}])."""
    if isinstance(blocks, str):
        return blocks
    parts: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            if isinstance(node.get("text"), str):
                parts.append(node["text"])
            walk(node.get("children"))
    walk(blocks)
    return "".join(parts).strip()


def _sections(*pairs: tuple[str | None, str]) -> str:
    """Headed sections in order, empty ones left out."""
    out = []
    for heading, body in pairs:
        body = (body or "").strip()
        if body:
            out.append(f"{heading}\n{body}" if heading else body)
    return "\n\n".join(out)


def nuxt_items(page: str) -> list:
    """The resolved objects of a Nuxt page's data (`__NUXT_DATA__`): a flat list where
    values are indexes into the same list."""
    match = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', page or "", re.S)
    if not match:
        return []
    flat = json.loads(match.group(1))
    wrappers = {"Reactive", "ShallowReactive", "Ref", "ShallowRef", "EmptyRef"}

    def resolve(value: object, depth: int = 0) -> object:
        if depth > 12:
            return None
        if isinstance(value, bool) or value is None:
            return value
        if isinstance(value, int):
            if not 0 <= value < len(flat):
                return value
            value = flat[value]
            if isinstance(value, int) and not isinstance(value, bool):
                return value
        if isinstance(value, dict):
            return {k: resolve(v, depth + 1) for k, v in value.items()}
        if isinstance(value, list):
            if value and value[0] in wrappers and len(value) == 2:
                return resolve(value[1], depth + 1)
            return [resolve(v, depth + 1) for v in value]
        return value
    return [resolve(index) for index, item in enumerate(flat) if isinstance(item, dict)]


def json_ld_posting(page: str) -> dict | None:
    """The page's schema.org JobPosting, if it has one."""
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>',
                            page or "", re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else [data]:
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                return item
    return None


# ── where a posting is open ───────────────────────────────────────────────

def _words_text(texts: list[str]) -> str:
    return " | ".join(" ".join(common.words(t)) for t in texts if t)


def _has(text: str, word: str) -> bool:
    phrase = " ".join(common.words(word))
    return bool(phrase) and re.search(rf"\b{re.escape(phrase)}\b", text) is not None


def open_to_country(texts: list[str], places: list[str], regions: list[str]) -> bool:
    """Kept when the posting names the country or one of its cities, names the region or
    the whole world, or says nothing about where beyond "remote" (these companies hire
    across Latin America; the agent reads the text). Dropped when it names only other
    places."""
    text = _words_text(texts)
    if any(_has(text, p) for p in places) or any(_has(text, r) for r in regions) \
            or any(_has(text, w) for w in WORLD_WORDS):
        return True
    rest = text
    for word in sorted(REMOTE_WORDS + ("multiple locations", "hybrid", "full time", "fully"),
                       key=len, reverse=True):
        rest = re.sub(rf"\b{re.escape(word)}\b", " ", rest)
    return not re.sub(r"[^a-z]+", "", rest)


def settings_path(paths: Paths, provider: str) -> Path:
    return paths.home / "provider-settings" / f"{provider}.json"


def country_words(paths: Paths, provider: str, country: str | None,
                  place_words: str | None) -> tuple[list[str], list[str]]:
    """Place and region words for the country: the provider file's table, the user's saved
    words, or words the user gave now (saved for later). The first place word is the
    country's English name."""
    code = (country or "").upper()
    if not code:
        raise JobTrackerError("missing_country", "The profile has no country. Set it in /setup.")
    path = settings_path(paths, provider)
    settings = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    settings.setdefault("countries", {})
    table = providers._countries_table(
        (providers.providers_dir() / f"{provider}.md").read_text(encoding="utf-8")) or {}
    row = table.get(code)
    split = lambda words: [w.strip() for w in re.split(r"[;,]", words or "") if w.strip()]  # noqa: E731
    if place_words:
        settings["countries"][code] = {"places": split(place_words),
                                       "regions": split(row[2]) if row and len(row) > 3 else []}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(settings, ensure_ascii=False, indent=1), encoding="utf-8")
    saved = settings["countries"].get(code)
    if saved:
        return saved["places"], saved.get("regions") or []
    if row and len(row) >= 4:
        return split(row[1]), split(row[2])
    raise JobTrackerError(
        "missing_country", f"The place words of {provider} for {code} are not known yet. Ask the "
        "user which words mark a job as being in their country (the country's English name "
        "first, then its Spanish name and main cities), and pass them with --place-words "
        "\"Chile; Santiago; Valparaíso\" (they are saved, so this is asked once).",
        country=code)


# ── one company's list: requests and their normalized jobs ────────────────
#
# A job is a dict: id, url, title, company, location, places (texts saying where it is
# open), posted_at, description (None: read it from `detail`), and site hints.

class Fetcher:
    """Paced requests for one call, each one saved in the capture folder and repeated
    after a throttle (common.attempt); still throttled after the retries, it raises
    common.Stop("throttled")."""

    def __init__(self, ctx: common.Context, state: dict, summary: dict, get: Getter,
                 clock: Callable[[], float], sleep: Callable[[float], None],
                 rand: Callable[[], float]) -> None:
        self.ctx, self.state, self.summary, self._get = ctx, state, summary, get
        self.clock, self.sleep, self.rand = clock, sleep, rand

    def text(self, url: str, data: bytes | None = None) -> str:
        return common.attempt(lambda: self._once(url, data), self.state,
                              min_seconds=self.ctx.min_seconds, clock=self.clock,
                              sleep=self.sleep, rand=self.rand)

    def json(self, url: str, data: bytes | None = None) -> object:
        body = self.text(url, data)
        try:
            return json.loads(body)
        except ValueError:
            raise CompanyProblem(f"unreadable answer from {url}") from None

    def _once(self, url: str, data: bytes | None) -> str:
        """One request. The pause is per site (host): a company's own site and the job
        board it uses never wait for each other."""
        host = urllib.parse.urlparse(url).netloc
        last = self.state.setdefault("last_by_host", {}).get(host, 0.0)
        wait = last + self.ctx.min_seconds - self.clock()
        if last and wait > 0:
            self.sleep(wait)
        self.state["requests"] += 1
        self.summary["requests"] += 1
        rest: list = []
        try:
            status, body, *rest = self._get(url) if data is None else self._get(url, data)
        except (OSError, ValueError) as error:
            status, body = None, str(error)
        self.state["last_request_at"] = self.state["last_by_host"][host] = self.clock()
        (self.ctx.folder / f"{self.ctx.provider}-{self.state['requests']}.txt").write_text(
            body or "", encoding="utf-8")
        common.save_state(self.ctx, self.state)
        retry_after = common.parse_retry_after(rest[0] if rest else None, self.clock())
        if common.soft_status(status, retry_after):
            raise common.Throttle(f"{status} from {url}", retry_after)
        if status is None:
            raise CompanyProblem(f"no answer from {url}: {body}", pause=True)
        if status >= 500:
            raise CompanyProblem(f"{status} from {url}", pause=True)
        if status != 200:
            raise CompanyProblem(f"{status} from {url}")
        return body


def _fullstack(company: Company, fetch: Fetcher, country_name: str | None) -> list[dict]:
    if not country_name:
        raise CompanyProblem("the profile has no country: FullStack lists jobs by country")
    groups: dict[str, dict] = {}
    for page in range(1, MAX_PAGES + 1):
        query = urllib.parse.urlencode({"page": page, "take": 30,
                                        "filter": f"region={country_name}"})
        data = fetch.json(f"{FULLSTACK_API}/public?{query}")
        if not isinstance(data, dict) or not isinstance(data.get("data"), list):
            raise CompanyProblem("FullStack's answer has no job list")
        for item in data["data"]:
            if not isinstance(item, dict) or not item.get("jobId") or not item.get("id"):
                continue
            job = groups.setdefault(str(item["jobId"]), {
                "id": str(item["jobId"]), "posting_id": str(item["id"]),
                "url": f"https://talent.fullstack.com/jobs/{item['id']}",
                "title": _clean(item.get("jobTitle")), "company": company.name,
                "cities": [], "places": [country_name], "posted_at": None,
                "description": None, "detail": f"{FULLSTACK_API}/{item['id']}",
                "site_work_mode": item.get("linkedInWorkplaceType"),
                "site_seniority": item.get("linkedInSeniority"),
                "site_job_type": item.get("linkedInJobType"),
                "site_department": item.get("departmentName")})
            if item.get("city") and item["city"] not in job["cities"]:
                job["cities"].append(item["city"])
            day = _day(item.get("createdAt"))
            if day and (job["posted_at"] is None or day < job["posted_at"]):
                job["posted_at"] = day           # the first time it was listed there
        meta = data.get("meta") or {}
        if not meta.get("hasNextPage"):
            break
    for job in groups.values():
        cities = job.pop("cities")
        job["location"] = country_name + (f" ({', '.join(cities[:8])})" if cities else "")
    return list(groups.values())


def _fullstack_detail(job: dict, fetch: Fetcher) -> None:
    data = fetch.json(job["detail"])
    if not isinstance(data, dict):
        raise CompanyProblem(f"unreadable posting {job['detail']}")
    sections = [(_clean(s.get("title")) or None, _html_text(s.get("body")))
                for s in data.get("sections") or [] if isinstance(s, dict)]
    job["description"] = _sections(*sections)
    job["site_form_questions"] = [_clean(q.get("name")) for q in data.get("questions") or []
                                  if isinstance(q, dict) and q.get("name")]


def _jobsity(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    data = fetch.json(JOBSITY_API, json.dumps({"query": JOBSITY_QUERY}).encode())
    openings = ((data or {}).get("data") or {}).get("openings") if isinstance(data, dict) \
        else None
    if not isinstance(openings, list):
        raise CompanyProblem("Jobsity's answer has no openings")
    jobs = []
    for item in openings:
        if not isinstance(item, dict) or not item.get("slug"):
            continue
        lists = []
        for block in item.get("bulletLists") or []:
            bullets = [_blocks_text(b.get("description")) for b in block.get("bullets") or []
                       if isinstance(b, dict) and b.get("show", True)]
            lists.append((_clean(block.get("name")) or None,
                          "\n".join(f"- {b}" for b in bullets if b)))
        codes = [str(c.get("country")).upper() for c in item.get("countries") or []
                 if isinstance(c, dict) and c.get("country")]
        jobs.append({
            "id": str(item["slug"]),
            "url": f"https://careers.jobsity.com/opportunities/{item['slug']}",
            "title": _clean(item.get("title")), "company": company.name,
            "location": ", ".join(codes) or None, "places": [], "codes": codes,
            "posted_at": _day(item.get("publishedAt")),
            "description": _sections((None, str(item.get("description") or "")), *lists)})
    return jobs


def _howdy(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    page = fetch.text(f"{HOWDY}/careers")
    jobs, seen = [], set()
    for path, inner in re.findall(r'<a[^>]+href="(/careers/[a-z0-9-]+)"[^>]*>(.*?)</a>',
                                  page, re.S):
        if path in seen:
            continue
        seen.add(path)
        chunks = [c for c in (_clean(html.unescape(t)) for t in re.split(r"<[^>]+>", inner))
                  if c]
        if not chunks:
            continue
        jobs.append({"id": path.rsplit("-", 1)[-1], "url": f"{HOWDY}{path}",
                     "title": chunks[0], "company": company.name, "location": None,
                     "places": [], "posted_at": None, "description": None,
                     "detail": f"{HOWDY}{path}", "site_list_text": " · ".join(chunks[1:4])})
    if not jobs:
        raise CompanyProblem("Howdy's careers page lists no posting links: it may have changed")
    return jobs


def _howdy_detail(job: dict, fetch: Fetcher) -> None:
    posting = json_ld_posting(fetch.text(job["detail"]))
    if posting is None:
        raise CompanyProblem(f"no posting data on {job['detail']}")
    countries = [_clean(c.get("name")) for c in posting.get("applicantLocationRequirements")
                 or [] if isinstance(c, dict) and c.get("name")]
    job.update(title=_clean(posting.get("title")) or job["title"],
               description=_html_text(posting.get("description")),
               posted_at=_day(posting.get("datePosted")), places=countries,
               location=", ".join(countries) or None,
               site_work_mode=posting.get("jobLocationType"),
               site_job_type=posting.get("employmentType"))


def _talently(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    jobs: dict[str, dict] = {}
    total_pages = 1
    for number in range(1, MAX_PAGES + 1):
        items = nuxt_items(fetch.text(f"{TALENTLY}?page={number}"))
        offers = [i for i in items if isinstance(i, dict) and "salary_max" in i
                  and i.get("public_url")]
        meta = next((i for i in items if isinstance(i, dict) and "total_pages" in i), {})
        if number == 1 and not offers and not meta:
            raise CompanyProblem("Talently's page has no offers data: it may have changed")
        for item in offers:
            if item.get("is_closed"):
                continue
            country = _clean((item.get("country") or {}).get("name")) \
                if isinstance(item.get("country"), dict) else ""
            city = _clean((item.get("city") or {}).get("name")) \
                if isinstance(item.get("city"), dict) else ""
            business = item.get("business") if isinstance(item.get("business"), dict) else {}
            modality = item.get("work_modality") if isinstance(item.get("work_modality"),
                                                               dict) else {}
            jobs[str(item["id"])] = {
                "id": str(item["id"]),
                "url": f"{TALENTLY}?offer={urllib.parse.quote(str(item['public_url']))}",
                "title": _clean(item.get("name")),
                "company": _clean(business.get("name")) or company.name,
                "location": ", ".join(p for p in (city, country) if p) or None,
                "places": [p for p in (city, country, _clean(item.get("full_address"))) if p],
                "posted_at": _day(item.get("published_at")),
                "description": _sections(
                    (None, str(item.get("description") or "")),
                    (None, str(item.get("responsibility") or "")),
                    (None, str(item.get("requirement") or "")),
                    (None, str(item.get("benefits") or "")
                     if isinstance(item.get("benefits"), str) else "")),
                "site_via": company.name, "site_work_mode": modality.get("label"),
                "site_salary": {"min": item.get("salary_min"), "max": item.get("salary_max"),
                                "note": "the list shows these amounts in USD"}
                if item.get("salary_min") or item.get("salary_max") else None,
                "site_language": item.get("language")}
        total_pages = int(meta.get("total_pages") or total_pages)
        if number >= total_pages:
            break
    return list(jobs.values())


def _beon(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    data = fetch.json(BEON_API)
    items = data.get("data") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise CompanyProblem("BEON.tech's answer has no job list")
    return [{"id": str(i["uuid"]), "url": f"https://beon.tech/remote-jobs/{i['uuid']}/",
             "title": _clean(i.get("title")), "company": company.name,
             "location": None, "places": [], "posted_at": _day(i.get("createdAt")),
             "description": _html_text(i.get("description")),
             "site_client_city": _clean(i.get("city")) or None,
             "site_timezone": i.get("timezone"), "site_english": i.get("englishLevel")}
            for i in items if isinstance(i, dict) and i.get("uuid")]


def _lever(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    data = fetch.json(f"https://api.lever.co/v0/postings/{company.source}?mode=json")
    if not isinstance(data, list):
        raise CompanyProblem("Lever's answer is not a job list")
    jobs = []
    for item in data:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        categories = item.get("categories") or {}
        places = [str(p) for p in categories.get("allLocations") or [] if p] \
            or [str(categories.get("location") or "")]
        lists = [(_clean(block.get("text")) or None, _html_text(block.get("content")))
                 for block in item.get("lists") or [] if isinstance(block, dict)]
        jobs.append({
            "id": str(item["id"]), "url": str(item.get("hostedUrl") or ""),
            "title": _clean(item.get("text")), "company": company.name,
            "location": ", ".join(p for p in places if p) or None, "places": places,
            "posted_at": _day(item.get("createdAt")),
            "description": _sections((None, str(item.get("descriptionPlain") or "")), *lists,
                                     (None, str(item.get("additionalPlain") or ""))),
            "site_work_mode": item.get("workplaceType"),
            "site_job_type": categories.get("commitment")})
    return jobs


def _ashby(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    data = fetch.json(f"https://api.ashbyhq.com/posting-api/job-board/{company.source}"
                      "?includeCompensation=true")
    items = data.get("jobs") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise CompanyProblem("Ashby's answer has no job list")
    jobs = []
    for item in items:
        if not isinstance(item, dict) or not item.get("id") or item.get("isListed") is False:
            continue
        places = [str(item.get("location") or "")] + [
            str(s.get("location") or "") for s in item.get("secondaryLocations") or []
            if isinstance(s, dict)]
        pay = item.get("compensation") or {}
        jobs.append({
            "id": str(item["id"]), "url": str(item.get("jobUrl") or ""),
            "title": _clean(item.get("title")), "company": company.name,
            "location": ", ".join(p for p in places if p) or None, "places": places,
            "posted_at": _day(item.get("publishedAt")),
            "description": str(item.get("descriptionPlain") or "").strip()
            or _html_text(item.get("descriptionHtml")),
            "site_work_mode": item.get("workplaceType"), "site_remote": item.get("isRemote"),
            "site_job_type": item.get("employmentType"),
            "site_salary": pay.get("compensationTierSummary") if isinstance(pay, dict)
            else None})
    return jobs


TT = "{https://teamtailor.com/locations}"


def _teamtailor(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    try:
        root = ET.fromstring(fetch.text(f"{company.source}/jobs.rss"))
    except ET.ParseError:
        raise CompanyProblem("Teamtailor's feed is not readable") from None
    jobs = []
    for item in root.iter("item"):
        link = _clean(item.findtext("link"))
        if not link:
            continue
        places = []
        for place in item.iter(f"{TT}location"):
            places += [_clean(place.findtext(f"{TT}{tag}")) for tag in ("city", "country")]
        places = [p for p in places if p]
        remote = _clean(item.findtext("remoteStatus"))
        jobs.append({
            "id": _clean(item.findtext("guid")) or link, "url": link,
            "title": _clean(item.findtext("title")), "company": company.name,
            "location": ", ".join(dict.fromkeys(places)) or None,
            "places": places + ([remote] if remote and remote != "none" else []),
            "posted_at": _day(item.findtext("pubDate")),
            "description": _html_text(item.findtext("description")),
            "site_remote": remote or None})
    return jobs


def _greenhouse(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    data = fetch.json(f"https://boards-api.greenhouse.io/v1/boards/{company.source}/jobs"
                      "?content=true")
    items = data.get("jobs") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise CompanyProblem("Greenhouse's answer has no job list")
    jobs = []
    for item in items:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        places = [str((item.get("location") or {}).get("name") or "")] + [
            str(o.get("name") or "") for o in item.get("offices") or [] if isinstance(o, dict)]
        jobs.append({
            "id": str(item["id"]), "url": str(item.get("absolute_url") or ""),
            "title": _clean(item.get("title")), "company": company.name,
            "location": (item.get("location") or {}).get("name") or None, "places": places,
            "posted_at": _day(item.get("first_published") or item.get("updated_at")),
            "description": _html_text(item.get("content"))})
    return jobs


def _workable(company: Company, fetch: Fetcher, _country: str | None) -> list[dict]:
    """Workable's public widget data: every open job with its text in one request (its
    search API answered 429 to the reader on 2026-12-22)."""
    data = fetch.json(f"https://apply.workable.com/api/v1/widget/accounts/{company.source}"
                      "?details=true")
    items = data.get("jobs") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise CompanyProblem("Workable's answer has no job list")
    jobs = []
    for item in items:
        if not isinstance(item, dict) or not item.get("shortcode"):
            continue
        where = [item] + [w for w in item.get("locations") or [] if isinstance(w, dict)]
        places = [_clean(", ".join(str(w.get(k)) for k in ("city", "country") if w.get(k)))
                  for w in where]
        places = list(dict.fromkeys(p for p in places if p))
        jobs.append({
            "id": str(item["shortcode"]),
            "url": str(item.get("url") or f"https://apply.workable.com/j/{item['shortcode']}"),
            "title": _clean(item.get("title")), "company": company.name,
            "location": ", ".join(places) or None,
            "places": places + (["remote"] if item.get("telecommuting") else []),
            "posted_at": _day(item.get("published_on") or item.get("created_at")),
            "description": _html_text(item.get("description")),
            "site_remote": item.get("telecommuting"),
            "site_job_type": item.get("employment_type"),
            "site_seniority": item.get("experience")})
    return jobs


READERS: dict[str, Callable[[Company, Fetcher, str | None], list[dict]]] = {
    "fullstack": _fullstack, "jobsity": _jobsity, "howdy": _howdy, "talently": _talently,
    "beon": _beon, "lever": _lever, "ashby": _ashby, "teamtailor": _teamtailor,
    "greenhouse": _greenhouse, "workable": _workable}
DETAILS: dict[str, Callable[[dict, Fetcher], None]] = {
    "fullstack": _fullstack_detail, "howdy": _howdy_detail}




# ── drafts ────────────────────────────────────────────────────────────────

HINTS = ("site_work_mode", "site_remote", "site_seniority", "site_job_type", "site_department",
         "site_salary", "site_via", "site_language", "site_client_city", "site_timezone",
         "site_english", "site_form_questions", "site_list_text")


def _draft(job: dict, ctx: common.Context, company: Company) -> dict:
    draft = {
        "provider": ctx.provider, "external_id": job["id"], "url": job["url"],
        "title": job["title"] or None, "company": job.get("company") or company.name,
        "location": job.get("location"), "country": ctx.country,
        "posted_at": job.get("posted_at"), "description": job.get("description") or "",
        "seniority": None, "contract_type": None,
        # The agent's reading (see the company's provider file):
        "work_mode": None, "work_mode_detail": None, "language": None, "flags": [],
        "published_salary": None,
    }
    # What the site states (hints for the agent's reading, never imported as they are):
    draft.update({k: job[k] for k in HINTS if job.get(k) not in (None, "", [])})
    return draft


# ── the reader ────────────────────────────────────────────────────────────

def read(paths: Paths, run_id: int, title: str, location: str | None = None, *,
         company: str | Company, place_words: str | None = None, get: Getter | None = None,
         clock: Callable[[], float] = time.time, sleep: Callable[[float], None] | None = None,
         rand: Callable[[], float] = random.random) -> dict:
    """Match one title against one talent network's open jobs (its list read once per
    run) and write the drafts of the new postings open to the profile's country.
    `location` is not used: the companies hire remotely across countries."""
    get = get or http_get              # looked up at call time (tests replace it)
    sleep = sleep or time.sleep
    which = company if isinstance(company, Company) else BY_KEY.get(company)
    if which is None:
        raise JobTrackerError("no_reader", f"'{company}' is not a talent network")
    title = " ".join((title or "").split())
    if not title:
        raise JobTrackerError("invalid_title", "give the title to search with --title")
    with db.session(paths) as conn:
        ctx = common.context(conn, paths, run_id, which.key, which.name, now=clock())
    places, regions = country_words(paths, which.key, ctx.country, place_words)
    ctx.folder.mkdir(parents=True, exist_ok=True)
    lock = common.lock(ctx, which.name, clock())
    try:
        if common.already_done(ctx, title):
            return common.done_summary(which.key, title)
        return _read(paths, ctx, which, title, places, regions, get, clock, sleep, rand)
    finally:
        lock.unlink(missing_ok=True)


def _list_path(ctx: common.Context) -> Path:
    return ctx.folder / f"{ctx.provider}-list.json"


def _read(paths: Paths, ctx: common.Context, company: Company, title: str,
          places: list[str], regions: list[str], get: Getter, clock: Callable[[], float],
          sleep: Callable[[float], None], rand: Callable[[], float]) -> dict:
    state = common.load_state(ctx)
    handled = set(state["job_ids"])
    summary: dict = {"provider": ctx.provider, "title": title, "requests": 0, "jobs": 0,
                     "from": None, "cards": 0, "other_title": 0, "other_country": 0,
                     "outside_window": 0, "duplicate_in_run": 0, "already_seen": 0,
                     "new": 0, "capped": False, "unreadable": [], "drafts_path": None,
                     "stopped": None, "title_problem": None, "title_retries": 0,
                     "site_may_have_changed": False}
    drafts: list[dict] = []
    seen: list[dict] = []
    since = date.fromisoformat(ctx.since)
    fetch = Fetcher(ctx, state, summary, get, clock, sleep, rand)
    path = _list_path(ctx)
    try:
        if path.is_file():
            jobs = json.loads(path.read_text(encoding="utf-8"))
            summary["from"] = "kept list"
        else:
            jobs = READERS[company.kind](company, fetch, places[0] if places else None)
            path.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
            summary["from"] = "site"
    except common.Stop as stop:                   # still asking to slow down
        summary["stopped"] = common.stopped(stop)
        jobs = []
    except CompanyProblem as problem:
        if problem.pause:                         # no answer or a server error: a pause
            summary["stopped"] = common.stopped(common.Stop("throttled", problem.detail))
        else:                                     # not what the reader expects
            summary["stopped"] = common.stopped(common.Stop("error", problem.detail))
            summary["site_may_have_changed"] = True
        jobs = []
    summary["jobs"] = len(jobs)
    for job in jobs:
        summary["cards"] += 1
        if not common.title_matches(title, job.get("title") or ""):
            summary["other_title"] += 1
            continue
        key = str(job["id"])
        if key in handled:
            summary["duplicate_in_run"] += 1
            continue

        def old(job: dict = job) -> bool:
            return bool(job.get("posted_at")) and date.fromisoformat(job["posted_at"]) < since
        if old():
            summary["outside_window"] += 1
            continue
        if job.get("description") is None and job.get("detail") and key not in ctx.known:
            try:
                DETAILS[company.kind](job, fetch)
            except (CompanyProblem, common.Stop) as problem:
                summary["unreadable"].append({"url": job["url"], "detail": problem.detail})
                if isinstance(problem, common.Stop):   # asking to slow down: pause here
                    summary["stopped"] = common.stopped(problem)
                    break
                continue
            if old():                     # its date was only on its own page
                summary["outside_window"] += 1
                continue
        codes = job.get("codes")
        open_here = ((ctx.country or "").upper() in codes) if codes else \
            open_to_country(list(job.get("places") or []), places, regions)
        if not open_here:
            summary["other_country"] += 1
            continue
        handled.add(key)
        state["job_ids"].append(key)
        if key in ctx.known:
            seen.append({"external_id": key, "posted_at": job.get("posted_at")})
            continue
        if len(drafts) >= ctx.max_results:
            summary["capped"] = True
            break
        drafts.append(_draft(job, ctx, company))
    return common.finish(paths, ctx, state, summary, drafts, seen, title, now=clock())
