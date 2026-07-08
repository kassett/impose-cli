from __future__ import annotations

from types import ModuleType

from helpers import module_for

from impose import ImposeApplication, impose
from impose.cli.confirmation import (
    argument_value,
    confirm_command,
    format_arguments_table,
    format_confirmation_message,
    truncate_value,
)
from impose.commands import CommandSpec
from impose.decorator import get_impose_metadata


def test_confirmation_message_formats_alarming_table_with_truncated_values() -> None:
    @impose(impose_require_confirmation=True)
    def delete_user(username: str, reason: str) -> None:
        pass

    command = CommandSpec("delete-user", ("admin",), delete_user, get_impose_metadata(delete_user))
    message = format_confirmation_message(
        command,
        {
            "username": "sam",
            "reason": "x" * 80,
        },
        color=True,
    )

    assert "\033[1;37;41m!!! CONFIRM DESTRUCTIVE COMMAND !!!\033[0m" in message
    assert "\033[1;31mCommand: admin delete-user\033[0m" in message
    assert "+----------+--------------------------------------------------+" in message
    assert '| username | "sam"                                            |' in message
    assert '| reason   | "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx...' in message
    assert "x" * 80 not in message


def test_argument_table_handles_empty_and_multiline_values() -> None:
    assert format_arguments_table({}) == "\n".join(
        [
            "+----------+-------+",
            "| Argument | Value |",
            "+----------+-------+",
            "+----------+-------+",
        ]
    )
    assert truncate_value("line-one\nline-two", max_width=20) == "line-one\\nline-two"


def test_argument_value_falls_back_to_string_for_unjsonable_values() -> None:
    assert argument_value({1: "one", "two": 2}).startswith("{")


def test_confirm_command_accepts_only_exact_yes_and_no(monkeypatch, capsys) -> None:
    @impose(impose_require_confirmation=True)
    def deploy(environment: str) -> str:
        return environment

    command = CommandSpec("deploy", (), deploy, get_impose_metadata(deploy))
    answers = iter(["Y", "YES", "yes"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    assert confirm_command(
        command,
        {"environment": "prod"},
        color=False,
    )
    assert capsys.readouterr().out.count("Type yes or no.") == 2


def test_confirmation_abort_skips_command_invocation(monkeypatch, capsys) -> None:
    calls: list[str] = []

    @impose(impose_require_confirmation=True)
    def delete_user(username: str) -> str:
        calls.append(username)
        return username

    app = ImposeApplication(modules=[module_for(delete_user, "delete_user_commands")])
    monkeypatch.setattr("builtins.input", lambda _: "no")

    assert app.run(["delete-user", "sam"]) is None
    assert calls == []
    assert "Aborted." in capsys.readouterr().out


def test_confirmation_runs_after_interactive_prompts(monkeypatch, capsys) -> None:
    answers = iter(["customers", "/tmp/customers.json", "yes"])

    @impose(impose_require_confirmation=True)
    def download_data(dataset: str, destination: str) -> str:
        return f"{dataset}:{destination}"

    module = ModuleType("confirmed_interactive_commands")
    download_data.__module__ = module.__name__
    module.download_data = download_data
    app = ImposeApplication(modules=[module])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    assert app.run(["-i", "download-data"]) == "customers:/tmp/customers.json"
    output = capsys.readouterr().out
    assert '| dataset     | "customers"           |' in output
    assert '| destination | "/tmp/customers.json" |' in output
    assert '"customers:/tmp/customers.json"' in output
