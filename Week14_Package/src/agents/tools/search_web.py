
"""src/agents/tools/search_web.py — an external-API tool (web search).

Wraps a web-search API (Tavily) so the agent can reach information beyond
the knowledge base.

For offline runs and tests, the tool falls back to a local fixture file.
No network or TAVILY_API_KEY is required in offline mode.
"""

from __future__ import annotations

import json
import os

from pathlib import Path

from pydantic import BaseModel, Field

from .base import Tool


# Resolve fixtures relative to Week14_Package.
FIXTURES_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "web_fixtures.json"
)


class SearchWebArgs(BaseModel):

    query: str = Field(
        ...,
        description="A concise web-search query."
    )

    max_results: int = Field(
        3,
        ge=1,
        le=5,
        description="How many results to return."
    )


class SearchWebTool(Tool):

    name = "search_web"

    description = (
        "Search the public web and return short result snippets. Use this "
        "ONLY when the answer is not in the internal knowledge base — "
        "for current events, live figures, recent releases, or anything "
        "outside company documents. It has cost and latency, so prefer "
        "the internal tools when they can answer. Returns titles and "
        "snippets, not full pages."
    )

    Args = SearchWebArgs

    idempotent = True
    has_side_effects = False

    def __init__(self, offline: bool | None = None):

        # Offline when explicitly set, or when no API key is available.
        self.offline = (
            not os.environ.get("TAVILY_API_KEY")
            if offline is None
            else offline
        )

    def _fixture(self, query: str, k: int) -> str:

        try:
            data = json.loads(
                FIXTURES_PATH.read_text(encoding="utf-8")
            )

        except Exception:
            data = {
                "_default": [
                    {
                        "title": "No fixture",
                        "snippet": "offline stub result."
                    }
                ]
            }

        results = None

        for key, res in data.items():

            if key != "_default" and key.lower() in query.lower():
                results = res
                break

        results = (
            results or data.get("_default", [])
        )[:k]

        lines = [
            f"[web:{query}] (offline fixture)"
        ]

        for r in results:

            lines.append(
                f"- {r['title']}: {r['snippet']}"
            )

        return "\n".join(lines)

    def run(
        self,
        query: str,
        max_results: int = 3
    ) -> str:

        if self.offline:
            return self._fixture(query, max_results)

        # Live path: requires network and TAVILY_API_KEY.
        try:

            from tavily import TavilyClient

            client = TavilyClient(
                api_key=os.environ["TAVILY_API_KEY"]
            )

            resp = client.search(
                query=query,
                max_results=max_results
            )

            lines = [f"[web:{query}]"]

            for r in resp.get("results", [])[:max_results]:

                lines.append(
                    f"- {r.get('title', '')}: "
                    f"{r.get('content', '')[:160]}"
                )

            return "\n".join(lines)

        except Exception as e:

            return (
                f"search_web error: {e} (falling back offline)\n"
                + self._fixture(query, max_results)
            )
