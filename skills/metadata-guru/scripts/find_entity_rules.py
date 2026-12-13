#!/usr/bin/env python3
"""
Find all rules defined for a GDF3 entity.

This script extracts every rule hook (init, input, save, read) defined at:
- Entity-model level
- Workflow start level
- Workflow model level
- Workflow action model level
- Property level (including nested objects and array items)

Each result includes the context path, hook name, rule name, description, and implementing Java class.

Generated/modified by AI RooCode, used model google/claude-haiku-4-5
"""

import json
import sys
from pathlib import Path


def find_entity_rules(entity_name, metadata_folder="gkov3/meta/metadataExport"):
    """
    Find all rules for a given entity.
    
    Args:
        entity_name: Name of the entity (e.g., 'project', 'task')
        metadata_folder: Path to the metadata folder containing entity JSON files
    
    Returns:
        List of rule dictionaries with contextPath, hook, name, description, implementedInClass
    """
    metadata_path = Path(metadata_folder) / f"{entity_name}.json"
    
    if not metadata_path.exists():
        raise FileNotFoundError(f"Metadata file not found: {metadata_path}")
    
    with open(metadata_path) as f:
        data = json.load(f)
    
    HOOKS = ['init', 'input', 'save', 'read']
    results = []
    
    def extract_rules(obj, ctx):
        """Extract rules from an object at a given context path."""
        for hook in HOOKS:
            for name, rdef in obj.get(hook, {}).get('rules', {}).items():
                results.append({
                    'contextPath': f"{ctx}.{hook}",
                    'hook': hook,
                    'name': name,
                    'description': rdef.get('description', '-'),
                    'implementedInClass': rdef.get('implementedInClass', '-')
                })
    
    def collect_prop_rules(obj, prefix):
        """Recursively collect rules from properties."""
        for pname, pdef in obj.get('properties', {}).items():
            pprefix = f"{prefix}.properties.{pname}"
            extract_rules(pdef, pprefix)
            if pdef.get('type') == 'object':
                collect_prop_rules(pdef, pprefix)
            elif pdef.get('type') == 'array':
                items = pdef.get('items', {})
                iprefix = f"{pprefix}[]"
                extract_rules(items, iprefix)
                if items.get('type') == 'object':
                    collect_prop_rules(items, iprefix)
    
    def collect_model_rules(obj, prefix):
        """Collect rules from a model object."""
        extract_rules(obj, prefix)
        collect_prop_rules(obj, prefix)
    
    # entityModel
    collect_model_rules(data.get('entityModel', {}), 'entityModel')
    
    # workflowModels
    for wf, wfdef in data.get('workflowModels', {}).items():
        wfpfx = f"workflowModels.{wf}"
        # workflow start rules
        for name, rdef in wfdef.get('start', {}).get('rules', {}).items():
            results.append({
                'contextPath': f"{wfpfx}.start",
                'hook': 'input',
                'name': name,
                'description': rdef.get('description', '-'),
                'implementedInClass': rdef.get('implementedInClass', '-')
            })
        # workflow model rules (shared across all states)
        collect_model_rules(wfdef.get('model', {}), f"{wfpfx}.model")
        # per-state action model rules
        for state, sdef in wfdef.get('states', {}).items():
            for action, adef in sdef.get('actions', {}).items():
                amodel = adef.get('model')
                if amodel:
                    collect_model_rules(amodel, f"{wfpfx}.states.{state}.actions.{action}.model")
    
    results.sort(key=lambda r: (r['contextPath'], r['hook'], r['name']))
    return results


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python3 find_entity_rules.py <entity_name> [metadata_folder]")
        print("Example: python3 find_entity_rules.py project")
        sys.exit(1)
    
    entity_name = sys.argv[1]
    metadata_folder = sys.argv[2] if len(sys.argv) > 2 else "gkov3/meta/metadataExport"
    
    try:
        results = find_entity_rules(entity_name, metadata_folder)
        
        print(f"\n=== {entity_name.upper()} ENTITY RULES ===\n")
        for i, r in enumerate(results, 1):
            print(f"{i}. {r['name']}")
            print(f"   Context: {r['contextPath']}")
            print(f"   Hook: {r['hook']}")
            print(f"   Class: {r['implementedInClass']}")
            print(f"   Description: {r['description']}\n")
        
        print(f"--- TOTAL: {len(results)} rule occurrences ---")
    
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
