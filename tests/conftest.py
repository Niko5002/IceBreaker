"""Set placeholder keys before the app is imported.

Some modules read their keys on import. Setting them here also keeps the tests
from using real keys, because load_dotenv() doesn't override existing variables.
"""

import os

for name in (
    "OPENAI_API_KEY",
    "SCRAPIN_API_KEY",
    "TAVILY_API_KEY",
    "TWITTER_BEARER_TOKEN",
    "TWITTER_API_KEY",
    "TWITTER_API_KEY_SECRET",
    "TWITTER_ACCESS_TOKEN",
    "TWITTER_ACCESS_TOKEN_SECRET",
):
    os.environ[name] = "not-a-real-key"

os.environ["LANGCHAIN_TRACING_V2"] = "false"
