"""Public API for impose-cli."""

from __future__ import annotations

from impose.application import ImposeApplication
from impose.decorator import ImposeMetadata, impose

__all__ = ["ImposeApplication", "ImposeMetadata", "__version__", "impose"]

__version__ = "0.1.0"
