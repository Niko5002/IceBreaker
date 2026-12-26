# Copilot Instructions

## Project and runtime

Ice Breaker is a small Flask application that combines LangChain agents, external profile services, Pydantic output parsing, and OpenAI models to generate personalized conversation starters.

- Python 3.10 is required, as declared in `Pipfile`.
- Install dependencies with `pipenv sync`, which installs the versions in `Pipfile.lock`. Keep the LangChain and `langsmith` version limits in the `Pipfile`: newer versions break the agents. Re-locking (`pipenv lock`, `pipenv update`, or `pipenv install <package>`) still upgrades the other packages, so run the tests and the app afterwards.
- Use Pipenv for project commands rather than invoking global Python packages.
- Flask and LangChain are the primary runtime dependencies.

## Commands

### Run the application

```bash
pipenv run python app.py
```

The app starts on `0.0.0.0:5000` with Flask debug mode enabled.

### Tests

Install the development dependencies with `pipenv sync --dev`, then run the full suite:

```bash
pipenv run pytest .
```

Run one test file or test case with pytest selectors:

```bash
pipenv run pytest tests/test_agents.py
pipenv run pytest "tests/test_agents.py::test_lookup_searches_and_returns_answer[linkedin]"
```

The tests cover the lookup agents, with a fake model and search, and the success, 404 and 502 responses of `/process`. They need no API keys, but need network access to download the ReAct prompt. GitHub Actions runs them on every pull request.

### Formatting and linting

```bash
pipenv run black .
pipenv run isort .
pipenv run pylint app.py ice_breaker.py output_parsers.py
```

Lint a specific module when working in one area, for example:

```bash
pipenv run pylint chains/custom_chains.py
```

## Configuration

Create a root `.env` file. `load_dotenv()` is used throughout the application and integrations.

Required for the normal pipeline:

- `OPENAI_API_KEY`
- `SCRAPIN_API_KEY`
- `TAVILY_API_KEY`

Twitter integration uses these names in `third_parties/twitter.py`:

- `TWITTER_BEARER_TOKEN`
- `TWITTER_API_KEY`
- `TWITTER_API_KEY_SECRET`
- `TWITTER_ACCESS_TOKEN`
- `TWITTER_ACCESS_TOKEN_SECRET`

Optional LangSmith settings:

- `LANGCHAIN_TRACING_V2=true`
- `LANGCHAIN_API_KEY`
- `LANGCHAIN_PROJECT`

Do not enable tracing unless `LANGCHAIN_API_KEY` is configured. Secrets and `.env` files must remain uncommitted.

## High-level architecture

The request flow is:

1. `app.py` renders `templates/index.html` and exposes `POST /process`.
2. `/process` passes the submitted name to `ice_break_with()` in `ice_breaker.py`.
3. The lookup agents in `agents/` use a LangChain ReAct agent, GPT-4o-mini, and Tavily to discover LinkedIn and Twitter identifiers.
4. `third_parties/linkedin.py` fetches LinkedIn profile data through Scrapin.io.
5. `third_parties/twitter.py` fetches or mocks tweet data.
6. `chains/custom_chains.py` runs three separate LangChain prompt chains against the profile and tweet data.
7. `output_parsers.py` validates and parses model output into Pydantic models.
8. `ice_breaker.py` returns the structured results and LinkedIn `photoUrl`; `app.py` serializes them via `to_dict()` for the browser.

The core entry point is `ice_break_with()` in `ice_breaker.py`. Changes to the pipeline should normally pass through that function rather than embedding orchestration in Flask routes or templates.

## Repository conventions

- Lookup agents return identifiers, not parsed data: LinkedIn lookup returns a profile URL, while Twitter lookup returns a username.
- Each analysis result has a dedicated Pydantic model in `output_parsers.py` and a matching `to_dict()` shape. Keep Flask JSON keys aligned with `templates/index.html` fields.
- LangChain chains are defined with runnable pipeline syntax (`PromptTemplate | llm | parser`). Keep format instructions in Pydantic parsers rather than duplicating JSON schemas in prompt text.
- Agents use GPT-4o-mini and `verbose=True`; the summary and interest chains use GPT-3.5-turbo with `temperature=0`, while the creative chain should use the intended creative LLM where applicable.
- `ice_breaker.py` currently uses `scrape_user_tweets_mock()` instead of live `scrape_user_tweets()`. Preserve this distinction unless a change is explicitly for live Twitter integration.
- `third_parties/linkedin.py` has a `mock=True` branch that retrieves sample data from a gist. Use it for local development without spending Scrapin.io credits, instead of changing the normal API call. It still needs network access.
- `third_parties/twitter.py` constructs a Tweepy client at module import time, so missing Twitter environment variables can fail even when using the mock. Preserve or improve credential loading carefully when changing this module.
- External HTTP calls should use explicit timeouts, consistent with the existing LinkedIn and Twitter integration code.
- The frontend is server-rendered by Flask and uses inline JavaScript; API response handling belongs in `/process` and the existing fetch handler in `templates/index.html`.
