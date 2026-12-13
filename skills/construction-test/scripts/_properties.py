# Generated/modified by AI RooCode 3.51.1, used model google/claude-sonnet-4-6
"""Property-walking helpers: entity properties and ref-typed properties."""

from __future__ import annotations

from typing import Any

from _types import EntityProperties, RefProperty, BooleanProperty, DateProperty
from _meta_io import _load_metadata


# ---------------------------------------------------------------------------
# Shared filter helper
# ---------------------------------------------------------------------------


def _should_skip(
    prop_def: dict[str, Any],
    include_calculated: bool,
    include_internal: bool,
    include_framework: bool,
    include_dms_id: bool = True,
) -> bool:
    """Return True when the property should be excluded based on filter flags.

    Properties with ``generated: true`` are server-generated IDs (e.g. MongoDB
    ObjectIds such as ``noteId``) and are always excluded — they cannot be set
    by the client.

    Properties with ``type == "json"`` are internal migration/system fields
    (e.g. ``_migration``, ``_migrationFiltered``) and are always excluded.

    Properties with ``dmsId: true`` are checked first and have superior priority:
    - If ``include_dms_id`` is True, the property is included regardless of other flags.
    - If ``include_dms_id`` is False, the property is excluded regardless of other flags.
    """
    # dmsId flag has superior priority
    if prop_def.get("dmsId", False):
        return not include_dms_id

    # All other exclusion criteria
    return (
        (not include_internal and prop_def.get("internal", False))
        or (not include_calculated and prop_def.get("calculated", False))
        or (not include_framework and prop_def.get("framework", False))
        or prop_def.get("generated", False)
        or prop_def.get("type") == "json"
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_entity_properties(
    meta_dir: str,
    entity_name: str,
    *,
    include_calculated: bool = False,
    include_internal: bool = False,
    include_framework: bool = False,
    include_dms_id: bool = True,
) -> EntityProperties:
    """Return all client-visible properties of the entity model.

    Properties are collected recursively from ``entityModel`` using
    dot-notation paths (e.g. ``"solver.userId"``), split into required/optional.

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory (e.g. ``"gkov3/meta"``).
    entity_name:
        Name of the entity (e.g. ``"task"``, ``"project"``).
    include_calculated / include_internal / include_framework:
        When ``True``, include properties with the respective flag set.
    include_dms_id:
        When ``True``, include the ``dmsId`` property if present. Defaults to ``True``.

    Returns
    -------
    EntityProperties
        A named tuple with two sorted lists: ``required`` and ``optional``.
    """
    metadata = _load_metadata(meta_dir, entity_name)
    required_props: list[str] = []
    optional_props: list[str] = []
    _walk_properties(
        node=metadata.get("entityModel", {}),
        prefix="",
        required_out=required_props,
        optional_out=optional_props,
        include_calculated=include_calculated,
        include_internal=include_internal,
        include_framework=include_framework,
        include_dms_id=include_dms_id,
        parent_required=True,
    )
    return EntityProperties(
        required=sorted(required_props), optional=sorted(optional_props)
    )


def get_ref_properties(
    meta_dir: str,
    entity_name: str,
    *,
    include_calculated: bool = False,
    include_internal: bool = False,
    include_framework: bool = False,
    include_dms_id: bool = True,
) -> list[RefProperty]:
    """Return all ref-typed properties of the entity model.

    Walks ``entityModel`` recursively and collects every property whose
    definition contains a ``ref`` descriptor (foreign-key / lookup references).

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory (e.g. ``"gkov3/meta"``).
    entity_name:
        Name of the entity (e.g. ``"task"``, ``"project"``).
    include_calculated / include_internal / include_framework:
        When ``True``, include properties with the respective flag set.
    include_dms_id:
        When ``True``, include properties with ``dmsId`` flag set. Defaults to ``True``.

    Returns
    -------
    list[RefProperty]
        List of :class:`RefProperty` instances sorted by ``path``.
    """
    metadata = _load_metadata(meta_dir, entity_name)
    out: list[RefProperty] = []
    _walk_ref_properties(
        node=metadata.get("entityModel", {}),
        prefix="",
        out=out,
        include_calculated=include_calculated,
        include_internal=include_internal,
        include_framework=include_framework,
        include_dms_id=include_dms_id,
        parent_required=True,
    )
    return sorted(out, key=lambda r: r.path)


def get_boolean_properties(
    meta_dir: str,
    entity_name: str,
    *,
    include_calculated: bool = False,
    include_internal: bool = False,
    include_framework: bool = False,
    include_dms_id: bool = True,
) -> list[BooleanProperty]:
    """Return all boolean-typed properties of the entity model.

    Walks ``entityModel`` recursively and collects every property whose
    definition has type ``boolean``.

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory (e.g. ``"gkov3/meta"``).
    entity_name:
        Name of the entity (e.g. ``"task"``, ``"project"``).
    include_calculated / include_internal / include_framework:
        When ``True``, include properties with the respective flag set.
    include_dms_id:
        When ``True``, include properties with ``dmsId`` flag set. Defaults to ``True``.

    Returns
    -------
    list[BooleanProperty]
        List of :class:`BooleanProperty` instances sorted by ``path``.
    """
    metadata = _load_metadata(meta_dir, entity_name)
    out: list[BooleanProperty] = []
    _walk_boolean_properties(
        node=metadata.get("entityModel", {}),
        prefix="",
        out=out,
        include_calculated=include_calculated,
        include_internal=include_internal,
        include_framework=include_framework,
        include_dms_id=include_dms_id,
        parent_required=True,
    )
    return sorted(out, key=lambda r: r.path)


# Metadata type names treated as date/time properties.
_DATE_TYPES = {"date", "datetime", "time"}


def get_date_properties(
    meta_dir: str,
    entity_name: str,
    *,
    include_calculated: bool = False,
    include_internal: bool = False,
    include_framework: bool = False,
    include_dms_id: bool = True,
) -> list[DateProperty]:
    """Return all date/time-typed properties of the entity model.

    Walks ``entityModel`` recursively and collects every property whose
    definition has a date/time type (``date``, ``datetime`` or ``time``).
    These properties must be set in the generated test body using the
    matching ``java.time`` type (``LocalDate`` / ``LocalDateTime`` /
    ``LocalTime``) — never ``java.util.Date`` / ``new Date()``.

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory (e.g. ``"gkov3/meta"``).
    entity_name:
        Name of the entity (e.g. ``"task"``, ``"project"``).
    include_calculated / include_internal / include_framework:
        When ``True``, include properties with the respective flag set.
    include_dms_id:
        When ``True``, include properties with ``dmsId`` flag set. Defaults to ``True``.

    Returns
    -------
    list[DateProperty]
        List of :class:`DateProperty` instances sorted by ``path``.
    """
    metadata = _load_metadata(meta_dir, entity_name)
    out: list[DateProperty] = []
    _walk_date_properties(
        node=metadata.get("entityModel", {}),
        prefix="",
        out=out,
        include_calculated=include_calculated,
        include_internal=include_internal,
        include_framework=include_framework,
        include_dms_id=include_dms_id,
        parent_required=True,
    )
    return sorted(out, key=lambda r: r.path)


# ---------------------------------------------------------------------------
# Internal walkers
# ---------------------------------------------------------------------------


def _walk_properties(
    node: dict[str, Any],
    prefix: str,
    required_out: list[str],
    optional_out: list[str],
    include_calculated: bool,
    include_internal: bool,
    include_framework: bool,
    include_dms_id: bool = True,
    parent_required: bool = True,
) -> None:
    """Recursively walk *node* and populate *required_out* / *optional_out*."""
    for prop_name, prop_def in node.get("properties", {}).items():
        if _should_skip(
            prop_def,
            include_calculated,
            include_internal,
            include_framework,
            include_dms_id,
        ):
            continue

        full_path = f"{prefix}.{prop_name}" if prefix else prop_name
        prop_type = prop_def.get("type", "")
        is_required = parent_required and bool(prop_def.get("required", False))
        kwargs = dict(
            include_calculated=include_calculated,
            include_internal=include_internal,
            include_framework=include_framework,
            include_dms_id=include_dms_id,
            parent_required=is_required,
        )

        if prop_type == "object":
            _walk_properties(
                node=prop_def,
                prefix=full_path,
                required_out=required_out,
                optional_out=optional_out,
                **kwargs,
            )
        elif prop_type == "array":
            items_def: dict[str, Any] = prop_def.get("items", {})
            # Skip arrays whose items are calculated (e.g. "path" array with calculated items)
            if items_def.get("calculated", False):
                continue
            if items_def.get("type") == "object":
                # Only include the array property itself when its items are not all calculated/internal/framework.
                # If items are skipped, the array has no settable content and should be omitted entirely.
                if not _should_skip(
                    items_def,
                    include_calculated,
                    include_internal,
                    include_framework,
                    include_dms_id,
                ):
                    (required_out if is_required else optional_out).append(full_path)
                    _walk_properties(
                        node=items_def,
                        prefix=full_path + "[]",
                        required_out=required_out,
                        optional_out=optional_out,
                        **kwargs,
                    )
            else:
                # Scalar array (string[], int[], etc.) — always include
                (required_out if is_required else optional_out).append(full_path)
        elif prop_type == "oneOf":
            for type_def in prop_def.get("types", []):
                _walk_properties(
                    node=type_def,
                    prefix=full_path,
                    required_out=required_out,
                    optional_out=optional_out,
                    **kwargs,
                )
        else:
            (required_out if is_required else optional_out).append(full_path)


def _walk_ref_properties(
    node: dict[str, Any],
    prefix: str,
    out: list[RefProperty],
    include_calculated: bool,
    include_internal: bool,
    include_framework: bool,
    include_dms_id: bool = True,
    parent_required: bool = True,
) -> None:
    """Recursively walk *node* and populate *out* with :class:`RefProperty` entries."""
    for prop_name, prop_def in node.get("properties", {}).items():
        if _should_skip(
            prop_def,
            include_calculated,
            include_internal,
            include_framework,
            include_dms_id,
        ):
            continue

        full_path = f"{prefix}.{prop_name}" if prefix else prop_name
        prop_type = prop_def.get("type", "")
        is_required = parent_required and bool(prop_def.get("required", False))
        kwargs = dict(
            include_calculated=include_calculated,
            include_internal=include_internal,
            include_framework=include_framework,
            include_dms_id=include_dms_id,
            parent_required=is_required,
        )

        if "ref" in prop_def:
            ref_info: dict[str, Any] = prop_def["ref"]
            out.append(
                RefProperty(
                    path=full_path,
                    entity=ref_info.get("entity"),
                    repository=ref_info.get("repository")
                    or ref_info.get("repositoryName"),
                    required=is_required,
                )
            )
        elif prop_type == "object":
            _walk_ref_properties(node=prop_def, prefix=full_path, out=out, **kwargs)
        elif prop_type == "array":
            items_def: dict[str, Any] = prop_def.get("items", {})
            if "ref" in items_def and not _should_skip(
                items_def,
                include_calculated,
                include_internal,
                include_framework,
                include_dms_id,
            ):
                ref_info = items_def["ref"]
                out.append(
                    RefProperty(
                        path=full_path + "[]",
                        entity=ref_info.get("entity"),
                        repository=ref_info.get("repository")
                        or ref_info.get("repositoryName"),
                        required=is_required,
                    )
                )
            elif items_def.get("type") == "object" and not _should_skip(
                items_def,
                include_calculated,
                include_internal,
                include_framework,
                include_dms_id,
            ):
                _walk_ref_properties(
                    node=items_def, prefix=full_path + "[]", out=out, **kwargs
                )
        elif prop_type == "oneOf":
            for type_def in prop_def.get("types", []):
                _walk_ref_properties(node=type_def, prefix=full_path, out=out, **kwargs)


def _walk_boolean_properties(
    node: dict[str, Any],
    prefix: str,
    out: list[BooleanProperty],
    include_calculated: bool,
    include_internal: bool,
    include_framework: bool,
    include_dms_id: bool = True,
    parent_required: bool = True,
) -> None:
    """Recursively walk *node* and populate *out* with :class:`BooleanProperty` entries."""
    for prop_name, prop_def in node.get("properties", {}).items():
        if _should_skip(
            prop_def,
            include_calculated,
            include_internal,
            include_framework,
            include_dms_id,
        ):
            continue

        full_path = f"{prefix}.{prop_name}" if prefix else prop_name
        prop_type = prop_def.get("type", "")
        is_required = parent_required and bool(prop_def.get("required", False))
        kwargs = dict(
            include_calculated=include_calculated,
            include_internal=include_internal,
            include_framework=include_framework,
            include_dms_id=include_dms_id,
            parent_required=is_required,
        )

        if prop_type == "boolean":
            out.append(
                BooleanProperty(
                    path=full_path,
                    required=is_required,
                )
            )
        elif prop_type == "object":
            _walk_boolean_properties(node=prop_def, prefix=full_path, out=out, **kwargs)
        elif prop_type == "array":
            items_def: dict[str, Any] = prop_def.get("items", {})
            if items_def.get("type") == "boolean" and not _should_skip(
                items_def,
                include_calculated,
                include_internal,
                include_framework,
                include_dms_id,
            ):
                out.append(
                    BooleanProperty(
                        path=full_path + "[]",
                        required=is_required,
                    )
                )
            elif items_def.get("type") == "object" and not _should_skip(
                items_def,
                include_calculated,
                include_internal,
                include_framework,
                include_dms_id,
            ):
                _walk_boolean_properties(
                    node=items_def, prefix=full_path + "[]", out=out, **kwargs
                )
        elif prop_type == "oneOf":
            for type_def in prop_def.get("types", []):
                _walk_boolean_properties(
                    node=type_def, prefix=full_path, out=out, **kwargs
                )


def _walk_date_properties(
    node: dict[str, Any],
    prefix: str,
    out: list[DateProperty],
    include_calculated: bool,
    include_internal: bool,
    include_framework: bool,
    include_dms_id: bool = True,
    parent_required: bool = True,
) -> None:
    """Recursively walk *node* and populate *out* with :class:`DateProperty` entries."""
    for prop_name, prop_def in node.get("properties", {}).items():
        if _should_skip(
            prop_def,
            include_calculated,
            include_internal,
            include_framework,
            include_dms_id,
        ):
            continue

        full_path = f"{prefix}.{prop_name}" if prefix else prop_name
        prop_type = prop_def.get("type", "")
        is_required = parent_required and bool(prop_def.get("required", False))
        kwargs = dict(
            include_calculated=include_calculated,
            include_internal=include_internal,
            include_framework=include_framework,
            include_dms_id=include_dms_id,
            parent_required=is_required,
        )

        if prop_type in _DATE_TYPES:
            out.append(
                DateProperty(
                    path=full_path,
                    required=is_required,
                    type=prop_type,
                )
            )
        elif prop_type == "object":
            _walk_date_properties(node=prop_def, prefix=full_path, out=out, **kwargs)
        elif prop_type == "array":
            items_def: dict[str, Any] = prop_def.get("items", {})
            if items_def.get("type") in _DATE_TYPES and not _should_skip(
                items_def,
                include_calculated,
                include_internal,
                include_framework,
                include_dms_id,
            ):
                out.append(
                    DateProperty(
                        path=full_path + "[]",
                        required=is_required,
                        type=items_def.get("type", ""),
                    )
                )
            elif items_def.get("type") == "object" and not _should_skip(
                items_def,
                include_calculated,
                include_internal,
                include_framework,
                include_dms_id,
            ):
                _walk_date_properties(
                    node=items_def, prefix=full_path + "[]", out=out, **kwargs
                )
        elif prop_type == "oneOf":
            for type_def in prop_def.get("types", []):
                _walk_date_properties(node=type_def, prefix=full_path, out=out, **kwargs)


def _collect_model_properties(model: dict[str, Any], prefix: str = "") -> set[str]:
    """Recursively collect all non-calculated, non-internal, non-json property paths from *model*.

    Also skips arrays whose items are ``calculated: true`` (e.g. the ``path``
    array whose items are server-computed).
    """
    result: set[str] = set()
    for prop_name, prop_def in model.get("properties", {}).items():
        if (
            prop_def.get("calculated")
            or prop_def.get("internal")
            or prop_def.get("framework")
            or prop_def.get("generated")
            or prop_def.get("type") == "json"
        ):
            continue
        full_path = f"{prefix}.{prop_name}" if prefix else prop_name
        prop_type = prop_def.get("type", "")
        if prop_type == "object":
            nested = _collect_model_properties(prop_def, prefix=full_path)
            result.update(nested if nested else {full_path})
        elif prop_type == "array":
            items_def = prop_def.get("items", {})
            # Skip arrays whose items are calculated (e.g. "path")
            if items_def.get("calculated"):
                continue
            result.add(full_path)
            if items_def.get("type") == "object" and not (
                items_def.get("calculated") or items_def.get("internal")
            ):
                nested = _collect_model_properties(items_def, prefix=full_path + "[]")
                result.update(nested)
        else:
            result.add(full_path)
    return result
