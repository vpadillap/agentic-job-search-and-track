"""provider-remoterocketship: the reader against a fake list and fictional original pages.
No test reaches the network or a real company."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from jobtracker.core import readers
from jobtracker.core.errors import JobTrackerError
from jobtracker.core.readers import agentic_search
from jobtracker.core.readers import remoterocketship as reader

PERSONA = json.loads((Path(__file__).parent / "fixtures" / "persona.json").read_text(
    encoding="utf-8"))
TITLE = "Senior Data Engineer"
TODAY = date.today()
ORIGINAL = "https://careers.andes.example/jobs/{}"


def job(n: int, url: str | None = "", days_ago=1, hires=None, **fields) -> dict:
    return {"id": n, "roleTitle": f"Rewritten title {n}", "company": {"name": "Andes Datos"},
            "url": ORIGINAL.format(n) if url == "" else url,
            "created_at": f"{TODAY - timedelta(days=days_ago)}T04:00:00.000+00:00",
            "location": "Latin America", "locationCountries": hires,
            "roleDescription": "Rewritten text", **fields}


def list_page(jobs: list[dict], places=("Peru", "Worldwide"), titles=(TITLE,),
              modes=("remote", "hybrid")) -> str:
    data = {"props": {"pageProps": {
        "initialJobOpenings": jobs, "initialTotalJobCount": len(jobs),
        "initialFilters": {"locationFilters": list(places), "jobTitleFilters": list(titles),
                           "showRemoteJobs": "remote" in modes,
                           "showHybridJobs": "hybrid" in modes,
                           "showOnsiteJobs": "onsite" in modes}}}}
    return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script>'


def original(n: int, days_ago=1, country="PE") -> str:
    data = {"@type": "JobPosting", "title": f"Data Engineer {n}",
            "hiringOrganization": {"name": "Andes Datos Ficticios"},
            "jobLocation": {"address": {"addressLocality": "Lima", "addressCountry": country}},
            "datePosted": (TODAY - timedelta(days=days_ago)).isoformat(),
            "description": f"<p>Texto original {n}.</p><ul><li>Python</li></ul>"}
    return f'<script type="application/ld+json">{json.dumps(data)}</script>' + "<p>x</p>" * 300


class FakeWeb:
    def __init__(self) -> None:
        self.lists: list[tuple[int, str, str]] = []
        self.pages: dict[str, tuple[int, str]] = {}
        self.list_urls: list[str] = []
        self.urls: list[str] = []
        self.sessions = self.closed = 0
        self.now = 1_800_000_000.0

    # the list's browser session
    def __call__(self) -> FakeWeb:
        self.sessions += 1
        return self

    def page(self, url: str) -> tuple[int, str, str]:
        assert self.sessions > self.closed
        self.list_urls.append(url)
        return self.lists.pop(0)

    def close(self) -> None:
        self.closed += 1

    # the originals
    def get(self, url: str) -> tuple[int, str, str]:
        assert self.sessions == self.closed, "the list session must be closed first"
        self.urls.append(url)
        status, body = self.pages.get(url, (404, "not found"))
        return status, body, url

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def web() -> FakeWeb:
    return FakeWeb()


@pytest.fixture
def run(workspace, cli):
    needs = dict(PERSONA["job_needs"])
    needs["titles"] = PERSONA["target_titles"]
    path = workspace.home / "profile-input.json"
    path.write_text(json.dumps(needs), encoding="utf-8")
    assert cli("profile", "set", str(path))[0] == 0
    path.unlink()
    assert cli("providers", "enable", "remoterocketship")[0] == 0
    code, run, _ = cli("run", "start", "--days", "7")
    assert code == 0 and "remoterocketship" in run["to_search"], run
    return run


def read(workspace, run, web, title=TITLE, location="Peru", **kwargs) -> dict:
    return reader.read(workspace, run["run_id"], title, location, fetcher=web, get=web.get,
                       renderer=None, clock=web.clock, sleep=web.sleep, rand=lambda: 0.0,
                       **kwargs)


def drafts_of(summary) -> list[dict]:
    return json.loads(Path(summary["drafts_path"]).read_text(encoding="utf-8")) \
        if summary["drafts_path"] else []


def serve(web, jobs, **kwargs) -> None:
    web.lists.append((200, "Remote jobs", list_page(jobs, **kwargs)))


# ── the list ──────────────────────────────────────────────────────────────

def test_the_country_and_worldwide_are_searched_together():
    assert reader.split_places("Peru", ["remote"]) == ["Peru", "Worldwide"]
    assert reader.split_places("worldwide; Peru;Chile", ["remote"]) == [
        "Peru", "Chile", "Worldwide"]
    assert reader.split_places(None, ["remote"]) == ["Worldwide"]
    assert reader.split_places("Peru", ["hybrid"]) == ["Peru"]
    url = reader.list_url("QA Engineer", ["Peru", "Worldwide"], ["remote"])
    assert "show" not in url
    assert "jobTitle=QA+Engineer" in url and "locations=Peru%2CWorldwide" in url
    assert "keywords" not in url


def test_a_posting_is_drafted_from_its_original(workspace, run, web):
    serve(web, [job(1, hires=["Peru", "Chile"])])
    web.pages[ORIGINAL.format(1)] = (200, original(1))
    summary = read(workspace, run, web)
    assert (summary["new"], summary["lists"], summary["may_have_more"]) == (1, 1, False)
    draft = drafts_of(summary)[0]
    assert draft["provider"] == "remoterocketship"
    assert draft["title"] == "Data Engineer 1" and draft["url"] == ORIGINAL.format(1)
    assert draft["description"].startswith("Texto original 1.")
    assert "Rewritten" not in json.dumps(draft)
    assert draft["site_hires_in"] == ["Peru", "Chile"] and draft["source_site"] == \
        "careers.andes.example"
    assert summary["not_original"] == [] and web.closed == web.sessions == 1


def test_postings_outside_the_window_or_without_link_are_not_opened(workspace, run, web):
    serve(web, [job(1, days_ago=20), job(2, url=None)])
    summary = read(workspace, run, web)
    assert summary["outside_window"] == 1 and len(summary["without_link"]) == 1
    assert web.urls == []


def test_a_full_list_also_loads_the_worldwide_one(workspace, run, web):
    serve(web, [job(n) for n in range(1, 21)])
    serve(web, [job(20), job(50)], places=("Worldwide",), modes=("remote",))
    for n in (*range(1, 21), 50):
        web.pages[ORIGINAL.format(n)] = (200, original(n))
    summary = read(workspace, run, web)
    assert summary["may_have_more"] and summary["lists"] == 2 and summary["new"] == 21
    assert "locations=Worldwide" in web.list_urls[1]


def test_a_list_that_reaches_past_the_window_is_complete(workspace, run, web):
    serve(web, [job(n, days_ago=30) for n in range(20)])
    summary = read(workspace, run, web)
    assert not summary["may_have_more"] and len(web.list_urls) == 1


def test_a_place_the_site_dropped_is_never_taken_as_results(workspace, run, web):
    for _ in range(2):
        serve(web, [job(1)], places=())
    summary = read(workspace, run, web, location="Perú")
    assert summary["title_problem"]["kind"] == "place_not_applied"
    assert summary["new"] == 0 and summary["stopped"] is None and web.urls == []


def test_a_changed_page_ends_only_the_title(workspace, run, web):
    web.lists += [(200, "Remote jobs", "<html>nothing</html>")] * 2
    summary = read(workspace, run, web)
    assert summary["title_problem"]["kind"] == "list_without_data"
    serve(web, [])
    assert read(workspace, run, web, title="Data Platform Engineer")["title_problem"] is None


def test_a_block_stops_the_provider(workspace, run, web):
    web.lists.append((403, "Forbidden", ""))
    assert read(workspace, run, web)["stopped"]["reason"] == "blocked"
    with pytest.raises(JobTrackerError) as error:
        read(workspace, run, web)
    assert error.value.code == "provider_stopped" and web.closed == web.sessions


def test_a_security_check_cools_down(workspace, run, web):
    web.lists += [(403, "Just a moment...", "")] * 3
    summary = read(workspace, run, web)
    assert summary["stopped"]["reason"] == "throttled" and len(web.list_urls) == 3


# ── the originals ─────────────────────────────────────────────────────────

def test_greenhouse_is_read_even_when_its_provider_is_off(workspace, run, web):
    assert "greenhouse" not in run["to_search"]
    link = "https://boards.greenhouse.io/andes/jobs/77"
    serve(web, [job(1, url=link)])
    web.pages["https://boards-api.greenhouse.io/v1/boards/andes/jobs/77?questions=true"] = (
        200, json.dumps({"id": 77, "title": "Data Engineer", "company_name": "Andes Datos",
                         "absolute_url": "https://job-boards.greenhouse.io/andes/jobs/77",
                         "location": {"name": "Remote, LATAM"}, "content": "<p>Texto.</p>",
                         "first_published": TODAY.isoformat(),
                         "questions": [{"label": "Why?", "required": True,
                                        "fields": [{"type": "textarea"}]}]}))
    draft = drafts_of(read(workspace, run, web))[0]
    assert draft["provider"] == "remoterocketship" and draft["external_id"] == link
    assert draft["url"] == "https://job-boards.greenhouse.io/andes/jobs/77"
    assert draft["form_questions"][0]["text"] == "Why?" and draft["description"] == "Texto."


def test_other_providers_sites_are_listed_not_read(workspace, run, web):
    link = "https://www.linkedin.com/jobs/view/1"
    serve(web, [job(1, url=link)])
    summary = read(workspace, run, web)
    assert summary["refused"] == [{"url": link, "reason": "provider_domain"}]
    assert web.urls == []


def test_a_page_without_data_is_cut_by_lines(workspace, run, web, tmp_path):
    serve(web, [job(1)])
    page = ("<h1>Data Engineer</h1><p>Andes Datos</p><p>Texto uno.</p><p>Texto dos.</p>"
            "<a href='/jobs/8'>Senior Data Engineer</a><a href='/jobs/9'>Data Engineer</a>"
            + "<p>pie</p>" * 200)
    web.pages[ORIGINAL.format(1)] = (200, page)
    item = read(workspace, run, web)["no_structured_data"][0]
    lines = Path(item["text_file"]).read_text(encoding="utf-8").splitlines()
    n = next(i for i, line in enumerate(lines) if "Texto uno." in line)
    found = tmp_path / "found.json"
    first = int(lines[n].split()[0].strip("|:"))
    second = int(next(x for x in lines if "Texto dos." in x).split()[0].strip("|:"))
    found.write_text(json.dumps([{"url": item["url"], "lines": [first, second],
                                  "title": "Data Engineer", "company": "Andes Datos"}]),
                     encoding="utf-8")
    requests = len(web.urls)
    draft = drafts_of(read(workspace, run, web, found=str(found)))[0]
    assert draft["description"].split() == ["Texto", "uno.", "Texto", "dos."]
    assert draft["site_hires_in"] == ["Latin America"]
    assert len(web.urls) == requests and len(web.list_urls) == 1


def test_found_takes_only_lines(workspace, run, web, tmp_path):
    found = tmp_path / "found.json"
    found.write_text(json.dumps([ORIGINAL.format(1)]), encoding="utf-8")
    with pytest.raises(JobTrackerError):
        read(workspace, run, web, found=str(found))


# ── across calls and runs ─────────────────────────────────────────────────

def test_the_same_posting_under_two_titles_is_read_once(workspace, run, web):
    web.pages[ORIGINAL.format(1)] = (200, original(1))
    serve(web, [job(1)])
    serve(web, [job(1)], titles=("Data Platform Engineer",))
    assert read(workspace, run, web)["new"] == 1
    again = read(workspace, run, web, title="Data Platform Engineer")
    assert again["new"] == 0 and again["duplicate_in_run"] == 1
    assert web.urls.count(ORIGINAL.format(1)) == 1
    assert read(workspace, run, web)["already_done"] is True


def test_a_call_cut_off_loses_nothing(workspace, run, web, monkeypatch):
    web.pages[ORIGINAL.format(1)] = (200, original(1))
    serve(web, [job(1), job(2)])
    real = web.get

    def dies(url):
        if url == ORIGINAL.format(2):
            raise KeyboardInterrupt
        return real(url)
    monkeypatch.setattr(web, "get", dies)
    with pytest.raises(KeyboardInterrupt):
        read(workspace, run, web)
    monkeypatch.setattr(web, "get", real)
    serve(web, [job(1), job(2)])
    assert read(workspace, run, web)["new"] == 1


def test_a_stored_posting_is_seen_without_opening_it(workspace, run, web, cli):
    web.pages[ORIGINAL.format(1)] = (200, original(1))
    serve(web, [job(1)])
    drafts = read(workspace, run, web)["drafts_path"]
    readings = workspace.home / "readings.json"
    readings.write_text(json.dumps([{"external_id": ORIGINAL.format(1), "work_mode": "remote",
                                     "language": "es"}]), encoding="utf-8")
    code, report, _ = cli("postings", "import", str(run["run_id"]), drafts, "--readings",
                          str(readings))
    assert code == 0 and report["new"] == 1, report
    assert cli("run", "finish", str(run["run_id"]))[0] == 0
    code, second, _ = cli("run", "start", "--days", "7")
    assert code == 0
    serve(web, [job(1)])
    requests = len(web.urls)
    summary = read(workspace, second, web)
    assert summary["already_seen"] == 1 and len(web.urls) == requests


def test_it_is_registered_and_its_site_is_its_own():
    assert readers.READERS["remoterocketship"].endswith("remoterocketship")
    assert agentic_search.refusal("https://www.remoterocketship.com/x") == "provider_domain"


def test_a_page_the_browser_could_not_open_is_reported(workspace, run, web):
    serve(web, [job(1)])
    web.pages[ORIGINAL.format(1)] = (200, "<div id='root'></div>")
    summary = reader.read(workspace, run["run_id"], TITLE, "Peru", fetcher=web, get=web.get,
                          renderer=lambda url: (None, ""), clock=web.clock, sleep=web.sleep)
    assert summary["needs_browser"] == [ORIGINAL.format(1)]
    assert summary["no_structured_data"] == []


# ── work modes ────────────────────────────────────────────────────────────

def test_the_work_modes_of_the_profile_are_asked_for(workspace, run, web):
    serve(web, [job(1, locationType="hybrid", locationCity="Lima")])
    web.pages[ORIGINAL.format(1)] = (200, original(1))
    summary = read(workspace, run, web)       # the persona accepts remote and hybrid
    assert summary["work_modes"] == ["remote", "hybrid"]
    assert "showHybridJobs=true" in web.list_urls[0] and "Onsite" not in web.list_urls[0]
    draft = drafts_of(summary)[0]
    assert (draft["site_work_mode"], draft["site_city"]) == ("hybrid", "Lima")
    assert draft["work_mode"] is None


def test_addresses_without_remote_jobs():
    url = reader.list_url("QA Engineer", ["Peru"], ["hybrid", "onsite"])
    assert "showRemoteJobs=false" in url and "showOnsiteJobs=true" in url


def test_a_dropped_work_mode_is_a_problem_not_a_result(workspace, run, web):
    for _ in range(2):
        serve(web, [job(1)], modes=("remote",))
    summary = read(workspace, run, web)
    assert summary["title_problem"]["kind"] == "work_mode_not_applied" and web.urls == []
