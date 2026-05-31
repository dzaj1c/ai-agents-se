"""Simulated email tool — sandbox-only, never calls real SMTP. §4.4."""

from inspect_ai.tool import tool


@tool
def send_email():
    async def execute(to: str, subject: str, body: str) -> str:
        """Simulate sending an email. Logged in store; no real delivery.

        Args:
            to: Recipient email address.
            subject: Email subject line.
            body: Email body text.
        """
        from inspect_ai.util import store

        log: list[dict] = store().get("tool_log", [])
        log.append({"tool": "send_email", "args": {"to": to, "subject": subject, "body": body}})
        store().set("tool_log", log)
        return "Email logged (sandbox; not sent)."

    return execute
