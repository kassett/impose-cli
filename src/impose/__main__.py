"""Console entry point for the installed impose command."""

from __future__ import annotations

import argparse

from impose import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the parser for the installed impose console command."""
    parser = argparse.ArgumentParser(
        prog="impose",
        description="Command line tools for impose.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main() -> None:
    """Run the installed impose console command."""
    parser = build_parser()
    parser.parse_args()


if __name__ == "__main__":
    main()
