---
name: generate-techdoc
description: Generates complete technical documentation from entity metadata JSON files. Creates PlantUML class diagrams, Mermaid workflow state diagrams, and detailed markdown tables for entity models and workflows. Use this skill when asked to generate techdoc, create technical documentation, or regenerate documentation from metadata.
---

<!-- Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-5 -->

# Generate Technical Documentation Skill

**Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-5**

## Purpose

This skill generates comprehensive technical documentation from entity metadata JSON files. It creates:

- **PlantUML class diagrams** - UML diagrams showing entity structure, properties, relationships, and rules (pre-rendered to SVG via Kroki)
- **Mermaid workflow diagrams** - State diagrams showing workflow states, actions, and transitions (pre-rendered to SVG via Kroki)
- **Class model tables** - Detailed markdown tables with all entity properties, types, and metadata
- **Workflow tables** - Tables describing workflow states, actions, branches, rules, and permissions
- **Diagram source files** - Original PlantUML (`.puml`) and Mermaid (`.mmd`) files saved separately

**Diagram Rendering:**
- Diagrams are pre-rendered to SVG using the Kroki server and saved as separate `.svg` files
- SVG files are saved in the same directory as the markdown files for easy reference
- Markdown files use standard image syntax: `![alt text](diagram.svg)` - **GitLab compatible**
- Original diagram source code saved in separate files in `diagrams/` folder (sibling to `mkdocs/`)
- Source files follow naming convention: `{entity}-class.puml` and `{entity}-workflow-{workflowName}.mmd`
- No escaping needed - diagram files can be copied directly to online renderers
- Fallback to code blocks if Kroki server is unavailable

The generated documentation is suitable for:
- **Developer reference** - Understanding entity structure and business logic
- **MkDocs sites** - Publishing as static documentation with embedded SVG diagrams
- **Code reviews** - Reviewing entity model changes
- **Onboarding** - Helping new developers understand the system
- **Offline viewing** - SVG diagrams work without additional rendering plugins

## When to Use

Trigger this skill when:
- Asked to "generate techdoc", "create technical documentation", or "regenerate documentation"
- Metadata has been updated and documentation needs to be refreshed
- Setting up documentation for a new entity
- Creating or updating MkDocs documentation site

## Repo Settings

Before executing, read the `## Agent Configuration` section in [`AGENTS.md`](../../../../AGENTS.md).

> **Configuration source:** Read app settings from `AGENTS.md` → `## Agent Configuration`.

Key fields used by this skill:

| Field | AGENTS.md location | Description |
|-------|-------------------|-------------|
| Meta directory | `meta_dir` column in Spring Applications table | Where metadata JSON files are stored |
| Techdoc output | `techdoc_dir` column in Spring Applications table | Where to generate documentation files |
| Kroki server | `kroki_server` row in Skill Settings table | URL of the Kroki server for diagram rendering |

**Kroki Server Configuration Priority:**
1. Environment variable `KROKI_SERVER` (highest priority)
2. `kroki_server` in `AGENTS.md` → Skill Settings table
3. If neither is set, ask the user for the Kroki server URL (no built-in default)

Apply the **App Selection Rule** defined in `AGENTS.md`.

## Workflow

### Step 1: Read Configuration

Read the `## Agent Configuration` section in [`AGENTS.md`](../../../../AGENTS.md) and extract:
- `meta_dir` - source directory containing metadata JSON files (from Spring Applications table)
- `techdoc_dir` - target directory for generated documentation (from Spring Applications table)
- `kroki_server` - URL of the Kroki server for rendering PlantUML and Mermaid diagrams (from Skill Settings table)

**Kroki server resolution order:**
1. Check environment variable `KROKI_SERVER`
2. If not set, read `kroki_server` from `AGENTS.md` → Skill Settings table
3. If neither is set, ask the user for the Kroki server URL (no built-in default)

If `techdoc_output` is not specified in settings, use `{meta_dir}/../techDoc/mkdocs/docs` as default.

### Step 2: Execute Generation Script

Run the batch generation script from the skill directory:

```bash
bash <skill_dir>/generate-all-techdoc.sh <meta_dir> <techdoc_dir> <kroki_server> <app_name>
```

Where `<skill_dir>` is the directory containing this SKILL.md (e.g. `.kilo/skills/jaq/generate-techdoc`, or `.kilo/skills/generate-techdoc` when installed flat).

The script will:
1. Read the `kroki_server` URL from environment variable or `AGENTS.md`
2. Scan all JSON files in the metadata directory
3. Extract the `modules` array from each entity's metadata JSON
4. Use the first module as the folder name (e.g., `pm`, `request`, `security`)
5. Generate documentation for each entity, passing the Kroki server URL
6. Pre-render all PlantUML and Mermaid diagrams to SVG via Kroki server
7. Embed SVG diagrams directly in markdown files
8. Preserve diagram source code as HTML comments
9. Organize output into module subdirectories (capitalized: `Pm/`, `Request/`, `Security/`)
10. Entities without a `modules` field are placed in the `Other/` folder as fallback
11. Copy `mkdocs.yml` template (no Kroki plugin needed - diagrams are pre-rendered)

### Step 3: Verify Output

Check that documentation was generated successfully:
- Count of entities processed
- Success/failure statistics
- Location of generated files

Report any errors to the user.

## Generated File Structure

For each entity, the following files are generated:

### Documentation Files (in `mkdocs/docs/`)

**ClassModel.md**
- Reference to SVG class diagram file (standard markdown image syntax)
- Document title `# <Entity>` (the only H1), with `## <Entity> UML Model` (the class diagram) and `## <Entity> Overview` below it. The Overview holds Base URL and Database Table and the sub-chapter `### URL Permissions`. `## <Entity> Model` (entity description, property table, `### Entity Rules`) follows on the same level as the nested class models; there is no chapter named after the entity.
- **URL Permissions sub-chapter** (`### URL Permissions`) of the Overview — directly below the Base URL and Database Table and above the model: who may call the REST endpoints of the entity, one row per operation (read/write/delete/all) with the declared permission tokens (`controller.permissions`, e.g. `pm#write`) and the roles they expand to (`controller.roles`). Metadata exported before the exporter change has no tokens; they are then shown as `—`. This is entity level only and is never mixed with workflow permissions.
- Nested class chapters for complex properties (`## <Name> Model`): the `Model` suffix is added because the chapter describes a model (not doubled when the name already ends with `Model`)

**{entity}-class.svg**
- Pre-rendered SVG class diagram file
- Saved in the same directory as ClassModel.md
- GitLab compatible - displays directly in markdown preview

**Workflow-{workflowName}.md** (only for entities with workflows)
- Reference to SVG state diagram file (standard markdown image syntax)
- Workflow description
- State tables with actions, branches and rules
- **State Actions sub-section** (`### State Actions`) per state (and for `## start state`) — placed immediately after the `## <state> state` heading; contains the actions table (Action | Target State | Description | Roles | Predicates | Rules). `Roles` is the action's own `roles` node: who can execute the action (declared allow tokens expanded to role codes, `@...` dynamic roles kept as-is). Gateway branches inherit the roles of their action; an empty cell means the action declares no restriction. URL permissions are never part of it. `## Global Actions` keeps its table directly under its own heading.
- **Action Functions sub-section** (`### Action Functions`) per state — single combined table listing all distinct rules and predicates used by the state's actions, with columns: Type (rule/predicate), Name, Description, Implemented In Class. The section is omitted when neither rules nor predicates are present.
- **Property Permissions by Action sub-section** (`### Property Permissions by Action`) per state — nested under its `## <state> state` heading, directly after `### Action Functions`. Documents the action's optional `permissions.write` node (property permissions of actions that accept a payload, e.g. `update`), with columns: Action, Access (write/read), Roles, Properties, Denied. There is no State column because the enclosing state heading gives the state. Roles and properties are comma-separated lists (`—` when absent) and `Denied = yes` marks a denied property entry. Omitted when no action in the state defines permissions. Only workflow-declared permissions appear here; URL permissions are documented in `ClassModel.md`.

**{entity}-workflow-{workflowName}.svg**
- Pre-rendered SVG workflow diagram file
- Saved in the same directory as Workflow-{workflowName}.md
- GitLab compatible - displays directly in markdown preview

### Diagram Source Files (in `diagrams/`)

**{entity}-class.puml**
- PlantUML source code for class diagram
- Can be copied directly to https://www.plantuml.com/plantuml/

**{entity}-workflow-{workflowName}.mmd**
- Mermaid source code for workflow diagram
- Can be copied directly to https://mermaid.live/

**Note**: Entities without workflows will not have workflow files generated.

## Technical Details

### PlantUML Diagram Features
- Shows entity name and rules (init, read, save)
- Properties with types and constraints
- Required fields marked with `**field**`
- Calculated fields marked with `*field*`
- Relationships between entities
- Nested class expansion
- **Pre-rendered to SVG** via Kroki server for immediate viewing
- **Source code saved** in separate `.puml` file

### Mermaid Diagram Features
- Uses `stateDiagram-v2` syntax for modern rendering
- Shows all workflow states
- Transitions labeled with: `action | rule1 | rule2`
- Initial and final states marked with `[*]`
- **Start node support**: Recognizes workflow root `start` node with action syntax and uses its target state as the initial state
- Start transition labeled with rules from the start node (e.g., `start | runParseBatch`)
- **Pre-rendered to SVG** via Kroki server for immediate viewing
- **Source code saved** in separate `.mmd` file

### SVG Rendering Process
1. Generate diagram source code (PlantUML or Mermaid)
2. Save source code to separate file in `diagrams/` folder
3. Compress and encode diagram using zlib + base64
4. Call Kroki server API: `{kroki_server}/{diagram_type}/svg/{encoded}`
5. Save returned SVG to separate `.svg` file in the same directory as the markdown
6. Reference SVG file in markdown using standard image syntax: `![alt](file.svg)`
7. Add link to diagram source file
8. Fallback to code block if Kroki server is unavailable

## Example Usage

**User request**: "Generate techdoc for all entities"

**Skill execution**:
1. Read `AGENTS.md` → `## Agent Configuration` section
2. Extract from Spring Applications table: `meta_dir`, `techdoc_dir`
3. Extract from Skill Settings table: `kroki_server`
4. Determine `app_name` using App Selection Rule
5. Run `bash <skill_dir>/generate-all-techdoc.sh <meta_dir> <techdoc_dir> <kroki_server> <app_name>` (see Step 2 for `<skill_dir>`)
6. Report success with entity count and output location

## Scripts Included

### generate-techdoc.py
Python script that generates documentation for a single entity with SVG diagram rendering.

**Usage**:
```bash
python3 generate-techdoc.py <metadata_json_file> <output_directory> <kroki_server>
```

**Example**:
```bash
python3 generate-techdoc.py \
  gkov3/meta/metadataExport/docPackage.json \
  gkov3/meta/techDoc/mkdocs/docs/Doc/doc-Package \
  <kroki_server>
```

**Features**:
- Renders PlantUML and Mermaid diagrams to SVG via Kroki
- Embeds SVG directly in markdown for immediate viewing
- Preserves source code as HTML comments
- Falls back to code blocks if Kroki is unavailable

### generate-all-techdoc.sh
Bash script that processes all entities in the metadata directory.

**Features**:
- Auto-detects repository root
- Scans all JSON files in metadata directory
- Extracts module from `modules` array in metadata (uses first module if multiple)
- Organizes entities by module folder (capitalized)
- Creates organized directory structure
- Reports success/failure statistics

**Module Organization**:
- Reads the `modules` field from each entity's JSON metadata
- Uses the first module in the array as the folder name
- Capitalizes the first letter (e.g., `pm` → `Pm/`, `request` → `Request/`)
- Falls back to `Other/` folder if `modules` field is empty or missing

## Dependencies

**For Documentation Generation:**
- Python 3.6+
- Bash shell
- Standard Python libraries (json, pathlib, sys, os, base64, zlib)
- `requests` library for HTTP calls to Kroki server
- Running Kroki server (configured via `KROKI_SERVER` env var or `kroki_server` in AGENTS.md Skill Settings table)

**For MkDocs Site:**
- MkDocs with Material theme
- `mkdocs-awesome-pages-plugin` for navigation
- `mkdocs-print-site-plugin` for print support
- **No Kroki plugins needed** - diagrams are pre-rendered to SVG during generation

## Notes

- The skill automatically skips workflow file generation for entities with empty `workflowModels`
- Multiple workflows per entity are supported (each gets a separate file)
- All generated files include AI generation markers as per EU AI Act requirements
- The documentation is compatible with MkDocs Material theme and PlantUML/Mermaid plugins
- Workflow action functions (rules + predicates) are collected from all actions and branches within a state and deduplicated by (type, name) — the first occurrence definition wins
- State action predicates are read from `action.model.predicates` (the correct metadata location); root-level workflow actions use `action.predicates` directly
- The actions table column order is: Action | Target State | Description | Predicates | Rules
- Per-state heading hierarchy: `## <state> state` → `### State Actions` → `### Action Functions` → `### Property Permissions by Action` (all `###` siblings, each omitted when empty except State Actions)
- Permissions support both metadata shapes: a plain list or a dict such as `{'write': [{'roles': [...], 'properties': [...], 'deny': true}]}`. The Mermaid edge label only includes role names (and a `-deny` marker) to keep the diagram readable.
- Three permission levels exist and are documented separately: URL/controller permissions (`controller.permissions`/`controller.roles` -> `### URL Permissions` in `ClassModel.md`), action execution roles (`action.roles` -> `Roles` column of `### State Actions`) and property permissions (`action.permissions.write` -> `### Property Permissions by Action`). The exporter (`MetadataExportComponent`) expands workflow tokens from the workflow's own tokens only and never adds the controller roles.

## Who Am I

Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
