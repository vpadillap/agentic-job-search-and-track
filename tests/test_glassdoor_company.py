"""Salaries of one company on Glassdoor: the reader against fictional pages."""
from __future__ import annotations

import json
from datetime import date

import pytest

from jobtracker.core import readers
from jobtracker.core.errors import JobTrackerError
from jobtracker.core.readers import glassdoor
from jobtracker.core.readers import glassdoor_company as company
from tests.test_glassdoor_reader import fake, set_profile  # noqa: F401

NAME = "Andes Datos Ficticios"
PERU = {"id": 189, "place": "peru"}
TODAY = date(2026, 12, 21)
LINK = ("/Salary/Andes-Datos-Ficticios-Data-Engineer-Peru-Salaries-EJI_IE77.0,21_KO22,35"
        "_IL.36,40_IN189.htm")
JOB = "https://www.glassdoor.com" + LINK


def flight(data: str) -> str:
    return f"<script>self.__next_f.push({json.dumps([1, data])})</script>"


def search_page(*companies: tuple[int, str]) -> tuple:
    cards = "".join(
        f'<div data-test="company-card"><a href="/Overview/Working-at-X-EI_IE{n}.11,17.htm">'
        f'<span class="employer-card_employerName__k">{name}</span></a>'
        f'<span class="CompanyCard_companyCount__u">9</span><span>reviews</span></div>'
        for n, name in companies)
    return 200, "results", f"<html>{cards}</html>"


def titles_page(*titles: str, employer=77, place="Peru", total=None) -> tuple:
    stats = {"percentiles": [{"ident": "P25", "value": 4000.4}, {"ident": "P50", "value": 5000},
                             {"ident": "P75", "value": 6000}]}
    listing = {"jobTitleCount": total or len(titles), "queryLocation": {"name": place}, "results": [
        {"basePayStatistics": stats, "currency": {"code": "PEN"}, "salaryCount": 3,
         "jobTitle": {"text": t}, "mostRecent": "2026-10-01T10:00:00"} for t in titles]}
    links = "".join(f'<a class="x" href="{LINK}"><h3 class="y">{t}</h3></a>' for t in titles)
    return 200, "salaries", links + flight(f'{{"employerId":{employer},"x":'
                                           f'{json.dumps(listing, separators=(",", ":"))}}}')


def report(low, high, when, years="ONE_TO_THREE", period="MONTHLY") -> dict:
    return {"jobTitle": "Data Engineer", "city": {"name": "Lima"}, "reviewDate": when,
            "yearsOfExperience": years, "payForPayPeriod": {
                "payPeriod": period, "totalPayAnonymityMinAmount": low,
                "totalPayAnonymityMaxAmount": high}}


def reports_page(*reports: dict) -> tuple:
    data = {"individualSalariesForGoc": {"currency": {"code": "PEN"}, "results": list(reports)}}
    return 200, "reports", flight(json.dumps(data, separators=(",", ":")))


def ask(workspace, fake, words="Data", name=NAME, **kwargs):  # noqa: F811
    return glassdoor.salary(workspace, words, company=name, fetcher=fake, today=TODAY,
                            clock=fake.clock, sleep=fake.sleep, **kwargs)


@pytest.fixture
def pages(workspace, cli, fake):  # noqa: F811
    set_profile(workspace, cli)
    fake.pages[company.search_url(NAME)] = search_page((77, NAME), (78, "Andes Seguros"))
    fake.pages[company.titles_url(NAME, 77, PERU)] = titles_page("Data Engineer")
    return fake


def test_the_company_is_found_and_its_titles_listed(workspace, pages):
    result = ask(workspace, pages)
    assert result["data"] and result["company"] == {"employer": 77, "name": NAME}
    assert result["titles"] == [{
        "title": "Data Engineer", "reports": 3, "latest": "2026-10-01", "currency": "PEN",
        "base_pay": {"low": 4000, "median": 5000, "high": 6000}, "job_url": JOB}]
    assert pages.times[1] - pages.times[0] >= glassdoor.SALARY_MIN_SECONDS
    ask(workspace, pages)                                      # the company is remembered
    assert pages.actions.count(company.search_url(NAME)) == 1


def test_companies_with_the_same_name_are_not_guessed(workspace, pages):
    pages.pages[company.search_url(NAME)] = search_page((77, NAME), (79, NAME.upper()))
    result = ask(workspace, pages)
    assert not result["data"] and [c["employer"] for c in result["choose_company"]] == [77, 79]
    assert len(pages.actions) == 1
    assert ask(workspace, pages, employer=77)["data"]


def test_a_long_list_is_filtered_by_words_in_order(workspace, pages):
    pages.pages[company.titles_url(NAME, 77, PERU)] = titles_page("Consultant", total=40)
    pages.pages[company.titles_url(NAME, 77, PERU, "Datos")] = titles_page()
    pages.pages[company.titles_url(NAME, 77, PERU, "Data")] = titles_page("Data Engineer")
    result = ask(workspace, pages, ["Datos", "Data"])
    assert [t.get("titles") for t in result["tried"][1:]] == [40, 0, 1]
    assert result["titles"][0]["title"] == "Data Engineer" and result["titles_in_country"] == 40


def test_a_short_list_needs_no_filter(workspace, pages):
    result = ask(workspace, pages, ["QA"])
    assert [t["title"] for t in result["titles"]] == ["Data Engineer"]
    assert len(pages.actions) == 2                             # the search and the list


def test_words_without_titles_still_list_the_most_reported(workspace, pages):
    pages.pages[company.titles_url(NAME, 77, PERU)] = titles_page("Data Engineer", total=40)
    pages.pages[company.titles_url(NAME, 77, PERU, "QA")] = titles_page()
    assert [t["title"] for t in ask(workspace, pages, "QA")["titles"]] == ["Data Engineer"]


@pytest.mark.parametrize("wrong", [{"place": "United States"}, {"employer": 5}])
def test_figures_of_another_country_or_company_are_never_used(workspace, pages, wrong):
    pages.pages[company.titles_url(NAME, 77, PERU)] = titles_page("Data Engineer", **wrong)
    result = ask(workspace, pages)
    assert not result["data"] and result["titles"] == []


def test_reports_become_evidence_by_experience(workspace, pages, cli, tmp_path):
    pages.pages[JOB] = reports_page(
        report(4000, 5000, "2026-10-01"), report(5000, 6000, "2026-01-15"),
        report(96000, 120000, "2026-05-01", "SEVEN_TO_NINE", "ANNUAL"),
        report(1000, 1200, "2022-01-01"), report(20, 30, "2026-05-01", period="HOURLY"))
    result = ask(workspace, pages, "Data Engineer", job_url=JOB)
    assert len(result["reports"]) == 4 and result["too_old"] == 1
    drafts = result["evidence_by_experience"]
    assert set(drafts) == {"1-3 years", "7-9 years", "all experience"}
    junior = drafts["1-3 years"]
    assert (junior["amount_min"], junior["amount_max"], junior["sample_size"],
            junior["scope"], junior["observed_on"]) == (4000, 6000, 2, "company", "2026-10-01")
    assert (drafts["7-9 years"]["amount_min"], drafts["7-9 years"]["amount_max"]) == (8000, 10000)
    assert result["warnings"]["7-9 years"] == ["only 1 report"]
    path = tmp_path / "evidence.json"
    path.write_text(json.dumps([{**junior, "observed_on": date.today().isoformat(),
                                 "basis": "gross", "level": "Junior", "research": {
                                     "company": NAME, "role": "Data Engineer"}}]),
                    encoding="utf-8")
    code, out, _ = cli("salary", "evidence", "add", str(path))
    assert code == 0 and out["evidence"][0]["scope"] == "company", out


def test_only_old_reports_are_no_data(workspace, pages):
    pages.pages[JOB] = reports_page(report(4000, 5000, "2022-10-01"))
    result = ask(workspace, pages, "Data Engineer", job_url=JOB)
    assert not result["data"] and "18 months" in result["reason"]


def test_a_refusal_cools_down_like_the_market_pages(workspace, pages):
    pages.pages[company.search_url(NAME)] = (429, "", "")
    result = ask(workspace, pages)
    assert result["throttled"] and not result["data"]
    before = len(pages.actions)
    assert ask(workspace, pages)["throttled"] and len(pages.actions) == before


def test_wrong_options_are_refused(workspace, pages):
    with pytest.raises(JobTrackerError):
        ask(workspace, pages, job_url="https://example.test/x")
    with pytest.raises(JobTrackerError):
        ask(workspace, pages, job_url=JOB.replace("IN189", "IN1"))
    with pytest.raises(JobTrackerError):
        readers.salary("indeed", workspace, "Data", company=NAME)
