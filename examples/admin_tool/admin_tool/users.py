from __future__ import annotations

from impose import impose

from .middleware import require_delete_user_approval


@impose(impose_api_method="DELETE", impose_middleware=[require_delete_user_approval])
def delete_user(user_id: str, reason: str) -> str:
    """Delete a user account.

    This example stands in for a privileged destructive operation. A real
    implementation could verify the ticket, revoke sessions, delete user-owned
    records, and write an audit event with the supplied reason.

    Args:
        user_id: Unique user identifier to delete.
        reason: Human-readable audit reason for deleting the user.
    """
    message = f"Deleted user {user_id} because: {reason}."
    print(message)
    return message


@impose(impose_api_method="PATCH")
def disable_user(user_id: str, ticket: str) -> str:
    """Disable a user account for an incident ticket.

    Use this for a reversible account action during support or security
    workflows. A real implementation could set a disabled flag, invalidate
    tokens, and record the incident ticket for audit review.

    Args:
        user_id: Unique user identifier to disable.
        ticket: Support or incident ticket authorizing the action.
    """
    message = f"Disabled user {user_id} for ticket {ticket}."
    print(message)
    return message
