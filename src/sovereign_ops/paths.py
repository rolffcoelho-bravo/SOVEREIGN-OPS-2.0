"""Where local data and receipts may live relative to a repository checkout."""

from __future__ import annotations

from pathlib import Path

__all__ = ["in_tracked_area"]


def in_tracked_area(path: Path, repository: Path) -> bool:
    """True if ``path`` is inside the checkout but outside its ``data/`` folder.

    ``data/`` is listed in ``.gitignore`` and is the documented place for raw
    and derived data; anywhere else in the checkout could be committed by
    mistake, so the acquisition and audit scripts refuse such paths.
    """
    resolved = path.resolve()
    root = repository.resolve()
    return resolved.is_relative_to(root) and not resolved.is_relative_to(root / "data")
