from __future__ import annotations

from impose import impose
from impose.commands import CommandSpec, command_count, command_summary, command_tree
from impose.decorator import get_impose_metadata


def test_command_summary_uses_docstring_summary() -> None:
    @impose
    def command() -> None:
        """Original summary."""

    def undocumented() -> None:
        pass

    assert command_summary(command) == "Original summary."
    assert command_summary(undocumented) is None


def test_command_tree_and_count() -> None:
    @impose
    def first() -> None:
        pass

    @impose
    def second() -> None:
        pass

    commands = [
        CommandSpec("first", ("admin",), first, get_impose_metadata(first)),
        CommandSpec("second", ("admin", "users"), second, get_impose_metadata(second)),
    ]
    tree = command_tree(commands)

    assert command_count(tree) == 2
    assert tree["admin"]["first"].name == "first"
    assert tree["admin"]["users"]["second"].name == "second"
