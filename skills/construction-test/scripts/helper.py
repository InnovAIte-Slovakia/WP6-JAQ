# Generated/modified by AI RooCode 3.52.0, used model google/claude-sonnet-4-6

"""
Utility functions for querying GDF3 entity metadata.

This module is a thin re-export facade.  The actual implementations live in
focused sub-modules:

  _types.py      – shared data types (EntityRule, EntityProperties, RefProperty, ActionStep)
  _meta_io.py    – JSON loading and controller.baseUrl lookup
  _properties.py – property walkers (get_entity_properties, get_ref_properties)
  _rules.py      – lifecycle-hook rule collectors (get_entity_rules)
  _workflow.py   – workflow/permission helpers (get_creatable_properties,
                   get_actualizable_properties,
                   get_workflow_states_actions_with_roles)

Public API (unchanged – backward-compatible with skill.py):

  get_entity_properties()               – required / optional property paths
  get_ref_properties()                  – ref-typed (foreign-key) property paths
  get_entity_base_url()                 – controller.baseUrl from metadata
  get_entity_rules()                    – all lifecycle-hook rules
  get_creatable_properties()            – fillable properties for a role on entity create (start)
  get_actualizable_properties()         – writable properties for a role/action/state
  get_workflow_states_actions_with_roles() – minimal action-paths per workflow state

Permission resolution logic (GDF3):
  - permissions.write entries without deny → ALLOW for listed roles/properties.
  - permissions.write entries with deny: true → DENY for listed roles/properties.
  - When no allow entries exist, all action-model properties are implicitly allowed.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Bootstrap: ensure this directory is on sys.path so that the private
# sub-modules (_types, _meta_io, …) can be imported with plain absolute names
# regardless of how this file is loaded (as a package or via importlib.util).
# ---------------------------------------------------------------------------
import sys as _sys
import pathlib as _pathlib

_HERE = str(_pathlib.Path(__file__).parent.resolve())
if _HERE not in _sys.path:
    _sys.path.insert(0, _HERE)

# ---------------------------------------------------------------------------
# Re-exports – import sub-modules by absolute name (works after sys.path fix)
# ---------------------------------------------------------------------------
from _types import EntityRule, EntityProperties, RefProperty, ActionStep  # noqa: E402
from _meta_io import get_entity_base_url  # noqa: E402
from _properties import (  # noqa: E402
    get_entity_properties,
    get_ref_properties,
)
from _rules import (  # noqa: E402
    get_entity_rules,
)
from _workflow import (  # noqa: E402
    get_creatable_properties,
    get_actualizable_properties,
    get_workflow_states_actions_with_roles,
    get_create_roles,
)

__all__ = [
    # types
    "EntityRule",
    "EntityProperties",
    "RefProperty",
    "ActionStep",
    # public functions
    "get_entity_base_url",
    "get_entity_properties",
    "get_ref_properties",
    "get_entity_rules",
    "get_creatable_properties",
    "get_actualizable_properties",
    "get_workflow_states_actions_with_roles",
    "get_create_roles",
]


# ---------------------------------------------------------------------------
# Quick smoke-test  (run directly: python helper.py <meta_dir> <entity_name>)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys
    import json as _json

    if len(sys.argv) < 3:
        print("Usage: python helper.py <meta_dir> <entity_name>")
        sys.exit(1)

    _meta_dir = sys.argv[1]
    _entity_name = sys.argv[2]

    # ------------------------------------------------------------------
    # Roles that can CREATE the entity + their creatable properties
    # ------------------------------------------------------------------
    print("=" * 70)
    print("Entity CREATE: roles and available properties")
    print("=" * 70)

    # Load metadata to extract start.roles from the first workflow model
    _json_path = __import__("os").path.join(_meta_dir, f"{_entity_name}.json")
    with open(_json_path, "r", encoding="utf-8") as _fh:
        _meta = _json.load(_fh)

    _create_roles: list[str] = []
    for _wf_name, _wf in _meta.get("workflowModels", {}).items():
        _create_roles = _wf.get("start", {}).get("roles", [])
        break  # use the first workflow model

    # If start.roles are empty, fall back to controller write roles
    if not _create_roles:
        _controller = _meta.get("controller", {})
        _create_roles = _controller.get("roles", {}).get("write", [])

    if _create_roles:
        print(f"Roles allowed to create ({len(_create_roles)}): {_create_roles}")
        print()
        for _rl in _create_roles:
            _props = get_creatable_properties(_meta_dir, _entity_name, _rl)
            print(f"  role={_rl!r}")
            if _props:
                for _p in _props:
                    print(f"    {_p}")
            else:
                print("    (no properties)")
            print()
    else:
        print("  No start.roles defined and no controller.roles.write (entity may not use a workflow model).")
        print()

    print("=" * 70)
    print("get_creatable_properties examples")
    print("=" * 70)
    for rl in ["SS_PMO", "@projectMember", "ADMIN"]:
        props = get_creatable_properties(_meta_dir, _entity_name, rl)
        print(f"role={rl!r:20s}  → {props}")

    print()
    print("=" * 70)
    print("get_actualizable_properties examples")
    print("=" * 70)
    for st, act, rl in [
        ("approved", "update", "@solver"),
        ("approved", "update", "SS_PMO"),
        ("approved", "update", "@approver"),
        ("canceled", "restartWork", "@projectAdmin"),
    ]:
        props = get_actualizable_properties(_meta_dir, _entity_name, st, act, rl)
        print(f"state={st!r:12s}  action={act!r:14s}  role={rl!r:16s}  → {props}")

    print()
    print("=" * 70)
    print("get_entity_properties (entityModel, skip calculated/internal/framework), include internal")
    print("=" * 70)
    ep = get_entity_properties(_meta_dir, _entity_name)
    print(f"Required ({len(ep.required)}):")
    for p in ep.required:
        print(f"  [R] {p}")
    print(f"Optional ({len(ep.optional)}):")
    for p in ep.optional:
        print(f"  [ ] {p}")

    print()
    print("=" * 70)
    print("get_ref_properties (entityModel, skip calculated/internal/framework)")
    print("=" * 70)
    refs = get_ref_properties(_meta_dir, _entity_name)
    print(f"Ref properties ({len(refs)}):")
    for r in refs:
        req_marker = "[R]" if r.required else "[ ]"
        print(f"  {req_marker} {r.path:40s}  entity={r.entity!r:30s}  repo={r.repository!r}")

    print()
    print("=" * 70)
    print("get_entity_base_url")
    print("=" * 70)
    print(f"  baseUrl = {get_entity_base_url(_meta_dir, _entity_name)!r}")

    print()
    print("=" * 70)
    print("get_workflow_states_actions_with_roles")
    print("=" * 70)
    print(get_workflow_states_actions_with_roles(_meta_dir, _entity_name))

    print()
    print("=" * 70)
    print("get_entity_rules")
    print("=" * 70)
    entity_rules = get_entity_rules(_meta_dir, _entity_name)
    print(f"Rules ({len(entity_rules)}):")
    for r in entity_rules:
        print(f"  [{r.hook:5s}] {r.context_path:60s}  {r.name}")
        if r.description:
            print(f"           description: {r.description}")
        if r.implemented_in_class:
            print(f"           class:       {r.implemented_in_class}")
    print("=" * 70)
