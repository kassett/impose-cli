"""Command model and command-tree helpers."""

from __future__ import annotations

import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from impose.decorator import ImposeMetadata


@dataclass(frozen=True)
class CommandSpec:
    """Discovered command metadata used by CLI and API builders."""

    name: str
    path: tuple[str, ...]
    function: Callable[..., Any]
    metadata: ImposeMetadata


def command_name(name: str) -> str:
    """Convert a Python identifier into a CLI-friendly command name."""
    return name.replace("_", "-")


def command_summary(function: Callable[..., Any]) -> str | None:
    """Return the short help summary for a command function."""
    doc = inspect.getdoc(function)
    if doc is None:
        return None
    return doc.splitlines()[0]


def command_tree(commands: list[CommandSpec]) -> dict[str, Any]:
    """Return a nested command tree keyed by command path segments."""
    tree: dict[str, Any] = {}
    for command in commands:
        cursor = tree
        for part in command.path:
            cursor = cursor.setdefault(part, {})
        cursor[command.name] = command
    return tree


def command_count(tree: dict[str, Any]) -> int:
    """Count leaf commands in a nested command tree."""
    count = 0
    for value in tree.values():
        if isinstance(value, CommandSpec):
            count += 1
        else:
            count += command_count(value)
    return count
