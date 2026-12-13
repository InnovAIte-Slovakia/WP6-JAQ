---
name: random-walk-test
description: Generates and executes an adversarial chaos test scenario against a GDF3 entity API. Designs attack sequences using the endpoint catalogue AND metadata (workflow graph, entity properties, init rules), then probes edge cases, boundary violations, wrong-state transitions, type confusion, RQL injection, and HTTP verb abuse. Produces a Python runner script, raw JSON results, and a structured markdown report with a chronological summary table and evidence chapters. Use this skill when asked to run a random scenario, chaos test an API, try to break an entity with weird inputs, or generate an adversarial test. Also triggers on phrases like "try to break", "chaos test", "adversarial test", "fuzz the API", "probe edge cases", "what happens if I do X wrong", or "test weird inputs on entity Y".
---

## Prompt Format

```
random-walk-test <entity> --user <username> --password <password> [--calls <number>]
```

**Parameters:**
| Param | Required | Default |
|-------|----------|---------|
| entity | Yes | - |
| user | Yes | - |
| password | Yes | - |
| calls | No | 15 (minimum) |

**Examples:**
```
random-walk-test task --user admin --password secret123
random-walk-test project --user testuser --password mypass --calls 30
random-walk-test slachr --user john --password john123 --calls 25
```

Parse these from the prompt and pass them to the runner template.

# Random Walk (Chaos) Skill

Adversarial chaos testing for GDF3 entity APIs. Goal: discover unexpected behaviour, wrong error codes, missing validations, and state machine violations.

**Philosophy:** Design attack categories from common sense + endpoint catalogue. Read metadata (workflow graph, entity properties, init rules) **before** writing the scenario to get real action names, property names, required references, and state names. Use metadata *after* execution only to explain surprising results.

---

## Entity Selection

**No entity specified** → list available metadata files and ask the user to pick one (or "all"):

```bash
# meta_dir is read from AGENTS.md → ## Agent Configuration → Spring Applications table
META_DIR="<project>/meta/metadataExport"
names = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(f'./{META_DIR}/*.json'))
print('\n'.join(names))
```

- **Single entity** → proceed with single-entity flow below.
- **Multiple entities** → combine into one script; interleave calls; use entity keys `A`, `B`, …; output to `plans/<entityA>_<entityB>_<N>/`.
- **All** → run one combined multi-entity scenario across every entity.

Do NOT proceed until the user answers if no entity was specified.

---

## Step 0 — Create Output Directory

**Do this immediately after the entity is known, before any other step.**

```bash
INDEX=$(ls plans/ | grep -c "^<entity>_" | echo "0")
INDEX=$((INDEX + 1))
mkdir -p plans/<entity>_${INDEX}
```

Record `OUTPUT_DIR=plans/<entity>_${INDEX}`. Use this path for **all** output files in Steps 4, 5, 7, and 8. Never write files outside this directory.

For multiple entities, join names: `plans/<entityA>_<entityB>_${INDEX}/`.

---

## Step 1 — Resolve URLs

```python
import json

def get_local_url(catalogue_path="./endpoint-catalogue.json"):
    with open(catalogue_path) as f:
        cat = json.load(f)
    return cat["servers"][0]["url"].rstrip("/")

def find_base_url(entity_name, catalogue_path="./endpoint-catalogue.json"):
    with open(catalogue_path) as f:
        cat = json.load(f)
    for path in cat["paths"]:
        parts = path.strip("/").split("/")
        if len(parts) >= 2:
            seg2 = parts[1].split("?")[0].split("{")[0].rstrip("/")
            if seg2 == entity_name:
                return f"{parts[0]}/{seg2}"
    raise ValueError(f"Entity '{entity_name}' not found in endpoint catalogue")

# local_url from catalogue servers[0].url (should match the local_url field in AGENTS.md)
# entity base URL: find_base_url("task") → "pm/task"
# full URL: f"{local_url}/{entity_base_url}"
```

`meta_dir` comes from `AGENTS.md` → `## Agent Configuration` → Spring Applications table (`meta_dir` column matching `local_url`). Pass this value to scripts via command-line argument or environment variable.

---

## Step 2 — Read Workflow Graph + Find Live Entity

### 2a — Build workflow transition graph from metadata

```python
def load_workflow_graph(entity_name: str, meta_dir: str) -> dict:
    with open(f"{meta_dir}/{entity_name}.json") as f:
        meta = json.load(f)
    graph = {}
    for _, wf in meta.get("workflowModels", {}).items():
        for state_name, state_def in wf.get("states", {}).items():
            graph.setdefault(state_name, {})
            for action_name, action_def in (state_def.get("actions") or {}).items():
                to_state = action_def.get("state") or action_def.get("nextState") or action_def.get("toState") or "?"
                graph[state_name][action_name] = to_state
    return graph
```

**Print the graph before proceeding.** Use it to identify:
- Valid actions per state → use for happy-path calls
- Invalid actions per state → use for wrong-state attack calls
- Terminal states → use for double-action probes

### 2b — Find entity to attack

1. `GET {full_base_url}/?limit(1)` — use first result's `code`.
2. If empty → read `entityModel.init.rules`, resolve required refs, POST to create, then re-fetch with `sort(createdAt,desc)&limit(1)` to get the actual `code`.
3. Always load `entityModel.properties` (for property validation throughout the scenario).

> **Never assume sequential IDs.** Always fetch after creation.

---

## Step 3 — Design Scenario

**MANDATORY:** Minimum calls = value from `--calls` parameter (default 15). Cover ≥8 attack families. Non-action calls (GET, update body, verb confusion, RQL) must be ≥40% of total.

| # | Family | Example |
|---|--------|---------|
| 1 | Valid happy-path | valid action from current state → 201 |
| 2 | GET probe | fetch by ID, list with RQL |
| 3 | Wrong-state action | action not in graph for current state → 400 |
| 4 | Double action | same action twice → second is 400 |
| 5 | Fake action name | `YOLO_DESTROY_ALL` → 400 or 404 |
| 6 | Missing required fields | POST create with empty body → 400 |
| 7 | Fake ref | `parentItem: "PRJ-DOES-NOT-EXIST"` → 400 or 404 |
| 8 | Garbage body on action | `{"force":true,"sudo":true}` → 201 or 400 |
| 9 | RQL valid | `?workflow.state=inProgress&limit(5)` → 200 |
| 10 | RQL adversarial | deeply nested / malformed → 400 (not 500!) |
| 11 | HTTP verb confusion | PUT, DELETE → 405 |
| 12 | Boundary/overflow | 10k-char string, MAX_INT, negative → 400 |
| 13 | Type confusion | array where scalar expected, string where int expected → 400 |
| 14 | Cross-entity ID pollution | B's ID against A's endpoint → 404 or 400 |
| 15 | Null for property | `{"name": null}` → 400 or 200 |
| 16 | Concurrency/race | same action from two threads simultaneously |

**Checklist before coding:**
- [ ] ≥2 GET calls
- [ ] ≥1 valid RQL filter
- [ ] ≥1 adversarial/malformed RQL
- [ ] ≥1 HTTP verb confusion (DELETE or PUT)
- [ ] ≥1 boundary/overflow value
- [ ] ≥1 type confusion
- [ ] ≥1 fake action name
- [ ] ≥1 wrong-state action
- [ ] ≥1 double/repeat action

### RQL Syntax Rules

| ✅ Correct | ❌ Wrong |
|-----------|---------|
| `workflow.state=inProgress` | `workflow.state==inProgress` |
| `sort(createdAt,desc)` | `orderBy(createdAt)` |
| `limit(10)` | `?limit=10` |
| literal spaces in values | `%20` URL-encoded spaces |

Use single `=` for equality. `==` matches literal string `=value` (rarely useful).

---

## Step 4 — Write Python Runner

**Use the template at `.kilo/skills/jaq/random-walk-test/assets/runner_template.py`** (or `.kilo/skills/random-walk-test/assets/runner_template.py` if jaq was installed with `--flat`).

Copy it to `plans/<entity>_<N>/random_<entity>_scenario.py` and:
1. Set `ENTITY_NAME = "<entity>"`
2. Replace all `<placeholder>` values in SCENARIO CALLS with real action/property names from the graph and metadata
3. Add more calls until ≥15 (aim for 20+)
4. Resolve required refs in `resolve_entity_id()` if the fallback creation path is needed

The template already implements:
- `get_local_url()` / `find_base_url()` / `get_meta_dir()`
- `load_entity_properties()` + `check_body_properties()`
- `load_workflow_graph()` + `print_workflow_graph()`
- `fetch_entity_state()` — call before each action to update `current_state`
- `make_request()` — records `state_before`, `action_in_graph`, `graph_valid_actions`, curl, response into `results`
- `resolve_entity_id()` — fetch-first, create-only-if-empty fallback
- Saves all results to `random_results.json`

**Auth:** credentials from prompt arguments (`--user`, `--password`). `allow_redirects=False` on every request.

---

## Step 5 — Execute

```bash
python3 plans/<entity>_<N>/random_<entity>_scenario.py --user <username> --password <password> [--calls <number>]
```

Verify `random_results.json` was written and is valid JSON. **Do not proceed to Step 6 until the file exists.**

---

## Step 6 — Investigate Surprising Responses

Read the full `random_results.json`. For every call where the result is NOT self-evident from the graph, investigate:

**Skip** (self-evident):
- Action NOT in graph → 400 ✅
- Action IN graph → 201 ✅
- GET valid entity → 200 ✅
- GET fake ID → 404 ✅
- PUT/DELETE → 405 ✅

**Investigate** (surprising):
- Any 500
- Action NOT in graph → 201 (state machine bypassed?)
- Action IN graph → 400 (metadata drift vs running code?)
- 403 (which roles are required?)
- Wrong error code (e.g. `SCHEMA_VALIDATION_ERROR` instead of `WF_ACTION_UNAVAILABLE`)

**Evidence sources (in priority order):**
1. `random_results.json` — `state_before`, `action_in_graph`, `graph_valid_actions`, `response`
2. Workflow graph (Step 2a)
3. `{meta_dir}/<entity>.json` — `workflowModels`, `entityModel.init.rules`, `entityModel.input.rules`, `entityModel.properties`
4. `endpoint-catalogue.json`
5. Source code in `gkov3/bl/src/` (last resort)

**Known GDF3 patterns:**
- Schema validation fires **before** action name lookup → garbage body on fake action returns `SCHEMA_VALIDATION_ERROR` not `WF_ACTION_UNAVAILABLE`
- Workflow actions return `201` (not `200`) on success
- `WF_ACTION_UNAVAILABLE` params: `[actionName, currentState, workflowClass]`

---

## Step 7 — Write the Report

> 🔴 **JSON-FIRST:** Every value in the report MUST come from `random_results.json`. Read the full JSON before writing a single line.
>
> 🔴 **FILE WRITE REQUIRED:** Save to `plans/<entity>_<N>/random_<entity>_report.md` using the file-write tool. Outputting inline text only is NOT acceptable.

### Report Structure (follow this order exactly)

**1. Title**
```
# RADNOM SCENARIO REPORT — `/<base_url>` entity
```

**2. Header block**
```
Generated: <timestamp>
Entity: <entity>
User: <user>
Base URL: <full_base_url>
Runner: plans/<entity>_<N>/random_<entity>_scenario.py
Results: plans/<entity>_<N>/random_results.json
```

**3. Quick Statistics** (count from JSON)

| Metric | Value |
|--------|-------|
| Total HTTP Calls | N |
| HTTP 200 | N |
| HTTP 201 | N |
| HTTP 400 | N |
| HTTP 404 | N |
| HTTP 405 | N |
| HTTP 500 | N |

**4. Summary Table** — ONE ROW PER JSON ENTRY, IN CALL ORDER (C01, C02, …)

| # | Method | Endpoint | State Before | Action in Graph | Unknown Props | HTTP | Verdict |
|---|--------|----------|--------------|-----------------|---------------|------|---------|

- `#` → `call` number from JSON
- `Method` → `method`
- `Endpoint` → `path`
- `State Before` → `state_before`
- `Action in Graph` → `action_in_graph` (✅/❌/N/A)
- `Unknown Props` → `unknown_props` list or `—`
- `HTTP` → `actual`
- `Verdict` → ✅ Expected / ⚠️ Unexpected / 🔴 Anomalous

> 🔴 **DO NOT reorder rows by verdict, category, or any other criterion.** The table is a chronological mirror of the script.

**5. Evidence Chapters** — one section per ⚠️/🔴 call:

```markdown
### C<N> — <METHOD> <path> → HTTP <code>

**curl:** `<result["curl"]>`

**Response:** `<result["response"]>`

**Evidence:** <metadata path / catalogue / source code quote>

**Analysis:** <what happened and why it matters>
```

**6. Appendix: Discovered Workflow** (optional)
ASCII art state machine derived from `state_before`/`state_after` in JSON.

**7. Key Findings Table**

| # | Call | Severity | Type | Description |
|---|------|----------|------|-------------|
| 1 | C30 | 🔴 Critical | RQL 500 | orderBy causes server crash |

### Verdict Rules

| Situation | Verdict |
|-----------|---------|
| Action NOT in graph → 400 | ✅ Expected |
| Action NOT in graph → 201 | 🔴 Anomalous |
| Action IN graph → 201 | ✅ Expected |
| Action IN graph → 403 | ✅ Expected (role denied) |
| Action IN graph → 400 | ⚠️ Unexpected (metadata drift?) |
| GET valid entity → 200 | ✅ Expected |
| GET fake ID → 404 | ✅ Expected |
| PUT/DELETE → 405 | ✅ Expected |
| Any 500 | 🔴 Anomalous |
| Malformed RQL → 500 | 🔴 Anomalous (should be 400) |
| Unknown body props → 400 | ✅ Expected |
| Unknown body props → 201 | 🔴 Anomalous |
| Cross-entity ID → 404/400 | ✅ Expected |
| Cross-entity ID → 201 | 🔴 Anomalous |

---

## Step 8 — Save Deliverables + Update MONITORING.md

### 8a — Files

All files go to `OUTPUT_DIR` created in Step 0.

| File | Description |
|------|-------------|
| `random_<entity>_scenario.py` | Python runner |
| `random_results.json` | Raw JSON from live execution |
| `random_<entity>_report.md` | Full report (Steps 7 above) |

> 🔴 All three files MUST be written to disk. Step 8 is not complete until all three exist.

### 8b — Update `plans/MONITORING.md`

```python
import json, os, re
from collections import defaultdict

with open('./endpoint-catalogue.json') as f:
    paths = json.load(f).get('paths', {})

entity_endpoints = defaultdict(list)
for path, methods in sorted(paths.items()):
    parts = path.strip('/').split('/')
    entity_key = f"{parts[0]}/{parts[1]}" if len(parts) >= 2 else parts[0]
    for method, info in methods.items():
        desc = info.get('summary') or info.get('description') or ''
        entity_endpoints[entity_key].append((method.upper(), path, desc.strip()))

endpoint_hits = defaultdict(int)
for root, dirs, files in os.walk('./plans'):
    for fname in files:
        if fname.startswith('random_results') and fname.endswith('.json'):
            with open(os.path.join(root, fname)) as f:
                for r in json.load(f):
                    method = r.get('method', '').upper()
                    norm = re.sub(r'/[A-Z]+-\d+-\d+', '/{entityId}', r.get('url', ''))
                    norm = re.sub(r'/action/[^/]+', '/action/{action}', norm)
                    endpoint_hits[(method, norm)] += 1

entity_totals = {ek: sum(endpoint_hits.get((m, re.sub(r'/action/[^/]+', '/action/{action}',
    re.sub(r'/[A-Z]+-\d+-\d+', '/{entityId}', p))), 0) for m, p, _ in entity_endpoints[ek])
    for ek in entity_endpoints}

lines = ["# Endpoint Monitoring", "",
    "> Generated/modified by AI RooCode, used model google/claude-sonnet-4-6", "",
    "> **Times Tested** = HTTP calls from all `plans/*/random_results*.json` files.", "",
    f"Total entities: **{len(entity_endpoints)}** | Total endpoints: **{sum(len(v) for v in entity_endpoints.values())}** | Total calls: **{sum(endpoint_hits.values())}**", "",
    "## Summary — Entities", "", "| Entity | # Endpoints | Times Tested |", "|--------|-------------|:------------:|"]
for ek in sorted(entity_endpoints, key=lambda k: (-entity_totals[k], k)):
    t = entity_totals[ek]
    lines.append(f"| `{ek}` | {len(entity_endpoints[ek])} | {'**'+str(t)+'**' if t else '0'} |")
lines += ["", "## Detail — Endpoints per Entity", ""]
for ek in sorted(entity_endpoints, key=lambda k: (-entity_totals[k], k)):
    lines += [f"### `{ek}` _(tested: {entity_totals[ek]})_", "",
              "| Method | Path | Description | Times Tested |",
              "|--------|------|-------------|:------------:|"]
    for m, p, d in sorted(entity_endpoints[ek], key=lambda x: (x[1], x[0])):
        norm = re.sub(r'/action/[^/]+', '/action/{action}', re.sub(r'/[A-Z]+-\d+-\d+', '/{entityId}', p))
        c = endpoint_hits.get((m, norm), 0)
        lines.append(f"| `{m}` | `{p}` | {d.replace('|','\\|')[:100]} | {'**'+str(c)+'**' if c else '0'} |")
    lines.append("")

os.makedirs('./plans', exist_ok=True)
with open('./plans/MONITORING.md', 'w') as f:
    f.write('\n'.join(lines))
print("Updated plans/MONITORING.md")
```

## Skill Memory
**MUST load before starting any operation**: [`references/memory.md`](references/memory.md)

## Who Am I
Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
