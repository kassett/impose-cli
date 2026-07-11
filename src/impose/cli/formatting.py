"""Help formatting utilities for generated CLIs."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Iterable
from typing import Any


def supports_color() -> bool:
    """Return whether help output should use ANSI colors."""
    color_setting = os.environ.get("IMPOSE_COLOR", "auto").lower()
    if color_setting in {"always", "1", "true", "yes"}:
        return True
    if color_setting in {"never", "0", "false", "no"}:
        return False
    if os.environ.get("NO_COLOR") is not None:
        return False
    return sys.stdout.isatty()


def style(value: str, code: str, *, enabled: bool) -> str:
    """Wrap a string in an ANSI style code when colors are enabled."""
    if not enabled:
        return value
    return f"\033[{code}m{value}\033[0m"


class ImposeHelpFormatter(argparse.HelpFormatter):
    """argparse help formatter with compact spacing and optional color."""

    def __init__(self, prog: str, *, color: bool = False) -> None:
        """Initialize the formatter for one parser."""
        super().__init__(prog, max_help_position=34, width=100)
        self._color = color

    def start_section(self, heading: str | None) -> None:
        """Start a help section with optional colored headings."""
        if heading is not None:
            heading = style(heading, "1;36", enabled=self._color)
        super().start_section(heading)

    def _format_usage(
        self,
        usage: str | None,
        actions: Iterable[argparse.Action],
        groups: Iterable[Any],
        prefix: str | None,
    ) -> str:
        """Format the usage line with an Impose-styled prefix."""
        if prefix is None:
            prefix = style("Usage: ", "1;36", enabled=self._color)
        return super()._format_usage(usage, actions, groups, prefix)

    def _format_action_invocation(self, action: argparse.Action) -> str:
        """Format one action invocation with optional color."""
        if not self._color:
            return super()._format_action_invocation(action)
        if action.option_strings:
            options = ", ".join(
                style(option, "33", enabled=True) for option in action.option_strings
            )
            if action.nargs == 0:
                return options
            metavar = self._format_args(
                action,
                self._get_default_metavar_for_optional(action),
            )
            return f"{options} {metavar}"
        invocation = super()._format_action_invocation(action)
        if action.__class__.__name__ == "_SubParsersAction":
            return style(invocation, "32", enabled=True)
        return invocation
