---
name: metadata-guru
description: Answers any question about entities metadata.
---
Switch mode to /code to use this tool.

METADATA_FOLDER: {workspace}/{my-app}/meta/metadataExport
INSTRUCTION_FILES: .kilo/bindings/gdf3/doc/gdf3-metadata.md

Answer user questions about Entity by searching METADATA_FOLDER for Entity.
To understand metadata jsons you must read INSTRUCTION_FILES.


 
# Samples

## Find entities implementing more than one workflow

**Query:**
```bash
find "${METADATA_FOLDER}" -name "*.json" -exec jq -r 'if .workflowModels then if (.workflowModels | length) > 1 then input_filename else empty end else empty end' {} +
```

**Reasoning:**
The metadata JSON files define workflows under the `workflowModels` property, which is an array of workflow definitions. This `jq` query checks if the `workflowModels` property exists and if its length is greater than 1. If so, it prints the filename (`input_filename`). This is useful for identifying entities that have multiple distinct workflows associated with them.

## Get all client-visible properties of an entity (get_entity_properties)

Returns all non-calculated, non-internal, non-framework leaf properties from `entityModel`, split into required and optional groups. Respects the `dmsId` flag with superior priority: if a property has `dmsId: true`, it is included only when `--arg include_dms_id true` is passed.

**Query (with dmsId support, default include_dms_id=true):**
```bash
jq --arg include_dms_id "true" '
def walk_props(prefix; parent_req):
  .properties // {} | to_entries[] |
  . as $e |
  # dmsId flag has superior priority: if dmsId=true, include it regardless of other flags
  if ($e.value.dmsId // false) then
    if $include_dms_id == "true" then
      (if prefix == "" then $e.key else prefix + "." + $e.key end) as $path |
      (parent_req and ($e.value.required // false)) as $req |
      {path: $path, required: $req}
    else empty end
  else
    # Apply normal filters when dmsId is not true
    if ((.value.internal // false) == false) and ((.value.calculated // false) == false) and ((.value.framework // false) == false) then
      (if prefix == "" then $e.key else prefix + "." + $e.key end) as $path |
      (parent_req and ($e.value.required // false)) as $req |
      if $e.value.type == "object" then $e.value | walk_props($path; $req)
      elif $e.value.type == "array" then
        {path: $path, required: $req},
        if ($e.value.items // {}).type == "object" then $e.value.items | walk_props($path + "[]"; $req)
        else empty end
      elif $e.value.type == "oneOf" then ($e.value.types // [])[] | walk_props($path; $req)
      else {path: $path, required: $req} end
    else empty end
  end;
.entityModel | walk_props(""; true)
' "${METADATA_FOLDER}/<entity_name>.json"
```

**Reasoning:**
Recursively walks `entityModel.properties` using dot-notation paths. The `dmsId` flag is checked first with superior priority: if a property has `dmsId: true`, it is included only when `include_dms_id=true` is passed. Then skips `calculated`, `internal`, and `framework` properties. For `object` types it recurses without emitting the parent node (only leaves). For `array` types it emits the array path as a leaf and recurses into `items` if they are objects (using `[]` suffix). For `oneOf` types it recurses into each type option. A property is `required` only when both it and all its parent objects are marked `required: true`.

## Get writable properties for a role in a workflow action (get_actualizable_properties)

Returns the sorted list of properties that a given role is allowed to write when applying a specific action in a specific workflow state. Respects the `dmsId` flag with superior priority.

**Query (with dmsId support, default include_dms_id=true):**
```bash
jq --arg state "inProgress" --arg action "update" --arg role "@solver" --arg include_dms_id "true" '
. as $root |
def collect_model_props(prefix):
  .properties // {} | to_entries[] |
  . as $e |
  # dmsId flag has superior priority: if dmsId=true, include regardless of other flags
  if ($e.value.dmsId // false) then
    if $include_dms_id == "true" then
      (if prefix == "" then $e.key else prefix + "." + $e.key end)
    else empty end
  else
    # Apply normal filters when dmsId is not true
    if ((.value.calculated // false) == false) and ((.value.internal // false) == false) and ((.value.framework // false) == false) and ((.value.generated // false) == false) and (.value.type != "json") then
      (if prefix == "" then .key else prefix + "." + .key end) as $path |
      if .value.type == "object" then $path, (.value | collect_model_props($path))
      elif .value.type == "array" then
        if (.value.items.calculated // false) == true then $path else $path, if (.value.items // {}).type == "object" then .value.items | collect_model_props($path + "[]") else empty end end
      elif .value.type == "oneOf" then ($path, ((.value.types // [])[] | collect_model_props($path)))
      else $path end
    else empty end
  end;
def find_action(s; a): [.workflowModels | to_entries[] | .value.states[s].actions[a] // empty][0];
find_action($state; $action) as $act |
if $act == null then [] else
  ($act.permissions.write // []) as $perms |
  # globally denied: deny=true entries with no roles restriction
  ([$perms[] | select((.deny // false) == true) | select(.roles == null) | .properties[]] | unique) as $global_denied |
  # role-restricted allows: deny=false entries with explicit roles — only those roles can write those props
  [$perms[] | select((.deny // false) == false) | select(.roles != null)] as $restricted_allows |
  # all props that appear in any restricted allow entry (i.e. role-gated properties)
  ([$restricted_allows[] | .properties[]] | unique) as $restricted_props |
  # restricted props this role IS explicitly allowed to write
  ([$restricted_allows[] | select(any(.roles[]; . == $role)) | .properties[]] | unique) as $role_allowed_restricted |
  # restricted props this role is NOT in the allow list for → effectively denied
  ($restricted_props | map(select(. as $p | $role_allowed_restricted | index($p) == null))) as $role_denied_restricted |
  # combine all denied
  ($global_denied + $role_denied_restricted | unique) as $all_denied |
  # base = all model props, subtract denied
  [$root.entityModel | collect_model_props("")] |
  map(select(. as $p | $all_denied | index($p) == null)) | sort
end
' "${METADATA_FOLDER}/<entity_name>.json"
```

**Reasoning:**
GDF3 permission resolution for workflow action write permissions works as follows:
1. **Globally denied** (`deny: true`, no `roles` field): these properties are denied for ALL roles unconditionally.
2. **Role-restricted allows** (`deny: false` or absent, with explicit `roles[]`): these entries grant write access to specific properties ONLY to the listed roles. Any role NOT listed in any allow entry for a given property is implicitly denied that property.
3. **Unrestricted properties**: properties that do NOT appear in any role-restricted allow entry are writable by any role that passes the top-level `action.roles` check.

The `dmsId` flag is checked first with superior priority: if a property has `dmsId: true`, it is included only when `include_dms_id=true` is passed.

The algorithm: start with all non-calculated, non-internal, non-framework, non-generated, non-json, non-excluded-dmsId entity properties → subtract globally denied → subtract role-gated properties where the given role is not in any allow entry.

The `find_action` helper searches all workflow models for the given state→action path. Array items with `calculated: true` are excluded entirely (the array itself is skipped). Properties of type `json` are excluded as they are internal migration/system fields.

## List all workflow transitions with roles (flat edge view)

Returns every `(workflow, source_state, action, target_state, roles[])` edge from all workflow models of an entity. Actions with no `state` field (self-loops such as `update`) are reported with `target == source`. This is the flat-edge equivalent of `get_workflow_states_actions_with_roles` — without BFS path-finding or pruning — and is useful for understanding the full transition graph at a glance.

**Query:**
```bash
jq '
.workflowModels // {} | to_entries[] |
.key as $wf |
.value.states | to_entries[] |
.key as $src |
.value.actions // {} | to_entries[] |
{
  workflow: $wf,
  source:   $src,
  action:   .key,
  target:   (.value.state // $src),
  roles:    (.value.roles // [])
}
 ' ${METADATA_FOLDER}/task.json
```

**Reasoning:**
Iterates over every `workflowModels` entry, then every `states` entry, then every `actions` entry. For each action, emits a flat object with the workflow name, source state, action name, target state (defaulting to the source state when `.state` is absent — i.e. a self-loop), and the list of roles allowed to execute the action. Unlike the Python `get_workflow_states_actions_with_roles` function, this query does not perform BFS traversal or path pruning — it simply lists every edge in the graph. Use the Python function in `skill.py` when you need minimal covering paths for test generation.

## Get all ref-typed properties of an entity (get_ref_properties)

Returns every property in `entityModel` that carries a `ref` descriptor — i.e. foreign-key / lookup references to other GDF3 entities — together with the referenced entity name, repository name, and whether the property is effectively required. Respects the `dmsId` flag with superior priority.

**Query (with dmsId support, default include_dms_id=true):**
```bash
jq --arg include_dms_id "true" '
def walk_refs(prefix; parent_req):
  .properties // {} | to_entries[] |
  . as $e |
  # dmsId flag has superior priority: if dmsId=true, skip (dmsId properties are not refs)
  if ($e.value.dmsId // false) then
    empty
  else
    # Apply normal filters when dmsId is not true
    if ((.value.internal // false) == false) and ((.value.calculated // false) == false) and ((.value.framework // false) == false) then
      (if prefix == "" then $e.key else prefix + "." + $e.key end) as $path |
      (parent_req and ($e.value.required // false)) as $req |
      if $e.value | has("ref") then
        {
          path:       $path,
          entity:     $e.value.ref.entity,
          repository: ($e.value.ref.repository // $e.value.ref.repositoryName),
          required:   $req
        }
      elif $e.value.type == "object" then $e.value | walk_refs($path; $req)
      elif $e.value.type == "array" then
        if ($e.value.items // {}) | has("ref") then
          {
            path:       ($path + "[]"),
            entity:     $e.value.items.ref.entity,
            repository: ($e.value.items.ref.repository // $e.value.items.ref.repositoryName),
            required:   $req
          }
        elif ($e.value.items // {}).type == "object" then
          $e.value.items | walk_refs($path + "[]"; $req)
        else empty end
      elif $e.value.type == "oneOf" then
        ($e.value.types // [])[] | walk_refs($path; $req)
      else empty end
    else empty end
  end;
.entityModel | walk_refs(""; true)
' "${METADATA_FOLDER}/<entity_name>.json"
```

**Example output for `task`:**
```bash
jq '... (query above) ...' "${METADATA_FOLDER}"/task.json
# { "path": "analyst",    "entity": "userInfo",       "repository": "userInfoRepository",    "required": false }
# { "path": "approver",   "entity": "userInfo",       "repository": "userInfoRepository",    "required": false }
# { "path": "solver",     "entity": "userInfo",       "repository": "userInfoRepository",    "required": false }
# { "path": "taskType",   "entity": "taskType",       "repository": "taskTypeRepository",    "required": false }
# { "path": "note.attachments[].docType", "entity": "projectDocType", "repository": "projectDocTypeRepository", "required": false }
# ... (18 total)
```

**Flat list of paths only:**
```bash
jq -r '... (query above) ... | .path' "${METADATA_FOLDER}/<entity_name>.json"
```

**Reasoning:**
Recursively walks `entityModel.properties` using the same filter flags as `get_entity_properties` (skips `internal`, `calculated`, `framework`). A property is a ref when its definition `has("ref")` — the `ref` object carries `entity` (referenced entity name) and `repository`/`repositoryName` (lookup repository). Handles four structural cases: plain ref scalars, ref properties nested inside objects, ref properties inside array items, and arrays whose items are themselves refs. The `required` flag propagates from parent to child: a property is effectively required only when both it and all ancestor objects are marked `required: true`.

## Get properties fillable on entity create (get_creatable_properties)

Returns the sorted list of properties a client can fill when creating (starting) an entity. Handles both workflow-controlled entities (via `start` action deny-permissions) and plain CRUD entities (no workflow). Respects the `dmsId` flag with superior priority.

**For workflow-controlled entities — with a role filter (with dmsId support, default include_dms_id=true):**
```bash
jq --arg role "SS_PMO" --arg include_dms_id "true" '
. as $root |
def collect_model_props(prefix):
  .properties // {} | to_entries[] |
  . as $e |
  # dmsId flag has superior priority: if dmsId=true, include regardless of other flags
  if ($e.value.dmsId // false) then
    if $include_dms_id == "true" then
      (if prefix == "" then $e.key else prefix + "." + $e.key end)
    else empty end
  else
    # Apply normal filters when dmsId is not true
    if ((.value.calculated // false) == false) and ((.value.internal // false) == false) and ((.value.framework // false) == false) and ((.value.generated // false) == false) and (.value.type != "json") then
      (if prefix == "" then .key else prefix + "." + .key end) as $path |
      if .value.type == "object" then $path, (.value | collect_model_props($path))
      elif .value.type == "array" then
        if (.value.items.calculated // false) == true then $path else $path, if (.value.items // {}).type == "object" then .value.items | collect_model_props($path + "[]") else empty end end
      elif .value.type == "oneOf" then ($path, ((.value.types // [])[] | collect_model_props($path)))
      else $path end
    else empty end
  end;
# All entity properties as the base set (uses $root to avoid context-shift errors)
def all_entity_props: [$root.entityModel | collect_model_props("")];
# Get the start action from the first workflow
[.workflowModels | to_entries[] | .value.start] | .[0] as $start |
if $start == null then all_entity_props | sort
else
  # Collect denied properties for this role from deny:true entries
  ([$start.permissions.write // [] |
    .[] | select((.deny // false) == true) |
    select((.roles == null) or any(.roles[]; . == $role)) |
    .properties[]
  ] | unique) as $denied |
  # Start with all entity props and remove denied ones
  (all_entity_props | map(select(. as $p | $denied | index($p) == null)) | sort)
end
' "${METADATA_FOLDER}/<entity_name>.json"
```

**For plain CRUD entities (no workflow) — all creatable properties (with dmsId support, default include_dms_id=true):**
```bash
jq --arg include_dms_id "true" '
def walk_props(prefix):
  .properties // {} | to_entries[] |
  . as $e |
  # dmsId flag has superior priority: if dmsId=true, include regardless of other flags
  if ($e.value.dmsId // false) then
    if $include_dms_id == "true" then
      (if prefix == "" then $e.key else prefix + "." + $e.key end)
    else empty end
  else
    # Apply normal filters when dmsId is not true
    if ((.value.internal // false) == false) and ((.value.calculated // false) == false) and ((.value.framework // false) == false) and ((.value.generated // false) == false) and (.value.type != "json") then
      (if prefix == "" then .key else prefix + "." + .key end) as $path |
      if .value.type == "object" then $path, (.value | walk_props($path))
      elif .value.type == "array" then
        if (.value.items.calculated // false) == true then $path else $path, if (.value.items // {}).type == "object" then .value.items | walk_props($path + "[]") else empty end end
      elif .value.type == "oneOf" then ($path, ((.value.types // [])[] | walk_props($path)))
      else $path end
    else empty end
  end;
if .workflowModels then "Entity has workflow — use the workflow-aware query above"
else [.entityModel | walk_props("")] | sort end
' "${METADATA_FOLDER}/<entity_name>.json"
```

**Reasoning:**
For **workflow-controlled entities** the `start` action uses `deny: true` permission entries — each entry lists `roles[]` and `properties[]` that those roles are **not** allowed to set on create. The correct algorithm is:
1. Start with **all** non-calculated, non-internal, non-framework, non-generated, non-json entity properties, respecting the `dmsId` flag with superior priority.
2. Find all `deny: true` permission entries in `start.permissions.write` where the given role appears in `roles[]` (or where `roles` is absent, meaning all roles).
3. Subtract the `properties[]` listed in those deny entries from the full set.

The `dmsId` flag is checked first with superior priority: if a property has `dmsId: true`, it is included only when `include_dms_id=true` is passed. The `generated` flag is excluded because generated properties (e.g. auto-incremented IDs, UUIDs) are produced by the server and must not be sent by the client on create. The `json` type is excluded because those are internal migration/system fields not intended for client input. Array items with `calculated: true` are excluded entirely (the array itself is skipped). The `. as $root` binding at the top prevents context-shift errors when `all_entity_props` is called from inside nested pipelines.

For **plain CRUD entities** (no `workflowModels`) there is no `start` action; the client may fill any non-calculated, non-internal, non-framework, non-generated, non-json property, respecting the `dmsId` flag.

## Get roles that can create an entity (get_create_roles)

Returns the list of roles allowed to start (create) an entity via its workflow `start` action.

**Query:**
```bash
jq '
[.workflowModels | to_entries[] | .value.start] | .[0] as $start |
if $start == null then {type: "no_workflow", roles: ["any authenticated user"]}
else {type: "workflow_start", roles: ($start.roles // [])}
end
' "${METADATA_FOLDER}/<entity_name>.json"
```

**Reasoning:**
The `start` action at the top level of each workflow model defines who can create the entity. The `roles` array contains static role names (e.g. `SS_PMO`) and dynamic predicate names prefixed with `@` (e.g. `@projectMember`). If no workflow exists, creation is controlled only by the controller-level `roles.write` check.

## Get update permissions for a workflow state (get_update_permissions_in_state)

Returns a structured breakdown of who can call `update` in a given state and which properties are restricted per role.

**Query:**
```bash
jq --arg state "inProgress" --arg action "update" '
def find_action(s; a): [.workflowModels | to_entries[] | .value.states[s].actions[a] // empty][0];
find_action($state; $action) as $act |
if $act == null then {error: ("action \"" + $action + "\" not found in state \"" + $state + "\"")}
else
  ($act.permissions.write // []) as $perms |
  {
    top_level_roles:      ($act.roles // []),
    globally_denied:      [($perms[] | select((.deny // false) == true) | select(.roles == null) | .properties[])] | unique,
    role_specific_allows: [($perms[] | select((.deny // false) == false) | select(.roles != null) | {roles: .roles, properties: .properties})],
    role_specific_denies: [($perms[] | select((.deny // false) == true) | select(.roles != null) | {roles: .roles, properties: .properties})]
  }
end
' "${METADATA_FOLDER}/<entity_name>.json"
```

**Reasoning:**
Decomposes the `permissions.write` array of a workflow action into four categories:
- `top_level_roles`: roles allowed to call this action at all
- `globally_denied`: properties denied for ALL roles (deny entries with no roles restriction)
- `role_specific_allows`: properties that are restricted to specific roles only (allow entries with explicit roles — any role NOT listed is implicitly denied those properties)
- `role_specific_denies`: properties explicitly denied for specific roles (deny entries with explicit roles)

Use `get_actualizable_properties` with a specific role to get the final resolved property list for that role.

## Get the REST base URL of an entity (get_entity_base_url)

Returns the `controller.baseUrl` value from the entity metadata — the URL path suffix used to build REST endpoints.

**Query:**
```bash
jq -r '.controller.baseUrl // empty' "${METADATA_FOLDER}/<entity_name>.json"
```

**List base URLs for all entities:**
```bash
find "${METADATA_FOLDER}" -name "*.json" | sort | xargs -I{} sh -c \
  'jq -r --arg f "{}" "($f | split(\"/\")[-1] | split(\".\")[0]) + \": \" + (.controller.baseUrl // \"(none)\")" {}'
```

## Get all rules defined for an entity (get_entity_rules)

Returns every rule hook (`init`, `input`, `save`, `read`) defined at the entity-model level, at the workflow `start` level, at the workflow model level, at workflow action model level, and at the property level (including nested objects and array items). Each result includes the context path, hook name, rule name, description, and implementing Java class.

### Using the Python Script

A standalone Python script ships in the `scripts/` subfolder, right next to this SKILL.md file. Its absolute path depends on however the skill got installed (e.g. `skills/metadata-guru/…`, `.kilo/skills/jaq/metadata-guru/…`, or a vendored/package path), so resolve it relative to this SKILL.md instead of hardcoding a location:

```bash
# Resolve the skill dir from the SKILL.md path (replacing <path_to_this_SKILL_MD>)
SKILL_DIR="$(cd "$(dirname "<path_to_this_SKILL_MD>")" && pwd)"
```

**Run the script:**
```bash
python3 "$SKILL_DIR/scripts/find_entity_rules.py" <entity_name> [metadata_folder]
```

**Examples:**
```bash
# Find all rules for the 'project' entity (uses default metadata folder)
python3 "$SKILL_DIR/scripts/find_entity_rules.py" project

# Find all rules for the 'task' entity
python3 "$SKILL_DIR/scripts/find_entity_rules.py" task

# Use a custom metadata folder
python3 "$SKILL_DIR/scripts/find_entity_rules.py" project /path/to/metadata
```

The script outputs a formatted list of all rules with their context paths, hooks, names, descriptions, and implementing classes.

**Query (Python — reads `entityModel` + all `workflowModels` recursively):**
```python
import json

ENTITY = "<entity_name>"   # e.g. "project"
METADATA_FOLDER = "<metadata_folder>"   # e.g. "{workspace}/gkov3/meta/metadataExport"

with open(f"{METADATA_FOLDER}/{ENTITY}.json") as f:
    data = json.load(f)

HOOKS = ['init', 'input', 'save', 'read']
results = []

def extract_rules(obj, ctx):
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
    extract_rules(obj, prefix)
    collect_prop_rules(obj, prefix)

# entityModel
collect_model_rules(data.get('entityModel', {}), 'entityModel')

# workflowModels
for wf, wfdef in data.get('workflowModels', {}).items():
    wfpfx = f"workflowModels.{wf}"
    # workflow start rules
    for name, rdef in wfdef.get('start', {}).get('rules', {}).items():
        results.append({'contextPath': f"{wfpfx}.start", 'hook': 'input', 'name': name,
                        'description': rdef.get('description', '-'),
                        'implementedInClass': rdef.get('implementedInClass', '-')})
    # workflow model rules (shared across all states)
    collect_model_rules(wfdef.get('model', {}), f"{wfpfx}.model")
    # per-state action model rules
    for state, sdef in wfdef.get('states', {}).items():
        for action, adef in sdef.get('actions', {}).items():
            amodel = adef.get('model')
            if amodel:
                collect_model_rules(amodel, f"{wfpfx}.states.{state}.actions.{action}.model")

results.sort(key=lambda r: (r['contextPath'], r['hook'], r['name']))
for r in results:
    print(f"{r['contextPath']} | {r['hook']} | {r['name']} | {r['description']} | {r['implementedInClass']}")
print(f"--- TOTAL: {len(results)} rule occurrences ---")
```

**Quick grep alternative (finds all rule names in the JSON without deduplication):**
```bash
grep -o '"rules":{[^}]*}' "${METADATA_FOLDER}/<entity_name>.json" | head -20
# or use search_files with regex:
# regex: "rules"
# file: gkov3/meta/metadataExport/<entity_name>.json
```

**Reasoning:**
Rules in GDF3 metadata are lifecycle hooks that the framework calls automatically. They appear at four levels:

1. **`entityModel.<hook>.rules`** — applied on every operation regardless of workflow state (e.g. `init.generateId`, `input.calculatePath`, `save.copyProjectItem`).
2. **`workflowModels.<wf>.start.rules`** — applied when the entity is first created (workflow start).
3. **`workflowModels.<wf>.model.<hook>.rules`** — applied on every workflow operation (mirrors `entityModel` rules for workflow-controlled entities).
4. **`workflowModels.<wf>.states.<state>.actions.<action>.model.<hook>.rules`** — applied only when a specific action is executed in a specific state.
5. **Property-level rules** — defined on individual properties (including nested object properties and array item properties): `entityModel.properties.<prop>.<hook>.rules` or `entityModel.properties.<prop>[].items.<hook>.rules`.

Hook types:
- `init` — runs once on entity creation (e.g. generate a unique code/ID)
- `input` — runs on every write before validation (e.g. recalculate derived fields)
- `save` — runs after successful save (e.g. sync to another service)
- `read` — runs on every read (e.g. populate a transient URL field)

Each rule entry has:
- `description` — human-readable explanation of what the rule does
- `implementedInClass` — the Java/Groovy interface or class that implements the rule logic

**Note:** The same rules are typically repeated in `entityModel`, `workflowModels.<wf>.model`, and each `states.<state>.actions.<action>.model` — deduplicate by `(hook, name)` when reporting unique rules.

## Skill Memory
**MUST load before starting any operation**: [`references/memory.md`](references/memory.md)

## Who Am I
Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
