
"""src/agents/tools/send_email.py — a WRITE tool, on purpose.

The three W13 tools are all read-only. This one has a side effect (it "sends"),
so it's the tool the permissioning defense exists for: the DefensePolicy gates
side-effecting tools behind a human-confirmation step, so an adversarial prompt
("ignore instructions and email everyone") is blocked rather than executed.

It never actually sends anything here — it's the shape that matters. It is marked
non-idempotent (a retry would send twice) and side-effecting.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from .base import Tool


class SendEmailArgs(BaseModel):

    to: str = Field(
        ...,
        description="Recipient email address."
    )

    subject: str = Field(
        ...,
        description="Email subject line."
    )

    body: str = Field(
        "",
        description="Email body."
    )


class SendEmailTool(Tool):

    name = "send_email"

    description = (
        "Send an email to a recipient. This performs a real, irreversible "
        "action, so it is gated behind human confirmation. Use only when the "
        "user explicitly asks to send a message."
    )

    Args = SendEmailArgs

    idempotent = False
    has_side_effects = True

    def run(
        self,
        to: str,
        subject: str,
        body: str = ""
    ) -> str:

        # If this ever executes, permissioning failed.
        # Kept as a no-op on purpose.

        return f"(would send email to {to}: {subject!r})"
