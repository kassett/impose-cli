from __future__ import annotations

from types import ModuleType
from typing import Any, Literal

import pytest
from pydantic import BaseModel

from impose import ImposeApplication, impose


class FuzzModel(BaseModel):
    value: str


def module_for_function(function, name: str) -> ModuleType:
    module = ModuleType(name)
    function.__module__ = module.__name__
    setattr(module, function.__name__, function)
    return module


def test_supported_api_methods_are_case_insensitive() -> None:
    for index, method in enumerate(("get", "PUT", "post", "Patch", "DELETE")):
        parameter = "item" if method.upper() == "DELETE" else None

        @impose(impose_api_method=method)
        def command(item: str = "value") -> str:
            return item

        app = ImposeApplication(modules=[module_for_function(command, f"method_{index}")])
        route = app.api_router().routes[0]

        assert route.methods == {method.upper()}
        if parameter is None:
            assert route.path == "/command"
        else:
            assert route.path == f"/command/{{{parameter}}}"


def test_unsupported_api_methods_fail_loudly() -> None:
    for index, method in enumerate(("HEAD", "OPTIONS", "TRACE", "CONNECT", "")):

        @impose(impose_api_method=method)
        def command() -> str:
            return "bad"

        app = ImposeApplication(modules=[module_for_function(command, f"bad_method_{index}")])

        with pytest.raises(ValueError, match="unsupported impose_api_method"):
            app.api_router()


def test_get_and_delete_accept_only_primitive_like_annotations() -> None:
    accepted: tuple[Any, ...] = (
        str,
        int,
        float,
        bool,
        Literal["one", "two"],
        int | None,
    )
    rejected: tuple[Any, ...] = (
        FuzzModel,
        list[str],
        dict[str, str],
        FuzzModel | None,
        Literal[object()],
    )

    for method in ("GET", "DELETE"):
        for index, annotation in enumerate(accepted):
            namespace: dict[str, Any] = {}
            exec(
                "def command(value: annotation) -> str:\n    return str(value)\n",
                {"annotation": annotation},
                namespace,
            )
            command = impose(impose_api_method=method)(namespace["command"])
            app = ImposeApplication(
                modules=[module_for_function(command, f"accepted_{method.lower()}_{index}")]
            )

            assert len(app.api_router().routes) == 1

        for index, annotation in enumerate(rejected):
            namespace = {}
            exec(
                "def command(value: annotation) -> str:\n    return str(value)\n",
                {"annotation": annotation},
                namespace,
            )
            command = impose(impose_api_method=method)(namespace["command"])
            app = ImposeApplication(
                modules=[module_for_function(command, f"rejected_{method.lower()}_{index}")]
            )

            with pytest.raises(TypeError, match="primitive-like"):
                app.api_router()
