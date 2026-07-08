"""Application facade for discovering and exposing imposed commands."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from types import ModuleType
from typing import Any

from impose.api import build_api_app, build_api_router
from impose.cli import build_parser
from impose.commands import CommandSpec
from impose.discovery import discover_commands
from impose.middleware import HttpMiddleware


class ImposeApplication:
    """Discover decorated functions and expose them as CLI commands or API routes."""

    def __init__(
        self,
        *,
        root_module: ModuleType | None = None,
        modules: Sequence[ModuleType] | None = None,
        use_project_structure: bool = False,
        modules_as_subcommands: bool = True,
    ) -> None:
        """Initialize an Impose application configuration."""
        self.root_module = root_module
        self.modules = tuple(modules or ())
        self.use_project_structure = use_project_structure
        self.modules_as_subcommands = modules_as_subcommands
        self._middleware: list[HttpMiddleware] = []
        self._command_set_middleware: dict[str, list[HttpMiddleware]] = {}

    def add_middleware(
        self,
        middleware: HttpMiddleware,
    ) -> None:
        """Add HTTP middleware that applies to every generated endpoint."""
        self._middleware.append(middleware)

    def add_command_set_middleware(
        self,
        impose_cs: str,
        middleware: HttpMiddleware,
    ) -> None:
        """Add HTTP middleware that applies to endpoints in one command set."""
        self._command_set_middleware.setdefault(impose_cs, []).append(middleware)

    def commands(self) -> list[CommandSpec]:
        """Return all commands discovered from configured modules."""
        return discover_commands(
            root_module=self.root_module,
            modules=self.modules,
            use_project_structure=self.use_project_structure,
            modules_as_subcommands=self.modules_as_subcommands,
        )

    def cli(
        self,
        *,
        prog: str = "impose",
        interactive_mode: bool = False,
    ) -> argparse.ArgumentParser:
        """Build an argparse parser for the discovered commands."""
        return build_parser(
            self.commands(),
            self._call,
            prog=prog,
            interactive_mode=interactive_mode,
        )

    def run(self, argv: Sequence[str] | None = None, *, prog: str = "impose") -> Any:
        """Run the generated CLI and return the invoked command result."""
        arguments = list(sys.argv[1:] if argv is None else argv)
        parser = self.cli(
            prog=prog,
            interactive_mode="-i" in arguments or "--interactive" in arguments,
        )
        namespace = parser.parse_args(arguments)
        handler = getattr(namespace, "__impose_handler__", None)
        if handler is None:
            parser.print_help()
            return None
        return handler(namespace)

    def api_router(self) -> Any:
        """Build a FastAPI router for the discovered commands."""
        return build_api_router(
            self.commands(),
            self._call,
            application_middleware=self._middleware,
            command_set_middleware=self._command_set_middleware,
        )

    def api_app(self, *, title: str = "Impose API") -> Any:
        """Build a FastAPI application for the discovered commands."""
        return build_api_app(
            self.commands(),
            self._call,
            application_middleware=self._middleware,
            command_set_middleware=self._command_set_middleware,
            title=title,
        )

    def _call(self, command: CommandSpec, kwargs: dict[str, Any]) -> Any:
        """Invoke a command function."""
        return command.function(**kwargs)
