from __future__ import annotations

import asyncio

import pytest
from admin_tool.application import application
from fastapi import HTTPException


class Request:
    def __init__(
        self,
        payload=None,
        *,
        headers=None,
        path_params=None,
        query_params=None,
        path: str = "/",
    ):
        self.payload = payload
        self.headers = headers or {}
        self.path_params = path_params or {}
        self.query_params = query_params or {}
        self.url = type("URL", (), {"path": path})()

    async def json(self):
        return self.payload


def api_routes():
    return {route.path: route for route in application.api_router().routes}


def admin_headers(**extra):
    return {
        "x-auth-user": "sam@example.com",
        "x-auth-user-scopes": "admin",
        **extra,
    }


def test_admin_tool_cli_uses_project_structure(capsys) -> None:
    result = application.run(["data", "seed-data", "dev", "--rows", "10"], prog="admin-tool")

    assert result == "Seeded 10 rows into the dev environment."
    assert "Seeded 10 rows into the dev environment." in capsys.readouterr().out


def test_admin_tool_api_requires_admin_scope() -> None:
    endpoint = api_routes()["/data/seed-data"].endpoint

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            endpoint(
                Request(
                    {"environment": "dev", "rows": 10},
                    headers={"x-auth-user-scopes": "reader"},
                )
            )
        )

    assert exc.value.status_code == 403
    assert "admin" in exc.value.detail


def test_admin_tool_api_allows_admin_scope() -> None:
    endpoint = api_routes()["/data/seed-data"].endpoint

    assert (
        asyncio.run(
            endpoint(
                Request(
                    {"environment": "dev", "rows": 10},
                    headers=admin_headers(),
                )
            )
        )
        == "Seeded 10 rows into the dev environment."
    )


def test_admin_tool_user_command_set_middleware_audits(capsys) -> None:
    endpoint = api_routes()["/users/disable-user"].endpoint

    assert (
        asyncio.run(
            endpoint(
                Request(
                    {"user_id": "user-123", "ticket": "INC-42"},
                    headers=admin_headers(),
                    path="/users/disable-user",
                )
            )
        )
        == "Disabled user user-123 for ticket INC-42."
    )

    assert (
        "Audit user command actor=sam@example.com path=/users/disable-user"
        in capsys.readouterr().out
    )


def test_admin_tool_delete_user_requires_endpoint_approval() -> None:
    endpoint = api_routes()["/users/delete-user/{user_id}/{reason}"].endpoint

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            endpoint(
                Request(
                    headers=admin_headers(),
                    path_params={"user_id": "user-123", "reason": "duplicate-account"},
                    path="/users/delete-user/user-123/duplicate-account",
                )
            )
        )

    assert exc.value.status_code == 409
    assert "x-admin-delete-approved" in exc.value.detail


def test_admin_tool_delete_user_with_endpoint_approval() -> None:
    endpoint = api_routes()["/users/delete-user/{user_id}/{reason}"].endpoint

    assert (
        asyncio.run(
            endpoint(
                Request(
                    headers=admin_headers(**{"x-admin-delete-approved": "true"}),
                    path_params={"user_id": "user-123", "reason": "duplicate-account"},
                    path="/users/delete-user/user-123/duplicate-account",
                )
            )
        )
        == "Deleted user user-123 because: duplicate-account."
    )
