"""Tests for the responses of /process."""

import json

import pytest
import requests
from langchain_core.language_models import FakeListChatModel

import ice_breaker
from app import app
from chains import custom_chains
from third_parties import linkedin

NO_PROFILE = json.dumps({"success": False})
HTML_PAGE = "<html>Bad gateway</html>"


@pytest.fixture
def post_name(monkeypatch):
    """Submit a name while Scrapin.io gives the status and body, or the error."""

    def post(status=None, body="", error=None):
        def fake_get(*args, **kwargs):
            if error:
                raise error
            response = requests.Response()
            response.status_code = status
            response._content = body.encode()
            return response

        monkeypatch.setattr(
            ice_breaker,
            "linkedin_lookup_agent",
            lambda name: "https://www.linkedin.com/in/someone/",
        )
        monkeypatch.setattr(linkedin.requests, "get", fake_get)
        return app.test_client().post("/process", data={"name": "Some One"})

    return post


@pytest.mark.parametrize(
    "status, body",
    [
        (404, NO_PROFILE),
        (400, NO_PROFILE),
        (200, json.dumps({"success": True, "person": None})),
    ],
)
def test_missing_profile_returns_404(post_name, status, body):
    response = post_name(status, body)

    assert response.status_code == 404
    assert response.get_json() == {"error": "No LinkedIn profile found for Some One."}


@pytest.mark.parametrize(
    "status, body",
    [
        (401, NO_PROFILE),
        (402, NO_PROFILE),
        (403, NO_PROFILE),
        (429, NO_PROFILE),
        (500, NO_PROFILE),
        (503, NO_PROFILE),
        (502, HTML_PAGE),
        (200, HTML_PAGE),
    ],
)
def test_service_failure_returns_502(post_name, status, body):
    response = post_name(status, body)

    assert response.status_code == 502
    assert response.get_json() == {
        "error": "LinkedIn lookup is currently unavailable. Try again later."
    }


@pytest.mark.parametrize(
    "error_type", [requests.exceptions.ConnectionError, requests.exceptions.Timeout]
)
def test_unreachable_service_returns_502_without_logging_key(
    post_name, caplog, error_type
):
    response = post_name(error=error_type("/enrichment/profile?apikey=secret-key"))

    assert response.status_code == 502
    assert response.get_json() == {
        "error": "LinkedIn lookup is currently unavailable. Try again later."
    }
    assert error_type.__name__ in caplog.text
    assert "secret-key" not in caplog.text


def test_successful_lookup_returns_all_sections(monkeypatch, post_name):
    summary = {"summary": "A short summary", "facts": ["Fact 1", "Fact 2"]}
    interests = {"topics_of_interest": ["Topic 1", "Topic 2", "Topic 3"]}
    ice_breakers = {"ice_breakers": ["Opener 1", "Opener 2"]}

    monkeypatch.setattr(ice_breaker, "twitter_lookup_agent", lambda name: "someone")
    monkeypatch.setattr(
        ice_breaker,
        "scrape_user_tweets_mock",
        lambda username: [{"text": "Hello", "url": "https://twitter.com/someone/1"}],
    )
    monkeypatch.setattr(
        custom_chains,
        "llm",
        FakeListChatModel(responses=[json.dumps(summary), json.dumps(interests)]),
    )
    monkeypatch.setattr(
        custom_chains,
        "llm_creative",
        FakeListChatModel(responses=[json.dumps(ice_breakers)]),
    )
    person = {"firstName": "Some", "photoUrl": "https://example.com/photo.jpg"}

    response = post_name(200, json.dumps({"success": True, "person": person}))

    assert response.status_code == 200
    assert response.get_json() == {
        "summary_and_facts": summary,
        "interests": interests,
        "ice_breakers": ice_breakers,
        "picture_url": "https://example.com/photo.jpg",
    }
