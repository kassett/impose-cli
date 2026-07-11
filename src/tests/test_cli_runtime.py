from __future__ import annotations

import sys

import pytest
from helpers import module_for

from impose import ImposeApplication, impose


def test_cli_errors_for_missing_required_and_unsupported_parameter(capsys) -> None:
    @impose
    def required(name: str) -> str:
        return name

    app = ImposeApplication(modules=[module_for(required, "required_commands")])
    with pytest.raises(SystemExit) as exc:
        app.run(["required"])
    assert exc.value.code == 2
    assert "the following arguments are required: name" in capsys.readouterr().err

    @impose
    def unsupported(*values: str) -> None:
        pass

    bad_app = ImposeApplication(modules=[module_for(unsupported, "unsupported_commands")])
    with pytest.raises(TypeError, match="unsupported parameter"):
        bad_app.cli()


def test_cli_permission_errors_and_empty_output(capsys) -> None:
    @impose
    def quiet() -> None:
        return None

    quiet_app = ImposeApplication(modules=[module_for(quiet, "quiet_commands")])
    assert quiet_app.run(["quiet"]) is None
    assert capsys.readouterr().out == ""

    @impose
    def restricted() -> str:
        raise PermissionError("denied")

    restricted_app = ImposeApplication(modules=[module_for(restricted, "restricted_commands")])
    with pytest.raises(SystemExit) as exc:
        restricted_app.run(["restricted"])
    assert exc.value.code == 2
    assert "denied" in capsys.readouterr().err


def test_application_prints_help_when_no_handler(capsys) -> None:
    app = ImposeApplication()
    assert app.run([]) is None
    assert "Usage:" in capsys.readouterr().out


def test_application_uses_sys_argv_when_argv_is_none(monkeypatch) -> None:
    @impose
    def hello(name: str) -> str:
        return name

    app = ImposeApplication(modules=[module_for(hello, "argv_commands")])
    monkeypatch.setattr(sys, "argv", ["prog", "hello", "sam"])

    assert app.run() == "sam"
