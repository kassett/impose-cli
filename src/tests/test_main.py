from __future__ import annotations

import runpy
import sys
from pathlib import Path

import pytest

import impose.__main__ as impose_main


def test_main_parser_version_and_main(capsys) -> None:
    parser = impose_main.build_parser()
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["--version"])
    assert exc.value.code == 0
    assert "impose 0.1.0" in capsys.readouterr().out

    with pytest.raises(SystemExit) as exc:
        sys.argv = ["impose", "--version"]
        impose_main.main()
    assert exc.value.code == 0

    with pytest.raises(SystemExit) as exc:
        sys.argv = ["python -m impose", "--version"]
        runpy.run_path(Path(impose_main.__file__), run_name="__main__")
    assert exc.value.code == 0
