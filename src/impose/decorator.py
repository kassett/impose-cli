"""Decorator and metadata primitives for marking imposed functions."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, TypeVar, cast, overload

FunctionT = TypeVar("FunctionT", bound=Callable[..., Any])
HttpCallNext = Callable[[Any], Any]
HttpMiddleware = Callable[[Any, HttpCallNext], Any]
ApiMethod = Literal["GET", "PUT", "POST", "PATCH", "DELETE"]


@dataclass(frozen=True)
class ImposeMetadata:
    """Metadata attached to a function decorated with @impose."""

    command_set: str | None = None
    api_method: str | None = None
    require_confirmation: bool = False
    middleware: tuple[HttpMiddleware, ...] = field(default_factory=tuple)


@overload
def impose(function: FunctionT, /) -> FunctionT: ...


@overload
def impose(
    *,
    impose_cs: str | None = None,
    impose_command_set: str | None = None,
    impose_api_method: ApiMethod | str | None = None,
    impose_require_confirmation: bool = False,
    impose_middleware: tuple[HttpMiddleware, ...] | list[HttpMiddleware] = (),
) -> Callable[[FunctionT], FunctionT]: ...


def impose(
    function: FunctionT | None = None,
    /,
    *,
    impose_cs: str | None = None,
    impose_command_set: str | None = None,
    impose_api_method: ApiMethod | str | None = None,
    impose_require_confirmation: bool = False,
    impose_middleware: tuple[HttpMiddleware, ...] | list[HttpMiddleware] = (),
) -> FunctionT | Callable[[FunctionT], FunctionT]:
    """Mark a function for Impose discovery without wrapping or replacing it."""
    if impose_cs is not None and impose_command_set is not None:
        raise ValueError("Use either impose_cs or impose_command_set, not both.")

    command_set = impose_cs if impose_cs is not None else impose_command_set
    metadata = ImposeMetadata(
        command_set=command_set,
        api_method=impose_api_method,
        require_confirmation=impose_require_confirmation,
        middleware=tuple(impose_middleware),
    )

    def decorate(inner: FunctionT) -> FunctionT:
        """Attach Impose metadata to a function and return it unchanged."""
        cast(Any, inner).__impose__ = metadata
        return inner

    if function is not None:
        return decorate(function)
    return decorate


def get_impose_metadata(function: Callable[..., Any]) -> ImposeMetadata | None:
    """Return Impose metadata attached to a function, if present."""
    metadata = getattr(function, "__impose__", None)
    if isinstance(metadata, ImposeMetadata):
        return metadata
    return None
