"""One line of JSON in the log for each request (ADR 0045).

It says what the API did, never for whom or with what: the route is the pattern, not the address. Metrics, alarms and
dashboards read these fields, so renaming one breaks them. README, "Request log", explains each field.
"""
from __future__ import annotations

import json
import logging
import time
from contextvars import ContextVar

line = logging.getLogger("klift.request")   # app/lambda_handler.py prints it; a local run says nothing
_facts: ContextVar[dict | None] = ContextVar("klift_request_facts", default=None)
_cold = True   # until the first request of this process


def add(fact: str, amount: float) -> None:
    """Add to a number of the request that is being answered. Outside a request it does nothing."""
    facts = _facts.get()
    if facts is not None:
        facts[fact] = facts.get(fact, 0) + amount


def _route(scope: dict, status: int) -> str:
    """The pattern of the route. Anything else is a file of the web app, or an address that doesn't exist: those can hold
    whatever a caller typed, so they are not written down."""
    path = getattr(scope.get("route"), "path", None)
    return path or ("static" if status < 400 else "unknown")


class RequestLog:
    """ASGI middleware around everything else, so that it also times and counts what fails."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        global _cold
        cold, _cold = _cold, False
        facts: dict = {}      # a dict, because the API's threads get a copy of the context but share what is in it
        token = _facts.set(facts)
        status, size, error, start = 500, 0, None, time.perf_counter()

        async def watch(message):
            nonlocal status, size
            if message["type"] == "http.response.start":
                status = message["status"]
            elif message["type"] == "http.response.body":
                size += len(message.get("body", b""))
            await send(message)
        try:
            await self.app(scope, receive, watch)
        except Exception as exc:
            status, error = 500, type(exc).__name__   # the kind only: a message can hold someone's values
            raise
        finally:
            _facts.reset(token)
            out = {"event": "request", "method": scope["method"], "route": _route(scope, status), "status": status,
                   "ms": round((time.perf_counter() - start) * 1000, 1), "bytes": size, "cold": cold}
            out |= {k: round(v, 1) for k, v in facts.items()}
            if error:
                out["error"] = error
            if aws := scope.get("aws.context"):
                out["request_id"] = aws.aws_request_id   # finds the other lines of the same request
            line.info(json.dumps(out, separators=(",", ":")))
