"""provider-talent-networks: each talent network is its own provider, read by one module,
against a fake HTTP getter and fictional answers, one per kind of source. No test reaches
any company."""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from jobtracker.core import db, providers, readers, search
from jobtracker.core.errors import JobTrackerError
from jobtracker.core.readers import talent_networks as tn

PERSONA = json.loads((Path(__file__).parent / "fixtures" / "persona.json").read_text(
    encoding="utf-8"))
TITLE = "Data Engineer"


def day(days_ago: int = 1) -> str:
    return (date.today() - timedelta(days=days_ago)).isoformat()


def stamp(days_ago: int = 1) -> str:
    return f"{day(days_ago)}T10:00:00.000Z"


def millis(days_ago: int = 1) -> int:
    return int((datetime.now() - timedelta(days=days_ago)).timestamp() * 1000)


# ── fictional answers, one per kind ───────────────────────────────────────

def fullstack_page(*items: dict, more: bool = False) -> dict:
    return {"data": list(items), "meta": {"page": 1, "take": 30, "hasNextPage": more}}


def fullstack_item(posting: str, job: str = "j1", title: str = "Data Engineer - Remote",
                   city: str = "Lima", days_ago: int = 1) -> dict:
    return {"id": posting, "jobId": job, "jobTitle": title, "city": city, "region": "Peru",
            "createdAt": stamp(days_ago)[:-1], "linkedInWorkplaceType": "Remote",
            "linkedInSeniority": "Mid-Level", "linkedInJobType": "FULL_TIME",
            "departmentName": "Engineering"}


FULLSTACK_DETAIL = {"sections": [{"title": "About the role", "body": "<p>Build <b>data</b> "
                                  "pipelines.</p>"},
                                 {"title": "Requirements", "body": "<ul><li>SQL</li></ul>"}],
                    "questions": [{"name": "Resume/CV"}, {"name": "English level"}]}


def jobsity(*openings: dict) -> dict:
    return {"data": {"openings": list(openings)}}


def jobsity_opening(slug: str = "data-engineer", title: str = "Data Engineer",
                    countries=(), days_ago: int = 1) -> dict:
    return {"title": title, "slug": slug, "description": "A fictional data role.",
            "publishedAt": stamp(days_ago), "countries": [{"country": c} for c in countries],
            "bulletLists": [{"name": "Requirements", "bullets": [
                {"show": True, "description": [{"type": "paragraph", "children": [
                    {"text": "Python", "type": "text"}]}]},
                {"show": False, "description": "hidden"}]}]}


HOWDY_LIST = ('<a href="/careers/data-engineer-a1zfake01"><h3>Data Engineer</h3>'
              '<span>Full-Time</span></a><a href="/careers/designer-a1zfake02">'
              '<h3>Designer</h3></a>')


def howdy_posting(countries=("Peru", "Chile"), days_ago: int = 1) -> str:
    data = {"@context": "https://schema.org", "@type": "JobPosting", "title": "Data Engineer",
            "description": "&lt;p&gt;Fictional data work.&lt;/p&gt;", "datePosted":
            stamp(days_ago), "jobLocationType": "TELECOMMUTE", "employmentType": "FULL_TIME",
            "applicantLocationRequirements": [{"@type": "Country", "name": c}
                                              for c in countries]}
    return f'<html><script type="application/ld+json">{json.dumps(data)}</script></html>'


def talently_page(page: int = 1, pages: int = 1, offers=None) -> str:
    offers = offers if offers is not None else [{"id": 7, "name": "Data Engineer",
                                                 "country": "Peru", "days_ago": 1}]
    flat: list = [["ShallowReactive", 1], {"data": 2, "meta": 3}, [], None]
    for offer in offers:
        country = len(flat)
        flat.append({"id": 900 + len(flat), "name": len(flat) + 1})
        flat.append(offer["country"])
        business = len(flat)
        flat.append({"name": len(flat) + 1})
        flat.append("Cliente Ficticio SAC")
        fields = {"id": offer["id"], "name": offer["name"], "public_url": f"data-{offer['id']}",
                  "published_at": stamp(offer["days_ago"]), "country": country,
                  "city": None, "business": business, "salary_min": 3000,
                  "salary_max": 4000, "requirement": "**Requisitos**\n- SQL",
                  "responsibility": "Construir pipelines.", "description": None,
                  "is_closed": False, "full_address": offer["country"], "language": "es"}
        item: dict = {}
        for key, value in fields.items():
            if isinstance(value, int) and key in ("country", "business"):
                item[key] = value
            else:
                item[key] = len(flat)
                flat.append(value)
        flat[2].append(len(flat))
        flat.append(item)
    flat[3] = len(flat)
    flat.append({"total_pages": len(flat) + 1, "current_page": len(flat) + 2})
    flat.extend([pages, page])
    return f'<script type="application/json" id="__NUXT_DATA__">{json.dumps(flat)}</script>'


BEON = {"total": 1, "data": [{"uuid": "u-1", "title": "Data Engineer for a Fictional Bank",
                              "createdAt": stamp(2), "description": "<p>Remote role.</p>",
                              "city": "New York", "timezone": "America/New_York",
                              "englishLevel": "Great"}]}

LEVER = [{"id": "lv1", "text": "Data Engineer", "hostedUrl": "https://jobs.lever.co/x/lv1",
          "createdAt": millis(1), "categories": {"allLocations": ["Buenos Aires"],
                                                 "commitment": "Full-Time"},
          "workplaceType": "hybrid", "descriptionPlain": "Fictional.", "lists": [],
          "additionalPlain": ""},
         {"id": "lv2", "text": "Senior Data Engineer", "hostedUrl": "https://jobs.lever.co/x/lv2",
          "createdAt": millis(1), "categories": {"allLocations": ["Remote LATAM"]},
          "workplaceType": "remote", "descriptionPlain": "Fictional remote.",
          "lists": [{"text": "You will", "content": "<li>Model data</li>"}],
          "additionalPlain": "Benefits."}]

ASHBY = {"jobs": [{"id": "as1", "title": "Data Engineer", "location": "Remote",
                   "secondaryLocations": [], "isRemote": True, "workplaceType": "Remote",
                   "publishedAt": stamp(1), "jobUrl": "https://jobs.ashbyhq.com/x/as1",
                   "descriptionPlain": "Fictional Ashby text.", "employmentType": "FullTime",
                   "compensation": {"compensationTierSummary": "$4K – $5K"}}]}

TEAMTAILOR = """<?xml version="1.0"?><rss xmlns:tt="https://teamtailor.com/locations"><channel>
<item><title>Data Engineer</title><description>&lt;p&gt;Fictional feed text.&lt;/p&gt;</description>
<pubDate>{date}</pubDate><link>https://x.teamtailor.com/jobs/1-data-engineer</link>
<guid>tt-1</guid><remoteStatus>fully</remoteStatus><tt:locations><tt:location>
<tt:city>Lima</tt:city><tt:country>Peru</tt:country></tt:location></tt:locations></item>
</channel></rss>"""

GREENHOUSE = {"jobs": [{"id": 55, "title": "Data Engineer", "absolute_url":
                        "https://job-boards.greenhouse.io/x/jobs/55", "first_published":
                        stamp(1), "location": {"name": "Mexico City"}, "offices": [],
                        "content": "&lt;p&gt;Fictional GH.&lt;/p&gt;"}]}

WORKABLE = {"jobs": [{"shortcode": "AB12", "title": "Data Engineer",
                      "url": "https://apply.workable.com/j/AB12", "published_on": day(1),
                      "country": "Peru", "city": "Lima", "locations": [],
                      "telecommuting": True, "employment_type": "Full-time",
                      "experience": "Mid-Senior level", "description": "<p>Workable text.</p>"}]}


class FakeGet:
    """Answers by address; records the requests (and POST bodies) and the clock."""

    def __init__(self) -> None:
        self.answers: dict[str, object] = {}
        self.urls: list[str] = []
        self.bodies: list[bytes | None] = []
        self.times: list[float] = []
        self.now = 1_000.0

    def __call__(self, url: str, data: bytes | None = None) -> tuple:
        self.urls.append(url)
        self.bodies.append(data)
        self.times.append(self.now)
        for prefix, answer in self.answers.items():
            if url.startswith(prefix):
                if isinstance(answer, list) and answer and isinstance(answer[0], tuple):
                    answer = answer.pop(0) if len(answer) > 1 else answer[0]
                if isinstance(answer, tuple):
                    return answer
                if isinstance(answer, BaseException):
                    raise answer
                return 200, answer if isinstance(answer, str) else json.dumps(answer)
        return 404, "not found"

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def fake() -> FakeGet:
    return FakeGet()


def set_profile(workspace, cli, **changes) -> None:
    needs = dict(PERSONA["job_needs"])
    needs["titles"] = PERSONA["target_titles"]
    needs.update(changes)
    path = workspace.home / "profile-input.json"
    path.write_text(json.dumps(needs), encoding="utf-8")
    assert cli("profile", "set", str(path))[0] == 0
    path.unlink()


@pytest.fixture
def run(workspace, cli):
    set_profile(workspace, cli)
    for key in readers.TALENT_NETWORKS:
        assert cli("providers", "enable", key)[0] == 0
    code, run, _ = cli("run", "start", "--days", "7")
    assert code == 0 and set(run["to_search"]) == set(readers.TALENT_NETWORKS), run
    return run


def read(workspace, run, fake, company, title=TITLE, **options):
    return tn.read(workspace, run["run_id"], title, company=company, get=fake,
                   clock=fake.clock, sleep=fake.sleep, **options)


def drafts_of(summary) -> list[dict]:
    return json.loads(Path(summary["drafts_path"]).read_text(encoding="utf-8"))


def run_provider(workspace, run_id: int, key: str) -> dict:
    with db.session(workspace) as conn:
        return next(p for p in search.summary(conn, run_id)["providers"] if p["id"] == key)


# ── each talent network is its own provider ───────────────────────────────

def test_every_company_is_a_provider_with_its_own_file():
    listed = {p["id"]: p for p in providers.list_providers()}
    assert "talent-networks" not in listed
    assert tuple(c.key for c in tn.COMPANIES) == readers.TALENT_NETWORKS
    root = Path(__file__).resolve().parents[1] / "providers"
    for company in tn.COMPANIES:
        item = listed[company.key]
        assert item["valid"], (company.key, item["problems"])
        assert item["name"] == company.name
        assert (item["coverage"], item["access"], item["dependencies"],
                item["requires_login"]) == ("global", "http", [], False)
        text = (root / f"{company.key}.md").read_text(encoding="utf-8")
        for required in (f"jt providers read {company.key} <run_id> --title", "--readings",
                         "--place-words", f"provider-settings/{company.key}.json",
                         "never closed", "site_may_have_changed"):
            assert required in text, (company.key, required)


@pytest.mark.parametrize("key,both", [("talently", True), ("coderio", True),
                                      ("jobsity", False), ("azumo", False)])
def test_the_file_says_which_languages_to_search_titles_in(key, both):
    text = (Path(__file__).resolve().parents[1] / "providers" / f"{key}.md").read_text(
        encoding="utf-8")
    assert ("**English and Spanish**" in text) is both
    assert ("**English** names" in text) is not both


def test_the_cli_reads_one_company(workspace, run, fake, monkeypatch):
    monkeypatch.setattr(tn, "http_get", fake)
    monkeypatch.setattr(tn.time, "sleep", fake.sleep)
    monkeypatch.setattr(tn.urllib.request, "urlopen", None)   # never the network
    fake.answers["https://beon.tech/api/jobs"] = BEON
    summary = readers.read("beon", workspace, run["run_id"], TITLE)
    assert summary["provider"] == "beon" and summary["new"] == 1
    assert fake.urls == ["https://beon.tech/api/jobs?page=0&pageSize=100&order=desc"]
    with pytest.raises(JobTrackerError) as wrong:
        readers.read("beon", workspace, run["run_id"], TITLE, found="x")
    assert wrong.value.code == "invalid_option"


# ── each kind of source ───────────────────────────────────────────────────

def test_fullstack_groups_a_job_listed_per_city_and_reads_its_page(workspace, run, fake):
    fake.answers[f"{tn.FULLSTACK_API}/public"] = fullstack_page(
        fullstack_item("p1", city="Lima", days_ago=1),
        fullstack_item("p2", city="Cusco", days_ago=3),
        fullstack_item("p3", job="j2", title="Account Executive"))
    fake.answers[f"{tn.FULLSTACK_API}/p1"] = FULLSTACK_DETAIL
    summary = read(workspace, run, fake, "fullstack")
    assert "filter=region%3DPeru" in fake.urls[0]          # the country's English name
    assert fake.urls[1] == f"{tn.FULLSTACK_API}/p1"           # only the matching job's page
    draft, = drafts_of(summary)
    assert (draft["provider"], draft["external_id"], draft["url"], draft["location"],
            draft["posted_at"]) == ("fullstack", "j1", "https://talent.fullstack.com/jobs/p1",
                                    "Peru (Lima, Cusco)", day(3))
    assert draft["description"] == ("About the role\nBuild data pipelines.\n\n"
                                    "Requirements\n- SQL")
    assert draft["site_form_questions"] == ["Resume/CV", "English level"]
    assert draft["site_work_mode"] == "Remote" and draft["company"] == "FullStack"
    assert Path(summary["drafts_path"]).with_name("fullstack-list.json").is_file()


def test_fullstack_reads_every_page(workspace, run, fake):
    fake.answers[f"{tn.FULLSTACK_API}/public"] = [
        (200, json.dumps(fullstack_page(fullstack_item("p1"), more=True))),
        (200, json.dumps(fullstack_page(fullstack_item("p9", job="j9"))))]
    fake.answers[f"{tn.FULLSTACK_API}/p"] = FULLSTACK_DETAIL
    summary = read(workspace, run, fake, "fullstack")
    assert summary["new"] == 2 and "page=2" in fake.urls[1]
    assert fake.times[1] - fake.times[0] >= 5         # the same site waits


def test_jobsity_reads_country_codes(workspace, run, fake):
    fake.answers[tn.JOBSITY_API] = jobsity(
        jobsity_opening(), jobsity_opening("data-engineer-mx", countries=("MX",)),
        jobsity_opening("data-engineer-pe", countries=("PE", "CO")))
    summary = read(workspace, run, fake, "jobsity")
    assert json.loads(fake.bodies[0])["query"].startswith("{ openings(filters:{isClosed")
    assert [d["external_id"] for d in drafts_of(summary)] == ["data-engineer",
                                                               "data-engineer-pe"]
    assert summary["other_country"] == 1
    first = drafts_of(summary)[0]
    assert first["url"] == "https://careers.jobsity.com/opportunities/data-engineer"
    assert first["description"] == "A fictional data role.\n\nRequirements\n- Python"


def test_howdy_reads_the_matching_postings_own_data(workspace, run, fake):
    fake.answers[f"{tn.HOWDY}/careers/"] = howdy_posting()
    fake.answers[f"{tn.HOWDY}/careers"] = HOWDY_LIST
    summary = read(workspace, run, fake, "howdy")
    assert fake.urls == [f"{tn.HOWDY}/careers", f"{tn.HOWDY}/careers/data-engineer-a1zfake01"]
    draft, = drafts_of(summary)
    assert (draft["external_id"], draft["location"], draft["posted_at"],
            draft["description"]) == ("a1zfake01", "Peru, Chile", day(1),
                                      "Fictional data work.")


def test_howdy_posting_for_other_countries_is_dropped(workspace, run, fake):
    fake.answers[f"{tn.HOWDY}/careers/"] = howdy_posting(countries=("Argentina", "Mexico"))
    fake.answers[f"{tn.HOWDY}/careers"] = HOWDY_LIST
    summary = read(workspace, run, fake, "howdy")
    assert (summary["new"], summary["other_country"]) == (0, 1)


def test_talently_reads_its_pages_data(workspace, run, fake):
    fake.answers[tn.TALENTLY] = talently_page(offers=[
        {"id": 7, "name": "Data Engineer", "country": "Peru", "days_ago": 1},
        {"id": 8, "name": "Data Engineer", "country": "Mexico", "days_ago": 1}])
    summary = read(workspace, run, fake, "talently")
    draft, = drafts_of(summary)
    assert (draft["provider"], draft["external_id"], draft["company"], draft["site_via"],
            draft["url"]) == ("talently", "7", "Cliente Ficticio SAC", "Talently",
                              "https://talently.tech/trabajos?offer=data-7")
    assert draft["description"] == "Construir pipelines.\n\n**Requisitos**\n- SQL"
    assert draft["site_salary"]["min"] == 3000 and summary["other_country"] == 1


def test_talently_a_spanish_title_is_its_own_call(workspace, run, fake):
    fake.answers[tn.TALENTLY] = talently_page(offers=[
        {"id": 7, "name": "Ingeniero de Datos", "country": "Peru", "days_ago": 1}])
    english = read(workspace, run, fake, "talently")
    spanish = read(workspace, run, fake, "talently", title="Ingeniero de Datos")
    assert (english["new"], spanish["new"], spanish["from"]) == (0, 1, "kept list")
    assert len(fake.urls) == 1


@pytest.mark.parametrize("key,prefix,answer,expected", [
    ("beon", "https://beon.tech/api/jobs", BEON, "u-1"),
    ("coderio", "https://api.lever.co/v0/postings/coderio", LEVER, "lv2"),
    ("bluecoding", "https://api.lever.co/v0/postings/bluecoding", LEVER, "lv2"),
    ("silverdev", "https://api.ashbyhq.com/posting-api/job-board/silver", ASHBY, "as1"),
    ("devsavant", "https://api.ashbyhq.com/posting-api/job-board/devsavant", ASHBY, "as1"),
    ("ioet", "https://ioet.na.teamtailor.com/jobs.rss", "teamtailor", "tt-1"),
    ("vairix", "https://careers.vairix.com/jobs.rss", "teamtailor", "tt-1"),
    ("wizeline", "https://boards-api.greenhouse.io/v1/boards/wizeline", GREENHOUSE, None),
    ("azumo", "https://apply.workable.com/api/v1/widget/accounts/azumo", WORKABLE, "AB12")])
def test_each_board_company(workspace, run, fake, key, prefix, answer, expected):
    if answer == "teamtailor":
        answer = TEAMTAILOR.format(date=date.today().strftime("%a, %d %b %Y 10:00:00 -0500"))
    fake.answers[prefix] = answer
    summary = read(workspace, run, fake, key)
    assert fake.urls[0].startswith(prefix) and summary["stopped"] is None
    if expected is None:                       # Mexico City only: another country
        assert (summary["new"], summary["other_country"]) == (0, 1)
        return
    draft, = drafts_of(summary)
    assert (draft["provider"], draft["external_id"], draft["country"]) == (key, expected, "PE")
    assert draft["company"] == next(c.name for c in tn.COMPANIES if c.key == key)


def test_board_details(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = BEON
    fake.answers["https://api.lever.co/v0/postings/coderio"] = LEVER
    fake.answers["https://api.ashbyhq.com/posting-api/job-board/silver"] = ASHBY
    fake.answers["https://ioet.na.teamtailor.com/jobs.rss"] = TEAMTAILOR.format(
        date=date.today().strftime("%a, %d %b %Y 10:00:00 -0500"))
    beon, = drafts_of(read(workspace, run, fake, "beon"))
    coderio = read(workspace, run, fake, "coderio")
    silver, = drafts_of(read(workspace, run, fake, "silverdev"))
    ioet, = drafts_of(read(workspace, run, fake, "ioet"))
    assert beon["site_client_city"] == "New York"
    assert coderio["other_country"] == 1          # Buenos Aires
    assert drafts_of(coderio)[0]["description"] == ("Fictional remote.\n\nYou will\n- Model "
                                                    "data\n\nBenefits.")
    assert silver["site_salary"] == "$4K – $5K"
    assert (ioet["location"], ioet["description"]) == ("Lima, Peru", "Fictional feed text.")


def test_readings_import_the_drafts(workspace, run, fake, cli, tmp_path):
    fake.answers["https://beon.tech/api/jobs"] = BEON
    summary = read(workspace, run, fake, "beon")
    readings = tmp_path / "r.json"
    readings.write_text(json.dumps([{"external_id": "u-1", "language": "en",
                                     "work_mode": "remote"}]), encoding="utf-8")
    code, report, _ = cli("postings", "import", str(run["run_id"]), summary["drafts_path"],
                          "--readings", str(readings))
    assert code == 0 and report["new"] == 1, report


# ── lists, window, countries ──────────────────────────────────────────────

def test_the_list_is_read_once_per_run(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = BEON
    first = read(workspace, run, fake, "beon")
    later = read(workspace, run, fake, "beon", title="Product Owner")
    assert first["from"] == "site" and first["jobs"] == 1
    assert len(fake.urls) == 1 and later["requests"] == 0 and later["from"] == "kept list"


def test_outside_the_window(workspace, run, fake):
    fake.answers[tn.JOBSITY_API] = jobsity(jobsity_opening(days_ago=30))
    summary = read(workspace, run, fake, "jobsity")
    assert (summary["new"], summary["outside_window"]) == (0, 1)


@pytest.mark.parametrize("places,kept", [
    (["Lima"], True), (["Perú"], True), (["Remote LATAM"], True), (["Latin America"], True),
    (["Worldwide"], True), (["Remote"], True), ([], True), (["Multiple Locations"], True),
    (["Buenos Aires"], False), (["Remote - USA"], False),
    (["Argentina", "Chile", "Colombia", "Mexico"], False)])
def test_where_a_posting_is_open(places, kept):
    words = ["Peru", "Perú", "Lima"], ["LATAM", "Latin America"]
    assert tn.open_to_country(places, *words) is kept


def test_a_country_without_words_asks_for_them(workspace, cli, fake):
    set_profile(workspace, cli, country="BO")
    assert cli("providers", "enable", "beon")[0] == 0
    code, run, _ = cli("run", "start", "--days", "7")
    with pytest.raises(JobTrackerError) as missing:
        read(workspace, run, fake, "beon")
    assert missing.value.code == "missing_country" and fake.urls == []
    assert "beon" in missing.value.message
    fake.answers["https://beon.tech/api/jobs"] = BEON
    read(workspace, run, fake, "beon", place_words="Bolivia; La Paz")
    saved = json.loads(tn.settings_path(workspace, "beon").read_text(encoding="utf-8"))
    assert saved["countries"]["BO"]["places"] == ["Bolivia", "La Paz"]


# ── failures: a pause, unless the site changed ────────────────────────────

def test_a_server_error_pauses_and_the_next_call_reads_again(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = (500, "error")
    summary = read(workspace, run, fake, "beon")
    assert summary["stopped"]["reason"] == "throttled" and summary["new"] == 0
    provider = run_provider(workspace, run["run_id"], "beon")
    assert provider["status"] == "pending" and provider["cooldown_until"]
    fake.now += 3600                            # after the cool-down
    fake.answers["https://beon.tech/api/jobs"] = BEON
    later = read(workspace, run, fake, "beon")
    assert later["new"] == 1 and later["from"] == "site"


def test_a_company_that_keeps_throttling_pauses_only_itself(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = (429, "slow down")
    fake.answers[tn.JOBSITY_API] = jobsity(jobsity_opening())
    summary = read(workspace, run, fake, "beon")
    assert summary["stopped"]["reason"] == "throttled" and "429" in \
        summary["stopped"]["detail"]
    assert run_provider(workspace, run["run_id"], "beon")["status"] == "pending"
    other = read(workspace, run, fake, "jobsity")
    assert other["new"] == 1 and other["stopped"] is None


def test_a_throttle_that_clears_goes_on(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = [(429, "slow down"), (200, json.dumps(BEON))]
    summary = read(workspace, run, fake, "beon")
    assert summary["new"] == 1 and 10 <= fake.times[1] - fake.times[0] <= 20


def test_no_answer_pauses_never_closes(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = OSError("network down")
    summary = read(workspace, run, fake, "beon")
    assert summary["stopped"]["reason"] == "throttled"
    provider = run_provider(workspace, run["run_id"], "beon")
    assert provider["status"] == "pending" and provider["cooldown_until"]


@pytest.mark.parametrize("answer", [(404, "not found"), (200, "{\"nothing\": 1}"),
                                    (200, "not json")])
def test_an_unexpected_answer_closes_it_as_the_site_may_have_changed(workspace, run, fake,
                                                                     answer):
    fake.answers["https://beon.tech/api/jobs"] = answer
    summary = read(workspace, run, fake, "beon")
    assert summary["stopped"]["reason"] == "error" and summary["site_may_have_changed"]
    assert run_provider(workspace, run["run_id"], "beon")["status"] == "failed"
    assert run_provider(workspace, run["run_id"], "jobsity")["status"] == "pending"


def test_an_unreadable_posting_page_is_listed_and_the_rest_go_on(workspace, run, fake):
    fake.answers[f"{tn.HOWDY}/careers/"] = (404, "gone")
    fake.answers[f"{tn.HOWDY}/careers"] = HOWDY_LIST
    summary = read(workspace, run, fake, "howdy")
    assert summary["stopped"] is None and summary["unreadable"][0]["url"].endswith("a1zfake01")


def test_a_completed_title_is_not_searched_again(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = BEON
    read(workspace, run, fake, "beon")
    again = read(workspace, run, fake, "beon")
    assert again.get("already_done") and len(fake.urls) == 1


def test_an_unknown_company_is_refused(workspace, run, fake):
    with pytest.raises(JobTrackerError) as unknown:
        read(workspace, run, fake, "nobody")
    assert unknown.value.code == "no_reader"


def test_the_nuxt_reader_resolves_indexes():
    page = talently_page()
    offer = next(i for i in tn.nuxt_items(page) if isinstance(i, dict) and "salary_max" in i)
    assert (offer["name"], offer["country"]["name"], offer["business"]["name"]) == (
        "Data Engineer", "Peru", "Cliente Ficticio SAC")
