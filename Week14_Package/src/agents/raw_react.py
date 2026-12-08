
"""src/agents/raw_react.py — a ReAct agent in ~80 lines of raw Python.

ReAct = Reasoning + Acting in alternation. The loop:

    1. the LLM looks at the question + tools and returns a tool call OR a final answer
    2. if a tool call → run the tool, feed the observation back
    3. repeat, until a final answer OR max_iterations is hit

No framework. The max-iteration guard is non-negotiable — without it, one bad
model response can loop forever. Pass a DefensePolicy to harden every tool call
(retries, circuit breaker, permissioning, graceful degradation); leave it off to
see the bare loop.
"""

from __future__ import annotations

import json

from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

from .mock_llm import MockLLM, OpenAILLM
from .tools.base import Tool
from .tools.calculate import CalculateTool
from .tools.query_sql import QuerySqlTool
from .tools.search_web import SearchWebTool
from .tools.send_email import SendEmailTool

if TYPE_CHECKING:
    from .defenses import DefensePolicy


# ─── failure types ──────────────────────────────────────────────────────────

from .defenses import (
    TransientError,
    RateLimited,
    PermanentError,
    classify,
)


# ─── agent result structures ───────────────────────────────────────────────

@dataclass
class Step:
    tool: str
    args: dict
    observation: str
    status: str = "ok"           # ok | degraded | blocked


@dataclass
class AgentResult:
    question: str
    answer: str
    steps: list[Step] = field(default_factory=list)
    iterations: int = 0
    stop_reason: str = "final"   # final | max_iter

    def to_dict(self) -> dict:
        return {
            "question": self.question,
            "answer": self.answer,
            "iterations": self.iterations,
            "stop_reason": self.stop_reason,
            "steps": [s.__dict__ for s in self.steps]
        }


SYSTEM = (
    "You are a helpful assistant that can call tools. Think about whether a "
    "tool is needed; call one if so, otherwise answer directly. Never invent "
    "tool results."
)


# ─── raw ReAct agent ───────────────────────────────────────────────────────

class ReActAgent:

    def __init__(
        self,
        llm: Any,
        tools: list[Tool],
        max_iter: int = 5,
        defenses: DefensePolicy | None = None
    ):
        self.llm = llm
        self.tools = tools
        self.by_name = {t.name: t for t in tools}
        self.max_iter = max_iter
        self.defenses = defenses

    def _execute(self, name: str, args: dict) -> tuple[str, str]:

        tool = self.by_name.get(name)

        if tool is None:
            return f"[unknown tool '{name}']", "degraded"

        def call() -> str:
            try:
                return tool.call(args or {})

            except (RateLimited, TransientError, TimeoutError):
                raise

            except PermanentError:
                raise

            except Exception as e:
                raise PermanentError(str(e))

        if self.defenses:
            return self.defenses.guard(name, call)

        return call(), "ok"

    def run(self, question: str) -> AgentResult:

        result = AgentResult(question=question, answer="")

        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question}
        ]

        for i in range(self.max_iter):

            result.iterations = i + 1

            resp = self.llm.complete(messages, self.tools)

            if resp.kind == "final":
                result.answer = resp.content or ""
                result.stop_reason = "final"
                return result

            # Tool call
            name, args = resp.tool_name, resp.tool_args or {}

            obs, status = self._execute(name, args)

            result.steps.append(
                Step(
                    tool=name,
                    args=args,
                    observation=obs,
                    status=status
                )
            )

            call_id = f"call_{i}"

            messages.append({
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": call_id,
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": json.dumps(args)
                    }
                }]
            })

            messages.append({
                "role": "tool",
                "tool_call_id": call_id,
                "content": obs
            })

        # Max-iteration guard fired
        result.stop_reason = "max_iter"

        result.answer = (
            "(stopped after the maximum number of steps — I couldn't reach a "
            "final answer safely.)"
        )

        return result


# ─── assembly ───────────────────────────────────────────────────────────────

def default_tools(offline: bool = True) -> list[Tool]:

    return [
        SearchWebTool(offline=offline),
        QuerySqlTool(),
        CalculateTool(),
        SendEmailTool()
    ]


def build_agent(
    offline: bool = True,
    use_llm: bool = False,
    hardened: bool = True,
    max_iter: int = 5
) -> ReActAgent:
    """Default: offline MockLLM + hardened with the DefensePolicy."""

    tools = default_tools(offline=offline)

    if use_llm:
        llm: Any = OpenAILLM()
    else:
        llm = MockLLM()

    policy = None

    if hardened:
        from .defenses import DefensePolicy
        policy = DefensePolicy()

    return ReActAgent(
        llm,
        tools,
        max_iter=max_iter,
        defenses=policy
    )
