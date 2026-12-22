"""provider-talent-networks: the talent-networks reader against a fake HTTP getter and
fictional answers, one per kind of source. No test reaches any company."""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from jobtracker.core import db, providers, search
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
    assert cli("providers", "enable", "talent-networks")[0] == 0
    code, run, _ = cli("run", "start", "--days", "7")
    assert code == 0 and run["to_search"] == ["talent-networks"], run
    return run


def only(*keys: str) -> tuple[tn.Company, ...]:
    return tuple(c for c in tn.COMPANIES if c.key in keys)


def read(workspace, run, fake, companies, title=TITLE, **options):
    return tn.read(workspace, run["run_id"], title, get=fake, clock=fake.clock,
                   sleep=fake.sleep, companies=companies, **options)


def drafts_of(summary) -> list[dict]:
    return json.loads(Path(summary["drafts_path"]).read_text(encoding="utf-8"))


def run_provider(workspace, run_id: int) -> dict:
    with db.session(workspace) as conn:
        return next(p for p in search.summary(conn, run_id)["providers"]
                    if p["id"] == "talent-networks")


# ── each kind of source ───────────────────────────────────────────────────

def test_fullstack_groups_a_job_listed_per_city_and_reads_its_page(workspace, run, fake):
    fake.answers[f"{tn.FULLSTACK_API}/public"] = fullstack_page(
        fullstack_item("p1", city="Lima", days_ago=1),
        fullstack_item("p2", city="Cusco", days_ago=3),
        fullstack_item("p3", job="j2", title="Account Executive"))
    fake.answers[f"{tn.FULLSTACK_API}/p1"] = FULLSTACK_DETAIL
    summary = read(workspace, run, fake, only("fullstack"))
    assert "filter=region%3DPeru" in fake.urls[0]          # the country's English name
    assert fake.urls[1] == f"{tn.FULLSTACK_API}/p1"           # only the matching job's page
    draft, = drafts_of(summary)
    assert (draft["external_id"], draft["url"], draft["location"], draft["posted_at"]) == (
        "fullstack:j1", "https://talent.fullstack.com/jobs/p1", "Peru (Lima, Cusco)", day(3))
    assert draft["description"] == ("About the role\nBuild data pipelines.\n\n"
                                    "Requirements\n- SQL")
    assert draft["site_form_questions"] == ["Resume/CV", "English level"]
    assert (draft["site_work_mode"], draft["site_network"]) == ("Remote", "FullStack")


def test_fullstack_reads_every_page(workspace, run, fake):
    fake.answers[f"{tn.FULLSTACK_API}/public"] = [
        (200, json.dumps(fullstack_page(fullstack_item("p1"), more=True))),
        (200, json.dumps(fullstack_page(fullstack_item("p9", job="j9"))))]
    fake.answers[f"{tn.FULLSTACK_API}/p"] = FULLSTACK_DETAIL
    summary = read(workspace, run, fake, only("fullstack"))
    assert summary["new"] == 2 and "page=2" in fake.urls[1]


def test_jobsity_keeps_its_lists_and_reads_country_codes(workspace, run, fake):
    fake.answers[tn.JOBSITY_API] = jobsity(
        jobsity_opening(), jobsity_opening("data-engineer-mx", countries=("MX",)),
        jobsity_opening("data-engineer-pe", countries=("PE", "CO")))
    summary = read(workspace, run, fake, only("jobsity"))
    assert json.loads(fake.bodies[0])["query"].startswith("{ openings(filters:{isClosed")
    assert [d["external_id"] for d in drafts_of(summary)] == [
        "jobsity:data-engineer", "jobsity:data-engineer-pe"]
    assert summary["other_country"] == 1
    first = drafts_of(summary)[0]
    assert first["url"] == "https://careers.jobsity.com/opportunities/data-engineer"
    assert first["description"] == "A fictional data role.\n\nRequirements\n- Python"


def test_howdy_reads_the_matching_postings_own_data(workspace, run, fake):
    fake.answers[f"{tn.HOWDY}/careers/"] = howdy_posting()
    fake.answers[f"{tn.HOWDY}/careers"] = HOWDY_LIST
    summary = read(workspace, run, fake, only("howdy"))
    assert fake.urls == [f"{tn.HOWDY}/careers", f"{tn.HOWDY}/careers/data-engineer-a1zfake01"]
    draft, = drafts_of(summary)
    assert (draft["external_id"], draft["location"], draft["posted_at"],
            draft["description"]) == ("howdy:a1zfake01", "Peru, Chile", day(1),
                                      "Fictional data work.")


def test_howdy_posting_for_other_countries_is_dropped(workspace, run, fake):
    fake.answers[f"{tn.HOWDY}/careers/"] = howdy_posting(countries=("Argentina", "Mexico"))
    fake.answers[f"{tn.HOWDY}/careers"] = HOWDY_LIST
    summary = read(workspace, run, fake, only("howdy"))
    assert (summary["new"], summary["other_country"]) == (0, 1)


def test_talently_reads_its_pages_data(workspace, run, fake):
    fake.answers[tn.TALENTLY] = talently_page(offers=[
        {"id": 7, "name": "Data Engineer", "country": "Peru", "days_ago": 1},
        {"id": 8, "name": "Data Engineer", "country": "Mexico", "days_ago": 1}])
    summary = read(workspace, run, fake, only("talently"))
    draft, = drafts_of(summary)
    assert (draft["external_id"], draft["company"], draft["site_via"], draft["url"]) == (
        "talently:7", "Cliente Ficticio SAC", "Talently",
        "https://talently.tech/trabajos?offer=data-7")
    assert draft["description"] == "Construir pipelines.\n\n**Requisitos**\n- SQL"
    assert draft["site_salary"]["min"] == 3000 and summary["other_country"] == 1


def test_board_kinds_beon_lever_ashby_teamtailor_greenhouse_workable(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = BEON
    fake.answers["https://api.lever.co/v0/postings/coderio"] = LEVER
    fake.answers["https://api.ashbyhq.com/posting-api/job-board/silver"] = ASHBY
    fake.answers["https://ioet.na.teamtailor.com/jobs.rss"] = TEAMTAILOR.format(
        date="Mon, 21 Dec 2026 10:00:00 -0500".replace("21 Dec 2026", date.today().strftime(
            "%d %b %Y")))
    fake.answers["https://boards-api.greenhouse.io/v1/boards/wizeline"] = GREENHOUSE
    fake.answers["https://apply.workable.com/api/v1/widget/accounts/azumo"] = WORKABLE
    summary = read(workspace, run, fake, only("beon", "coderio", "silver", "ioet",
                                               "wizeline", "azumo"))
    drafts = {d["external_id"]: d for d in drafts_of(summary)}
    assert set(drafts) == {"beon:u-1", "coderio:lv2", "silver:as1", "ioet:tt-1", "azumo:AB12"}
    assert summary["other_country"] == 2          # Buenos Aires (Lever), Mexico City (GH)
    assert drafts["beon:u-1"]["site_client_city"] == "New York"
    assert drafts["coderio:lv2"]["description"] == "Fictional remote.\n\nYou will\n- Model " \
        "data\n\nBenefits."
    assert drafts["silver:as1"]["site_salary"] == "$4K – $5K"
    assert (drafts["ioet:tt-1"]["location"], drafts["ioet:tt-1"]["description"]) == (
        "Lima, Peru", "Fictional feed text.")
    assert drafts["azumo:AB12"]["url"] == "https://apply.workable.com/j/AB12"
    assert all(d["provider"] == "talent-networks" and d["country"] == "PE"
               for d in drafts.values())


def test_readings_import_the_drafts(workspace, run, fake, cli, tmp_path):
    fake.answers["https://beon.tech/api/jobs"] = BEON
    summary = read(workspace, run, fake, only("beon"))
    readings = tmp_path / "r.json"
    readings.write_text(json.dumps([{"external_id": "beon:u-1", "language": "en",
                                     "work_mode": "remote"}]), encoding="utf-8")
    code, report, _ = cli("postings", "import", str(run["run_id"]), summary["drafts_path"],
                          "--readings", str(readings))
    assert code == 0 and report["new"] == 1, report


# ── lists, window, countries ──────────────────────────────────────────────

def test_each_list_is_read_once_per_run(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = BEON
    fake.answers[tn.JOBSITY_API] = jobsity(jobsity_opening())
    read(workspace, run, fake, only("beon", "jobsity"))
    later = read(workspace, run, fake, only("beon", "jobsity"), title="Product Owner")
    assert len(fake.urls) == 2 and later["requests"] == 0
    assert all(c["from"] == "kept list" for c in later["companies"])


def test_outside_the_window(workspace, run, fake):
    fake.answers[tn.JOBSITY_API] = jobsity(jobsity_opening(days_ago=30))
    summary = read(workspace, run, fake, only("jobsity"))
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
    assert cli("providers", "enable", "talent-networks")[0] == 0
    code, run, _ = cli("run", "start", "--days", "7")
    with pytest.raises(JobTrackerError) as missing:
        read(workspace, run, fake, only("beon"))
    assert missing.value.code == "missing_country" and fake.urls == []
    fake.answers["https://beon.tech/api/jobs"] = BEON
    read(workspace, run, fake, only("beon"), place_words="Bolivia; La Paz")
    saved = json.loads(tn.settings_path(workspace).read_text(encoding="utf-8"))
    assert saved["countries"]["BO"]["places"] == ["Bolivia", "La Paz"]


# ── failures: one company never stops the others ──────────────────────────

def test_a_failing_company_is_skipped_and_tried_again(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = (500, "error")
    fake.answers[tn.JOBSITY_API] = jobsity(jobsity_opening())
    summary = read(workspace, run, fake, only("beon", "jobsity"))
    assert summary["new"] == 1 and summary["stopped"] is None
    assert summary["companies_failed"][0]["company"] == "BEON.tech"
    fake.answers["https://beon.tech/api/jobs"] = BEON
    later = read(workspace, run, fake, only("beon", "jobsity"), title="Data Engineer Lead")
    assert later["companies_failed"] == [] and later["requests"] == 1


def test_a_company_that_keeps_throttling_only_skips_itself(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = (429, "slow down")
    fake.answers[tn.JOBSITY_API] = jobsity(jobsity_opening())
    summary = read(workspace, run, fake, only("beon", "jobsity"))
    assert summary["stopped"] is None and summary["new"] == 1
    assert "slow down" in summary["companies_failed"][0]["detail"]
    assert run_provider(workspace, run["run_id"])["status"] == "pending"


def test_a_throttle_that_clears_goes_on(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = [(429, "slow down"), (200, json.dumps(BEON))]
    summary = read(workspace, run, fake, only("beon"))
    assert summary["new"] == 1 and 10 <= fake.times[1] - fake.times[0] <= 20


def test_no_answer_at_all_pauses_never_closes(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = OSError("network down")
    fake.answers[tn.JOBSITY_API] = OSError("network down")
    summary = read(workspace, run, fake, only("beon", "jobsity"))
    assert summary["stopped"]["reason"] == "throttled"
    provider = run_provider(workspace, run["run_id"])
    assert provider["status"] == "pending" and provider["cooldown_until"]


def test_pacing_is_per_site(workspace, run, fake):
    fake.answers[f"{tn.FULLSTACK_API}/public"] = [
        (200, json.dumps(fullstack_page(fullstack_item("p1", title="Designer"), more=True))),
        (200, json.dumps(fullstack_page(fullstack_item("p2", title="Designer"))))]
    fake.answers["https://beon.tech/api/jobs"] = BEON
    read(workspace, run, fake, only("fullstack", "beon"))
    assert fake.times[1] - fake.times[0] >= 5         # the same site waits
    assert fake.times[2] == fake.times[1]             # another site does not


def test_a_completed_title_is_not_searched_again(workspace, run, fake):
    fake.answers["https://beon.tech/api/jobs"] = BEON
    read(workspace, run, fake, only("beon"))
    again = read(workspace, run, fake, only("beon"))
    assert again.get("already_done") and len(fake.urls) == 1


def test_the_nuxt_reader_resolves_indexes():
    page = talently_page()
    offer = next(i for i in tn.nuxt_items(page) if isinstance(i, dict) and "salary_max" in i)
    assert (offer["name"], offer["country"]["name"], offer["business"]["name"]) == (
        "Data Engineer", "Peru", "Cliente Ficticio SAC")


def test_provider_file():
    item = {p["id"]: p for p in providers.list_providers()}["talent-networks"]
    assert item["valid"], item["problems"]
    assert (item["coverage"], item["access"], item["dependencies"],
            item["requires_login"]) == ("global", "http", [], False)
    text = (Path(__file__).resolve().parents[1] / "providers" / "talent-networks.md").read_text(
        encoding="utf-8")
    for company in tn.COMPANIES:
        assert company.name in text, company.name
    for required in ("jt providers read talent-networks <run_id> --title", "--readings",
                     "--place-words", "companies_failed", "never closed"):
        assert required in text, required
