"""FastAPI integration helpers for Impose applications."""

from __future__ import annotations

import inspect
import warnings
from collections.abc import Callable
from enum import Enum
from types import UnionType
from typing import Any, Literal, Union, cast, get_args, get_origin, get_type_hints

from impose.commands import CommandSpec
from impose.middleware import HttpMiddleware, apply_http_middleware, middleware_for_endpoint
from impose.values import coerce_kwargs, inner_annotation, parse_value

SUPPORTED_API_METHODS = {"GET", "PUT", "POST", "PATCH", "DELETE"}
BODY_API_METHODS = {"PUT", "POST", "PATCH"}


def build_api_router(
    commands: list[CommandSpec],
    call_command: Callable[[CommandSpec, dict[str, Any]], Any],
    *,
    application_middleware: list[HttpMiddleware] | None = None,
    command_set_middleware: dict[str, list[HttpMiddleware]] | None = None,
) -> Any:
    """Build a FastAPI router from discovered commands."""
    try:
        from fastapi import APIRouter, Request
    except ImportError as exc:
        raise RuntimeError(
            "Install impose-cli with the 'api' extra to use FastAPI support."
        ) from exc

    router = APIRouter()
    app_middleware = application_middleware or []
    cs_middleware = command_set_middleware or {}
    for command in commands:
        method = api_method(command)
        if method is None:
            warnings.warn(
                f"Skipping {command.function.__module__}.{command.function.__name__}: "
                "set impose_api_method to expose it as an API endpoint.",
                stacklevel=2,
            )
            continue
        validate_api_command(command, method)
        route_path = api_route_path(command, method)
        router.add_api_route(
            route_path,
            api_endpoint(
                command,
                call_command,
                method=method,
                middleware=middleware_for_endpoint(
                    command,
                    application_middleware=app_middleware,
                    command_set_middleware=cs_middleware,
                ),
                request_type=Request,
            ),
            methods=[method],
        )
    return router


def api_method(command: CommandSpec) -> str | None:
    """Return the normalized API method for a command, if configured."""
    method = command.metadata.api_method
    if method is None:
        return None
    normalized = method.upper()
    if normalized not in SUPPORTED_API_METHODS:
        raise ValueError(
            f"{command.function.__name__} uses unsupported impose_api_method {method!r}. "
            "Supported methods are DELETE, GET, PATCH, POST, and PUT."
        )
    return normalized


def api_route_path(command: CommandSpec, method: str) -> str:
    """Return the generated route path for a command and HTTP method."""
    parts = [*command.path, command.name]
    if method == "DELETE":
        parts.extend(f"{{{parameter.name}}}" for parameter in api_parameters(command))
    return "/" + "/".join(parts)


def validate_api_command(command: CommandSpec, method: str) -> None:
    """Validate that a command can be exposed for the configured HTTP method."""
    if method in {"GET", "DELETE"}:
        for parameter in api_parameters(command):
            annotation = get_type_hints(command.function, include_extras=True).get(
                parameter.name, parameter.annotation
            )
            if not is_primitive_api_annotation(annotation):
                raise TypeError(
                    f"{command.function.__name__}.{parameter.name} cannot be used with "
                    f"{method}; GET and DELETE API parameters must be primitive-like."
                )


def api_parameters(command: CommandSpec) -> tuple[inspect.Parameter, ...]:
    """Return supported function parameters for an API command."""
    return tuple(inspect.signature(command.function).parameters.values())


def is_primitive_api_annotation(annotation: Any) -> bool:
    """Return whether an annotation can be represented as a primitive API value."""
    annotation = inner_annotation(annotation)
    if annotation is inspect.Signature.empty:
        return True
    if annotation in (str, int, float, bool):
        return True
    if inspect.isclass(annotation) and issubclass(annotation, Enum):
        return True
    origin = get_origin(annotation)
    if origin is Literal:
        return all(isinstance(value, str | int | float | bool) for value in get_args(annotation))
    if origin in (Union, UnionType):
        return all(
            arg is type(None) or is_primitive_api_annotation(arg) for arg in get_args(annotation)
        )
    return False


def api_endpoint(
    command: CommandSpec,
    call_command: Callable[[CommandSpec, dict[str, Any]], Any],
    *,
    method: str,
    middleware: list[HttpMiddleware],
    request_type: type[Any],
) -> Callable[[Any], Any]:
    """Build an async FastAPI endpoint for one command."""

    async def run_endpoint(request: Any) -> Any:
        """Coerce a request and invoke the command."""
        kwargs = await request_kwargs(command, request, method)
        return call_command(command, kwargs)

    async def endpoint(request: Any) -> Any:
        """Run middleware and the endpoint for a request."""
        return await apply_http_middleware(request, run_endpoint, middleware)

    endpoint.__annotations__["request"] = request_type
    return endpoint


async def request_kwargs(command: CommandSpec, request: Any, method: str) -> dict[str, Any]:
    """Return keyword arguments parsed from a request for an API method."""
    if method == "GET":
        return primitive_kwargs(command, request.query_params)
    if method == "DELETE":
        return primitive_kwargs(command, request.path_params)
    payload = await request.json()
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")
    return coerce_kwargs(command.function, cast(dict[str, Any], payload))


def primitive_kwargs(command: CommandSpec, values: Any) -> dict[str, Any]:
    """Parse primitive query or path values into command keyword arguments."""
    kwargs: dict[str, Any] = {}
    type_hints = get_type_hints(command.function, include_extras=True)
    for parameter in api_parameters(command):
        annotation = type_hints.get(parameter.name, parameter.annotation)
        if parameter.name not in values:
            if parameter.default is inspect.Parameter.empty:
                raise ValueError(f"Missing required argument {parameter.name!r}.")
            kwargs[parameter.name] = parameter.default
            continue
        kwargs[parameter.name] = parse_value(str(values[parameter.name]), annotation)
    return kwargs


def build_api_app(
    commands: list[CommandSpec],
    call_command: Callable[[CommandSpec, dict[str, Any]], Any],
    *,
    application_middleware: list[HttpMiddleware] | None = None,
    command_set_middleware: dict[str, list[HttpMiddleware]] | None = None,
    title: str = "Impose API",
) -> Any:
    """Build a FastAPI application from discovered commands."""
    try:
        from fastapi import FastAPI
    except ImportError as exc:
        raise RuntimeError(
            "Install impose-cli with the 'api' extra to use FastAPI support."
        ) from exc

    app = FastAPI(title=title)
    app.include_router(
        build_api_router(
            commands,
            call_command,
            application_middleware=application_middleware,
            command_set_middleware=command_set_middleware,
        )
    )
    return app
