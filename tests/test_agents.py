"""Smoke tests that catch dependency upgrades which break the lookup agents.

The model and the web search are faked, so no API keys or credits are needed.
The ReAct prompt is really downloaded from LangChain Hub, so network access is.
"""

import pytest
from langchain_core.language_models import FakeListChatModel

from agents import linkedin_lookup_agent, twitter_lookup_agent


@pytest.mark.parametrize(
    "agent_module, tool_name, answer",
    [
        (
            linkedin_lookup_agent,
            "Crawl Google 4 linkedin profile page",
            "https://www.linkedin.com/in/eden-marco/",
        ),
        (
            twitter_lookup_agent,
            "Crawl Google 4 Twitter profile page",
            "EdenEmarco177",
        ),
    ],
    ids=["linkedin", "twitter"],
)
def test_lookup_searches_and_returns_answer(
    monkeypatch, agent_module, tool_name, answer
):
    searches = []

    def fake_search(name):
        searches.append(name)
        return f"Search result: {answer}"

    fake_llm = FakeListChatModel(
        responses=[
            f"Thought: I should search\nAction: {tool_name}\nAction Input: Eden Marco",
            f"Thought: I now know the final answer\nFinal Answer: {answer}",
        ]
    )
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")
    monkeypatch.setattr(agent_module, "ChatOpenAI", lambda **kwargs: fake_llm)
    monkeypatch.setattr(agent_module, "get_profile_url_tavily", fake_search)

    assert agent_module.lookup(name="Eden Marco") == answer
    assert [search.strip() for search in searches] == ["Eden Marco"]
