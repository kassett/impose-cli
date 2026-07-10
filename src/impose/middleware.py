"""Middleware helpers for generated FastAPI endpoints."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable, Iterable
from typing import Any

from impose.commands import CommandSpec

HttpCallNext = Callable[[Any], Awaitable[Any]]
HttpMiddleware = Callable[[Any, HttpCallNext], Any]


def middleware_for_endpoint(
    command: CommandSpec,
    *,
    application_middleware: Iterable[HttpMiddleware],
    command_set_middleware: dict[str, list[HttpMiddleware]],
) -> list[HttpMiddleware]:
    """Return all HTTP middleware configured for an endpoint."""
    middleware = list(application_middleware)
    command_set = command_set_name(command)
    if command_set is not None:
        middleware.extend(command_set_middleware.get(command_set, []))
    middleware.extend(command.metadata.middleware)
    return middleware


def command_set_name(command: CommandSpec) -> str | None:
    """Return the command-set name for explicit or project-structure commands."""
    if command.metadata.command_set is not None:
        return command.metadata.command_set
    if command.path:
        return command.path[0]
    return None


async def apply_http_middleware(
    request: Any,
    endpoint: Callable[[Any], Awaitable[Any]],
    middleware: Iterable[HttpMiddleware],
) -> Any:
    """Apply HTTP middleware around an endpoint request handler."""
    chain = tuple(middleware)

    async def call_next(index: int, next_request: Any) -> Any:
        """Call the next middleware item or the endpoint."""
        if index == len(chain):
            return await endpoint(next_request)
        middleware_item = dispatch_callable(chain[index])
        result = middleware_item(
            next_request,
            lambda forwarded_request: call_next(index + 1, forwarded_request),
        )
        if inspect.isawaitable(result):
            return await result
        return result

    return await call_next(0, request)


def dispatch_callable(middleware: HttpMiddleware) -> HttpMiddleware:
    """Return a FastAPI-style dispatch callable for middleware."""
    dispatch = getattr(middleware, "dispatch", None)
    if callable(dispatch):
        return dispatch
    return middleware
