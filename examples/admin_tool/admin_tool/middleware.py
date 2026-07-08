from __future__ import annotations

from typing import Any

from fastapi import HTTPException, Request, Response


def _request_scopes(request: Request) -> set[str]:
    raw_scopes = request.headers.get("x-auth-user-scopes", "")
    return {scope.strip() for scope in raw_scopes.replace(",", " ").split() if scope.strip()}


async def require_admin_scope(request: Request, call_next: Any) -> Response:
    """Require the admin scope for every generated API endpoint."""
    if "admin" not in _request_scopes(request):
        raise HTTPException(
            status_code=403,
            detail="Missing required 'admin' scope in x-auth-user-scopes.",
        )
    return await call_next(request)


async def audit_user_command(request: Request, call_next: Any) -> Response:
    """Record an audit message for user-management API endpoints."""
    actor = request.headers.get("x-auth-user", "unknown")
    print(f"Audit user command actor={actor} path={request.url.path}")
    return await call_next(request)


async def require_delete_user_approval(request: Request, call_next: Any) -> Response:
    """Require an explicit approval header for the delete-user endpoint."""
    if request.headers.get("x-admin-delete-approved") != "true":
        raise HTTPException(
            status_code=409,
            detail="Set x-admin-delete-approved: true to delete a user.",
        )
    return await call_next(request)
