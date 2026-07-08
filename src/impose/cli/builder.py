"""Build argparse parsers from discovered Impose commands."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from typing import Any

from impose.cli.arguments import add_function_arguments, namespace_kwargs
from impose.cli.confirmation import confirm_command
from impose.cli.formatting import ImposeHelpFormatter, supports_color
from impose.commands import CommandSpec, command_count, command_summary, command_tree
from impose.docstrings import command_description
from impose.values import serialize_result


def build_parser(
    commands: list[CommandSpec],
    call_command: Callable[[CommandSpec, dict[str, Any]], Any],
    *,
    prog: str,
    interactive_mode: bool = False,
) -> argparse.ArgumentParser:
    """Build a root argparse parser for discovered commands."""
    color = supports_color()
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Commands generated from decorated Python functions.",
        formatter_class=lambda prog: ImposeHelpFormatter(
            prog,
            color=color,
        ),
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Prompt for supported argument values interactively.",
    )
    add_tree(
        parser,
        command_tree(commands),
        call_command,
        interactive_mode=interactive_mode,
    )
    return parser


def add_tree(
    parser: argparse.ArgumentParser,
    tree: dict[str, Any],
    call_command: Callable[[CommandSpec, dict[str, Any]], Any],
    *,
    interactive_mode: bool,
) -> None:
    """Add nested subparsers for a command tree."""
    subparsers = parser.add_subparsers(
        dest=f"command_{id(parser)}",
        metavar="<command>",
        title="commands",
    )
    for name, value in sorted(tree.items()):
        if isinstance(value, CommandSpec):
            command_parser = subparsers.add_parser(
                name,
                description=command_description(value.function),
                help=command_summary(value.function),
                formatter_class=parser.formatter_class,
            )
            add_function_arguments(
                command_parser,
                value,
                allow_missing_required=interactive_mode,
            )
            command_parser.set_defaults(
                __impose_handler__=command_handler(
                    value,
                    command_parser,
                    call_command,
                )
            )
            continue
        count = command_count(value)
        child = subparsers.add_parser(
            name,
            help=f"{count} command{'s' if count != 1 else ''}",
            formatter_class=parser.formatter_class,
        )
        add_tree(
            child,
            value,
            call_command,
            interactive_mode=interactive_mode,
        )


def handle_cli_command(
    command: CommandSpec,
    namespace: argparse.Namespace,
    parser: argparse.ArgumentParser,
    call_command: Callable[[CommandSpec, dict[str, Any]], Any],
) -> Any:
    """Invoke a command from a parsed namespace and print its result."""
    kwargs = namespace_kwargs(command, namespace, parser)
    if command.metadata.require_confirmation and not confirm_command(
        command,
        kwargs,
        color=supports_color(),
    ):
        return None
    try:
        result = call_command(command, kwargs)
    except PermissionError as exc:
        parser.error(str(exc))
    output = serialize_result(result)
    if output:
        print(output)
    return result


def command_handler(
    command: CommandSpec,
    parser: argparse.ArgumentParser,
    call_command: Callable[[CommandSpec, dict[str, Any]], Any],
) -> Callable[[argparse.Namespace], Any]:
    """Return an argparse handler bound to one command parser."""

    def handler(namespace: argparse.Namespace) -> Any:
        """Handle one parsed CLI invocation."""
        return handle_cli_command(command, namespace, parser, call_command)

    return handler
