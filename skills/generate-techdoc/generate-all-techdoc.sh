#!/bin/bash
# Generic batch generator for all entities - receives parameters from caller (LLM evaluating SKILL.md)
# Generated/modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR" && git rev-parse --show-toplevel)"
GENERATOR="$SCRIPT_DIR/generate-techdoc.py"

if [[ $# -lt 4 ]]; then
    echo "Usage: $0 <meta_dir> <techdoc_dir> <kroki_server> <app_name>" >&2
    echo "  meta_dir      - source directory containing metadata JSON files (e.g. project/meta/metadataExport)" >&2
    echo "  techdoc_dir   - target directory for generated documentation (e.g. project/meta/techDoc)" >&2
    echo "  kroki_server  - URL of Kroki server for diagram rendering (kroki_server from AGENTS.md Skill Settings table or KROKI_SERVER env var)" >&2
    echo "  app_name      - application name from AGENTS.md" >&2
    exit 1
fi

META_DIR="$1"
TECHDOC_DIR="$2"
KROKI_SERVER="$3"
APP_NAME="$4"

METADATA_DIR="${REPO_ROOT}/${META_DIR}"
OUTPUT_DIR="${REPO_ROOT}/${TECHDOC_DIR}/mkdocs/docs"

echo "Generating documentation for all entities..."
echo "App: $APP_NAME"
echo "Metadata: $METADATA_DIR"
echo "Output: $OUTPUT_DIR"
echo "Kroki Server: $KROKI_SERVER"
echo ""

# Verify metadata directory exists
if [ ! -d "$METADATA_DIR" ]; then
    echo "Error: Metadata directory not found: $METADATA_DIR"
    exit 1
fi

# Clean and create output directory (docs only, preserve mkdocs root)
MKDOCS_ROOT="$(dirname "$OUTPUT_DIR")"
rm -rf "$OUTPUT_DIR"
mkdir -p "$OUTPUT_DIR"

# Copy template files to mkdocs root
TEMPLATE_DIR="$SCRIPT_DIR/templates"
if [ -f "$TEMPLATE_DIR/mkdocs.yml" ]; then
    sed "s/{{APP_NAME}}/$APP_NAME/g" "$TEMPLATE_DIR/mkdocs.yml" > "$MKDOCS_ROOT/mkdocs.yml"
    echo "Copied mkdocs.yml to $MKDOCS_ROOT"
fi

# Copy extra.css to stylesheets directory
if [ -f "$TEMPLATE_DIR/extra.css" ]; then
    mkdir -p "$MKDOCS_ROOT/docs/stylesheets"
    cp "$TEMPLATE_DIR/extra.css" "$MKDOCS_ROOT/docs/stylesheets/extra.css"
    echo "Copied extra.css to $MKDOCS_ROOT/docs/stylesheets"
fi

# Create index
cat > "$OUTPUT_DIR/index.md" << EOF
# ${APP_NAME} Technical Documentation

Complete technical documentation automatically generated from metadata.

Generated: $(date)

---

<!-- Generated/modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash -->

*Generated/modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash*
EOF

# Process all JSON files
count=0
success=0
failed=0

for json_file in "$METADATA_DIR"/*.json; do
    [ -e "$json_file" ] || continue
    
    filename=$(basename "$json_file" .json)
    
    # Extract module from modules array in JSON metadata (use first module if multiple)
    module=$(python3 - "$json_file" <<'PYEOF'
import json
import sys

try:
    with open(sys.argv[1], 'r') as f:
        data = json.load(f)
    
    modules = data.get('modules', [])
    if modules and len(modules) > 0:
        # Use first module if multiple modules are defined
        print(modules[0])
    else:
        print('')
except:
    print('')
PYEOF
)
    
    # Use module name directly as category folder, fallback to "Other" if empty
    if [[ -z $module ]]; then
        category="Other"
    else
        # Capitalize first letter for folder name (pm -> Pm, security -> Security, etc.)
        category="$(echo ${module:0:1} | tr '[:lower:]' '[:upper:]')${module:1}"
    fi
    
    # Convert camelCase to kebab-case for directory name
    dir_name=$(echo "$filename" | sed 's/\([A-Z]\)/-\1/g' | sed 's/^-//' | tr '[:upper:]' '[:lower:]')
    
    output_entity_dir="$OUTPUT_DIR/$category/$dir_name"
    mkdir -p "$output_entity_dir"
    
    echo "[$count] $filename -> $category/$dir_name (module: $module)"
    
    # Generate documentation with Kroki server URL
    if python3 "$GENERATOR" "$json_file" "$output_entity_dir" "$KROKI_SERVER" > /dev/null 2>&1; then
        success=$((success + 1))
    else
        echo "  FAILED"
        failed=$((failed + 1))
    fi
    
    count=$((count + 1))
done

echo ""
echo "========================================="
echo "Done! Processed $count entities"
echo "Success: $success"
echo "Failed: $failed"
echo "Output in: $OUTPUT_DIR"
echo "========================================="

exit 0
