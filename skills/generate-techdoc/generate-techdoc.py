#!/usr/bin/env python3
"""
Complete Technical Documentation Generator

Generated/modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash

This script generates complete technical documentation from metadata JSON files,
including PlantUML class diagrams, Mermaid workflow diagrams, and comprehensive
markdown tables.

This is a complete replacement for the original Java-based techdoc generator.

Usage:
    python generate-techdoc.py <metadata_json_file> <output_directory> <kroki_server>

Example:
    python generate-techdoc.py myapp/meta/metadataExport/docPackage.json \\
           myapp/meta/techDoc/techDoc/docs/Doc/Doc-Package \\
           <kroki_server>

where <kroki_server> is the URL of the Kroki server (from the Skill Settings
table in AGENTS.md, or the KROKI_SERVER environment variable).
"""

import json
import sys
import os
import base64
import re
import zlib
import requests
from pathlib import Path
from typing import Dict, List, Any, Optional, Set

# Markdown heading prefix of the per-state "Property Permissions by Action" sub-section.
# "###" = one level below the "## <state> state" heading (sibling of "### Action Functions").
PERMISSIONS_HEADING = "###"

AI_MARKING = ("Generated/modified by AI Kilo Code 7.4.22-gratex-016, "
              "used model gti-litellm/deepseek-v4-flash")


class TechDocGenerator:
    """Generates complete technical documentation from metadata JSON files."""

    def __init__(self, metadata_path: str, output_dir: str, kroki_server: str):
        self.metadata_path = Path(metadata_path)
        self.output_dir = Path(output_dir)
        self.kroki_server = kroki_server.rstrip('/')
        self.metadata = self._load_metadata()
        self.entity_name = self.metadata_path.stem
        
        # Create diagrams directory (sibling to mkdocs/docs)
        # If output_dir is .../mkdocs/docs/Module/entity, diagrams go to .../diagrams/Module/entity
        docs_root = self.output_dir
        while docs_root.name != 'docs' and docs_root.parent != docs_root:
            docs_root = docs_root.parent
        if docs_root.name == 'docs':
            mkdocs_root = docs_root.parent
            self.diagrams_dir = mkdocs_root.parent / 'diagrams' / self.output_dir.relative_to(docs_root)
        else:
            # Fallback if not in standard structure
            self.diagrams_dir = self.output_dir / 'diagrams'
        
    def _load_metadata(self) -> Dict:
        """Load metadata from JSON file."""
        with open(self.metadata_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _format_field_name(self, name: str) -> str:
        """Format field name with proper capitalization from camelCase."""
        import re
        # Insert space before capital letters (camelCase to words)
        spaced = re.sub(r'([a-z])([A-Z])', r'\1 \2', name)
        # Replace underscores with spaces
        spaced = spaced.replace('_', ' ')
        # Capitalize each word
        return ' '.join(word.capitalize() for word in spaced.split())
    
    def _to_camel_case(self, name: str) -> str:
        """Convert to camelCase for PlantUML."""
        return name[0].lower() + name[1:] if name else name
    
    def _get_plantuml_type(self, prop: Dict) -> str:
        """Get PlantUML type string for a property."""
        prop_type = prop.get('type', 'unknown')
        
        # Handle references
        if 'ref' in prop:
            ref_entity = prop['ref'].get('entity', '')
            max_len = prop.get('maxLength', 512)
            return f"String<Ref<{ref_entity}>> [{max_len}]"
        
        # Handle arrays
        if prop_type == 'array':
            items = prop.get('items', {})
            item_type = items.get('className', items.get('type', 'Object'))
            # Capitalize object type
            if item_type.lower() == 'object':
                item_type = 'Object'
            if 'ref' in items:
                ref_entity = items['ref'].get('entity', '')
                return f"Array<String<Ref<{ref_entity}>>>"
            return f"Array<{item_type}>"
        
        # Handle objects
        if prop_type == 'object':
            class_name = prop.get('className', 'Object')
            return class_name
        
        # Handle primitives
        type_map = {
            'string': 'String',
            'integer': 'Int',
            'int': 'Int',
            'long': 'Long',
            'boolean': 'Boolean',
            'datetime': 'Datetime',
            'date': 'Date',
            'duration': 'Duration',
            'objectId': 'ObjectId',
            'decimal': 'Decimal',
            'double': 'Double',
            'binary': 'Binary'
        }
        
        formatted_type = type_map.get(prop_type.lower(), prop_type)
        
        # Add length info for strings
        if prop_type == 'string':
            max_len = prop.get('maxLength', 512)
            return f"{formatted_type} [{max_len}]"
        
        # Add precision info for decimal types
        if prop_type in ['decimal', 'double']:
            precision = prop.get('precision')
            if precision is not None:
                max_val = prop.get('maximum', '')
                return f"{formatted_type} [{max_val},{precision}]"
            return formatted_type
        
        # Integer types - no length notation
        if prop_type in ['int', 'integer', 'long']:
            return formatted_type
        
        return formatted_type
    
    def _get_field_markup(self, prop: Dict) -> str:
        """Get PlantUML markup for field (bold/italic)."""
        required = prop.get('required', False)
        calculated = prop.get('calculated', False)
        
        if required and calculated:
            return '//**{}**//'.format  # Bold italic
        elif required:
            return '**{}**'.format  # Bold
        elif calculated:
            return '//{}//'.format  # Italic
        else:
            return '{}'.format  # Normal
    
    def _render_diagram_to_svg(self, diagram_code: str, diagram_type: str) -> Optional[str]:
        """Render diagram to SVG using Kroki server."""
        try:
            # Encode diagram for Kroki
            compressed = zlib.compress(diagram_code.encode('utf-8'), 9)
            encoded = base64.urlsafe_b64encode(compressed).decode('utf-8')
            
            # Call Kroki server
            url = f"{self.kroki_server}/{diagram_type}/svg/{encoded}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                return response.text
            else:
                print(f"Warning: Kroki server returned status {response.status_code}", file=sys.stderr)
                return None
        except Exception as e:
            print(f"Warning: Failed to render diagram via Kroki: {e}", file=sys.stderr)
            return None
    
    def _generate_plantuml_class_diagram(self) -> str:
        """Generate PlantUML class diagram."""
        diagram_lines = []
        diagram_lines.append("@startuml\n")
        diagram_lines.append("hide circle\n")
        
        entity_model = self.metadata.get('entityModel', {})
        properties = entity_model.get('properties', {})
        
        # Generate rules first
        for rule_type in ['init', 'read', 'save', 'delete']:
            rules = entity_model.get(rule_type, {}).get('rules', {})
            for rule_name in rules.keys():
                diagram_lines.append(f"{self.entity_name} : {rule_name}() : {rule_type}Rule \n")
        
        # Process properties recursively
        self._generate_plantuml_properties(diagram_lines, self.entity_name, properties, set())
        
        diagram_lines.append("@enduml\n")
        diagram_code = ''.join(diagram_lines)
        
        # Save diagram source to separate file
        self.diagrams_dir.mkdir(parents=True, exist_ok=True)
        diagram_source_file = self.diagrams_dir / f"{self.entity_name}-class.puml"
        with open(diagram_source_file, 'w', encoding='utf-8') as f:
            f.write(diagram_code)
        
        # Build output with SVG and link to source
        output = []
        # Single H1 title of the document; the diagram is a section below it
        output.append(f"# {self._format_field_name(self.entity_name)}\n\n")
        output.append(f"## {self._format_field_name(self.entity_name)} UML Model\n\n")
        
        # Try to render to SVG and save as file
        svg_content = self._render_diagram_to_svg(diagram_code, 'plantuml')
        
        if svg_content:
            # Save SVG to file in the same directory as the markdown
            svg_file = self.output_dir / f"{self.entity_name}-class.svg"
            with open(svg_file, 'w', encoding='utf-8') as f:
                f.write(svg_content)
            
            # Reference SVG file with image link
            output.append(f"![{self._format_field_name(self.entity_name)} Class Diagram]({svg_file.name})\n\n\n\n")
        else:
            # Fallback to code block if Kroki fails
            output.append("```plantuml\n")
            output.append(diagram_code)
            output.append("```\n\n\n\n")
        
        return ''.join(output)
    
    def _generate_plantuml_properties(self, output: List[str], parent_class: str,
                                     properties: Dict, processed_classes: Set[str],
                                     parent_path: str = ""):
        """Recursively generate PlantUML properties and nested classes."""
        
        for field_name, prop in properties.items():
            # Skip framework fields
            if field_name.startswith('_') and prop.get('framework'):
                continue
            
            prop_type = prop.get('type', 'unknown')
            class_name = prop.get('className', '')
            
            # Determine the effective class name for nested objects
            effective_class_name = class_name if class_name else (field_name if prop_type == 'object' and 'properties' in prop else '')
            
            # For objects and arrays, show the class name in the type
            if prop_type == 'object' and effective_class_name:
                markup = self._get_field_markup(prop)
                output.append(f"{parent_class} : {markup(field_name)} : {effective_class_name}\n")
            elif prop_type == 'array':
                items = prop.get('items', {})
                item_class = items.get('className', '')
                if items.get('type') == 'object':
                    if not item_class and 'properties' in items:
                        # Use field name as class name if no className specified
                        item_class = field_name.rstrip('s') if field_name.endswith('s') else field_name
                    if item_class:
                        markup = self._get_field_markup(prop)
                        output.append(f"{parent_class} : {markup(field_name)} : Array<{item_class}>\n")
                    else:
                        markup = self._get_field_markup(prop)
                        type_str = self._get_plantuml_type(prop)
                        output.append(f"{parent_class} : {markup(field_name)} : {type_str}\n")
                else:
                    markup = self._get_field_markup(prop)
                    type_str = self._get_plantuml_type(prop)
                    output.append(f"{parent_class} : {markup(field_name)} : {type_str}\n")
            else:
                # Generate field line
                markup = self._get_field_markup(prop)
                type_str = self._get_plantuml_type(prop)
                output.append(f"{parent_class} : {markup(field_name)} : {type_str}\n")
            
            # Handle references
            if 'ref' in prop:
                ref_entity = prop['ref'].get('entity', '')
                output.append(f"{parent_class}::{field_name} --> {ref_entity}::code\n")
            
            # Handle arrays with references
            if prop_type == 'array':
                items = prop.get('items', {})
                if 'ref' in items:
                    ref_entity = items['ref'].get('entity', '')
                    output.append(f"{parent_class}::{field_name} --> {ref_entity}::code\n")
                
                # Handle array of objects - check for className, beanPath, or direct properties
                class_name = items.get('className') or items.get('beanPath', '').split('.')[-1]
                has_properties = bool(items.get('properties'))
                if items.get('type') == 'object' and (class_name or has_properties):
                    nested_class = class_name or field_name.rstrip('s')
                    if nested_class not in processed_classes:
                        output.append(f'{parent_class} "0" *-- "n" {nested_class}\n')
                        processed_classes.add(nested_class)
                        
                        # Generate nested class
                        output.append("hide circle\n")
                        nested_props = items.get('properties', {})
                        
                        # Rules for nested class
                        for rule_type in ['input', 'save', 'read']:
                            rules = items.get(rule_type, {}).get('rules', {})
                            for rule_name in rules.keys():
                                output.append(f"{nested_class} : {rule_name}() : {rule_type}Rule \n")
                        
                        self._generate_plantuml_properties(output, nested_class, nested_props,
                                                          processed_classes, f"{parent_path}.{field_name}")
            
            # Handle nested objects
            elif prop_type == 'object' and effective_class_name:
                if effective_class_name not in processed_classes:
                    output.append(f'{parent_class} "0" *-- "1" {effective_class_name}\n')
                    processed_classes.add(effective_class_name)
                    
                    # Generate nested class
                    output.append("hide circle\n")
                    nested_props = prop.get('properties', {})
                    self._generate_plantuml_properties(output, effective_class_name, nested_props,
                                                      processed_classes, f"{parent_path}.{field_name}")
    
    @staticmethod
    def _keys_or_list(d: Dict, key: str) -> List[str]:
        """Return dict keys or list items for the given key, defaulting to []."""
        val = d.get(key, {})
        if isinstance(val, dict):
            return list(val.keys())
        if isinstance(val, list):
            return val
        return []

    @staticmethod
    def _permission_entries(perms) -> List[Any]:
        """
        Normalize a permissions definition into (kind, entry) pairs.

        Supports both shapes found in metadata:
        - list: ['roleA', ...] or [{'roles': [...], 'properties': [...]}, ...]
        - dict: {'write': [{'roles': [...], 'properties': [...]}, ...]}
        """
        if not perms:
            return []
        if isinstance(perms, dict):
            pairs = []
            for kind, entries in perms.items():
                if not isinstance(entries, list):
                    entries = [entries]
                for entry in entries:
                    if isinstance(entry, dict):
                        pairs.append((str(kind), entry))
                    elif entry is not None:
                        pairs.append((str(kind), {'roles': [str(entry)]}))
            return pairs
        if isinstance(perms, list):
            pairs = []
            for entry in perms:
                if isinstance(entry, dict):
                    pairs.append(('', entry))
                elif entry is not None:
                    pairs.append(('', {'roles': [str(entry)]}))
            return pairs
        return [('', {'roles': [str(perms)]})]

    @staticmethod
    def _permission_parts(perms) -> List[str]:
        """
        Flatten a permissions definition into short edge-label strings.

        Metadata may store permissions either as a plain list of strings or as a
        dict of the form {'write': [{'roles': [...], 'properties': [...]}, ...]}.
        Mermaid labels must stay on one line and avoid ':' / ';', so each
        permission kind becomes '<kind> <role>,<role>[,-deny]'.
        """
        if not perms:
            return []
        if isinstance(perms, list):
            return [str(p) for p in perms]
        if isinstance(perms, dict):
            parts = []
            for kind, entries in perms.items():
                if not isinstance(entries, list):
                    entries = [entries]
                roles: List[str] = []
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    roles.extend(str(r) for r in (entry.get('roles') or []))
                    if entry.get('deny'):
                        roles.append('-deny')
                roles = list(dict.fromkeys(roles))
                if roles:
                    parts.append(f"{kind} " + ",".join(roles))
            return parts
        return [str(perms)]

    @staticmethod
    def _sanitize_mermaid_id(text: str) -> str:
        """Replace characters invalid in Mermaid state IDs with underscores."""
        return re.sub(r'[^A-Za-z0-9_.-]', '_', text)

    @staticmethod
    def _gateway_branch_label(branch_name: str, branch_def: Dict) -> str:
        """
        Build an edge label for one gatewayExclusive branch.

        Format: <branch display name> | <predicates> | <rules>.
        Falls back to the branch key when no predicates/rules/name are present.
        """
        parts = [branch_def.get('name') or branch_name]
        for key in ('predicates', 'rules'):
            parts.extend(TechDocGenerator._keys_or_list(branch_def, key))
        return ' | '.join(parts)

    def _emit_action_transitions(self, diagram_lines: List[str], source: str, action_name: str,
                                 action_def: Dict, default_target: str, gateway_id: str):
        """
        Render the transitions originating from a single action definition.

        The workflow-level 'start' node and every state's action share the same
        structure (gatewayExclusive / branches / rules / state), so both are
        rendered by this one routine to avoid duplication:

        - gatewayExclusive -> a decision point (choice node) branching to states,
          each edge labeled with the branch predicates/rules.
        - branches        -> one transition per branch (action label + rules/permissions).
        - simple action   -> a single transition to the target state.
        """
        gateway = action_def.get('gatewayExclusive', {})
        branches = action_def.get('branches', {})
        target_state = action_def.get('state', default_target)
        rules = self._keys_or_list(action_def, 'rules')
        permissions = self._permission_parts(action_def.get('permissions'))

        if gateway:
            # Note: use a bare 'state <id> <<choice>>' + note — the alias form
            # 'state "label" as id <<choice>>' is not parsed by this Mermaid version
            # and produces a disconnected diamond plus a phantom state.
            diagram_lines.append(f"state {gateway_id} <<choice>>\n")
            diagram_lines.append(f"{source} --> {gateway_id}: {action_name}\n")
            for branch_name, branch_def in gateway.items():
                branch_target = branch_def.get('state', target_state)
                label = self._gateway_branch_label(branch_name, branch_def)
                diagram_lines.append(f"{gateway_id} --> {branch_target}: {label}\n")
        elif branches:
            for branch_name, branch_def in branches.items():
                branch_target = branch_def.get('targetState', target_state)
                branch_rules = self._keys_or_list(branch_def, 'rules')
                branch_permissions = self._permission_parts(branch_def.get('permissions'))
                label = ' | '.join([action_name] + branch_rules + branch_permissions)
                diagram_lines.append(f"{source} --> {branch_target}: {label}\n")
        else:
            label = ' | '.join([action_name] + rules + permissions)
            diagram_lines.append(f"{source} --> {target_state}: {label}\n")

    def _generate_mermaid_workflow_diagram_single(self, workflow_name: str, wf_model: Dict) -> str:
        """Generate Mermaid workflow state diagram for a single workflow."""
        diagram_lines = []
        diagram_lines.append("stateDiagram-v2\n")
        
        states = wf_model.get('states', {})
        
        # Find initial state - check both 'start' node and state.initial flag
        initial_state = None
        final_states = []
        
        # The workflow root 'start' node has the same structure as a state action
        # (gatewayExclusive / branches / state), so its transitions are rendered
        # through the same routine used for state actions.
        start_node = wf_model.get('start', {})
        start_transitions_added = False

        if start_node:
            gateway = start_node.get('gatewayExclusive', {})
            if gateway:
                # Use the first branch state as initial_state for any fallback logic
                first_branch = next(iter(gateway.values()), {})
                initial_state = first_branch.get('state')
            elif 'state' in start_node:
                initial_state = start_node['state']

            if gateway or 'state' in start_node:
                # Start action originates from the initial pseudo-node [*]
                self._emit_action_transitions(diagram_lines, '[*]', 'start', start_node,
                                              initial_state or '', 'gateway_start')
                start_transitions_added = True
        
        # Fallback to state.initial flag if no start node
        if not initial_state:
            for state_name, state_def in states.items():
                if state_def.get('initial'):
                    initial_state = state_name
                    break
        
        # Add initial transition when no start node was defined (state.initial fallback)
        if not start_transitions_added:
            if initial_state:
                diagram_lines.append(f"[*] --> {initial_state}\n")
        
        # Find final states
        for state_name, state_def in states.items():
            if state_def.get('final'):
                final_states.append(state_name)
        
        # Process all states and their actions through the unified routine
        for state_name, state_def in states.items():
            actions = state_def.get('actions', {})
            
            for action_name, action_def in actions.items():
                gateway_id = self._sanitize_mermaid_id(f"gateway_{state_name}_{action_name}")
                self._emit_action_transitions(diagram_lines, state_name, action_name,
                                              action_def, state_name, gateway_id)
        
        # Add final transitions
        for final_state in final_states:
            diagram_lines.append(f"{final_state} --> [*]\n")
        
        diagram_code = ''.join(diagram_lines)
        
        # Save diagram source to separate file
        self.diagrams_dir.mkdir(parents=True, exist_ok=True)
        diagram_source_file = self.diagrams_dir / f"{self.entity_name}-workflow-{workflow_name}.mmd"
        with open(diagram_source_file, 'w', encoding='utf-8') as f:
            f.write(diagram_code)
        
        # Build output with SVG and link to source
        output = []
        output.append(f"\n# {self._format_field_name(self.entity_name)} State Diagram ({workflow_name})\n\n")
        
        # Try to render to SVG and save as file
        svg_content = self._render_diagram_to_svg(diagram_code, 'mermaid')
        
        if svg_content:
            # Save SVG to file in the same directory as the markdown
            svg_file = self.output_dir / f"{self.entity_name}-workflow-{workflow_name}.svg"
            with open(svg_file, 'w', encoding='utf-8') as f:
                f.write(svg_content)
            
            # Reference SVG file with image link
            output.append(f"![{self._format_field_name(self.entity_name)} Workflow Diagram ({workflow_name})]({svg_file.name})\n\n")
        else:
            # Fallback to code block if Kroki fails
            output.append("```mermaid\n")
            output.append(diagram_code)
            output.append("```\n\n")
        
        return ''.join(output)
    
    def _generate_mermaid_workflow_diagram(self) -> str:
        """Generate Mermaid workflow state diagram (legacy - uses first workflow)."""
        workflow_models = self.metadata.get('workflowModels', {})
        
        if not workflow_models:
            output = []
            output.append(f"\n# {self._format_field_name(self.entity_name)} State Diagram\n\n")
            output.append("```mermaid\n")
            output.append("stateDiagram-v2\n")
            output.append("```\n\n")
            return ''.join(output)
        
        # Get first workflow model for backward compatibility
        workflow_name = list(workflow_models.keys())[0]
        wf_model = list(workflow_models.values())[0]
        return self._generate_mermaid_workflow_diagram_single(workflow_name, wf_model)
    
    def _generate_rules_table(self, output: List[str], model_def: Dict, title: str = "Rules"):
        """Generate rules table for any model level (entity, nested object, array item)."""
        has_rules = False
        rules_data = []
        
        # Collect rules from different lifecycle stages
        for rule_type in ['init', 'input', 'read', 'save', 'delete']:
            rules_dict = model_def.get(rule_type, {}).get('rules', {})
            if rules_dict:
                has_rules = True
                for rule_name, rule_def in rules_dict.items():
                    rules_data.append({
                        'type': rule_type,
                        'name': rule_name,
                        'description': rule_def.get('description', ''),
                        'class': rule_def.get('implementedInClass', '')
                    })
        
        if has_rules:
            output.append(f"### {title}\n\n")
            output.append("| Type                  | Rule Name         | Description            | Implemented In Class   |\n")
            output.append("|:----------------------|-------------------|------------------------|------------------------|\n")
            
            for rule in rules_data:
                # Replace newlines with spaces to avoid breaking table layout
                desc = rule['description'].replace('\n', ' ').replace('|', '\\|')
                output.append(f"| {rule['type']} | {rule['name']} | {desc} | {rule['class']} |\n")
            
            output.append("\n\n\n\n")
    
    def _generate_url_permissions_table(self, output: List[str], controller: Dict):
        """
        Generate '### URL Permissions' for the entity (ClassModel.md), a sub-chapter of the Overview.

        Documents who may call the REST endpoints of the entity: the permission tokens
        declared on the URL (controller) per operation and the roles they expand to.
        This is independent of the workflow: action roles and property permissions are
        documented in the Workflow-*.md files and are never mixed into this table.

        controller.permissions - declared tokens per operation (read/write/delete/all)
        controller.roles       - the same permissions expanded to role codes
        Older metadata exports only contain controller.roles; tokens are then shown as '—'.
        Omitted when the controller declares neither.
        """
        tokens = controller.get('permissions') or {}
        roles = controller.get('roles') or {}
        if not tokens and not roles:
            return

        order = ['read', 'write', 'delete', 'all']
        operations = [op for op in order if op in tokens or op in roles]
        operations += [op for op in list(tokens) + list(roles)
                       if op not in operations and op not in order]
        operations = list(dict.fromkeys(operations))

        base_url = controller.get('baseUrl', '')
        output.append("### URL Permissions\n\n")
        output.append(f"Permissions required to call the REST endpoints of `{base_url}`. "
                      "They are independent of the workflow action permissions.\n\n")
        if 'all' in tokens or 'all' in roles:
            output.append("The `all` operation applies to read, write and delete; its roles are "
                          "already merged into those operations.\n\n")
        output.append("| Operation | Tokens                | Roles                 |\n")
        output.append("|:----------|:----------------------|:----------------------|\n")
        for op in operations:
            output.append(f"| {op} | {self._md_cell(tokens.get(op)) or '—'} "
                          f"| {self._md_cell(roles.get(op)) or '—'} |\n")
        output.append("\n\n\n\n")

    def _generate_class_model_table(self) -> str:
        """Generate class model markdown tables with PlantUML diagram at the top."""
        output = []
        
        # Add PlantUML diagram first
        output.append(self._generate_plantuml_class_diagram())
        output.append("\n\n")
        
        # Then add the description section
        output.append(f"## {self._format_field_name(self.entity_name)} Overview\n\n")
        
        entity_model = self.metadata.get('entityModel', {})
        controller = self.metadata.get('controller', {})
        
        # Main entity table
        base_url = controller.get('baseUrl', 'N/A')
        # Convert baseUrl to database table format: replace / and - with .
        db_table = base_url.replace('/', '.').replace('-', '.')
        
        # Base URL and Database Table sit directly under the "<Entity> Overview" chapter;
        # there is no separate chapter named after the entity.
        output.append(f"**Base URL** : `{base_url}`\n\n")
        output.append(f"**Database Table** : `{db_table}`\n\n")

        # URL (controller) permissions - entity level, separate from workflow permissions;
        # placed first, directly below the Database Table
        self._generate_url_permissions_table(output, controller)

        # The model of the entity is a chapter on the same level as the nested class models
        output.append(f"## {self._model_heading_name(self.entity_name)}\n\n")
        output.append(f"**Description** :\n\n{entity_model.get('description', '')}\n\n")

        properties = entity_model.get('properties', {})
        self._generate_property_table(output, properties, controller.get('baseUrl', ''))

        # Add rules table after property table if there are any rules
        self._generate_rules_table(output, entity_model, "Entity Rules")

        # Generate nested class tables - pass db_table as base_table parameter
        self._generate_nested_tables(output, properties, controller.get('baseUrl', ''), None, db_table)
        
        return ''.join(output)
    
    def _get_flags(self, prop: Dict) -> str:
        """Extract all boolean flags from property metadata."""
        flags = []
        
        # Common boolean flags to check
        flag_names = [
            'required', 'calculated', 'entityId', 'unique', 'indexed',
            'framework', 'resolve', 'localized', 'readOnly', 'writeOnly',
            'transient', 'virtual', 'deprecated', 'sensitive', 'encrypted',
            'audited', 'versioned', 'immutable', 'nullable', 'primary',
            'autoIncrement', 'generated', 'lazy', 'eager', 'cascade',
            'orphanRemoval', 'fetch', 'optional', 'insertable', 'updatable'
        ]
        
        for flag_name in flag_names:
            if prop.get(flag_name) is True:
                flags.append(flag_name)
        
        return ', '.join(flags) if flags else ''
    
    def _generate_property_table(self, output: List[str], properties: Dict, base_path: str):
        """Generate property table for a class."""
        output.append("| Field                 | Name              | Description     | Data type | Length        | Flags         |\n")
        output.append("|:----------------------|-------------------|-----------------|-----------|---------------|---------------|\n")
        
        for field_name, prop in properties.items():
            # Skip framework fields
            if field_name.startswith('_') and prop.get('framework'):
                continue
            
            # Handle external references - include them with ref info
            ref_entity = None
            if 'ref' in prop:
                ref_entity = prop['ref'].get('entity', 'unknown')
                type_str = f"Ref<{ref_entity}>"
                length = prop.get('maxLength', 512)
            else:
                type_str = self._get_plantuml_type(prop)
                # Extract length from type string
                length = ''
                if '[' in type_str and ']' in type_str:
                    length = type_str[type_str.index('[')+1:type_str.index(']')]
                    type_str = type_str[:type_str.index('[')].strip()
            
            # Use plain field name (no markup) since flags column shows the metadata
            field_display = f"**{field_name}**"
            
            name = prop.get('name', self._format_field_name(field_name))
            description = prop.get('description', '').replace('\n', ' ').replace('|', '\\|')
            
            # Get flags
            flags = self._get_flags(prop)
            
            output.append(f"| {field_display} | {name} | {description} | {type_str} | {length} | {flags} |\n")
        
        output.append("\n\n\n\n")
    
    def _get_database_table_name(self, base_table: str, field_name: str, prop: Dict) -> str:
        """
        Get database table name according to GDF3 metadata rules.
        
        - If subCollection exists: use subCollection.name (already in dot notation)
        - If no subCollection: use base_table_fieldName (underscore notation)
        """
        # Check for subCollection in the property
        sub_collection = prop.get('subCollection', {})
        if sub_collection and 'name' in sub_collection:
            # subCollection.name is already in dot notation (e.g., "doc.file")
            return sub_collection['name']
        
        # For arrays, check items for subCollection
        if prop.get('type') == 'array':
            items = prop.get('items', {})
            sub_collection = items.get('subCollection', {})
            if sub_collection and 'name' in sub_collection:
                return sub_collection['name']
        
        # No subCollection: use base_table_fieldName with underscore
        return f"{base_table}_{field_name}"
    
    def _model_heading_name(self, name: str) -> str:
        """Chapter title of a model chapter: formatted name plus a 'Model' suffix (not doubled)."""
        formatted = self._format_field_name(name)
        return formatted if formatted.split()[-1:] == ['Model'] else f"{formatted} Model"

    def _generate_nested_tables(self, output: List[str], properties: Dict, base_path: str,
                                processed: Set[str] = None, base_table: str = None):
        """Recursively generate tables for nested classes."""
        if processed is None:
            processed = set()
        
        for field_name, prop in properties.items():
            # Skip framework fields
            if field_name.startswith('_') and prop.get('framework'):
                continue
            
            # Skip external references
            if 'ref' in prop:
                continue
            
            prop_type = prop.get('type', 'unknown')
            class_name = prop.get('className', '')
            
            # Handle arrays of objects
            if prop_type == 'array':
                items = prop.get('items', {})
                
                # Skip arrays with external references
                if 'ref' in items:
                    continue
                
                # Handle arrays of objects with properties
                if items.get('type') == 'object' and 'properties' in items:
                    nested_class = items.get('className', field_name.rstrip('s') if field_name.endswith('s') else field_name)
                    
                    # Get proper database table name
                    db_table = self._get_database_table_name(base_table, field_name, prop)
                    
                    if nested_class not in processed:
                        processed.add(nested_class)
                        
                        output.append(f"## {self._model_heading_name(nested_class)}\n\n")
                        output.append(f"**Database Table** : `{db_table}`\n\n")
                        output.append(f"**Description** :\n\n{items.get('description', '')}\n\n")
                        
                        nested_props = items.get('properties', {})
                        self._generate_property_table(output, nested_props, db_table)
                        
                        # Add rules table for array items if any
                        self._generate_rules_table(output, items, f"{nested_class} Rules")
                        
                        self._generate_nested_tables(output, nested_props, base_path, processed, db_table)
            
            # Handle nested objects with properties
            elif prop_type == 'object' and 'properties' in prop:
                nested_class = class_name if class_name else field_name
                
                # Get proper database table name
                db_table = self._get_database_table_name(base_table, field_name, prop)
                
                if nested_class not in processed:
                    processed.add(nested_class)
                    
                    output.append(f"## {self._model_heading_name(nested_class)}\n\n")
                    output.append(f"**Database Table** : `{db_table}`\n\n")
                    output.append(f"**Description** :\n\n{prop.get('description', '')}\n\n")
                    
                    nested_props = prop.get('properties', {})
                    self._generate_property_table(output, nested_props, db_table)
                    
                    # Add rules table for nested object if any
                    self._generate_rules_table(output, prop, f"{nested_class} Rules")
                    
                    self._generate_nested_tables(output, nested_props, base_path, processed, db_table)
    
    @staticmethod
    def _extract_predicates_from_action(action_def: Dict) -> Dict:
        """
        Extract only the true action-guard predicates from an action definition.

        True action predicates (e.g. 'Can Request Cancel') are stored directly at
        action_def['predicates'] and control whether the action itself may be triggered.

        action_def['model']['predicates'] (e.g. '@projectMember', '@analyst') are
        sub-model access-control tokens that belong to the action's input/save model —
        they are equivalent to entity model predicates and are documented in the entity
        ClassModel, NOT here. They are intentionally excluded.

        workflow.model.predicates follows the same pattern and is also excluded.
        """
        direct_preds = action_def.get('predicates', {})
        return direct_preds if isinstance(direct_preds, dict) else {}

    def _collect_workflow_functions(self, actions: Dict) -> List[Dict]:
        """
        Collect all distinct rules and predicates from a dict of action nodes, recursing
        into nested gatewayExclusive trees at any depth.

        Every action node (whether a top-level state action, a start node, or a
        gatewayExclusive branch) shares the same shape:
            { rules?, predicates?, gatewayExclusive?: { branchName: <same shape> } }

        Deduplicates by (type, name); first occurrence wins.
        Returns a list of dicts with keys: type ('rule'|'predicate'), name, description,
        implementedInClass.
        """
        seen: set = set()
        items: List[Dict] = []

        def _add(entry_type: str, entry_name: str, entry_def: Dict):
            key = (entry_type, entry_name)
            if key not in seen:
                seen.add(key)
                d = entry_def if isinstance(entry_def, dict) else {}
                items.append({
                    'type': entry_type,
                    'name': d.get('name', entry_name),
                    'description': d.get('description', ''),
                    'implementedInClass': d.get('implementedInClass', ''),
                })

        def _traverse(node: Dict):
            """Depth-first: collect rules/predicates then recurse into gatewayExclusive."""
            for rule_name, rule_def in node.get('rules', {}).items():
                _add('rule', rule_name, rule_def)
            # Direct predicates only — model.predicates are sub-model tokens, excluded
            for pred_name, pred_def in self._extract_predicates_from_action(node).items():
                _add('predicate', pred_name, pred_def)
            for sub_node in node.get('gatewayExclusive', {}).values():
                _traverse(sub_node)

        for action_def in actions.values():
            _traverse(action_def)

        return items

    @staticmethod
    def _md_cell(values) -> str:
        """Render a list (or single value) as one markdown table cell; '' when empty."""
        if values is None:
            return ''
        if isinstance(values, dict):
            values = list(values.keys())
        if not isinstance(values, (list, tuple, set)):
            values = [values]
        return ', '.join(str(v) for v in values).replace('\n', ' ').replace('|', '\\|')

    def _emit_action_rows(self, output: List[str], action_name: str,
                          action_def: Dict, default_state: str = '',
                          inherited_roles=None):
        """
        Emit one or more action table rows for a single action node, recursing into
        nested gatewayExclusive branches at any depth.

        Every action node shares the same shape as a gatewayExclusive branch:
            { name?, description?, state?, roles?, predicates?, rules?,
              gatewayExclusive?: { branchName: <same shape> } }

        A node with a 'state' key and no gatewayExclusive is a leaf -> one row.
        A node with gatewayExclusive is a non-leaf -> recurse, appending the branch
        name to the label path so readers can follow the decision tree.

        'roles' lists who can execute the action (its own allow tokens, expanded).
        It is declared on the action, not on its branches, so branches inherit it.
        URL (controller) permissions are NOT part of it - see '### URL Permissions'
        in ClassModel.md.
        """
        gw = action_def.get('gatewayExclusive', {})
        description = action_def.get('description', '').replace('\n', ' ').replace('|', '\\|')
        roles = action_def.get('roles') or inherited_roles

        if gw:
            # Non-leaf: recurse into each branch, accumulating the path label
            for branch_name, branch_def in gw.items():
                self._emit_action_rows(
                    output,
                    f"{action_name} ({branch_name})",
                    branch_def,
                    default_state,
                    roles,
                )
        else:
            # Leaf: emit one row
            target_state = action_def.get('state', default_state)
            predicates_str = ', '.join(self._extract_predicates_from_action(action_def).keys())
            rules_dict = action_def.get('rules', {})
            rules_str = ', '.join(rules_dict.keys()) if isinstance(rules_dict, dict) else ''
            output.append(
                f"| {action_name} | {target_state} | {description} | {self._md_cell(roles)} "
                f"| {predicates_str} | {rules_str} |\n"
            )

    def _collect_action_permissions(self, actions: Dict) -> List[Dict]:
        """
        Collect property-level permission entries for every leaf action node, recursing
        into nested gatewayExclusive branches. Returns dicts with keys:
        action, kind, roles, properties, deny.
        """
        items: List[Dict] = []

        def _traverse(label: str, node: Dict):
            gateway = node.get('gatewayExclusive', {})
            if gateway:
                for branch_name, branch_def in gateway.items():
                    _traverse(f"{label} ({branch_name})", branch_def)
                return
            for kind, entry in self._permission_entries(node.get('permissions')):
                items.append({
                    'action': label,
                    'kind': kind,
                    'roles': [str(r) for r in (entry.get('roles') or [])],
                    'properties': [str(p) for p in (entry.get('properties') or [])],
                    'deny': bool(entry.get('deny')),
                })

        for action_name, action_def in actions.items():
            _traverse(action_name, action_def)
        return items

    def _generate_workflow_permissions_table(self, output: List[str], actions: Dict):
        """
        Generate a 'Property Permissions by Action' sub-section for one workflow state.

        Metadata can grant write/read permissions per property, optionally scoped to
        roles and flagged as denied. The table is nested under the state's own section
        (heading depth: PERMISSIONS_HEADING), right after its Action Functions table.
        The state is given by the enclosing section heading, so the table has no State
        column. The Mermaid edge label only carries role names, so the property-level
        detail is documented here. Omitted when no action defines permissions.
        """
        rows = self._collect_action_permissions(actions)
        if not rows:
            return

        def _cell(values: List[str]) -> str:
            text = ', '.join(values) if values else '—'
            return text.replace('\n', ' ').replace('|', '\\|')

        output.append(f"{PERMISSIONS_HEADING} Property Permissions by Action\n\n")
        output.append("| Action     | Access | Roles                 | Properties            | Denied |\n")
        output.append("|:-----------|:-------|:----------------------|:----------------------|:-------|\n")
        for row in rows:
            output.append(
                f"| {_cell([row['action']])} | {_cell([row['kind']])} "
                f"| {_cell(row['roles'])} | {_cell(row['properties'])} "
                f"| {'yes' if row['deny'] else ''} |\n"
            )
        output.append("\n\n\n\n")

    def _generate_workflow_state_rules_table(self, output: List[str], actions: Dict, state_name: str):
        """
        Generate a combined "### Action Functions" description table for a workflow state.

        Lists all distinct rules and predicates used by the state's actions in a single
        table with a Type column, analogous to the Entity Rules section in ClassModel.md.
        The section is omitted when neither rules nor predicates are present.
        """
        functions = self._collect_workflow_functions(actions)

        if functions:
            output.append("### Action Functions\n\n")
            output.append("| Type                  | Name                  | Description            | Implemented In Class   |\n")
            output.append("|:----------------------|-----------------------|------------------------|------------------------|\n")
            for fn in functions:
                desc = fn['description'].replace('\n', ' ').replace('|', '\\|')
                output.append(f"| {fn['type']} | {fn['name']} | {desc} | {fn['implementedInClass']} |\n")
            output.append("\n\n\n\n")

    def _generate_workflow_global_actions_section(self, output: List[str], wf_model: Dict):
        """
        Generate a '## Global Actions' section for root-level workflow actions.

        Root-level actions (e.g. requestCancel, requestFreeze) are defined directly on the
        workflow model under wf_model['actions']. They are cross-cutting actions that can be
        triggered regardless of the current state. They share the same node shape as all
        other action nodes and are rendered via the shared _emit_action_rows helper.
        """
        root_actions = wf_model.get('actions', {})
        if not root_actions:
            return

        output.append("## Global Actions\n\n\n\n")
        output.append("| Action                      | Target State      | Description            | Roles                  | Predicates             | Rules                  |\n")
        output.append("|:----------------------------|-------------------|------------------------|------------------------|------------------------|------------------------|\n")
        for action_name, action_def in root_actions.items():
            self._emit_action_rows(output, action_name, action_def)
        output.append("\n\n\n\n")
        self._generate_workflow_state_rules_table(output, root_actions, 'global')
        self._generate_workflow_permissions_table(output, root_actions)

    def _generate_workflow_start_section(self, output: List[str], wf_model: Dict):
        """
        Generate a '## start state' section documenting the workflow root 'start' node.

        The start node has the same shape as any other action node and is rendered via
        the shared _emit_action_rows / _generate_workflow_state_rules_table helpers,
        which recurse into nested gatewayExclusive trees at any depth.
        """
        start_node = wf_model.get('start')
        if not start_node:
            return

        output.append("## start state\n\n\n\n")
        output.append("### State Actions\n\n")
        output.append("| Action                      | Target State      | Description            | Roles                  | Predicates             | Rules                  |\n")
        output.append("|:----------------------------|-------------------|------------------------|------------------------|------------------------|------------------------|\n")
        self._emit_action_rows(output, 'start', start_node)
        output.append("\n\n\n\n")
        self._generate_workflow_state_rules_table(output, {'start': start_node}, 'start')
        self._generate_workflow_permissions_table(output, {'start': start_node})

    def _generate_workflow_table_single(self, workflow_name: str, wf_model: Dict) -> str:
        """Generate workflow documentation with Mermaid diagram and table for a single workflow."""
        output = []
        
        # Add Mermaid diagram first
        output.append(self._generate_mermaid_workflow_diagram_single(workflow_name, wf_model))
        output.append("\n\n")
        
        # Then add the workflow table section
        output.append(f"# {self._format_field_name(self.entity_name)} Workflow ({workflow_name})\n\n\n\n")

        # Global (cross-cutting) actions — shown before per-state sections
        self._generate_workflow_global_actions_section(output, wf_model)

        # Start node — documents the workflow starting point / initial action
        self._generate_workflow_start_section(output, wf_model)

        states = wf_model.get('states', {})
        
        for state_name, state_def in states.items():
            output.append(f"## {state_name} state\n\n\n\n")
            output.append("### State Actions\n\n")
            output.append("| Action                      | Target State      | Description            | Roles                  | Predicates             | Rules                  |\n")
            output.append("|:----------------------------|-------------------|------------------------|------------------------|------------------------|------------------------|\n")

            actions = state_def.get('actions', {})
            for action_name, action_def in actions.items():
                # default_state = state_name so self-transitions show the correct target
                self._emit_action_rows(output, action_name, action_def, state_name)

            output.append("\n\n\n\n")
            self._generate_workflow_state_rules_table(output, actions, state_name)
            self._generate_workflow_permissions_table(output, actions)

        return ''.join(output)
    
    def _generate_workflow_table(self) -> str:
        """Generate workflow table (legacy - uses first workflow)."""
        workflow_models = self.metadata.get('workflowModels', {})
        
        if not workflow_models:
            output = []
            output.append(f"# {self._format_field_name(self.entity_name)} Workflow\n\n\n\n")
            return ''.join(output)
        
        # Get first workflow model for backward compatibility
        workflow_name = list(workflow_models.keys())[0]
        wf_model = list(workflow_models.values())[0]
        return self._generate_workflow_table_single(workflow_name, wf_model)
    
    def _with_ai_marking(self, content: str) -> str:
        """Append the AI marking (HTML comment + visible label) required by repo rules."""
        return (content.rstrip()
                + "\n\n---\n\n"
                + f"<!-- {AI_MARKING} -->\n\n"
                + f"*{AI_MARKING}*\n")

    def generate_all(self):
        """Generate all documentation files."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate class model with diagram at the top
        class_model_path = self.output_dir / "ClassModel.md"
        with open(class_model_path, 'w', encoding='utf-8') as f:
            f.write(self._with_ai_marking(self._generate_class_model_table()))
        print(f"✓ Generated: {class_model_path}")
        
        # Generate workflow documentation (one file per workflow with diagram at top)
        workflows = self.metadata.get('workflowModels', {})
        
        if workflows:
            for workflow_name, workflow_model in workflows.items():
                # Generate workflow file with diagram and table combined
                workflow_path = self.output_dir / f"Workflow-{workflow_name}.md"
                with open(workflow_path, 'w', encoding='utf-8') as f:
                    f.write(self._with_ai_marking(
                        self._generate_workflow_table_single(workflow_name, workflow_model)))
                print(f"✓ Generated: {workflow_path}")
        else:
            print(f"⊘ Skipped workflow files (no workflows defined)")
        
        print(f"\n✓ Complete technical documentation generated successfully!")


def main():
    """Main entry point."""
    if len(sys.argv) < 4:
        print("Usage: python generate-techdoc.py <metadata_json_file> <output_directory> <kroki_server>")
        print("\n  kroki_server: URL of the Kroki server (from the Skill Settings table in AGENTS.md, or the KROKI_SERVER env var)")
        print("\nExample:")
        print("  python generate-techdoc.py myapp/meta/metadataExport/docPackage.json \\")
        print("         myapp/meta/techDoc/techDoc/docs/Doc/Doc-Package \\")
        print("         <kroki_server>")
        sys.exit(1)
    
    metadata_file = sys.argv[1]
    output_dir = sys.argv[2]
    kroki_server = sys.argv[3]
    
    if not os.path.exists(metadata_file):
        print(f"Error: Metadata file not found: {metadata_file}")
        sys.exit(1)
    
    generator = TechDocGenerator(metadata_file, output_dir, kroki_server)
    generator.generate_all()


if __name__ == "__main__":
    main()
