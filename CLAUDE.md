# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Ice Breaker is a Flask web application that takes a person's name, finds their LinkedIn and Twitter profiles, and generates a summary, topics of interest and conversation starters using LangChain and OpenAI. It is the companion project for a LangChain course.

## Commands

```bash
pipenv sync                          # Install the locked versions (Python 3.10)
pipenv run python app.py             # Run at http://localhost:5000 (debug mode, binds 0.0.0.0)

pipenv run black .
pipenv run isort .
pipenv run pylint app.py ice_breaker.py output_parsers.py agents chains third_parties tools
```

Tests need the dev dependencies (`pipenv sync --dev`). `tests/test_agents.py` runs both lookup agents with a fake model and a fake search, so it needs no API keys, but it downloads the real ReAct prompt and needs network access. `tests/test_app.py` checks the success, 404 and 502 responses of `/process`, running the real chains and output parsers with a fake model. `tests/conftest.py` sets placeholder keys before the app is imported, so tests never use real ones. The page is not covered yet.

```bash
pipenv run pytest .
pipenv run pytest "tests/test_agents.py::test_lookup_searches_and_returns_answer[linkedin]"   # Single test
```

### Dependency versions

The code relies on LangChain 0.3 APIs (`langchain.hub`, `create_react_agent`, `AgentExecutor`) that LangChain 1.x moved out of the `langchain` package. The `Pipfile` therefore limits the LangChain packages to 0.3-compatible versions, and `langsmith` to 0.4.x because newer versions block `hub.pull()` of public prompts by default. Keep these limits unless you migrate the agents. All other packages use `"*"` with prereleases allowed, so re-locking (`pipenv lock`, `pipenv update`, or `pipenv install <package>`) still upgrades them: run the tests and the app afterwards.

## Architecture

`ice_break_with(name)` in `ice_breaker.py` is the whole pipeline; `POST /process` in `app.py` only calls it and serializes the result. Keep orchestration there rather than in routes. Everything runs synchronously within the request:

1. **Lookup** (`agents/`): two ReAct agents (GPT-4o-mini) search with Tavily through `tools/tools.py`. The LinkedIn agent returns a profile URL and the Twitter agent returns a username, both as raw LLM output with no validation. The ReAct prompt is pulled from LangChain Hub on every call.
2. **Fetch** (`third_parties/`): LinkedIn data comes from Scrapin.io; tweets come from a mock (see below).
3. **Generate** (`chains/custom_chains.py`): three independent `prompt | llm | parser` chains (GPT-3.5-turbo) each receive the same `information` and `twitter_posts`. Summary and interests use `llm` (temperature 0); ice breakers use `llm_creative` (temperature 1).

### Changing the output shape

An output field spans several files that must stay in sync: the Pydantic model and its `to_dict()` in `output_parsers.py`, the JSON keys in `app.py`, and the inline JavaScript in `templates/index.html`. Format instructions are injected into prompts by the Pydantic parsers, so don't write JSON schemas into prompt text.

### Current behavior to know about

- **Tweets are always mocked.** The pipeline calls `scrape_user_tweets_mock()`, which returns the course author's tweets from a gist whoever is looked up. The live `scrape_user_tweets()` is imported but unused. Keep it this way unless asked for live Twitter integration.
- **Twitter credentials are still needed to start the app.** `third_parties/twitter.py` builds its Tweepy client at import time from `os.environ[...]`, so a missing variable raises `KeyError` on startup even with the mock.
- `scrape_linkedin_profile(..., mock=True)` returns sample data from a gist without spending Scrapin.io credits. Both mocks still need network access.
- `scrape_linkedin_profile` raises `ProfileNotFoundError` when no profile data comes back; `/process` turns it into a 404 with `{"error": ...}`, which the page displays. It raises `LinkedInServiceError` when Scrapin.io itself fails (unreachable, rejected key, quota, rate limit, 5xx or a non-JSON response); `/process` turns that into a 502 in the same format. Any other failure is an unhandled 500, for which the page shows a generic message.

## Environment Variables

Set these in a root `.env` file. `.env.example` is the template.

- `OPENAI_API_KEY`, `TAVILY_API_KEY`
- `SCRAPIN_API_KEY`
- `TWITTER_BEARER_TOKEN`, `TWITTER_API_KEY`, `TWITTER_API_KEY_SECRET`, `TWITTER_ACCESS_TOKEN`, `TWITTER_ACCESS_TOKEN_SECRET` (all needed at startup, see above)
- Optional LangSmith tracing: `LANGCHAIN_TRACING_V2=true`, `LANGCHAIN_API_KEY`, `LANGCHAIN_PROJECT`. Per the README, enabling tracing without a valid API key causes errors.

## GitHub Automation

`.github/workflows/tests.yml` runs the tests on every pull request and on pushes to `main`. It pins its own pipenv version. The other two workflows run Claude on `@claude` mentions and review every pull request, except those from forks. Both need the Claude GitHub App and a `CLAUDE_CODE_OAUTH_TOKEN` secret. The mention workflow instructs Claude to look up package documentation, especially LangChain's, through the context7 MCP server.
