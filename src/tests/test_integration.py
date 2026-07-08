from __future__ import annotations

from contextlib import suppress
from types import ModuleType

from pydantic import BaseModel, field_serializer

from impose import ImposeApplication, impose


class Region(BaseModel):
    partition: str
    name: str

    @field_serializer("name")
    def serialize_name(self, value: str) -> str:
        return value.lower()


def test_command_set_generates_cli_group(capsys) -> None:
    @impose(impose_cs="math")
    def add(left: int, right: int) -> int:
        return left + right

    module = ModuleType("math_commands")
    add.__module__ = module.__name__
    module.add = add
    application = ImposeApplication(modules=[module])
    result = application.run(["math", "add", "1", "2"])

    assert result == 3
    assert capsys.readouterr().out == "3\n"


def test_pydantic_argument_can_be_supplied_as_json(capsys) -> None:
    @impose(impose_cs="ec2")
    def list_instances(region: Region) -> dict[str, str]:
        return region.model_dump()

    module = ModuleType("ec2_commands")
    list_instances.__module__ = module.__name__
    module.list_instances = list_instances
    application = ImposeApplication(modules=[module])

    result = application.run(
        [
            "ec2",
            "list-instances",
            '{"partition":"aws","name":"US-EAST-1"}',
        ]
    )

    assert result == {"partition": "aws", "name": "us-east-1"}
    assert capsys.readouterr().out == '{"partition": "aws", "name": "us-east-1"}\n'


def test_docstring_argument_usage_is_used_in_help(capsys) -> None:
    @impose
    def seed_data(environment: str, rows: int = 100) -> str:
        """Seed sample data.

        Args:
            environment: Environment to seed.
            rows: Number of rows to create.

        """
        return environment

    module = ModuleType("usage_commands")
    seed_data.__module__ = module.__name__
    module.seed_data = seed_data
    application = ImposeApplication(modules=[module])

    with suppress(SystemExit):
        application.run(["seed-data", "--help"])

    output = capsys.readouterr().out
    assert "Environment to seed. (str)" in output
    assert "Number of rows to create. (int, default: 100)" in output


def test_interactive_mode_prompts_for_missing_required_positionals(monkeypatch) -> None:
    answers = iter(["customers", "/tmp/customers.json"])

    @impose
    def download_data(dataset: str, destination: str) -> str:
        return f"{dataset}:{destination}"

    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    module = ModuleType("interactive_commands")
    download_data.__module__ = module.__name__
    module.download_data = download_data
    application = ImposeApplication(modules=[module])

    assert application.run(["-i", "download-data"]) == "customers:/tmp/customers.json"
