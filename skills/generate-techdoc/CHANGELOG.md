# Generate TechDoc Skill - Changelog

<!-- Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-5 -->

## 2026-10-21 - Dict Permissions Crash Fix

**Generated/modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash**

### Changes

1. **Fixed `TypeError` for dict-shaped permissions**: Some entities (`absence`, `task`) store `permissions` as `{'write': [{'roles': [...], 'properties': [...]}, ...]}` instead of a plain list. `_emit_action_transitions()` concatenated the dict to a list, aborting Mermaid workflow generation with `TypeError: can only concatenate list (not "dict") to list`.
2. **New helper `_permission_parts()`**: Normalizes both list and dict permission shapes into flat, single-line label fragments such as `write @requester,@approver` and `write -deny,@admin`. Entries flagged `deny: true` contribute a `-deny` marker; role lists are deduplicated in declaration order.
3. Applied the helper to both state actions and branch permissions so gateway/branch edges are handled too.
4. **AI marking in generated markdown**: `ClassModel.md`, `Workflow-*.md`, and the batch `index.md` now end with an HTML-comment marking plus a visible label, as required by the repo AI-content rules. The skill documentation already claimed this behaviour, but the generator never emitted it.
5. **`### State Actions` sub-section**: the actions table of every `## <state> state` (and `## start state`) now sits under its own `### State Actions` heading, immediately after the state heading, so all state content is one consistent `###` level (State Actions, Action Functions, Property Permissions by Action).
6. **Property-level permissions in workflow markdown**: added a `### Property Permissions by Action` sub-section inside each state section (also `## start state` and `## Global Actions`), one heading level below the state heading and right after `### Action Functions`. Columns: Action | Access | Roles | Properties | Denied (no State column; the enclosing state heading provides it). Gateway-branch permissions are included. The heading depth is controlled by the `PERMISSIONS_HEADING` constant.
7. **URL Permissions in `ClassModel.md`**: new `### URL Permissions` sub-chapter with Operation | Tokens | Roles from `controller.permissions` / `controller.roles`. URL permissions are entity level and are no longer implied by workflow tables.
8. **`Roles` column in `### State Actions`**: shows the action's `roles` node (who can execute it); gateway branches inherit it. Table is now Action | Target State | Description | Roles | Predicates | Rules.
9. **Workflow permissions are not mixed with URL permissions**: the metadata exporter (`shared/spring-boot-libs`, `MetadataExportComponent`) no longer intersects/adds controller roles when expanding workflow tokens (`allowAll` on an action now means no `roles` node), and exports `controller.permissions` tokens. Re-run refresh-metadata after rebuilding/restarting the app.
10. **`ClassModel.md` restructured**: `URL Permissions` sits first, directly below the Database Table; the description, property table and `### Entity Rules` live in `## <Entity> Model`; nested class chapters got the `Model` suffix (`## Work Time Note Model`) via `_model_heading_name()`.
11. **No entity-named chapter in `ClassModel.md`**: the `## <Entity>` chapter was removed. Base URL and Database Table now sit under the `# <Entity> Description` H1, `## URL Permissions` follows, and `## <Entity> Model` is on the same level as the nested class model chapters (`## Work Time Note Model`).
12. **Single H1 in `ClassModel.md`**: the document title is `# <Entity>`; `## <Entity> UML Model` (diagram) and `## <Entity> Description` (later renamed Overview) are one level below it (they used to be separate H1 headings next to a second `# <Entity>` heading that only held the diagram).
13. **Overview chapter**: `## <Entity> Description` was renamed to `## <Entity> Overview`, and `URL Permissions` became its sub-chapter (`### URL Permissions`) next to Base URL and Database Table.

### Modified Files

1. **[`generate-techdoc.py`](generate-techdoc.py)**
   - Added `_model_heading_name()`; reordered the entity chapter and renamed nested class chapters
   - Added `_generate_url_permissions_table()`, `_md_cell()` and the `Roles` column in `_emit_action_rows()`
   - Added `_permission_entries()` and `_permission_parts()` static helpers
   - Replaced raw `permissions` list handling in `_emit_action_transitions()`
   - Added `### State Actions` heading in the state and start sections
   - Added `_collect_action_permissions()` and `_generate_workflow_permissions_table()`; wired into the state, start and global sections
   - Added `AI_MARKING` constant and `_with_ai_marking()`; applied to class-model and workflow markdown
2. **[`generate-all-techdoc.sh`](generate-all-techdoc.sh)**
   - Batch `index.md` now includes the AI marking comment and label
3. **[`SKILL.md`](SKILL.md)**
   - Documented the `### Property Permissions by Action` sub-section and both permission metadata shapes

## 2026-09-02 - Workflow Action Functions Section and Predicate Fix

**Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-6**

### Changes

1. **Fixed predicate extraction in the actions table**: State-level action predicates are stored under `action.model.predicates` in the metadata (not directly at `action.predicates`). The generator now correctly reads from `model.predicates` for state actions, with fallback to `action.predicates` for root-level (cross-cutting) workflow actions such as `requestCancel`.

2. **Column order in actions table**: Moved the Predicates column before the Rules column. The new order is: Action | Target State | Description | Predicates | Rules.

3. **Renamed and merged sub-section**: Replaced the separate `### Action Rules` and `### Action Predicates` sub-sections with a single `### Action Functions` section. The combined table has columns: Type (rule/predicate) | Name | Description | Implemented In Class. The section is omitted when a state has neither rules nor predicates.

4. **Deduplication**: Rules and predicates are deduplicated by (type, name) across all actions and branches of a state — the first occurrence wins.

### Modified Files

1. **[`generate-techdoc.py`](generate-techdoc.py)**
   - Added `_extract_predicates_from_action(action_def)` static helper that reads from `action.model.predicates` first, falling back to `action.predicates`
   - Replaced `_collect_workflow_rules_and_predicates()` with `_collect_workflow_functions()` returning a flat list of `{type, name, description, implementedInClass}` dicts
   - Updated `_generate_workflow_state_rules_table()` to emit a single `### Action Functions` table instead of two separate tables
   - Fixed predicate extraction in `_generate_workflow_table_single()` to use `_extract_predicates_from_action()`
   - Moved Predicates column before Rules column in the actions table header and row output

2. **[`SKILL.md`](SKILL.md)**
   - Updated `Workflow-{workflowName}.md` file description to reflect the new `### Action Functions` sub-section
   - Updated Notes section to document the `model.predicates` lookup, column order, and deduplication key

3. **[`CHANGELOG.md`](CHANGELOG.md)**
   - Added this changelog entry

## 2026-07-08 - SVG Files Saved Separately for GitLab Compatibility

**Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-5**

### Changes

1. **SVG Files Saved Separately**: Changed from embedded SVG to separate `.svg` files
   - SVG files are now saved in the same directory as the markdown files
   - Markdown files reference SVG files using standard image syntax: `![alt text](file.svg)`
   - **GitLab compatible**: GitLab markdown renderer can now display the diagrams
   - Files: `{entity}-class.svg` for class diagrams, `{entity}-workflow-{workflowName}.svg` for workflow diagrams

2. **Removed Source File Links**: Removed links to diagram source files from markdown
   - Source files are still saved in `diagrams/` folder following naming convention
   - Users can find source files by convention: `{entity}-class.puml` and `{entity}-workflow-{workflowName}.mmd`

### Modified Files

1. **[`generate-techdoc.py`](generate-techdoc.py)**
   - Updated PlantUML diagram generation to save SVG to file instead of embedding
   - Updated Mermaid diagram generation to save SVG to file instead of embedding
   - Changed markdown output to use `![alt](file.svg)` image syntax
   - Removed links to source files from markdown output

## 2026-07-08 - Simplified MkDocs Configuration

**Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-5**

### Changes

1. **Simplified mkdocs.yml Template**: Removed Kroki plugin configuration
   - Diagrams are pre-rendered to SVG during generation, so MkDocs doesn't need Kroki plugin
   - Removed `kroki` plugin and `inline-select-svg` plugin from template
   - Simplified bash script to just copy template without sed replacement

2. **Environment Variable Support**: Added support for `KROKI_SERVER` environment variable as fallback
   - Priority order: `KROKI_SERVER` env var → `kroki_server` in AGENTS.md Skill Settings table → default `http://127.0.0.1:8050`
   - Allows overriding Kroki server URL without modifying AGENTS.md

### Modified Files

1. **[`templates/mkdocs.yml`](templates/mkdocs.yml)**
   - Removed `kroki` plugin configuration (no longer needed - diagrams are pre-rendered)
   - Removed `inline-select-svg` plugin
   - Added comment explaining diagrams are pre-rendered
   - Updated AI generation marker

2. **[`generate-all-techdoc.sh`](generate-all-techdoc.sh)**
   - Updated to accept parameters from command line (from SKILL.md which reads AGENTS.md)
   - Parameters now passed from AGENTS.md via SKILL.md
   - Uses `KROKI_SERVER` env var or command-line parameter

3. **[`SKILL.md`](SKILL.md)**
   - Added "Kroki Server Configuration Priority" section documenting the resolution order
   - Updated "Step 1: Read Configuration" to explain the fallback mechanism
   - Updated workflow step 11 to reflect simplified mkdocs.yml copying

4. **[`CHANGELOG.md`](CHANGELOG.md)**
   - Added this changelog entry

## 2026-07-08 - SVG Pre-rendering with Separate Diagram Files

**Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-5**

### Major Changes

1. **SVG Pre-rendering**: Diagrams are now pre-rendered to SVG using Kroki server
2. **Kroki Server Configuration**: Kroki server URL is read from AGENTS.md (Skill Settings table)
3. **Separate Diagram Files**: Original diagram source code saved in separate files in `diagrams/` folder
4. **Easy Testing**: Diagram files can be copied directly to online renderers without escaping

### Modified Files

1. **[`generate-techdoc.py`](generate-techdoc.py)**
   - Added `requests`, `base64`, and `zlib` imports for Kroki API calls
   - Added `kroki_server` parameter to constructor (defaults to `http://127.0.0.1:8050`)
   - Implemented `_render_diagram_to_svg()` method to call Kroki server API
   - Modified `_generate_plantuml_class_diagram()` to render SVG and preserve source as HTML comment
   - Modified `_generate_mermaid_workflow_diagram_single()` to render SVG and preserve source as HTML comment
   - Updated `main()` to accept optional Kroki server URL parameter
   - Added fallback to code blocks if Kroki server is unavailable

2. **[`generate-all-techdoc.sh`](generate-all-techdoc.sh)**
   - Added parsing of `kroki_server` from command-line parameter (from SKILL.md/AGENTS.md)
   - Updated Python parsing script to extract `kroki_server` value (defaults to `http://127.0.0.1:8050`)
   - Modified mkdocs.yml template copying to inject the Kroki server URL using `sed`
   - Updated documentation generation call to pass Kroki server URL to Python script
   - Added Kroki server URL to console output for visibility

3. **[`SKILL.md`](SKILL.md)**
   - Updated "Purpose" section to mention SVG pre-rendering
   - Updated "Repo Settings" section to document the `skills.kroki_server` parameter
   - Updated "Workflow" section to mention SVG rendering steps
   - Added "SVG Rendering Process" subsection to "Technical Details"
   - Updated diagram features to mention pre-rendering and source preservation
   - Updated dependencies to include `requests` library and Kroki server requirement
   - Updated example usage to show Kroki server parameter

### Configuration

The Kroki server URL is now configured in [`AGENTS.md`](../../../../AGENTS.md) (Skill Settings table):

| Setting | Value |
|---------|-------|
| `kroki_server` | `http://127.0.0.1:8050` |

### File Structure

```
gkov3/meta/techDoc/
├── diagrams/              # Diagram source files (NEW)
│   ├── Pm/
│   │   └── project/
│   │       ├── project-class.puml
│   │       └── project-workflow-projectWorkflow.mmd
│   └── ...
└── mkdocs/
    └── docs/              # Markdown documentation
        ├── Pm/
        │   └── project/
        │       ├── ClassModel.md
        │       └── Workflow-projectWorkflow.md
        └── ...
```

### Benefits

- **Immediate diagram viewing**: SVG diagrams render instantly without browser plugins
- **Offline compatibility**: Generated documentation works without live Kroki server
- **Easy testing**: Copy `.puml` or `.mmd` files directly to online renderers
- **No escaping needed**: Diagram source files are plain text, no HTML comment conflicts
- **Clean separation**: Diagrams stored separately from documentation
- **Graceful degradation**: Falls back to code blocks if Kroki server is unavailable
- **Centralized configuration**: Kroki server URL is managed in one place
- **Environment flexibility**: Different environments can use different Kroki servers
- **Default fallback**: If not specified, defaults to `http://127.0.0.1:8050`

### SVG Rendering Details

**How it works:**
1. Generate PlantUML or Mermaid diagram source code
2. Compress using zlib and encode with base64 (URL-safe)
3. Call Kroki API: `GET {kroki_server}/{diagram_type}/svg/{encoded}`
4. Embed returned SVG directly in markdown
5. Add original source code as HTML comment: `<!-- PlantUML source: ... -->`

**Example output structure:**
```markdown
# Entity Name

<svg>...rendered diagram...</svg>

<!-- PlantUML source:
```plantuml
@startuml
...diagram code...
@enduml
```
-->
```

### Usage

No changes required for users. The skill automatically:
- Reads the Kroki server URL from settings
- Pre-renders all diagrams to SVG
- Preserves source code as comments

**To change the Kroki server URL**, update `AGENTS.md` (Skill Settings table) or set `KROKI_SERVER` environment variable.

**To view/edit diagram source code**, open the `.puml` or `.mmd` files in the `diagrams/` folder.

**To test diagrams online**:
- PlantUML: Copy `.puml` file content to https://www.plantuml.com/plantuml/
- Mermaid: Copy `.mmd` file content to https://mermaid.live/
