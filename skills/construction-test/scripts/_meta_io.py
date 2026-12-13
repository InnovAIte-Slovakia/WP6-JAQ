# Generated/modified by AI RooCode 3.51.1, used model google/claude-sonnet-4-6
"""Metadata I/O helpers: loading JSON files and reading controller base URLs."""

from __future__ import annotations

import json
import os
from typing import Any


def _load_metadata(meta_dir: str, entity_name: str) -> dict[str, Any]:
    """Load and return the parsed JSON metadata for *entity_name*.

    The file is resolved as ``{meta_dir}/{entity_name}.json``.
    ``meta_dir`` is expected to be the full path to the metadataExport directory
    (e.g. ``gkov3/meta/metadataExport``), as configured in ``AGENTS.md``.
    """
    json_path = os.path.join(meta_dir, f"{entity_name}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def get_entity_base_url(meta_dir: str, entity_name: str) -> str | None:
    """Return the REST base URL of the entity as declared in its metadata.

    Reads ``controller.baseUrl`` from the entity's JSON file
    (e.g. ``"pm/task"``, ``"brq/business-trip"``).

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory (e.g. ``"gkov3/meta"``).
    entity_name:
        Name of the entity (e.g. ``"task"``, ``"project"``).

    Returns
    -------
    str | None
        The ``controller.baseUrl`` string, or ``None`` when absent.
    """
    metadata = _load_metadata(meta_dir, entity_name)
    return metadata.get("controller", {}).get("baseUrl")
