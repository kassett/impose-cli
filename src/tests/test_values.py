from __future__ import annotations

from typing import Annotated, Literal

import pytest
from helpers import Color, Payload

from impose import ImposeOption
from impose.values import (
    annotation_accepts_none,
    annotation_name,
    choices_for_annotation,
    coerce_kwargs,
    option_shortcut,
    parse_value,
    serialize_result,
)


def test_value_helpers_cover_supported_annotations() -> None:
    assert annotation_accepts_none(str) is False
    assert annotation_accepts_none(str | None) is True
    assert annotation_accepts_none(__import__("inspect").Signature.empty) is False

    assert parse_value("1", int) == 1
    assert parse_value("1.5", float) == 1.5
    assert parse_value("yes", bool) is True
    assert parse_value("red", Color) is Color.red
    assert parse_value('{"name":"sam"}', Payload) == Payload(name="sam")
    assert parse_value("x", Literal["x", "y"]) == "x"
    assert parse_value("", str | None) is None
    assert parse_value("2", int | None) == 2
    assert parse_value("raw", list[int] | dict[str, int]) == "raw"
    assert parse_value("raw", object) == "raw"

    assert serialize_result(None) == ""
    assert serialize_result(Payload(name="sam")) == '{"name":"sam"}'
    assert serialize_result({"value": object()}).startswith('{"value":')

    assert choices_for_annotation(Color) == ["red", "blue"]
    assert choices_for_annotation(Literal["x", "y"]) == ["x", "y"]
    assert choices_for_annotation(str) is None

    assert annotation_name(bool) == "boolean"
    assert annotation_name(str) == "str"
    assert annotation_name(Color) == "choice"
    assert annotation_name(Payload) == "json"
    assert annotation_name(Literal["x"]) == "choice"
    assert annotation_name(object) == "value"


def test_value_helpers_unwrap_impose_option_annotations() -> None:
    assert annotation_accepts_none(Annotated[str | None, ImposeOption("n")]) is True
    assert parse_value("2", Annotated[int, ImposeOption("c")]) == 2
    assert parse_value("yes", Annotated[bool, ImposeOption("e")]) is True
    assert parse_value("red", Annotated[Color, ImposeOption("C")]) is Color.red
    assert parse_value('{"name":"sam"}', Annotated[Payload, ImposeOption("p")]) == Payload(
        name="sam"
    )
    assert parse_value("x", Annotated[Literal["x", "y"], ImposeOption("m")]) == "x"
    assert choices_for_annotation(Annotated[Color, ImposeOption("C")]) == ["red", "blue"]
    assert choices_for_annotation(Annotated[Literal["x", "y"], ImposeOption("m")]) == ["x", "y"]
    assert annotation_name(Annotated[Payload, ImposeOption("p")]) == "json"


def test_option_shortcut_checks_nested_annotated_metadata() -> None:
    assert option_shortcut(Annotated[Annotated[str, ImposeOption("s")], "metadata"]) == "s"
    assert option_shortcut(Annotated[str, "metadata"]) is None


def test_coerce_kwargs_handles_models_enums_defaults_and_errors() -> None:
    def command(payload: Payload, color: Color, count: int = 1) -> tuple[Payload, Color, int]:
        return payload, color, count

    assert coerce_kwargs(
        command,
        {"payload": {"name": "sam"}, "color": "red"},
    ) == {"payload": Payload(name="sam"), "color": Color.red, "count": 1}

    with pytest.raises(ValueError, match="Missing required argument"):
        coerce_kwargs(command, {"payload": {"name": "sam"}})


def test_coerce_kwargs_unwraps_impose_option_annotations() -> None:
    def command(
        payload: Annotated[Payload, ImposeOption("p")],
        color: Annotated[Color, ImposeOption("c")],
    ) -> tuple[Payload, Color]:
        return payload, color

    assert coerce_kwargs(
        command,
        {"payload": {"name": "sam"}, "color": "red"},
    ) == {"payload": Payload(name="sam"), "color": Color.red}
