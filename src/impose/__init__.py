"""Public API for impose-cli."""

from __future__ import annotations

from impose.application import ImposeApplication
from impose.decorator import ImposeMetadata, impose
from impose.values import ImposeOption

__all__ = ["ImposeApplication", "ImposeMetadata", "ImposeOption", "__version__", "impose"]

__version__ = "0.1.0"
