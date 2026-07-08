from __future__ import annotations

from importlib import import_module

from impose import ImposeApplication

if __package__:
    from .middleware import audit_user_command, require_admin_scope
else:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from admin_tool.middleware import audit_user_command, require_admin_scope


root_module = import_module(__package__ or "admin_tool")

application = ImposeApplication(
    root_module=root_module,
    use_project_structure=True,
    modules_as_subcommands=True,
)
application.add_middleware(require_admin_scope)
application.add_command_set_middleware("users", audit_user_command)


def main() -> None:
    application.run(prog="admin-tool")


if __name__ == "__main__":
    main()
