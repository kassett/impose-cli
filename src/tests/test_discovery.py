from __future__ import annotations

from types import ModuleType

from impose import ImposeApplication, impose
from impose.discovery import discover_commands


def test_discovery_explicit_module_package_and_external_module_paths(tmp_path, monkeypatch) -> None:
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text(
        "from impose import impose\n\n@impose\ndef root() -> str:\n    return 'root'\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    import pkg

    commands = discover_commands(
        root_module=pkg,
        modules=[pkg],
        use_project_structure=False,
        modules_as_subcommands=True,
    )

    assert [(command.path, command.name) for command in commands] == [((), "root")]


def test_discovery_skips_duplicate_explicit_and_walked_modules(tmp_path, monkeypatch) -> None:
    package = tmp_path / "dup_pkg"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "commands.py").write_text(
        "from impose import impose\n\n@impose\ndef run() -> str:\n    return 'run'\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    import dup_pkg
    import dup_pkg.commands

    commands = discover_commands(
        root_module=dup_pkg,
        modules=[dup_pkg.commands, dup_pkg.commands],
        use_project_structure=True,
        modules_as_subcommands=True,
    )

    assert [(command.path, command.name) for command in commands] == [(("commands",), "run")]


def test_discovery_ignores_imported_and_unmarked_functions_and_external_paths() -> None:
    def imported() -> str:
        return "imported"

    @impose
    def marked() -> str:
        return "marked"

    def unmarked() -> str:
        return "unmarked"

    module = ModuleType("scan_commands")
    marked.__module__ = module.__name__
    unmarked.__module__ = module.__name__
    imported.__module__ = "elsewhere"
    module.marked = marked
    module.unmarked = unmarked
    module.imported = imported

    commands = discover_commands(
        root_module=ModuleType("other_root"),
        modules=[module],
        use_project_structure=True,
        modules_as_subcommands=True,
    )

    assert [(command.path, command.name) for command in commands] == [((), "marked")]


def test_project_structure_can_include_modules_as_subcommands(tmp_path, monkeypatch) -> None:
    package = tmp_path / "cloud_tools"
    aws = package / "aws"
    aws.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (aws / "__init__.py").write_text("", encoding="utf-8")
    (aws / "rds.py").write_text(
        "from impose import impose\n\n"
        "@impose\n"
        "def reboot_instance(identifier: str) -> str:\n"
        "    return identifier\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    import cloud_tools

    application = ImposeApplication(
        root_module=cloud_tools,
        use_project_structure=True,
    )

    commands = application.commands()

    assert [(command.path, command.name) for command in commands] == [
        (("aws", "rds"), "reboot-instance")
    ]


def test_project_structure_can_ignore_modules_as_subcommands(tmp_path, monkeypatch) -> None:
    package = tmp_path / "admin_tools"
    aws = package / "aws"
    aws.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (aws / "__init__.py").write_text("", encoding="utf-8")
    (aws / "rds.py").write_text(
        "from impose import impose\n\n"
        "@impose\n"
        "def reboot_instance(identifier: str) -> str:\n"
        "    return identifier\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    import admin_tools

    application = ImposeApplication(
        root_module=admin_tools,
        use_project_structure=True,
        modules_as_subcommands=False,
    )

    commands = application.commands()

    assert [(command.path, command.name) for command in commands] == [(("aws",), "reboot-instance")]
