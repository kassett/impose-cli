"""Confirmation prompts for commands that require explicit approval."""

from __future__ import annotations

import json
from typing import Any

from impose.cli.formatting import style
from impose.commands import CommandSpec

MAX_TABLE_VALUE_WIDTH = 48


def confirm_command(
    command: CommandSpec,
    kwargs: dict[str, Any],
    *,
    color: bool,
) -> bool:
    """Print a confirmation prompt and return whether the command should run."""
    print(format_confirmation_message(command, kwargs, color=color))
    while True:
        response = input("Run this command? Type yes or no: ").strip()
        if response == "yes":
            return True
        if response == "no":
            print(style("Aborted.", "1;31", enabled=color))
            return False
        print(style("Type yes or no.", "1;31", enabled=color))


def format_confirmation_message(
    command: CommandSpec,
    kwargs: dict[str, Any],
    *,
    color: bool,
) -> str:
    """Format an alarming confirmation message with an argument table."""
    title = style("!!! CONFIRM DESTRUCTIVE COMMAND !!!", "1;37;41", enabled=color)
    command_name = " ".join((*command.path, command.name))
    lines = [
        title,
        style(f"Command: {command_name}", "1;31", enabled=color),
        style(
            "Review every argument before continuing. This command will not run without yes.",
            "1;33",
            enabled=color,
        ),
        "",
        format_arguments_table(kwargs),
    ]
    return "\n".join(lines)


def format_arguments_table(kwargs: dict[str, Any]) -> str:
    """Format keyword arguments as a compact fixed-width table."""
    rows = [(name, truncate_value(argument_value(value))) for name, value in kwargs.items()]
    name_width = max([len("Argument"), *(len(name) for name, _ in rows)])
    value_width = max([len("Value"), *(len(value) for _, value in rows)])
    border = f"+-{'-' * name_width}-+-{'-' * value_width}-+"
    output = [
        border,
        f"| {'Argument'.ljust(name_width)} | {'Value'.ljust(value_width)} |",
        border,
    ]
    output.extend(
        f"| {name.ljust(name_width)} | {value.ljust(value_width)} |" for name, value in rows
    )
    output.append(border)
    return "\n".join(output)


def argument_value(value: Any) -> str:
    """Return a stable single-line representation for an argument value."""
    try:
        return json.dumps(value, default=str, sort_keys=True)
    except TypeError:
        return str(value)


def truncate_value(value: str, *, max_width: int = MAX_TABLE_VALUE_WIDTH) -> str:
    """Truncate a table value with an ellipsis when it exceeds the maximum width."""
    single_line = value.replace("\n", "\\n")
    if len(single_line) <= max_width:
        return single_line
    return f"{single_line[: max_width - 3]}..."
