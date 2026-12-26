"""Tests for how /process reports failed LinkedIn lookups."""

import json

import pytest
import requests

import ice_breaker
from app import app
from third_parties import linkedin

NO_PROFILE = json.dumps({"success": False})
HTML_PAGE = "<html>Bad gateway</html>"


@pytest.fixture
def post_name(monkeypatch):
    """Submit a name while Scrapin.io answers with the given status and body."""

    def post(status, body):
        response = requests.Response()
        response.status_code = status
        response._content = body.encode()

        monkeypatch.setattr(
            ice_breaker,
            "linkedin_lookup_agent",
            lambda name: "https://www.linkedin.com/in/someone/",
        )
        monkeypatch.setattr(linkedin.requests, "get", lambda *args, **kwargs: response)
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
