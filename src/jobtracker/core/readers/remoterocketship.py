"""Remote Rocketship reader: finds remote postings on its public list and reads each one at
its original site (providers/remoterocketship.md).

One call loads the list for one title, filtered by the countries the job can hire from plus
"Worldwide" and by the work modes the profile accepts, newest first, in a headless Scrapling
session (no cookies, no account). The list's own data gives 20 postings with the link where
each was found. When all 20 are inside the run's window, the list of worldwide postings alone
is loaded too. Job pages, keyword searches, and the site's API are never requested.

The postings inside the window are then read at their original link by the same code as the
agentic web search (robots.txt, pacing per site, structured data, posting APIs); Greenhouse
postings through Greenhouse's public API. Remote Rocketship rewrites descriptions and titles:
nothing it writes is drafted, except the countries it says the job hires in, as a hint.
"""
from __future__ import annotations

import json
import random
import re
import time
import urllib.parse
from collections.abc import Callable
from pathlib import Path

from .. import db
from .. import profile as profile_service
from ..errors import JobTrackerError
from ..paths import Paths
from . import agentic_search, common, greenhouse, salary_pages

PROVIDER = "remoterocketship"
LABEL = "Remote Rocketship"
LIST_URL = "https://www.remoterocketship.com/remote-jobs/"
WORLDWIDE = "Worldwide"
MODES = {"remote": "showRemoteJobs", "hybrid": "showHybridJobs", "onsite": "showOnsiteJobs"}
PAGE_SIZE = 20                   # what a visitor gets; page 2 answers with page 1
NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)

FetcherFactory = Callable[[], salary_pages.Fetcher]


def list_url(title: str, places: list[str], modes: list[str]) -> str:
    """The list's address. The site shows only remote jobs unless told otherwise."""
    query = {"page": 1, "sort": "DateAdded", "jobTitle": title, "locations": ",".join(places)}
    if "remote" not in modes:
        query[MODES["remote"]] = "false"
    query |= {MODES[m]: "true" for m in ("hybrid", "onsite") if m in modes}
    return LIST_URL + "?" + urllib.parse.urlencode(query)


def split_places(location: str | None, modes: list[str]) -> list[str]:
    """The countries given with --location, then "Worldwide" when remote jobs count."""
    given = [" ".join(p.split()) for p in re.split(r"[;,]", location or "")]
    places = list(dict.fromkeys(p for p in given if p and p.casefold() != WORLDWIDE.casefold()))
    return [*places, WORLDWIDE] if "remote" in modes or not places else places


def parse_list(page: str, title: str, places: list[str], modes: list[str]) -> dict:
    """The postings of a list page: {"total", "cards"}. The site drops a filter it does not
    understand and answers with every job it has, so the filters it applied are checked."""
    match = NEXT_DATA.search(page)
    try:
        props = json.loads(match.group(1))["props"]["pageProps"] if match else {}
        jobs, filters = props["initialJobOpenings"], props["initialFilters"]
        applied = {str(p).casefold() for p in filters["locationFilters"]}
        titles = filters["jobTitleFilters"]
        shown = [mode for mode, name in MODES.items() if filters[name]]
    except (KeyError, TypeError, ValueError) as error:
        raise common.TitleProblem(
            "list_without_data", "the list page has no readable postings data: the site may "
            "have changed") from error
    missing = [p for p in places if p.casefold() not in applied]
    if missing:
        raise common.TitleProblem("place_not_applied", "Remote Rocketship does not know the "
                                  f"place {', '.join(missing)}: pass the country's English name "
                                  "with --location")
    if not titles:
        raise common.TitleProblem("title_not_applied", f"Remote Rocketship did not take "
                                  f"'{title}' as a job title")
    if set(shown) != set(modes):
        raise common.TitleProblem("work_mode_not_applied", f"the list shows {shown} jobs "
                                  f"instead of {modes}: the site may have changed")
    cards = []
    for job in jobs or []:
        if not isinstance(job, dict) or not job.get("id"):
            continue
        link = job.get("url")
        cards.append({
            "id": str(job["id"]), "title": job.get("roleTitle"),
            "company": (job.get("company") or {}).get("name"),
            "url": agentic_search.parse_found([link])[0]["url"]
            if isinstance(link, str) and link.startswith(("http://", "https://")) else None,
            "first_seen": str(job.get("created_at") or "")[:10] or None,
            "work_mode": job.get("locationType"), "city": job.get("locationCity"),
            "hires_in": job.get("locationCountries") or (
                [job["location"]] if job.get("location") else [])})
    return {"total": props.get("initialTotalJobCount"), "cards": cards}


class _Originals(agentic_search.Reader):
    """The original postings of the list. The site matched the title already, and says the
    link is the company's own, so neither is asked again."""

    provider = PROVIDER
    follow_listings = False

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.cards: dict[str, dict] = self.state.setdefault("cards", {})
        self.card_url: str | None = None
        self.tried: list[str] = []

    def _rank(self, url: str, company: str | None) -> int:
        return max(1, super()._rank(url, company))

    def _keep(self, draft: dict, synonym: bool = False) -> None:
        card = self.cards.get(self.card_url or "", {})
        draft["external_id"] = self.card_url or draft["external_id"]
        draft["site_hires_in"] = card.get("hires_in") or []
        draft["site_work_mode"] = card.get("work_mode")
        draft["site_city"] = card.get("city")
        super()._keep(draft, synonym=True)

    def _read_link(self, item: dict, depth: int = 0) -> None:
        if depth == 0:
            self.card_url = item["url"]
            self.tried.append(item["url"])
        match = greenhouse.LINK.match(item["url"])
        if match and match.group("job") and not item.get("lines"):
            self._greenhouse(item["url"], match.group("board"), match.group("job"))
            return
        super()._read_link(item, depth)

    def _greenhouse(self, url: str, board: str, job_id: str) -> None:
        host = agentic_search.host_of(greenhouse.API)
        job = None
        if host not in self.state["refused_hosts"]:
            job = self._api(f"{greenhouse.API}/{board}/jobs/{job_id}?questions=true")
        if host in self.state["refused_hosts"]:
            self.summary["refused"].append({"url": url, "reason": "site_refused"})
        if not isinstance(job, dict) or not job.get("id"):
            return
        fields = greenhouse._draft(job, board, self.ctx)
        fields.update(provider=PROVIDER, country=self._country(fields["location"], []))
        self._keep(self._draft(fields.pop("url"), **fields))


def _renderer() -> agentic_search.Renderer | None:
    """The plain headless browser for originals that need JavaScript. Optional here: when
    it does not start, those pages are reported instead of ending the call."""
    render = agentic_search.playwright_renderer()
    if render is None:
        return None

    def safe(url: str) -> tuple[int | None, str]:
        try:
            return render(url)
        except JobTrackerError:
            return None, ""
    return safe


def read(paths: Paths, run_id: int, title: str, location: str | None = None, *,
         found: str | None = None, fetcher: FetcherFactory | None = None,
         get: agentic_search.Getter = agentic_search.http_get,
         renderer: agentic_search.Renderer | None | bool = True,
         clock: Callable[[], float] = time.time,
         sleep: Callable[[float], None] = time.sleep,
         rand: Callable[[], float] = random.random) -> dict:
    """Read one title's list and its original postings, and write the drafts. `location` is
    the country's English name ("Peru"; several separated by ";"). With `found`, the lines
    of originals captured earlier in the run are drafted and nothing is searched."""
    title = " ".join((title or "").split())
    if not title:
        raise JobTrackerError("invalid_title", "give the title to search with --title")
    items = None
    if found:
        path = Path(found)
        if not path.is_file():
            raise JobTrackerError("not_found", f"There is no file at '{found}'")
        try:
            items = agentic_search.parse_found(json.loads(path.read_text(encoding="utf-8")))
        except ValueError as error:
            raise JobTrackerError("invalid_found", f"--found is not JSON: {error}") from error
        if not all(item.get("lines") for item in items):
            raise JobTrackerError("invalid_found", "--found takes only postings listed in "
                                  "'no_structured_data', each with its 'lines'")
    with db.session(paths) as conn:
        ctx = common.context(conn, paths, run_id, PROVIDER, LABEL, now=clock())
        accepted = (profile_service.get_active(conn) or {}).get("work_modes") or ["remote"]
    modes = [mode for mode in MODES if mode in accepted]
    places = split_places(location, modes)
    ctx.folder.mkdir(parents=True, exist_ok=True)
    lock = common.lock(ctx, LABEL, clock())
    try:
        key = common.title_key(title, "; ".join(places) + " | " + ", ".join(modes))
        if items is None and common.already_done(ctx, key):
            return common.done_summary(PROVIDER, title)
        if renderer is True:
            renderer = _renderer()
        reader = _Originals(paths, ctx, title, location, get, renderer or None, clock, sleep)
        if items is not None:
            return reader.run(items)
        make = fetcher or (lambda: salary_pages.ScraplingPages("en-US", PROVIDER))
        return _search(reader, places, modes, key, make, rand)
    finally:
        lock.unlink(missing_ok=True)


def _search(reader: _Originals, places: list[str], modes: list[str], key: str,
            make: FetcherFactory, rand: Callable[[], float]) -> dict:
    ctx, state, summary = reader.ctx, reader.state, reader.summary
    summary.update(places=places, work_modes=modes, lists=0, total=None, cards=0, outside_window=0,
                   without_link=[], may_have_more=False, title_problem=None, title_retries=0)

    def load(session: salary_pages.Fetcher, names: list[str], shown: list[str]) -> dict:
        def once() -> dict:
            wait = state.get("last_list_at", 0.0) + ctx.min_seconds - reader.clock()
            if state.get("last_list_at") and wait > 0:
                reader.sleep(wait)
            state["requests"] += 1
            summary["requests"] += 1
            try:
                status, page_title, page = session.page(list_url(reader.title, names, shown))
            except JobTrackerError:
                raise
            except Exception as error:  # noqa: BLE001  the browser's own errors vary
                raise common.TitleProblem("list_not_loaded", str(error)[:300]) from error
            finally:
                state["last_list_at"] = reader.clock()
                common.save_state(ctx, state)
            state["lists"] = state.get("lists", 0) + 1
            (ctx.folder / f"{PROVIDER}-list-{state['lists']}.html").write_text(
                page, encoding="utf-8")
            if common.soft_status(status) or common.is_challenge(page_title):
                raise common.Throttle(f"{status} '{page_title}' on the list")
            if status in (401, 403):
                raise common.Stop("blocked", f"{status} on the list")
            if status != 200:
                raise common.TitleProblem("list_not_loaded", f"HTTP {status} on the list")
            summary["lists"] += 1
            return parse_list(page, reader.title, names, shown)
        return common.retry_title(lambda: common.attempt(
            once, state, min_seconds=ctx.min_seconds, clock=reader.clock, sleep=reader.sleep,
            rand=rand), summary)

    def full(cards: list[dict]) -> bool:
        """The last posting a visitor sees is still inside the window: there may be more."""
        return len(cards) >= PAGE_SIZE and all(
            (c["first_seen"] or ctx.since) >= ctx.since for c in cards)

    cards: list[dict] = []
    try:
        session = make()
        try:
            first = load(session, places, modes)
            cards, summary["total"] = first["cards"], first["total"]
            if full(cards):
                summary["may_have_more"] = True
                if len(places) > 1 and WORLDWIDE in places:
                    cards = cards + load(session, [WORLDWIDE], ["remote"])["cards"]
        finally:
            session.close()      # before the originals: they may need their own browser
    except common.TitleProblem as problem:
        common.title_problem(summary, problem)
    except common.Stop as stop:
        summary["stopped"] = common.stopped(stop)

    handled = set(state["job_ids"])
    items: list[dict] = []
    for card in {c["id"]: c for c in cards}.values():
        summary["cards"] += 1
        url = card["url"]
        if card["first_seen"] and card["first_seen"] < ctx.since:
            summary["outside_window"] += 1
        elif not url:
            summary["without_link"].append({"title": card["title"], "company": card["company"]})
        elif url in handled:
            summary["duplicate_in_run"] += 1
        else:
            handled.add(url)
            reader.cards[url] = card
            if url in ctx.known:
                reader.seen.append({"external_id": url, "posted_at": None})
            else:
                items.append({"url": url})
    reader.read_links(items)
    # Only now: a call cut off before its drafts are written reads them again.
    state["job_ids"] += [*reader.tried, *(card["external_id"] for card in reader.seen
                                          if card["external_id"] not in reader.tried)]
    return reader.finish(key)
