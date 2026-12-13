# Generated/modified by AI RooCode 3.51.1, used model google/claude-sonnet-4-6
"""Rule-collection helpers: scanning lifecycle hooks across entity and workflow models."""

from __future__ import annotations

from typing import Any

from _types import EntityRule
from _meta_io import _load_metadata

_LIFECYCLE_HOOKS: tuple[str, ...] = ("init", "input", "save", "read")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_entity_rules(meta_dir: str, entity_name: str) -> list[EntityRule]:
    """Return all rules defined in the entity metadata across all lifecycle hooks.

    Scans ``entityModel``, nested property models, workflow-level models, and
    per-state/per-action models for ``init``, ``input``, ``save``, ``read`` hooks.

    Parameters
    ----------
    meta_dir:
        Path to the metadata directory (e.g. ``"gkov3/meta"``).
    entity_name:
        Name of the entity (e.g. ``"task"``, ``"absence"``).

    Returns
    -------
    list[EntityRule]
        Sorted by ``(context_path, hook, name)``.
    """
    metadata = _load_metadata(meta_dir, entity_name)
    out: list[EntityRule] = []

    _collect_rules_from_model(metadata.get("entityModel", {}), "entityModel", out)

    for wf_name, workflow in metadata.get("workflowModels", {}).items():
        wf_prefix = f"workflowModels.{wf_name}"
        start_rules = workflow.get("start", {}).get("rules", {})
        if start_rules:
            _extract_rules(start_rules, f"{wf_prefix}.start", "input", out)
        _collect_rules_from_model(workflow.get("model", {}), f"{wf_prefix}.model", out)
        for state_name, state_def in workflow.get("states", {}).items():
            for action_name, action_def in state_def.get("actions", {}).items():
                action_prefix = f"{wf_prefix}.states.{state_name}.actions.{action_name}.model"
                _collect_rules_from_model(action_def.get("model", {}), action_prefix, out)

    return sorted(out, key=lambda r: (r.context_path, r.hook, r.name))


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _extract_rules(
    rules: dict[str, Any],
    context_path: str,
    hook: str,
    out: list[EntityRule],
) -> None:
    """Append :class:`EntityRule` entries from a ``rules`` dict to *out*."""
    for rule_name, rule_def in rules.items():
        out.append(EntityRule(
            name=rule_name,
            description=rule_def.get("description"),
            implemented_in_class=rule_def.get("implementedInClass"),
            hook=hook,
            context_path=context_path,
        ))


def _collect_rules_from_model(
    model: dict[str, Any],
    model_prefix: str,
    out: list[EntityRule],
) -> None:
    """Collect rules from all lifecycle hooks of *model* and its nested properties."""
    if not model:
        return
    for hook in _LIFECYCLE_HOOKS:
        hook_def = model.get(hook, {})
        rules = hook_def.get("rules", {}) if isinstance(hook_def, dict) else {}
        if rules:
            _extract_rules(rules, f"{model_prefix}.{hook}", hook, out)
    _collect_rules_from_properties(model.get("properties", {}), model_prefix, out)


def _collect_rules_from_properties(
    properties: dict[str, Any],
    parent_prefix: str,
    out: list[EntityRule],
) -> None:
    """Recursively scan *properties* for lifecycle hooks containing rules."""
    for prop_name, prop_def in properties.items():
        if not isinstance(prop_def, dict):
            continue
        prop_prefix = f"{parent_prefix}.properties.{prop_name}"
        prop_type = prop_def.get("type", "")

        for hook in _LIFECYCLE_HOOKS:
            hook_def = prop_def.get(hook, {})
            rules = hook_def.get("rules", {}) if isinstance(hook_def, dict) else {}
            if rules:
                _extract_rules(rules, f"{prop_prefix}.{hook}", hook, out)

        if prop_type == "object":
            _collect_rules_from_properties(prop_def.get("properties", {}), prop_prefix, out)
        elif prop_type == "array":
            items_def = prop_def.get("items", {})
            if isinstance(items_def, dict):
                items_prefix = prop_prefix + "[]"
                for hook in _LIFECYCLE_HOOKS:
                    hook_def = items_def.get(hook, {})
                    rules = hook_def.get("rules", {}) if isinstance(hook_def, dict) else {}
                    if rules:
                        _extract_rules(rules, f"{items_prefix}.{hook}", hook, out)
                if items_def.get("type") == "object":
                    _collect_rules_from_properties(
                        items_def.get("properties", {}), items_prefix, out
                    )
