from __future__ import annotations

import asyncio
from enum import StrEnum
from typing import Annotated, Literal

import pytest
from helpers import module_for
from pydantic import BaseModel

from impose import ImposeApplication, ImposeOption, impose
from impose.commands import CommandSpec
from impose.decorator import get_impose_metadata
from impose.middleware import middleware_for_endpoint


class Request:
    def __init__(
        self,
        payload=None,
        *,
        path_params=None,
        query_params=None,
        scopes: str = "",
    ):
        self.payload = payload
        self.path_params = path_params or {}
        self.query_params = query_params or {}
        self.headers = {"x-auth-user-scopes": scopes}

    async def json(self):
        return self.payload


async def require_admin_scope(request, call_next):
    scopes = set(request.headers.get("x-auth-user-scopes", "").replace(",", " ").split())
    if "admin" not in scopes:
        raise PermissionError("missing admin scope")
    return await call_next(request)


class Region(BaseModel):
    name: str


class Tier(StrEnum):
    free = "free"
    paid = "paid"


def test_api_router_success_and_invalid_payload() -> None:
    @impose(impose_api_method="POST")
    def hello(name: str) -> dict[str, str]:
        return {"hello": name}

    app = ImposeApplication(modules=[module_for(hello, "api_commands")])
    router = app.api_router()
    endpoint = router.routes[0].endpoint

    assert asyncio.run(endpoint(Request({"name": "sam"}))) == {"hello": "sam"}
    with pytest.raises(ValueError, match="Request body must be a JSON object"):
        asyncio.run(endpoint(Request(["not", "object"])))


def test_api_app_builds_fastapi_app() -> None:
    @impose(impose_api_method="POST")
    def hello(name: str) -> dict[str, str]:
        return {"hello": name}

    app = ImposeApplication(modules=[module_for(hello, "api_app_commands")])
    fastapi_app = app.api_app(title="Example API")

    assert fastapi_app.title == "Example API"
    assert str(fastapi_app.url_path_for("endpoint")) == "/hello"


def test_api_router_missing_fastapi(monkeypatch) -> None:
    @impose(impose_api_method="POST")
    def hello() -> str:
        return "hello"

    real_import = __import__

    def fake_import(name, *args, **kwargs):
        if name == "fastapi":
            raise ImportError("missing")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", fake_import)
    app = ImposeApplication(modules=[module_for(hello, "missing_fastapi_commands")])

    with pytest.raises(RuntimeError, match="api"):
        app.api_router()

    with pytest.raises(RuntimeError, match="api"):
        app.api_app()


def test_api_app_middleware_checks_request_headers() -> None:
    @impose(impose_api_method="POST")
    def delete_user(username: str) -> dict[str, str]:
        return {"deleted": username}

    app = ImposeApplication(modules=[module_for(delete_user, "delete_commands")])
    app.add_middleware(require_admin_scope)
    endpoint = app.api_router().routes[0].endpoint

    with pytest.raises(PermissionError, match="missing admin scope"):
        asyncio.run(endpoint(Request({"username": "sam"}, scopes="reader")))

    assert asyncio.run(endpoint(Request({"username": "sam"}, scopes="reader admin"))) == {
        "deleted": "sam"
    }


def test_app_middleware_survives_including_api_router_in_parent_app() -> None:
    from fastapi import FastAPI

    @impose(impose_api_method="POST")
    def delete_user(username: str) -> dict[str, str]:
        return {"deleted": username}

    impose_app = ImposeApplication(modules=[module_for(delete_user, "mounted_commands")])
    impose_app.add_middleware(require_admin_scope)

    parent_app = FastAPI()
    parent_app.include_router(impose_app.api_router(), prefix="/tools")
    included_router = next(
        route for route in parent_app.routes if hasattr(route, "original_router")
    )
    routes = {route.path: route.endpoint for route in included_router.original_router.routes}
    endpoint = routes["/delete-user"]

    with pytest.raises(PermissionError, match="missing admin scope"):
        asyncio.run(endpoint(Request({"username": "sam"}, scopes="reader")))

    assert asyncio.run(endpoint(Request({"username": "sam"}, scopes="admin"))) == {"deleted": "sam"}


def test_command_set_and_endpoint_middleware_apply_to_matching_routes() -> None:
    calls: list[str] = []

    async def audit_command_set(request, call_next):
        calls.append("command-set")
        return await call_next(request)

    class EndpointAudit:
        async def dispatch(self, request, call_next):
            calls.append("endpoint")
            return await call_next(request)

    @impose(impose_cs="admin", impose_api_method="POST", impose_middleware=[EndpointAudit()])
    def delete_user(username: str) -> dict[str, str]:
        return {"deleted": username}

    @impose(impose_cs="public", impose_api_method="POST")
    def ping() -> dict[str, str]:
        return {"ok": "true"}

    module = module_for(delete_user, "middleware_commands")
    ping.__module__ = module.__name__
    module.ping = ping

    app = ImposeApplication(modules=[module])
    app.add_command_set_middleware("admin", audit_command_set)
    routes = {route.path: route.endpoint for route in app.api_router().routes}

    assert asyncio.run(routes["/admin/delete-user"](Request({"username": "sam"}))) == {
        "deleted": "sam"
    }
    assert calls == ["command-set", "endpoint"]

    calls.clear()
    assert asyncio.run(routes["/public/ping"](Request({}))) == {"ok": "true"}
    assert calls == []


def test_command_set_middleware_can_match_project_structure_path() -> None:
    async def audit_users(request, call_next):
        return await call_next(request)

    @impose
    def disable_user(username: str) -> dict[str, str]:
        return {"disabled": username}

    command = CommandSpec(
        "disable-user",
        ("users",),
        disable_user,
        get_impose_metadata(disable_user),
    )

    assert middleware_for_endpoint(
        command,
        application_middleware=[],
        command_set_middleware={"users": [audit_users]},
    ) == [audit_users]


def test_endpoint_middleware_only_runs_for_that_endpoint() -> None:
    calls: list[str] = []

    async def endpoint_only(request, call_next):
        calls.append("endpoint-only")
        return await call_next(request)

    @impose(impose_cs="admin", impose_api_method="POST", impose_middleware=[endpoint_only])
    def delete_user(username: str) -> dict[str, str]:
        return {"deleted": username}

    @impose(impose_cs="admin", impose_api_method="POST")
    def disable_user(username: str) -> dict[str, str]:
        return {"disabled": username}

    @impose(impose_cs="admin", impose_api_method="GET")
    def list_users(limit: int = 10) -> dict[str, int]:
        return {"limit": limit}

    module = module_for(delete_user, "endpoint_isolation_commands")
    for function in (disable_user, list_users):
        function.__module__ = module.__name__
        setattr(module, function.__name__, function)

    routes = {
        route.path: route.endpoint
        for route in ImposeApplication(modules=[module]).api_router().routes
    }

    assert asyncio.run(routes["/admin/disable-user"](Request({"username": "sam"}))) == {
        "disabled": "sam"
    }
    assert asyncio.run(routes["/admin/list-users"](Request(query_params={"limit": "25"}))) == {
        "limit": 25
    }
    assert calls == []

    assert asyncio.run(routes["/admin/delete-user"](Request({"username": "sam"}))) == {
        "deleted": "sam"
    }
    assert calls == ["endpoint-only"]

    calls.clear()
    assert asyncio.run(routes["/admin/disable-user"](Request({"username": "sam"}))) == {
        "disabled": "sam"
    }
    assert calls == []


def test_sync_endpoint_middleware_can_return_directly() -> None:
    def stop_request(_request, _call_next):
        return {"stopped": "true"}

    @impose(impose_api_method="POST", impose_middleware=[stop_request])
    def ping() -> dict[str, str]:
        return {"ok": "true"}

    app = ImposeApplication(modules=[module_for(ping, "sync_middleware_commands")])
    endpoint = app.api_router().routes[0].endpoint

    assert asyncio.run(endpoint(Request({}))) == {"stopped": "true"}


def test_api_router_skips_commands_without_api_method() -> None:
    @impose
    def cli_only() -> str:
        return "cli"

    app = ImposeApplication(modules=[module_for(cli_only, "cli_only_commands")])

    with pytest.warns(UserWarning, match="set impose_api_method"):
        router = app.api_router()

    assert router.routes == []


def test_api_methods_parse_query_path_and_nested_body_values() -> None:
    @impose(impose_api_method="GET")
    def list_users(tier: Tier, limit: int = 10, active: bool = True) -> dict[str, object]:
        return {"tier": tier.value, "limit": limit, "active": active}

    @impose(impose_api_method="DELETE")
    def delete_user(user_id: str, hard: bool) -> dict[str, object]:
        return {"user_id": user_id, "hard": hard}

    @impose(impose_api_method="PUT")
    def update_region(region: Region, owner: str) -> dict[str, str]:
        return {"region": region.name, "owner": owner}

    module = module_for(list_users, "api_method_commands")
    for function in (delete_user, update_region):
        function.__module__ = module.__name__
        setattr(module, function.__name__, function)

    routes = {
        route.path: route for route in ImposeApplication(modules=[module]).api_router().routes
    }

    assert routes["/list-users"].methods == {"GET"}
    assert asyncio.run(
        routes["/list-users"].endpoint(
            Request(query_params={"tier": "paid", "limit": "25", "active": "false"})
        )
    ) == {"tier": "paid", "limit": 25, "active": False}

    assert routes["/delete-user/{user_id}/{hard}"].methods == {"DELETE"}
    assert asyncio.run(
        routes["/delete-user/{user_id}/{hard}"].endpoint(
            Request(path_params={"user_id": "user-123", "hard": "true"})
        )
    ) == {"user_id": "user-123", "hard": True}

    assert routes["/update-region"].methods == {"PUT"}
    assert asyncio.run(
        routes["/update-region"].endpoint(
            Request({"region": {"name": "us-east-1"}, "owner": "platform"})
        )
    ) == {"region": "us-east-1", "owner": "platform"}


def test_api_method_validation_fails_loudly() -> None:
    @impose(impose_api_method="OPTIONS")
    def unsupported() -> str:
        return "bad"

    with pytest.raises(ValueError, match="unsupported impose_api_method"):
        ImposeApplication(
            modules=[module_for(unsupported, "unsupported_method_commands")]
        ).api_router()

    @impose(impose_api_method="GET")
    def invalid_get(region: Region) -> str:
        return region.name

    with pytest.raises(TypeError, match="primitive-like"):
        ImposeApplication(modules=[module_for(invalid_get, "invalid_get_commands")]).api_router()

    @impose(impose_api_method="DELETE")
    def invalid_delete(region: Region | None) -> str:
        return region.name if region else "none"

    with pytest.raises(TypeError, match="primitive-like"):
        ImposeApplication(
            modules=[module_for(invalid_delete, "invalid_delete_commands")]
        ).api_router()


def test_get_method_accepts_literal_and_optional_primitives() -> None:
    @impose(impose_api_method="GET")
    def choose(mode: Literal["fast", "safe"], count: int | None = None) -> dict[str, object]:
        return {"mode": mode, "count": count}

    endpoint = (
        ImposeApplication(modules=[module_for(choose, "literal_get_commands")])
        .api_router()
        .routes[0]
        .endpoint
    )

    assert asyncio.run(endpoint(Request(query_params={"mode": "fast", "count": ""}))) == {
        "mode": "fast",
        "count": None,
    }


def test_get_method_unwraps_impose_option_annotations() -> None:
    @impose(impose_api_method="GET")
    def choose(
        mode: Annotated[Literal["fast", "safe"], ImposeOption("m")],
        count: Annotated[int | None, ImposeOption("c")] = None,
    ) -> dict[str, object]:
        return {"mode": mode, "count": count}

    endpoint = (
        ImposeApplication(modules=[module_for(choose, "annotated_get_commands")])
        .api_router()
        .routes[0]
        .endpoint
    )

    assert asyncio.run(endpoint(Request(query_params={"mode": "fast", "count": "3"}))) == {
        "mode": "fast",
        "count": 3,
    }


def test_get_method_handles_unannotated_required_and_default_query_parameters() -> None:
    @impose(impose_api_method="GET")
    def search(term, page: int = 1) -> dict[str, object]:
        return {"term": term, "page": page}

    endpoint = (
        ImposeApplication(modules=[module_for(search, "query_default_commands")])
        .api_router()
        .routes[0]
        .endpoint
    )

    assert asyncio.run(endpoint(Request(query_params={"term": "impose"}))) == {
        "term": "impose",
        "page": 1,
    }
    with pytest.raises(ValueError, match="Missing required argument"):
        asyncio.run(endpoint(Request(query_params={})))
