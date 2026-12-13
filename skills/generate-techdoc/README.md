# Generate TechDoc Skill - README

<!-- Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-5 -->

**Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-5**

## Overview

This skill generates comprehensive technical documentation from GDF3 entity metadata JSON files, with **pre-rendered SVG diagrams** for immediate viewing.

## Key Features

### 🎨 SVG Pre-rendering
- **PlantUML class diagrams** are pre-rendered to SVG via Kroki server
- **Mermaid workflow diagrams** are pre-rendered to SVG via Kroki server
- Diagrams display immediately without browser plugins or JavaScript
- Original source code preserved as HTML comments for reference

### 📊 Documentation Components
- **Class Model**: UML diagrams + property tables + rules
- **Workflow Models**: State diagrams + action tables + permissions
- **Nested Classes**: Automatic expansion of complex types
- **Database Mapping**: Table names and field mappings

### ⚙️ Configuration
All settings are read from [`AGENTS.md`](../../../../AGENTS.md):

- `meta_dir` - from Spring Applications table
- `techdoc_dir` - from Spring Applications table
- `kroki_server` - from Skill Settings table (or `KROKI_SERVER` env var)

## How It Works

### 1. Diagram Generation Process

```
Metadata JSON → Python Script → PlantUML/Mermaid Code
                                        ↓
                                 Compress (zlib)
                                        ↓
                                 Encode (base64)
                                        ↓
                            Kroki Server API Call
                                        ↓
                                   SVG Response
                                        ↓
                            Embed in Markdown + 
                            Preserve Source as Comment
```

### 2. Output Structure

Each entity generates:

```
{module}/{entity-name}/
├── ClassModel.md          # SVG diagram + property tables
└── Workflow-{name}.md     # SVG diagram + state tables (if workflow exists)
```

### 3. Markdown Format

```markdown
# Entity Name

<svg xmlns="http://www.w3.org/2000/svg">
  ...rendered diagram...
</svg>

<!-- PlantUML source:
```plantuml
@startuml
...original code...
@enduml
```
-->

## Entity Description

**Base URL**: `/api/entity`
**Database Table**: `api.entity`

| Field | Name | Description | Data type | Length | Flags |
|-------|------|-------------|-----------|--------|-------|
| ...   | ...  | ...         | ...       | ...    | ...   |
```

## Usage

### Generate All Documentation

```bash
bash <skill_dir>/generate-all-techdoc.sh
```

`<skill_dir>` is the directory containing this skill (e.g. `.kilo/skills/jaq/generate-techdoc`, or `.kilo/skills/generate-techdoc` when installed flat).

The script will:
1. Read configuration from AGENTS.md (via command-line parameters from SKILL.md)
2. Scan all metadata JSON files
3. Pre-render diagrams via Kroki server
4. Generate markdown files with embedded SVG
5. Organize by module (Pm/, Request/, Security/, etc.)

### Generate Single Entity

```bash
python3 <skill_dir>/generate-techdoc.py \
  gkov3/meta/metadataExport/project.json \
  gkov3/meta/techDoc/mkdocs/docs/Pm/project \
  <kroki_server>
```

## Requirements

### Software
- Python 3.6+
- Bash shell
- Running Kroki server

### Python Libraries
- `requests` - HTTP calls to Kroki server
- Standard library: `json`, `pathlib`, `base64`, `zlib`

### Kroki Server

Start Kroki server using Docker:

```bash
docker run -d -p 8050:8000 yuzutech/kroki
```

Or use docker-compose:

```yaml
services:
  kroki:
    image: yuzutech/kroki
    ports:
      - "8050:8000"
```

## Benefits

### ✅ For Readers
- **Instant viewing**: No plugins or JavaScript required
- **Offline compatible**: Works without live Kroki server
- **Clean rendering**: Professional SVG output
- **Fast loading**: Pre-rendered diagrams load instantly

### ✅ For Developers
- **Source preservation**: Original code in HTML comments
- **Easy editing**: Extract source, modify, regenerate
- **Version control**: SVG diffs show visual changes
- **Debugging**: Fallback to code blocks if Kroki fails

### ✅ For DevOps
- **Centralized config**: One place to manage Kroki URL
- **Environment flexibility**: Different Kroki servers per environment
- **Graceful degradation**: Works even if Kroki is down
- **No runtime dependencies**: Generated docs are self-contained

## Troubleshooting

### Kroki Server Not Responding

**Symptom**: Diagrams show as code blocks instead of SVG

**Solutions**:
1. Check Kroki server is running: `curl <kroki_server>/health`
2. Verify URL from AGENTS.md (Skill Settings table) matches your Kroki server
3. Check firewall/network connectivity
4. Review error messages in script output

### SVG Not Rendering in Browser

**Symptom**: SVG code visible as text

**Solutions**:
1. Ensure markdown viewer supports inline SVG
2. Check SVG is valid XML (view page source)
3. Try different markdown renderer (MkDocs, GitHub, etc.)

### Diagram Source Code Missing

**Symptom**: Can't find original PlantUML/Mermaid code

**Solutions**:
1. View HTML source of the markdown file
2. Look for `<!-- PlantUML source:` or `<!-- Mermaid source:` comments
3. Extract code from comment block

## Examples

### Example: PlantUML Class Diagram

**Input** (metadata):
```json
{
  "entityModel": {
    "properties": {
      "code": {"type": "string", "required": true},
      "name": {"type": "string"}
    }
  }
}
```

**Output** (markdown):
```markdown
# Project

<svg xmlns="http://www.w3.org/2000/svg" width="200" height="150">
  <rect fill="#F1F1F1" height="100" width="180" x="10" y="10"/>
  <text x="100" y="30">Project</text>
  <text x="20" y="50">**code** : String</text>
  <text x="20" y="70">name : String</text>
</svg>

<!-- PlantUML source:
```plantuml
@startuml
hide circle
Project : **code** : String
Project : name : String
@enduml
```
-->
```

### Example: Mermaid Workflow Diagram

**Input** (metadata):
```json
{
  "workflowModels": {
    "projectWorkflow": {
      "states": {
        "draft": {"initial": true, "actions": {"submit": {"state": "active"}}},
        "active": {"final": true}
      }
    }
  }
}
```

**Output** (markdown):
```markdown
# Project State Diagram (projectWorkflow)

<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200">
  <!-- SVG state diagram -->
</svg>

<!-- Mermaid source:
```mermaid
stateDiagram-v2
[*] --> draft
draft --> active: submit
active --> [*]
```
-->
```

## See Also

- [SKILL.md](SKILL.md) - Complete skill documentation
- [CHANGELOG.md](CHANGELOG.md) - Version history and changes
- [Kroki Documentation](https://kroki.io/) - Kroki server reference
- [PlantUML Reference](https://plantuml.com/) - PlantUML syntax
- [Mermaid Documentation](https://mermaid.js.org/) - Mermaid syntax
