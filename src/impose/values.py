"""Value parsing and serialization helpers for CLI and API inputs."""

from __future__ import annotations

import inspect
import json
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from types import UnionType
from typing import Annotated, Any, Literal, Union, cast, get_args, get_origin, get_type_hints

from pydantic import BaseModel


@dataclass(frozen=True)
class ImposeOption:
    """CLI option metadata for an imposed function parameter."""

    shortcut: str


def inner_annotation(annotation: Any) -> Any:
    """Return the value annotation with Impose metadata removed."""
    if get_origin(annotation) is Annotated:
        return inner_annotation(get_args(annotation)[0])
    return annotation


def option_shortcut(annotation: Any) -> str | None:
    """Return the configured short option for an annotation, if any."""
    if get_origin(annotation) is not Annotated:
        return None
    for metadata in get_args(annotation)[1:]:
        if isinstance(metadata, ImposeOption):
            return metadata.shortcut
    return option_shortcut(get_args(annotation)[0])


def annotation_accepts_none(annotation: Any) -> bool:
    """Return whether an annotation accepts None."""
    annotation = inner_annotation(annotation)
    if annotation is inspect.Signature.empty:
        return False
    origin = get_origin(annotation)
    if origin in (Union, UnionType):
        return type(None) in get_args(annotation)
    return False


def is_pydantic_model(annotation: Any) -> bool:
    """Return whether an annotation is a Pydantic model class."""
    annotation = inner_annotation(annotation)
    return inspect.isclass(annotation) and issubclass(annotation, BaseModel)


def pydantic_model(annotation: Any) -> type[BaseModel]:
    """Cast an annotation to a Pydantic model class."""
    return cast(type[BaseModel], inner_annotation(annotation))


def parse_value(value: str, annotation: Any) -> Any:
    """Parse a string value according to a function annotation."""
    annotation = inner_annotation(annotation)
    if annotation is inspect.Signature.empty or annotation is str:
        return value
    if annotation is int:
        return int(value)
    if annotation is float:
        return float(value)
    if annotation is bool:
        return value.lower() in {"1", "true", "t", "yes", "y", "on"}
    if inspect.isclass(annotation) and issubclass(annotation, Enum):
        return annotation(value)
    if is_pydantic_model(annotation):
        return pydantic_model(annotation).model_validate_json(value)

    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is Literal:
        return value
    if origin in (Union, UnionType):
        non_none_args = [arg for arg in args if arg is not type(None)]
        if value == "" and annotation_accepts_none(annotation):
            return None
        if len(non_none_args) == 1:
            return parse_value(value, non_none_args[0])

    return value


def serialize_result(result: Any) -> str:
    """Serialize a command result for CLI output."""
    if result is None:
        return ""
    if isinstance(result, BaseModel):
        return result.model_dump_json()
    return json.dumps(result, default=str)


def choices_for_annotation(annotation: Any) -> list[str] | None:
    """Return CLI choices for enum and literal annotations."""
    annotation = inner_annotation(annotation)
    if inspect.isclass(annotation) and issubclass(annotation, Enum):
        return [str(item.value) for item in annotation]
    if get_origin(annotation) is Literal:
        return [str(item) for item in get_args(annotation)]
    return None


def annotation_name(annotation: Any) -> str:
    """Return a short display name for an annotation."""
    annotation = inner_annotation(annotation)
    if annotation is bool:
        return "boolean"
    if annotation in (str, int, float):
        return annotation.__name__
    if inspect.isclass(annotation) and issubclass(annotation, Enum):
        return "choice"
    if is_pydantic_model(annotation):
        return "json"
    if get_origin(annotation) is Literal:
        return "choice"
    return "value"


def coerce_kwargs(function: Callable[..., Any], values: dict[str, Any]) -> dict[str, Any]:
    """Coerce API payload values into keyword arguments for a function."""
    kwargs: dict[str, Any] = {}
    type_hints = get_type_hints(function, include_extras=True)
    for parameter in inspect.signature(function).parameters.values():
        if parameter.name not in values:
            if parameter.default is inspect.Parameter.empty:
                raise ValueError(f"Missing required argument {parameter.name!r}.")
            kwargs[parameter.name] = parameter.default
            continue
        value = values[parameter.name]
        annotation = inner_annotation(type_hints.get(parameter.name, parameter.annotation))
        if is_pydantic_model(annotation):
            kwargs[parameter.name] = pydantic_model(annotation).model_validate(value)
        elif inspect.isclass(annotation) and issubclass(annotation, Enum):
            kwargs[parameter.name] = annotation(value)
        else:
            kwargs[parameter.name] = value
    return kwargs
