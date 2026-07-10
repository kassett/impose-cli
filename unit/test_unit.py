from __future__ import annotations

import importlib
from typing import Any

UNIT_MODULES = (
    "test_api",
    "test_api_fuzz",
    "test_cli_arguments",
    "test_cli_confirmation",
    "test_cli_runtime",
    "test_commands",
    "test_decorator",
    "test_discovery",
    "test_formatting",
    "test_integration",
    "test_main",
    "test_values",
)


def _load_unit_tests() -> None:
    for module_name in UNIT_MODULES:
        module = importlib.import_module(module_name)
        for name, value in vars(module).items():
            if name.startswith("test_"):
                globals()[name] = value


_load_unit_tests()

del _load_unit_tests
del Any
