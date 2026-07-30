"""Argument generation and prompting for generated CLIs."""

from __future__ import annotations

import argparse
import inspect
from collections.abc import Callable
from typing import Any, Protocol, get_type_hints

from impose.commands import CommandSpec, command_name
from impose.docstrings import parameter_descriptions
from impose.values import (
    annotation_name,
    choices_for_annotation,
    inner_annotation,
    option_shortcut,
    parse_value,
)

ParseCallback = Callable[[str], Any]


class ArgumentTarget(Protocol):
    """Protocol for parser-like objects that accept argparse arguments."""

    def add_argument(self, *args: Any, **kwargs: Any) -> argparse.Action:
        """Add an argument to the target parser or argument group."""
        ...


def add_function_arguments(
    parser: argparse.ArgumentParser,
    command: CommandSpec,
    *,
    allow_missing_required: bool = False,
) -> None:
    """Add argparse arguments for a command function signature."""
    signature = inspect.signature(command.function)
    type_hints = get_type_hints(command.function, include_extras=True)
    descriptions = command_parameter_descriptions(command)
    parser._positionals.title = "required arguments"
    optional_group = parser.add_argument_group("optional arguments")
    for parameter in signature.parameters.values():
        if parameter.kind not in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        ):
            raise TypeError(
                f"{command.function.__name__} has unsupported parameter {parameter.name!r}."
            )
        if parameter.default is inspect.Parameter.empty:
            add_positional_argument(
                parser,
                parameter,
                type_hints,
                descriptions,
                allow_missing=allow_missing_required,
            )
        else:
            add_optional_argument(optional_group, parameter, type_hints, descriptions)


def add_positional_argument(
    parser: ArgumentTarget,
    parameter: inspect.Parameter,
    type_hints: dict[str, Any],
    descriptions: dict[str, str],
    *,
    allow_missing: bool,
) -> None:
    """Add one required function parameter as a positional argument."""
    annotation = type_hints.get(parameter.name, parameter.annotation)
    if option_shortcut(annotation) is not None:
        raise TypeError(f"{parameter.name} cannot use ImposeOption without a default value.")
    kwargs: dict[str, Any] = {
        "help": parameter_help(parameter, annotation, descriptions),
    }
    kwargs["type"] = parse_callback(annotation)
    choices = choices_for_annotation(annotation)
    if choices is not None:
        kwargs["choices"] = choices
    if allow_missing:
        kwargs["nargs"] = "?"
        kwargs["default"] = None
    parser.add_argument(parameter.name, metavar=command_name(parameter.name), **kwargs)


def add_optional_argument(
    parser: ArgumentTarget,
    parameter: inspect.Parameter,
    type_hints: dict[str, Any],
    descriptions: dict[str, str],
) -> None:
    """Add one defaulted function parameter as an optional argument."""
    annotation = type_hints.get(parameter.name, parameter.annotation)
    inner = inner_annotation(annotation)
    shortcut = option_shortcut(annotation)
    kwargs: dict[str, Any] = {
        "dest": parameter.name,
        "help": parameter_help(parameter, annotation, descriptions),
    }
    if inner is bool or isinstance(parameter.default, bool):
        kwargs["action"] = argparse.BooleanOptionalAction
        kwargs["default"] = None
    else:
        kwargs["type"] = parse_callback(inner)
        choices = choices_for_annotation(inner)
        if choices is not None:
            kwargs["choices"] = choices
        kwargs["default"] = parameter.default
    option_strings = [f"--{command_name(parameter.name)}"]
    if shortcut is not None:
        validate_shortcut(parameter, shortcut)
        option_strings.insert(0, f"-{shortcut}")
    parser.add_argument(*option_strings, **kwargs)


def validate_shortcut(parameter: inspect.Parameter, shortcut: str) -> None:
    """Validate one short option marker."""
    if len(shortcut) != 1 or shortcut.startswith("-"):
        raise TypeError(
            f"{parameter.name} uses invalid ImposeOption shortcut {shortcut!r}; "
            "shortcuts must be exactly one character without a leading dash."
        )


def parameter_help(
    parameter: inspect.Parameter,
    annotation: Any,
    descriptions: dict[str, str],
) -> str:
    """Build the help text for one function parameter."""
    details: list[str] = []
    if annotation is not inspect.Signature.empty:
        details.append(annotation_name(annotation))
    if parameter.default is not inspect.Parameter.empty:
        details.append(f"default: {parameter.default!r}")
    description = descriptions.get(parameter.name)
    if description is None:
        return ", ".join(details)
    if not details:
        return description
    return f"{description} ({', '.join(details)})"


def command_parameter_descriptions(command: CommandSpec) -> dict[str, str]:
    """Return parameter help parsed from the command docstring."""
    return parameter_descriptions(command.function)


def prompt_for_parameter(parameter: inspect.Parameter, annotation: Any) -> Any:
    """Prompt interactively for one parameter value."""
    choices = choices_for_annotation(annotation)
    prompt_name = command_name(parameter.name)
    if choices:
        print(f"{prompt_name}:")
        for index, choice in enumerate(choices, start=1):
            print(f"  {index}. {choice}")
        selected = input("> ").strip()
        if selected.isdigit() and 1 <= int(selected) <= len(choices):
            selected = choices[int(selected) - 1]
        return parse_value(selected, annotation)
    if annotation is bool or isinstance(parameter.default, bool):
        selected = input(f"{prompt_name} [y/N]: ").strip().lower()
        return selected in {"1", "true", "t", "yes", "y", "on"}
    selected = input(f"{prompt_name}: ")
    return parse_value(selected, annotation)


def namespace_kwargs(
    command: CommandSpec,
    namespace: argparse.Namespace,
    parser: argparse.ArgumentParser,
) -> dict[str, Any]:
    """Convert an argparse namespace into keyword arguments for a command."""
    kwargs: dict[str, Any] = {}
    type_hints = get_type_hints(command.function, include_extras=True)
    for parameter in inspect.signature(command.function).parameters.values():
        annotation = type_hints.get(parameter.name, parameter.annotation)
        value = getattr(namespace, parameter.name)
        if value is None:
            if namespace.interactive:
                value = prompt_for_parameter(parameter, annotation)
            elif parameter.default is inspect.Parameter.empty:
                parser.error(f"{command_name(parameter.name)} is required")
            else:
                value = parameter.default
        kwargs[parameter.name] = value
    return kwargs


def parse_callback(annotation: Any) -> ParseCallback:
    """Return an argparse type callback for an annotation."""

    def callback(value: str) -> Any:
        """Parse one command-line value using the captured annotation."""
        return parse_value(value, annotation)

    return callback
