# Generated/modified by AI RooCode 3.52.0, used model google/claude-sonnet-4-6
"""Workflow and permission helpers: actualizable properties and state/action paths."""

from __future__ import annotations

import json
import os
from collections import deque
from typing import Any

from _types import ActionStep
from _meta_io import _load_metadata
from _properties import _walk_properties


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_create_roles(
    meta_dir: str,
    entity_name: str,
) -> list[str]:
    """Return roles that can create the entity.

    First checks workflowModels.<wf>.start.roles from the first workflow model.
    If empty, falls back to controller.roles.write.

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory.
    entity_name:
        Name of the entity (e.g. ``"task"``).

    Returns
    -------
    list[str]
        Sorted list of roles that can create the entity.
    """
    metadata = _load_metadata(meta_dir, entity_name)

    # First try: workflowModels.<wf>.start.roles
    create_roles: list[str] = []
    for _wf_name, workflow in metadata.get("workflowModels", {}).items():
        create_roles = workflow.get("start", {}).get("roles", [])
        if create_roles:
            break  # use the first workflow model with roles

    # Fallback: controller.roles.write
    if not create_roles:
        create_roles = _get_controller_write_roles(metadata)

    return sorted(create_roles) if create_roles else []


def get_creatable_properties(
    meta_dir: str,
    entity_name: str,
    role: str,
    include_dms_id: bool = True,
) -> list[str]:
    """Return properties that can be filled when creating (starting) an entity.

    The GDF3 ``workflowModels.<wf>.start`` block defines creation permissions.
    All non-calculated, non-internal, non-framework, non-generated, non-json
    properties from ``entityModel`` form the candidate set.

    Permission resolution (GDF3 ``start.permissions.write``):
    - Entries with ``deny: true`` → DENY those properties for the listed roles
      (or for ALL roles when ``roles`` is absent).
    - Entries with ``deny: false`` (or absent) on ``start`` are not used for
      creation — the start action only uses deny entries to restrict the full
      candidate set.

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory.
    entity_name:
        Name of the entity (e.g. ``"task"``).
    role:
        Role name (e.g. ``"SS_PMO"``, ``"@projectMember"``).
    include_dms_id:
        When ``True``, include the ``dmsId`` property if present. Defaults to ``True``.

    Returns
    -------
    list[str]
        Sorted list of property paths the role may fill on create.
    """
    metadata = _load_metadata(meta_dir, entity_name)

    # Find the first workflow model's start block (entities typically have one)
    start_def: dict[str, Any] = {}
    for _wf_name, workflow in metadata.get("workflowModels", {}).items():
        start_def = workflow.get("start", {})
        break  # use the first workflow model

    # All client-visible entityModel properties are the base candidate set
    required_props: list[str] = []
    optional_props: list[str] = []
    _walk_properties(
        node=metadata.get("entityModel", {}),
        prefix="",
        required_out=required_props,
        optional_out=optional_props,
        include_calculated=False,
        include_internal=False,
        include_framework=False,
        include_dms_id=include_dms_id,
        parent_required=True,
    )
    candidate: set[str] = set(required_props) | set(optional_props)

    # Apply start permissions: subtract denied properties for this role
    write_permissions: list[dict[str, Any]] = start_def.get("permissions", {}).get(
        "write", []
    )
    deny_entries = [e for e in write_permissions if e.get("deny", False)]

    denied: set[str] = {
        prop
        for entry in deny_entries
        # deny applies when: no roles restriction (global deny) OR role is listed
        if (not entry.get("roles") or role in entry.get("roles", []))
        for prop in entry.get("properties", [])
    }

    return sorted(candidate - denied)


def get_actualizable_properties(
    meta_dir: str,
    entity_name: str,
    state: str,
    action: str,
    role: str,
    include_dms_id: bool = True,
) -> list[str]:
    """Return properties that can be written in *action* from *state* by *role*.

    GDF3 permission resolution for ``permissions.write`` entries:

    1. **Globally denied** (``deny: true``, no ``roles`` field): these
       properties are denied for ALL roles unconditionally.
    2. **Role-restricted allows** (``deny: false`` or absent, with explicit
       ``roles[]``): these entries grant write access to specific properties
       ONLY to the listed roles.  Any role NOT listed in any allow entry for a
       given property is **implicitly denied** that property.
    3. **Unrestricted properties**: properties that do NOT appear in any
       role-restricted allow entry are writable by any role that passes the
       top-level ``action.roles`` check.

    Algorithm:
    - Start with all non-calculated, non-internal, non-framework, non-generated,
      non-json entity properties (from ``entityModel``).
    - Subtract globally denied properties.
    - Collect all "role-gated" properties (those appearing in any allow entry
      with explicit roles).
    - For role-gated properties: keep only those where the given role appears
      in at least one allow entry.
    - Subtract role-specific deny entries (``deny: true`` with explicit roles).

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory.
    entity_name:
        Name of the entity (e.g. ``"task"``).
    state:
        Workflow state name (e.g. ``"inProgress"``).
    action:
        Workflow action name (e.g. ``"update"``).
    role:
        Role or dynamic-token name (e.g. ``"SS_PMO"``, ``"@solver"``).
    include_dms_id:
        When ``True``, include properties with ``dmsId`` flag set. Defaults to ``True``.

    Returns
    -------
    list[str]
        Sorted list of property paths the role may write.
    """
    metadata = _load_metadata(meta_dir, entity_name)
    action_def = _find_action(metadata, state, action)
    if action_def is None:
        return []

    # If the action has no permissions block at all, it writes nothing.
    # Only actions that explicitly define permissions.write can grant write access.
    if "permissions" not in action_def:
        return []

    write_permissions: list[dict[str, Any]] = action_def.get("permissions", {}).get(
        "write", []
    )

    # Globally denied: deny=True entries with no roles restriction
    global_denied: set[str] = {
        prop
        for entry in write_permissions
        if entry.get("deny", False) and not entry.get("roles")
        for prop in entry.get("properties", [])
    }

    # Role-restricted allows: deny=False entries with explicit roles list
    restricted_allow_entries = [
        e for e in write_permissions if not e.get("deny", False) and e.get("roles")
    ]

    # All properties that appear in any restricted allow entry (role-gated props)
    restricted_props: set[str] = {
        prop
        for entry in restricted_allow_entries
        for prop in entry.get("properties", [])
    }

    # Restricted props this role IS explicitly allowed to write
    role_allowed_restricted: set[str] = {
        prop
        for entry in restricted_allow_entries
        if role in entry.get("roles", [])
        for prop in entry.get("properties", [])
    }

    # Restricted props this role is NOT in any allow list for → implicitly denied
    role_denied_restricted: set[str] = restricted_props - role_allowed_restricted

    # Role-specific deny entries (deny=True with explicit roles)
    role_specific_denied: set[str] = {
        prop
        for entry in write_permissions
        if entry.get("deny", False)
        and entry.get("roles")
        and role in entry.get("roles", [])
        for prop in entry.get("properties", [])
    }

    all_denied = global_denied | role_denied_restricted | role_specific_denied

    # Base: all client-visible entity properties
    required_props: list[str] = []
    optional_props: list[str] = []
    _walk_properties(
        node=metadata.get("entityModel", {}),
        prefix="",
        required_out=required_props,
        optional_out=optional_props,
        include_calculated=False,
        include_internal=False,
        include_framework=False,
        include_dms_id=include_dms_id,
        parent_required=True,
    )
    all_props: set[str] = set(required_props) | set(optional_props)

    return sorted(all_props - all_denied)


def _get_controller_write_roles(
    metadata: dict[str, Any],
) -> list[str]:
    """Extract roles with write permission from controller metadata.

    Reads ``controller.roles.write`` from the entity metadata and returns
    the list of roles that have write permission at the controller level.

    Parameters
    ----------
    metadata:
        The loaded entity metadata dictionary.

    Returns
    -------
    list[str]
        List of roles with write permission in the controller,
        or empty list if no controller write roles are defined.
    """
    controller = metadata.get("controller", {})
    roles = controller.get("roles", {}).get("write", [])

    return sorted(roles) if roles else []


def _make_action_step(
    meta_dir: str,
    entity_name: str,
    state: str,
    action: str,
    roles: list[str],
    entity_required: set[str],
    creatable_by_role: dict[str, set[str]],
    metadata: dict[str, Any] | None = None,
    include_dms_id: bool = True,
) -> ActionStep:
    """Build an enriched :class:`ActionStep` for *action* in *state*.

    Computes per-role writable properties using the GDF3 permission algorithm,
    then subtracts the properties already settable on create so that
    ``writable_by_role`` only contains properties that can be **changed later**
    in the workflow (not already covered by the create payload).

    If ``roles`` is empty, falls back to using roles derived from controller
    write permissions (if available).

    ``required_properties`` is the intersection of entity-level required
    properties with the union of all roles' (post-subtraction) writable sets.

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory.
    entity_name:
        Entity name (e.g. ``"task"``).
    state:
        Workflow state name (e.g. ``"inProgress"``).
    action:
        Action name (e.g. ``"update"``).
    roles:
        Roles allowed to execute this action. If empty, will attempt to use
        roles from controller write permissions.
    entity_required:
        Set of entity-level required property paths (from ``entityModel``).
    creatable_by_role:
        Mapping of role → set of properties settable on create (from
        ``get_creatable_properties``).  Properties in this set are subtracted
        from the action's writable set so only "new" properties are shown.
    metadata:
        Optional pre-loaded entity metadata. If not provided, will be loaded
        from meta_dir.
    include_dms_id:
        When ``True``, include properties with ``dmsId`` flag set. Defaults to ``True``.
    """
    # If roles are empty, try to use controller write permissions
    effective_roles = list(roles)
    if not effective_roles and metadata:
        controller_roles = _get_controller_write_roles(metadata)
        if controller_roles:
            effective_roles = controller_roles

    writable_by_role: dict[str, list[str]] = {}
    all_writable: set[str] = set()
    for role in effective_roles:
        try:
            props = get_actualizable_properties(
                meta_dir, entity_name, state, action, role, include_dms_id
            )
        except Exception:
            props = []
        # Subtract properties already settable on create for this role
        creatable = creatable_by_role.get(role, set())
        new_props = sorted(set(props) - creatable)
        writable_by_role[role] = new_props
        all_writable.update(new_props)

    required_properties = sorted(entity_required & all_writable)
    return ActionStep(
        action=action,
        roles=effective_roles,
        required_properties=required_properties,
        writable_by_role=writable_by_role,
    )


def get_workflow_states_actions_with_roles(
    meta_dir: str,
    entity_name: str,
    include_dms_id: bool = True,
) -> dict[str, list[list[ActionStep]]]:
    """Return a dict mapping every workflow state to the list of action-paths
    that collectively cover every transition edge, with self-loop actions
    appended to the paths that reach each state.

    Each step in a path is an :class:`ActionStep` NamedTuple carrying:
    - ``action``: action name
    - ``roles``: roles allowed to execute the action
    - ``required_properties``: entity required props writable in this action
    - ``writable_by_role``: per-role mapping of writable property paths

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory.
    entity_name:
        Name of the entity (e.g. ``"task"``).
    include_dms_id:
        When ``True``, include properties with ``dmsId`` flag set. Defaults to ``True``.

    Algorithm:
    1. Separate edges into **real transitions** (src != tgt) and
        **self-loops** (src == tgt).
    2. For every real transition ``(src, action) → tgt`` where ``src`` is
        reachable, emit one path:
            path_to_state[src] + [ActionStep(...)]
    3. For every self-loop action on state ``s``, append it to **every**
        path that reaches ``s`` via a real transition.  This avoids emitting
        a separate path just for the self-loop while still covering it.
    4. States with no incoming real transitions (e.g. the initial state when
        it has only self-loops) get ``[[]]``.

    Returns
    -------
    dict[str, list[list[ActionStep]]]
        Mapping of state name → list of action-paths.
        Returns an empty dict if the entity has no workflow models.
    """
    json_path = os.path.join(meta_dir, f"{entity_name}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        entity_data = json.load(fh)

    workflow_models: dict = entity_data.get("workflowModels", {})
    if not workflow_models:
        return {}

    # Pre-compute entity-level required properties (used for all action steps)
    required_props_list: list[str] = []
    _walk_properties(
        node=entity_data.get("entityModel", {}),
        prefix="",
        required_out=required_props_list,
        optional_out=[],
        include_calculated=False,
        include_internal=False,
        include_framework=False,
        include_dms_id=include_dms_id,
        parent_required=True,
    )
    entity_required: set[str] = set(required_props_list)

    combined: dict[str, list[list[ActionStep]]] = {}

    for _wf_name, workflow in workflow_models.items():
        states: dict = workflow.get("states", {})
        initial_state: str = workflow.get("start", {}).get("state", "")

        # roles_lookup[(src_state, action_name)] → list of roles
        roles_lookup: dict[tuple[str, str], list[str]] = {
            (src, act): adef.get("roles", [])
            for src, sdef in states.items()
            for act, adef in sdef.get("actions", {}).items()
        }

        # Pre-compute creatable properties per role (properties settable on create).
        # Collect all unique roles across all actions so we can build the cache once.
        all_roles: set[str] = {
            role for roles in roles_lookup.values() for role in roles
        }
        # Also include start roles
        start_roles = workflow.get("start", {}).get("roles", [])
        for role in start_roles:
            all_roles.add(role)

        # If start roles are empty, fall back to controller write roles
        if not start_roles:
            controller_roles = _get_controller_write_roles(entity_data)
            for role in controller_roles:
                all_roles.add(role)

        creatable_by_role: dict[str, set[str]] = {}
        for role in all_roles:
            try:
                creatable_by_role[role] = set(
                    get_creatable_properties(
                        meta_dir, entity_name, role, include_dms_id
                    )
                )
            except Exception:
                creatable_by_role[role] = set()

        # Cache enriched ActionStep objects to avoid recomputing for the same
        # (state, action) pair (BFS may visit the same edge multiple times).
        step_cache: dict[tuple[str, str], ActionStep] = {}

        def _get_step(src_state: str, act_name: str) -> ActionStep:
            key = (src_state, act_name)
            if key not in step_cache:
                roles = roles_lookup.get(key, [])
                step_cache[key] = _make_action_step(
                    meta_dir,
                    entity_name,
                    src_state,
                    act_name,
                    roles,
                    entity_required,
                    creatable_by_role,
                    entity_data,
                    include_dms_id,
                )
            return step_cache[key]

        # Separate real transitions from self-loops
        real_edges: list[tuple[str, str, str]] = []
        self_loop_steps: dict[str, list[ActionStep]] = {s: [] for s in states}

        for src, sdef in states.items():
            for act, adef in sdef.get("actions", {}).items():
                tgt = adef.get("state") or src
                if tgt not in states:
                    continue
                if tgt == src:
                    # self-loop: only include if the action has at least one
                    # new property to fill (not already covered by create).
                    # Self-loops with no new writable properties are skipped —
                    # they add no value to the construction test.
                    step = _get_step(src, act)
                    if any(props for props in step.writable_by_role.values()):
                        self_loop_steps[src].append(step)
                else:
                    real_edges.append((src, act, tgt))

        # Build adjacency list for BFS (real transitions only, to avoid
        # infinite loops on self-loops)
        adjacency: dict[str, list[tuple[str, str]]] = {s: [] for s in states}
        for src, act, tgt in real_edges:
            adjacency[src].append((act, tgt))

        # BFS: find the shortest real-transition path to every reachable state.
        path_to_state: dict[str, list[ActionStep]] = {}
        if initial_state in states:
            path_to_state[initial_state] = []
            queue: deque[str] = deque([initial_state])
            while queue:
                current = queue.popleft()
                for act, tgt in adjacency[current]:
                    if tgt not in path_to_state:
                        step = _get_step(current, act)
                        path_to_state[tgt] = path_to_state[current] + [step]
                        queue.append(tgt)

        # For every real edge (src, act, tgt) where src is reachable, emit:
        #   path_to_state[src] + [ActionStep] + self_loop_steps[tgt]
        # The self-loop steps are appended so each path exercises the self-loop
        # actions of the target state without generating a separate entry.
        result: dict[str, list[list[ActionStep]]] = {}
        for src, act, tgt in real_edges:
            if src not in path_to_state:
                continue
            step = _get_step(src, act)
            path: list[ActionStep] = path_to_state[src] + [step] + self_loop_steps[tgt]
            result.setdefault(tgt, []).append(path)

        # States with no incoming real transitions get [[]] (already there).
        for state_name in states:
            if state_name not in result:
                result[state_name] = [[]]

        combined.update(result)

    return combined


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _find_action(
    metadata: dict[str, Any],
    state: str,
    action: str,
) -> dict[str, Any] | None:
    """Locate the action definition inside any workflow model of *metadata*."""
    for _wf_name, workflow in metadata.get("workflowModels", {}).items():
        state_def = workflow.get("states", {}).get(state)
        if state_def is None:
            continue
        action_def = state_def.get("actions", {}).get(action)
        if action_def is not None:
            return action_def
    return None
