from __future__ import annotations

import argparse
import sys

from impose.cli.formatting import ImposeHelpFormatter, style, supports_color


def test_formatting_color_modes(monkeypatch) -> None:
    monkeypatch.setenv("IMPOSE_COLOR", "always")
    assert supports_color() is True
    monkeypatch.setenv("IMPOSE_COLOR", "never")
    assert supports_color() is False
    monkeypatch.delenv("IMPOSE_COLOR")
    monkeypatch.setenv("NO_COLOR", "1")
    assert supports_color() is False
    monkeypatch.delenv("NO_COLOR")
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    assert supports_color() is True

    assert style("x", "31", enabled=False) == "x"
    assert style("x", "31", enabled=True) == "\033[31mx\033[0m"

    parser = argparse.ArgumentParser(
        prog="x",
        formatter_class=lambda prog: ImposeHelpFormatter(prog, color=True),
    )
    parser.add_argument("--name")
    parser.add_argument("--enabled", action="store_true")
    parser.add_argument("path")
    parser.add_subparsers(title="commands", metavar="<command>")
    help_text = parser.format_help()

    assert "\033[33m--name\033[0m NAME" in help_text
    assert "\033[33m--enabled\033[0m" in help_text
    assert "\033[32m<command>\033[0m" in help_text
    assert "path" in help_text

    formatter = ImposeHelpFormatter("x", color=True)
    formatter.start_section(None)
