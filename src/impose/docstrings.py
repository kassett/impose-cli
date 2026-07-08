"""Docstring parsing helpers for command and parameter usage."""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any

from docstring_parser import parse
from docstring_parser.common import Docstring


def parameter_descriptions(function: Callable[..., Any]) -> dict[str, str]:
    """Return parameter descriptions parsed from a function docstring."""
    docstring = parsed_docstring(function)
    return {
        parameter.arg_name: parameter.description
        for parameter in docstring.params
        if parameter.arg_name and parameter.description
    }


def command_description(function: Callable[..., Any]) -> str | None:
    """Return the long command description parsed from a function docstring."""
    docstring = parsed_docstring(function)
    description = "\n\n".join(
        part for part in (docstring.short_description, docstring.long_description) if part
    )
    return description or None


def parsed_docstring(function: Callable[..., Any]) -> Docstring:
    """Parse a function docstring into a docstring-parser object."""
    return parse(inspect.getdoc(function) or "")
