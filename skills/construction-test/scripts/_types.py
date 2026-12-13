# Generated/modified by AI RooCode 3.51.1, used model google/claude-sonnet-4-6
"""Public data types shared across construction-test helper modules."""

from __future__ import annotations

from typing import NamedTuple

# ---------------------------------------------------------------------------
# Public data types
# ---------------------------------------------------------------------------

class EntityRule(NamedTuple):
    """A single rule discovered in an entity's metadata.

    Attributes
    ----------
    name:
        The rule name as declared in the metadata (e.g. ``"calculatePath"``).
    description:
        Human-readable description of what the rule does.  May be ``None``
        when the metadata omits the ``description`` key.
    implemented_in_class:
        Fully-qualified Java/Groovy class name that implements the rule.
        May be ``None`` when the metadata omits the ``implementedInClass`` key.
    hook:
        Lifecycle hook: one of ``"init"``, ``"input"``, ``"save"``, ``"read"``.
    context_path:
        Dot-notation path describing where in the metadata the rule was found.
    """
    name: str
    description: str | None
    implemented_in_class: str | None
    hook: str
    context_path: str


class EntityProperties(NamedTuple):
    """Container returned by :func:`get_entity_properties`.

    Attributes
    ----------
    required:
        Sorted list of dot-notation property paths marked ``required: true``.
    optional:
        Sorted list of dot-notation property paths that are *not* required.
    """
    required: list[str]
    optional: list[str]


class RefProperty(NamedTuple):
    """A single ref-typed property discovered in an entity model.

    Attributes
    ----------
    path:
        Dot-notation path of the property (e.g. ``"solver"``, ``"note.attachments[].docType"``).
    entity:
        Name of the referenced entity (e.g. ``"userInfo"``).  May be ``None``.
    repository:
        Repository name for ID lookups (e.g. ``"userInfoRepository"``).  May be ``None``.
    required:
        ``True`` when the property and all its ancestors are marked required.
    """
    path: str
    entity: str | None
    repository: str | None
    required: bool


class BooleanProperty(NamedTuple):
    """A single boolean-typed property discovered in an entity model.

    Attributes
    ----------
    path:
        Dot-notation path of the property (e.g. ``"isActive"``, ``"isLocked"``).
    required:
        ``True`` when the property and all its ancestors are marked required.
    """
    path: str
    required: bool


class DateProperty(NamedTuple):
    """A single date/time-typed property discovered in an entity model.

    Attributes
    ----------
    path:
        Dot-notation path of the property (e.g. ``"startDate"``, ``"created.date"``).
    required:
        ``True`` when the property and all its ancestors are marked required.
    type:
        The raw metadata type — one of ``"date"``, ``"datetime"`` or ``"time"``.
        Maps to the ``java.time`` value type used in the generated test body:
        ``"date"`` → ``LocalDate``, ``"datetime"`` → ``LocalDateTime``, ``"time"`` → ``LocalTime``.
    """
    path: str
    required: bool
    type: str


class ActionStep(NamedTuple):
    """One step in a workflow action-path.

    Attributes
    ----------
    action:
        The action name (e.g. ``"update"``, ``"approve"``).
    roles:
        Roles that are allowed to execute this action (from ``action.roles``).
    required_properties:
        Entity-level required properties that are also writable in this action
        (intersection of entity ``required`` props and the union of all roles'
        writable sets).  These MUST appear in the request payload.
    writable_by_role:
        Mapping of role → sorted list of property paths that role may write in
        this action.  Computed via the GDF3 permission algorithm.
    """
    action: str
    roles: list[str]
    required_properties: list[str]
    writable_by_role: dict[str, list[str]]
