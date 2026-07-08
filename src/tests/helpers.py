from __future__ import annotations

from enum import StrEnum
from types import ModuleType

from pydantic import BaseModel


class Color(StrEnum):
    red = "red"
    blue = "blue"


class Payload(BaseModel):
    name: str


def module_for(function, name: str = "coverage_commands") -> ModuleType:
    module = ModuleType(name)
    function.__module__ = module.__name__
    setattr(module, function.__name__, function)
    return module
