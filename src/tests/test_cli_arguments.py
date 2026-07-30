from __future__ import annotations

import argparse
from typing import Annotated, Literal

import pytest
from helpers import Color, module_for

from impose import ImposeApplication, ImposeOption, impose
from impose.cli.arguments import namespace_kwargs, parameter_help, prompt_for_parameter
from impose.commands import CommandSpec
from impose.decorator import get_impose_metadata


def test_prompt_for_parameter_choices_bool_and_plain(monkeypatch) -> None:
    parameter = next(iter(__import__("inspect").signature(lambda color: None).parameters.values()))
    monkeypatch.setattr("builtins.input", lambda _: "2")
    assert prompt_for_parameter(parameter, Color) is Color.blue

    bool_parameter = next(
        iter(__import__("inspect").signature(lambda enabled=True: None).parameters.values())
    )
    monkeypatch.setattr("builtins.input", lambda _: "y")
    assert prompt_for_parameter(bool_parameter, bool) is True

    plain_parameter = next(
        iter(__import__("inspect").signature(lambda name: None).parameters.values())
    )
    monkeypatch.setattr("builtins.input", lambda _: "sam")
    assert prompt_for_parameter(plain_parameter, str) == "sam"

    monkeypatch.setattr("builtins.input", lambda _: "red")
    assert prompt_for_parameter(parameter, Color) is Color.red


def test_parameter_help_without_details() -> None:
    parameter = next(iter(__import__("inspect").signature(lambda value: None).parameters.values()))
    assert (
        parameter_help(parameter, __import__("inspect").Signature.empty, {"value": "Value help."})
        == "Value help."
    )


def test_optional_bool_choice_and_positional_choice_arguments() -> None:
    @impose
    def configure(
        color: Color, mode: Literal["fast", "safe"] = "fast", enabled: bool = False
    ) -> tuple[Color, str, bool]:
        return color, mode, enabled

    app = ImposeApplication(modules=[module_for(configure, "configure_commands")])

    assert app.run(["configure", "blue", "--mode", "safe", "--enabled"]) == (
        Color.blue,
        "safe",
        True,
    )


def test_optional_argument_supports_shortcut_metadata() -> None:
    @impose
    def filter_items(condition: Annotated[str, ImposeOption("c")] = "ready") -> str:
        return condition

    app = ImposeApplication(modules=[module_for(filter_items, "shortcut_commands")])

    assert app.run(["filter-items", "-c", "failed"]) == "failed"
    assert app.run(["filter-items", "--condition", "ready"]) == "ready"


def test_optional_bool_argument_supports_shortcut_metadata() -> None:
    @impose
    def delete_user(force: Annotated[bool, ImposeOption("f")] = False) -> bool:
        return force

    app = ImposeApplication(modules=[module_for(delete_user, "bool_shortcut_commands")])

    assert app.run(["delete-user", "-f"]) is True
    assert app.run(["delete-user", "--no-force"]) is False


def test_invalid_shortcut_metadata_fails_loudly() -> None:
    @impose
    def command(condition: Annotated[str, ImposeOption("condition")] = "ready") -> str:
        return condition

    app = ImposeApplication(modules=[module_for(command, "invalid_shortcut_commands")])

    with pytest.raises(TypeError, match="invalid ImposeOption shortcut"):
        app.cli()


def test_required_positional_argument_cannot_use_shortcut_metadata() -> None:
    @impose
    def command(condition: Annotated[str, ImposeOption("c")]) -> str:
        return condition

    app = ImposeApplication(modules=[module_for(command, "positional_shortcut_commands")])

    with pytest.raises(TypeError, match="without a default value"):
        app.cli()


def test_positional_argument_with_underscore_uses_python_parameter_name() -> None:
    @impose
    def delete_user(user_id: str) -> str:
        return user_id

    app = ImposeApplication(modules=[module_for(delete_user, "underscore_commands")])

    assert app.run(["delete-user", "user-123"]) == "user-123"


def test_namespace_kwargs_missing_required_and_default_branch() -> None:
    @impose
    def command(name: str, count: int = 3) -> str:
        return name

    command_spec = CommandSpec("command", (), command, get_impose_metadata(command))
    parser = argparse.ArgumentParser()

    with pytest.raises(SystemExit) as exc:
        namespace_kwargs(
            command_spec,
            argparse.Namespace(name=None, count=None, interactive=False),
            parser,
        )
    assert exc.value.code == 2

    assert namespace_kwargs(
        command_spec,
        argparse.Namespace(name="sam", count=None, interactive=False),
        parser,
    ) == {"name": "sam", "count": 3}
