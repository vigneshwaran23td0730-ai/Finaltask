import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.search import TOOLS, search

client = TestClient(app)


def run(query):
    response = client.post("/search", json={"query": query})
    assert response.status_code == 200
    return response.json()


def names(query):
    return [tool["name"] for tool in run(query)]


def test_dataset_is_complete():
    assert len(TOOLS) >= 20
    assert len({t["name"] for t in TOOLS}) == len(TOOLS)
    for tool in TOOLS:
        assert all(tool[k] for k in ("name", "category", "description", "keywords", "url"))
        assert tool["url"].startswith("https://")


@pytest.mark.parametrize("query", ["Canva", "Canvaa", " CANVA ", "canav"])
def test_name_search_handles_case_spaces_and_typos(query):
    assert names(query)[0] == "Canva"


def test_flyer_query_returns_design_tools():
    results = names("Create a business flyer")
    assert {"Canva", "Adobe Express"} <= set(results)


def test_text_to_video_returns_only_text_to_video_tools():
    by_name = {t["name"]: t for t in TOOLS}
    results = names("Convert text into video")
    assert results
    assert all("text to video" in by_name[n]["keywords"] for n in results)


def test_misspelt_keyword_still_matches():
    assert "Looka" in names("make a lgoo")


def test_two_tasks_are_both_covered():
    categories = {t["name"]: t["keywords"] for t in TOOLS}
    results = names("Create a logo and video")
    assert any("logo" in categories[n] for n in results)
    assert any("video" in categories[n] for n in results)


@pytest.mark.parametrize("query", ["Canva", "video", "Create a logo and video", "design"])
def test_results_are_limited_unique_and_ranked(query):
    results = run(query)
    scores = [r["score"] for r in results]
    assert 0 < len(results) <= 5
    assert len({r["name"] for r in results}) == len(results)
    assert scores == sorted(scores, reverse=True)
    assert set(results[0]) == {"name", "category", "url", "score"}


@pytest.mark.parametrize("query", ["zzqxunknown123", "qwertyuiop", "the a an"])
def test_no_match_returns_empty_list(query):
    assert run(query) == []


@pytest.mark.parametrize("body", [
    {"query": ""}, {"query": "   "}, {"query": "12345"}, {"query": "!!!"},
    {"query": 123}, {"query": None}, {"query": ["canva"]}, {"query": "a" * 201},
    {}, ["canva"],
])
def test_invalid_input_returns_clear_error(body):
    response = client.post("/search", json=body)
    assert response.status_code == 422
    assert response.json()["error"]


def test_malformed_json_does_not_crash():
    response = client.post("/search", content="{bad", headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert response.json()["error"] == "Request body is not valid JSON"


def test_home_page_loads():
    assert client.get("/").status_code == 200


def test_tool_covering_both_tasks_ranks_first():
    assert names("Create a logo and video")[0] == "Canva"


@pytest.mark.parametrize("query, expected", [
    ("edit a vidoe", "CapCut"),
    ("edit vidoes", "CapCut"),
    ("record screen", "Loom"),
    ("text to speech", "ElevenLabs"),
    ("speech to text", "Otter.ai"),
])
def test_word_order_and_actions(query, expected):
    assert names(query)[0] == expected


@pytest.mark.parametrize("bad_input", ["", "   ", None, 123])
def test_search_function_handles_blank_and_invalid_types(bad_input):
    assert search(bad_input) == []


def test_empty_request_body_returns_clear_error():
    response = client.post("/search")
    assert response.status_code == 422
    assert response.json()["error"]


def test_two_tasks_with_comma_separator():
    by_name = {t["name"]: t["keywords"] for t in TOOLS}
    results = names("logo, screen recording")
    assert 2 <= len(results) <= 5
    assert len(set(results)) == len(results)
    assert any("logo" in by_name[n] for n in results)
    assert any("screen recording" in by_name[n] for n in results)


def test_manage_tasks_and_team_chat():
    results = names("manage tasks and team chat")
    assert "Slack" in results
    assert any(tool in results for tool in ("Notion", "Trello"))
