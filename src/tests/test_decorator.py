from __future__ import annotations

import pytest

from impose import impose
from impose.decorator import get_impose_metadata


def test_impose_decorator_is_passthrough() -> None:
    @impose(impose_cs="math")
    def add(left: int, right: int) -> int:
        return left + right

    assert add(1, 2) == 3


def test_impose_without_parentheses_preserves_function_keyword_arguments() -> None:
    @impose
    def configure(*, impose_cs: str, enabled: bool = True) -> tuple[str, bool]:
        return impose_cs, enabled

    assert configure(impose_cs="local-value", enabled=False) == ("local-value", False)


def test_impose_with_parentheses_preserves_function_keyword_arguments() -> None:
    async def middleware(request, call_next):
        return await call_next(request)

    @impose(
        impose_cs="admin",
        impose_require_confirmation=True,
        impose_middleware=[middleware],
    )
    def delete_user(*, impose_middleware: str, reason: str = "manual") -> tuple[str, str]:
        return impose_middleware, reason

    assert delete_user(impose_middleware="function-value", reason="duplicate") == (
        "function-value",
        "duplicate",
    )


def test_impose_rejects_conflicting_command_set_names() -> None:
    with pytest.raises(ValueError, match="Use either impose_cs"):
        impose(impose_cs="one", impose_command_set="two")


def test_get_impose_metadata_ignores_unmarked_functions() -> None:
    def plain() -> None:
        pass

    assert get_impose_metadata(plain) is None
