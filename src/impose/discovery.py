"""Module discovery for decorated Impose functions."""

from __future__ import annotations

import inspect
import pkgutil
from collections.abc import Iterable, Sequence
from importlib import import_module
from types import ModuleType

from impose.commands import CommandSpec, command_name
from impose.decorator import ImposeMetadata, get_impose_metadata


def discover_commands(
    *,
    root_module: ModuleType | None,
    modules: Sequence[ModuleType],
    use_project_structure: bool,
    modules_as_subcommands: bool,
) -> list[CommandSpec]:
    """Discover decorated functions from configured modules."""
    commands: list[CommandSpec] = []
    for module, is_package in iter_modules(root_module=root_module, modules=modules):
        path = module_path(
            module,
            is_package=is_package,
            root_module=root_module,
            use_project_structure=use_project_structure,
            modules_as_subcommands=modules_as_subcommands,
        )
        for _, function in inspect.getmembers(module, inspect.isfunction):
            if function.__module__ != module.__name__:
                continue
            metadata = get_impose_metadata(function)
            if metadata is None:
                continue
            commands.append(
                CommandSpec(
                    name=command_name(function.__name__),
                    path=function_path(path, metadata),
                    function=function,
                    metadata=metadata,
                )
            )
    return sorted(commands, key=lambda command: (*command.path, command.name))


def iter_modules(
    *,
    root_module: ModuleType | None,
    modules: Sequence[ModuleType],
) -> Iterable[tuple[ModuleType, bool]]:
    """Yield configured modules and submodules without duplicates."""
    seen: set[str] = set()
    for module in modules:
        if module.__name__ not in seen:
            seen.add(module.__name__)
            yield module, hasattr(module, "__path__")
    if root_module is None:
        return
    if root_module.__name__ not in seen:
        seen.add(root_module.__name__)
        yield root_module, hasattr(root_module, "__path__")
    if not hasattr(root_module, "__path__"):
        return
    prefix = f"{root_module.__name__}."
    for module_info in pkgutil.walk_packages(root_module.__path__, prefix):
        module = import_module(module_info.name)
        if module.__name__ in seen:
            continue
        seen.add(module.__name__)
        yield module, module_info.ispkg


def module_path(
    module: ModuleType,
    *,
    is_package: bool,
    root_module: ModuleType | None,
    use_project_structure: bool,
    modules_as_subcommands: bool,
) -> tuple[str, ...]:
    """Return command path segments derived from a module name."""
    if not use_project_structure or root_module is None:
        return ()
    root_name = root_module.__name__
    if module.__name__ == root_name:
        return ()
    if not module.__name__.startswith(f"{root_name}."):
        return ()
    relative_parts = module.__name__[len(root_name) + 1 :].split(".")
    if modules_as_subcommands or is_package:
        return tuple(command_name(part) for part in relative_parts)
    return tuple(command_name(part) for part in relative_parts[:-1])


def function_path(
    module_path: tuple[str, ...],
    metadata: ImposeMetadata,
) -> tuple[str, ...]:
    """Return command path segments after applying decorator metadata."""
    if metadata.command_set is not None:
        return (command_name(metadata.command_set),)
    return module_path
