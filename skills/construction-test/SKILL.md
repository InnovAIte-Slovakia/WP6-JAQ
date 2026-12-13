---
name: construction-test
description: Generates a construction test for given entity names. Use this skill when asked to create a construction test, data construction test, or generate test data for entities.
---

# Construction Test Generator Skill

**"Modified by AI Kilo Code 7.4.22-gratex-016, used model litellm/glm-5.3: stateless private helpers are now 'private static' in the skeleton"**

## Purpose

This skill generates a JUnit5 GDF3 framework construction test by executing a structured
LangGraph workflow defined in [`skill.py`](scripts/skill.py).

The test creates entities in all workflow states using all available ref IDs, producing
a comprehensive data snapshot reusable by other tests.

The LLM generation is anchored on the canonical skeleton template
[`assets/EntityConstructionTestSkeleton.groovy`](assets/EntityConstructionTestSkeleton.groovy)
(Step 3 of the workflow reads it and passes its full content into the prompt — study that
skeleton whenever generating or fixing a test: it is the source of truth for class layout,
field conventions, and the `refData` parameter-object pattern).

The script **generates and writes the Groovy test file directly to disk** — no additional
agent file-writing step is needed.

## Repo Settings

Before executing, read the `## Agent Configuration` section in [`AGENTS.md`](../../../../AGENTS.md).

> **Configuration source:** Read app settings from `AGENTS.md` → `## Agent Configuration`.

Key fields used by this skill:

| Field | AGENTS.md location | Description |
|-------|-------------------|-------------|
| Local app URL | `local_url` column in Spring Applications table | Base URL of the locally running app for RQL queries |
| Test module path | `test_module` column in Spring Applications table | Root directory for generated test files |
| Meta directory | `meta_dir` column in Spring Applications table | Directory containing entity metadata JSON files |

Apply the **App Selection Rule** and **URL Selection Rule** defined in `AGENTS.md`.

## Required Inputs

Collect the following from the user before running:

| Parameter      | Type   | Description                                                                          |
|----------------|--------|--------------------------------------------------------------------------------------|
| `entity_names` | string | Comma-separated list of entity names (e.g., `audit`, `project,task`, `absenceType`) |
| `app`          | string | App name from the Spring Applications table in `AGENTS.md` (e.g., `gko` or `sla`)   |
| `properties`   | string | Optional: Comma-separated list of property paths to cover all values (e.g., `ref:refProperty1,ref:refProperty2,boolean:boolProperty`). Use `ref:` prefix for ref properties, `boolean:` for boolean properties. When specified, the test will iterate over all available values of these properties. |


## Prerequisites

Before running the skill, ensure `uv` is installed on the system. `uv` is required to execute the skill Python script.

Install `uv` if not already present:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env
```

Verify installation:

```bash
uv --version
```

### LLM gateway environment

The script resolves the LLM gateway and tracing from environment variables, validated at startup (missing variables abort with a listing):

| Variable | Required | Description |
|----------|----------|-------------|
| `LITELLM_BASE_URL` | yes | LiteLLM base URL (e.g., `http://localhost:4000`) |
| `LITELLM_API_KEY` | yes | LiteLLM API key |
| `LANGFUSE_URL` / `LANGFUSE_PUBLIC` / `LANGFUSE_SECRET` | yes | Langfuse tracing endpoint and keys |

### How it works (script-level, no agent action required)

[`skill.py`](scripts/skill.py) reads the entity metadata JSON files directly from `meta_dir`
(**no database access**). For each entity it computes required/optional properties,
creatable properties per role, workflow state paths with actions and roles, rules, and
reference-property info (referenced entity, repository, base URL), then passes all of it
into the LLM generation prompt.

Reference values are **not** prefetched by the script. The generated test fetches them at
**runtime** via RQL:
- key properties → `fetchCodes('/path/')` (all values, used in `.combinations()`)
- non-key properties → `fetchCodes('/path/', 'limit(1)')` (single value)
- properties referencing the `userInfo` entity → `<BASE_FIELD>.testUsers()`

See the validation checklist below for the exact fetch patterns.

## Execution

Run the Python script from the **workspace root directory** (where AGENTS.md is located) with all required parameters:

```bash
cd <workspace_root> && uv run .kilo/skills/jaq/construction-test/scripts/skill.py "<entity_names>" "<app>" "<properties>" "<test_module>" "<meta_dir>" "<local_url>"
```

Where:
- `<workspace_root>`: The root of the GKOv3 workspace (where AGENTS.md and gkov3/ folder are located)
- Script path: the suite installs under `.kilo/skills/jaq/` by default → `.kilo/skills/jaq/construction-test/scripts/skill.py`. With a `--flat` install the skills sit directly under `.kilo/skills/` → `.kilo/skills/construction-test/scripts/skill.py`. Universal fallback: `scripts/skill.py` always sits next to this SKILL.md — resolve the directory containing this file and run `<that_dir>/scripts/skill.py` (holds for any layout, link or copy)
- `<entity_names>`: Comma-separated list of entity names (e.g., `audit`, `project,task`)
- `<app>`: App name from the Spring Applications table in `AGENTS.md` (e.g., `gko` or `sla`)
- `<properties>`: Optional - Comma-separated list of property paths to cover all values (e.g., `ref:refProperty1,ref:refProperty2,boolean:boolProperty`). Use `ref:` prefix for ref properties and `boolean:` for boolean properties (these are hints passed to the LLM; the script does not parse the prefixes itself). When provided, the listed properties are treated as key properties in `.combinations()`. When **not provided**, the script uses the **no-key-property scenario**: all reference properties are fetched at runtime with `limit(1)` and used as single values (no `.combinations()`).
- `<test_module>`: **Full absolute path** derived from AGENTS.md → `test_module` column in Spring Applications table for the selected app. Prefix the relative value (e.g., `gkov3/bl/src/test/groovy` for gko) with `<workspace_root>` → e.g. `<workspace_root>/gkov3/bl/src/test/groovy`
- `<meta_dir>`: **Full absolute path** derived from AGENTS.md → `meta_dir` column in Spring Applications table for the selected app. Prefix the relative value (e.g., `gkov3/meta/metadataExport` for gko) with `<workspace_root>` → e.g. `<workspace_root>/gkov3/meta/metadataExport`
- `<local_url>`: **Read from AGENTS.md** → `local_url` column in Spring Applications table for the selected app

**Important**: 
1. The LLM **MUST read AGENTS.md** to get the values for `test_module`, `meta_dir`, and `local_url` for the selected app, then pass them as parameters to the script.
2. `test_module` and `meta_dir` **MUST be passed as full absolute paths** (prefix the AGENTS.md relative values with `<workspace_root>`). The script uses them as-is and does not resolve them against the workspace.
3. **Run from workspace root** - Do NOT use the `--directory` flag. `uv run` resolves the project from the script's own folder (its adjacent `pyproject.toml`), so the working directory only needs to be the workspace root.

The script outputs a JSON object with:
- `content`: the mission plan (steps 1–4, as a list)
- `generated_test`: the generated Groovy test source code (already written to disk)

## What the Script Does Internally

The script runs a LangGraph workflow with the following nodes executed in order:

### Step 1–2: `gather_entity_metadata` (no LLM)

Reads entity metadata JSON files directly from `meta_dir`. For each entity, computes:
- Base URL from `controller.baseUrl`
- Required and optional properties
- Creatable properties per role (roles discovered from metadata via `get_create_roles`; e.g. `SS_PMO`, `@projectMember`, `ADMIN`)
- Ref properties with their referenced entity base URLs
- Boolean properties
- Workflow state paths with action sequences and per-action roles
- Entity rules (lifecycle hooks: `init`, `input`, `save`, `read`)

### Step 3: `save_construction_test` (LLM call — default model: `laguna-s-2.1`)

Invokes the LLM with the full mission plan, the skeleton template content, and structured
workflow data to generate the complete Groovy test class. The generated file is **written
directly to disk** at:

```
<test_module>/com/gratex/bl/ai/construction/<group>/<EntityName>ConstructionTest.groovy
```

`<group>` is the first segment of the entity `controller.baseUrl` — e.g. `pm/task` → `pm`,
`brq/business-trip` → `brq`; entities without a recognized prefix fall back to `other`.
The generated package matches the folder: `package com.gratex.bl.ai.construction.<group>`.

No additional agent action is needed to write the file.

## Follow the Mission Plan

The script runs all steps autonomously — there is **no mode switching** between
`project-research` and `code` modes. Use `local_url`, `test_module`, and `meta_dir`
from `AGENTS.md` → `## Agent Configuration` as needed.

## Output

The generated test file is saved under the `test_module` path from `AGENTS.md`:
```
<test_module>/com/gratex/bl/ai/construction/<group>/<EntityName>ConstructionTest.groovy
```

where `<group>` is the entity baseUrl prefix (`pm`, `brq`, ...), and the package is
`com.gratex.bl.ai.construction.<group>`.

The file is written by the script directly — confirm the path from the script's stderr output
(`[save_construction_test] Written: <path>`) or from step 4 of the mission plan.

## Post-Generation Validation

After the script completes, **read the generated Groovy file** and verify it is structurally valid:

```
<test_module>/com/gratex/bl/ai/construction/<group>/<EntityName>ConstructionTest.groovy
```

### Validation Checklist

Use this checklist to validate the generated test file:

#### 1. **File Structure & Cleanup**
- [ ] **NO AI thinking/reasoning text** in the file, and the skeleton's instructional
      header comment and TODO placeholders are removed after adaptation
- [ ] **NO markdown code fences** — no opening ` ```groovy `/` ``` ` line at the start and
      no closing ` ``` ` line at the end (the script's `_clean_generated_code()` strips them
      automatically, so a residual fence means the write path was bypassed)
- [ ] **File ends with exactly one trailing newline** (a single empty line at the end)
- [ ] AI generation marker is present as a comment in the file: `// Generated/modified by AI Kilo Code {ai_assistant_version}, used model {model_name}`
- [ ] Package declaration is `package com.gratex.bl.ai.construction.<group>` where
      `<group>` is the entity baseUrl prefix (`pm`, `brq`, ...) and matches the output folder
- [ ] All imports are present and used
- [ ] No duplicate imports

#### 2. **Class Structure & Annotations**
- [ ] Class declares the correct base test class as an **explicit `private static final` field**
      with a CONSTANT_CASE field name, based on entity `controller.baseUrl` prefix:
  - `pm/*` entities → `private static final ProjectEntityTestBase PROJECT_ENTITY_BASE_TEST = new ProjectEntityTestBase()`
  - `brq/*` entities → `private static final RequestTestBase REQUEST_BASE_TEST = new RequestTestBase()`
  - all others → `private static final TestBase BASE_TEST = new TestBase()`
- [ ] Every base-test capability is called **through that field** — `BASE_TEST.init()`,
  `BASE_TEST.getSnapshotRoot(...)`, `BASE_TEST.allTestRun()`, `BASE_TEST.entityRolesUsers(...)`,
  `BASE_TEST.testUsers()` — NOT via a bare `AbstractBaseTest` static call
- [ ] **ALL fields are `private static final`** with CONSTANT_CASE names (never drop `private` or `final`); no unused constants
- [ ] **ALL stateless private helpers are `private static`** (`entityBody()`,
      `applyWorkflowActions()`, `fetchCodes()`) — the class holds no
      instance state (all fields are static constants); only the `@Test` method stays instance-level
      (JUnit 5 rejects static `@Test` methods under the default `PER_METHOD` lifecycle)
- [ ] The class Javadoc is the LAST thing before `@CompileStatic`, directly adjacent to the class declaration, AFTER all imports
- [ ] Class is annotated with `@CompileStatic`
- [ ] `@BeforeAll` method exists and is `static`
- [ ] `@AfterAll` method exists and is `static`
- [ ] `@Test` method exists for entity generation
- [ ] Body building follows the skeleton pattern: `generateEntities()` builds the body via a
      single `entityBody(refData)` — ALL properties (required base fields, required refs,
      entity-specific fields) are set in that ONE place — and applies workflow steps via
      `applyWorkflowActions()`

#### 3. **Snapshot Loading (`@BeforeAll`)**
- [ ] Loads snapshot through the base test field with correct class reference (exact skeleton form):
  `File sqlFile = new File(BASE_TEST.getSnapshotRoot(TestClass), '<dump>.sql')` — NOT a direct `AbstractBaseTest` static call
- [ ] Uses `TestSnapshot.reloadTables(sqlFile)` to initialize database
- [ ] Calls `TestHttp.post('/cache/release', null, [:])` to warm caches
- [ ] Wrapped in `TestContext.withUserAndApp()` with valid user role
- [ ] If using `ProjectEntityTestBase`: calls `PROJECT_ENTITY_BASE_TEST.init()` at the start of `@BeforeAll`
- [ ] **CRITICAL for `ProjectEntityTestBase` entities**: When calling `entityRolesUsers()` for role resolution, pass the parent entity map as the first argument (not `null`):
  - Pattern: `PROJECT_ENTITY_BASE_TEST.entityRolesUsers(parentMap, createRoles)` where `parentMap` is the parent item entity
  - For `TestBase` entities: pass `null` instead: `BASE_TEST.entityRolesUsers(null, createRoles)`

#### 4. **Reference Data Fetching**
- [ ] Reference codes are fetched at runtime using `TestHttp.getRql()`
- [ ] **Key properties** (used in combinations): fetch ALL codes → `fetchCodes(URL)`
  - Examples: `multiRefProperty1Codes`, `multiRefProperty2Codes`, `multiRefProperty3Codes` (used in `.combinations()`)
  - Pattern: `List<String> codes = fetchCodes('/path/')`
  - **MUST be included in `.combinations()` loop**
- [ ] **Non-key properties** (NOT used in combinations): fetch only first code → `fetchCodes(URL, "limit(1)")`
  - Examples: `singleRefProperty1Codes`, `singleRefProperty2Codes`, `singleRefProperty3Codes` (single value per entity)
  - Pattern: `List<String> codes = fetchCodes('/path/', 'limit(1)')`
  - **MUST NOT be included in `.combinations()` loop**
- [ ] Falls back to `[null]` if no reference entities exist (skeleton form: `List<String> someKeyList = someKeyCodes ?: EMPTY_FALLBACK` with `private static final List<String> EMPTY_FALLBACK = [null]`)
- [ ] Does NOT hardcode reference IDs
- [ ] Fetched ref values are bundled into ONE `refData` map and threaded through the body builder:
      `entityBody(refData)`
- [ ] REQUIRED ref fields (e.g. a required customer reference) are set inside `entityBody()` and read
      the threaded `refData` parameter — a bare out-of-scope variable inside a `@CompileStatic` class
      NEVER resolves at runtime, it fails compilation
- [ ] Only fetches reference entities that are actually used in entity creation

#### 4.1. **User Info Properties - Special Case**
- [ ] When a property references `userInfo` entity (e.g., `userInfoId`, `assignedUser`, `owner`)
- [ ] Use `<BASE_FIELD>.testUsers()` instead of `fetchCodes(...)` — `<BASE_FIELD>` is the explicit base test field declared in the class:
  - `pm/*` entities → `PROJECT_ENTITY_BASE_TEST.testUsers()`
  - `brq/*` entities → `REQUEST_BASE_TEST.testUsers()`
  - all others → `BASE_TEST.testUsers()`
- [ ] See **#7 No Key Property Scenario** for the full `testUsers()` + `limit(1)` pattern

#### 5. **Entity Creation**
- [ ] Only uses **creatable properties** from metadata (not all properties)
- [ ] Required properties are always set
- [ ] Reference properties use fetched codes/IDs (not hardcoded values)
- [ ] Uses `TestHttp.createEntity(ENTITY_URL, body)` to create entities
- [ ] Extracts entity ID with `TestHttp.id(createResponse)`
- [ ] Complex nested structures are simple and match API expectations
- [ ] Conditional property inclusion is clear and maintainable

#### 6. **Workflow State Transitions**
- [ ] All workflow states from metadata are covered
- [ ] Action sequences match metadata exactly
- [ ] Uses `TestHttp.updateWorkflowEntity(url, actionName, [:])` for state transitions
- [ ] Applies role-based actions correctly
- [ ] Handles `writableByRole` properties after state transitions — the update payload must contain ONLY
      properties that role is actually granted in `ENTITY_WORKFLOW_STATES` (one branch per granted property)
- [ ] When NO action is writable for the entity, the whole writable-branch block is DELETED
      (an update of a non-granted property is rejected at runtime, so leftover example branches are dead code)
- [ ] Uses correct Groovy syntax: `.first()` not `.first`
- [ ] `.combinations()` includes ONLY key properties (NOT non-key properties)

#### 7. **Role-Based Execution**
- [ ] Workflow actions are executed with correct user roles
- [ ] Uses `<BASE_FIELD>.entityRolesUsers(...)` to get users in role, where `<BASE_FIELD>` is the explicit base test field:
  - `pm/*` entities → `PROJECT_ENTITY_BASE_TEST.entityRolesUsers(parentMap, roles)` (first arg is parent entity map)
  - `brq/*` entities → `REQUEST_BASE_TEST.entityRolesUsers(parentMap, roles)` (first arg is parent entity map)
  - all others → `BASE_TEST.entityRolesUsers(null, roles)` (first arg is `null`)
- [ ] Uses `TestContext.randomUser(usersInRole)` to select a user
- [ ] Wraps action execution in `TestContext.withUserAndApp(user, 'appName', { ... })`
- [ ] Does NOT hardcode user names or roles

#### 8. **Test Data Variety**
- [ ] Creates entities in **all workflow states** from metadata
- [ ] Covers **all action sequences** for each state
- [ ] Uses **multiple roles** for entity creation and transitions
- [ ] Varies reference property values across combinations
- [ ] **Date/time properties are set with `java.time` values — `LocalDate` for `date`-type,
      `LocalDateTime` for `datetime`-type, `LocalTime` for `time`-type** (e.g. `LocalDate.now()`,
      `LocalDate.now().plusDays(n)`, `LocalDateTime.now()`), and the matching `java.time.*`
      import is present — **NEVER `java.util.Date` / `new Date()`**
- [ ] Includes date variations using `LocalDate.now()`
- [ ] Uses `AtomicInteger` for thread-safe counters

#### 9. **Snapshot Export (`@AfterAll`)**
- [ ] Checks `BASE_TEST.allTestRun()` (through the base test field, not a bare `AbstractBaseTest` call) before exporting
- [ ] Exports both SQL and JSON snapshots
- [ ] Uses correct snapshot root directory
- [ ] Filenames follow pattern: `<entityName>ConstructionDump.sql/json`

#### 10. **Code Quality & Best Practices**
- [ ] No hardcoded IDs or magic numbers (except for test data)
- [ ] Includes logging with `LoggerFactory`
- [ ] Proper error handling for missing reference data
- [ ] Uses `LocalDate.now()` for dynamic date generation — date/time properties use the `java.time`
      types (`LocalDate` / `LocalDateTime` / `LocalTime` by metadata `type`), never `java.util.Date` / `new Date()`
- [ ] Proper type casting with `as` operator
- [ ] No unused variables or imports
- [ ] No unused constants or private methods — the skeleton's commented-out helpers (e.g. `fetchCodes()`)
      and TODO constants must be deleted once adapted; keep only what the entity actually uses
- [ ] No DMS attachment ids invented or hardcoded — a `dmsId` must come from a real `TestHttp.postDms()`
      upload called INSIDE a `TestContext.withUserAndApp` block (every `TestHttp` call needs an auth context)
- [ ] Clear variable naming

### Fix Failed Checklist Items

If **any** checklist item above fails, **fix the generated test file in place** before
reporting the test as complete:

1. **Diagnose** — identify which checklist item(s) failed. The most common causes are:
   - **Unused imports** — imports not referenced anywhere in the test code
   - **Unused variables, constants, or methods** — e.g., fetched code lists that are never read, the
     skeleton's commented-out `fetchCodes()` helper left in, TODO placeholder constants kept
   - **Bare `AbstractBaseTest` static calls** — `getSnapshotRoot()` / `allTestRun()` must be called
     through the base test field (`BASE_TEST.getSnapshotRoot(...)`, `BASE_TEST.allTestRun()`)
   - **Ref data not threaded as refData** — fetched values referenced as bare out-of-scope variables in
     `entityBody()` (compile error under `@CompileStatic`); bundle them
     into one `refData` map parameter instead
   - **AI thinking/reasoning text** — stray `Thinking`/`Analyzing` blocks left in the file
   - **Structural issues** — wrong base test class, missing `@BeforeAll`/`@AfterAll`, missing snapshot load / cache warm-up, wrong fetch pattern (key vs non-key), `.combinations()` misuse
2. **Fix** — edit the generated Groovy file directly:
   - Remove **unused imports** and **unused variables**
   - Delete any **AI thinking/reasoning text**
   - Correct structural/checklist issues (see **Common Issues to Avoid** for the correct patterns)
3. **Re-validate** — re-read the file (or re-run the relevant checks) to confirm the fix resolved the failure and introduced no new ones.
4. **Keep/update the AI marker** — retain the `// Generated/modified by AI ...` marker at the top of the file and update it with the current tool version/model if the file was modified.

Only report the test as generated once **all** checklist items pass.

---

## Common Issues to Avoid

### ❌ **DO NOT** include in generated tests:

#### 1. **AI Thinking/Reasoning Text**
```groovy
// ❌ WRONG - AI thinking in file
<think>The user wants me to generate a Groovy test class...
Let me analyze the requirements:
1. **Entity**: `chr` with baseUrl `/pm/change-request/`
...
</think>

package com.gratex.bl.ai.construction.<group>

// ✅ CORRECT - clean file start
package com.gratex.bl.ai.construction.<group>

import com.gratex.bl.common.TestBase
...
```

#### 2. **Incorrect Class Structure**
```groovy
// ❌ WRONG - base field missing 'private static final' or not CONSTANT_CASE
static TestBase baseTest = new TestBase()

// ✅ CORRECT - explicit private static final base test field with CONSTANT_CASE name
// (determined from entity baseUrl prefix); all base capabilities are called through the field,
// and fetched reference data is threaded via the refData parameter into the body builders.
// pm/* entities:
@CompileStatic
class EntityConstructionTest {
    private static final ProjectEntityTestBase PROJECT_ENTITY_BASE_TEST = new ProjectEntityTestBase()

// brq/* entities:
@CompileStatic
class EntityConstructionTest {
    private static final RequestTestBase REQUEST_BASE_TEST = new RequestTestBase()

// all other entities:
@CompileStatic
class EntityConstructionTest {
    private static final TestBase BASE_TEST = new TestBase()
```

#### 3. **Fetching Unused Reference Entities**
```groovy
// ❌ WRONG - fetches many entities that may not be used
List<String> multiRefProperty1Codes = fetchCodes('/api/multi-ref-1/')
List<String> multiRefProperty2Codes = fetchCodes('/api/multi-ref-2/')
List<String> multiRefProperty3Codes = fetchCodes('/api/multi-ref-3/')
List<String> singleRefProperty1Codes = fetchCodes('/api/single-ref-1/')
// ... 10+ more fetches

// ✅ CORRECT - fetch only what's needed
List<String> multiRefProperty1Codes = fetchCodes('/api/multi-ref-1/')
List<String> multiRefProperty2Codes = fetchCodes('/api/multi-ref-2/')
// Only fetch what's actually used in entity creation
```

#### 4. **Incorrect Groovy Syntax**
```groovy
// ❌ WRONG - .first is a property, not method
String execRole = stepRoles.shuffled().first

// ✅ CORRECT - use .first() method
String execRole = stepRoles.shuffled().first()
```

#### 5. **No Key Property Scenario**

When the user requests a construction test with **no key property** (e.g., "generate chr construction test with no key property"), the test should:

1. **Fetch all reference properties with `limit(1)`** - Since there are no key properties, all properties are treated as non-key
2. **Do NOT use `.combinations()`** - When only `ENTITY_WORKFLOW_STATES` is in the list, use `.each()` directly instead
3. **Extract single values** - Get the first code from each fetched list

```groovy
// ✅ CORRECT - No key property scenario
// Fetch all properties with limit(1)
// SPECIAL CASE: For userInfo properties, use <BASE_FIELD>.testUsers() instead
// (BASE_FIELD = PROJECT_ENTITY_BASE_TEST for pm/*, REQUEST_BASE_TEST for brq/*, BASE_TEST for others)
List<String> userInfoCodes = BASE_TEST.testUsers()  // example for a TestBase entity
List<String> taskCategoryCodes = fetchCodes(TASK_CATEGORY_URL, "limit(1)")
List<String> chrStatusCodes = fetchCodes(CHR_STATUS_URL, "limit(1)")
// ... more properties with limit(1)

// Bundle the chosen values into ONE refData map and thread it into entityBody()
// (all fields — including required refs — are set in entityBody() and read refData)
Map<String, Object> refData = new HashMap<>([taskCategoryCode: taskCategoryCodes.first()])

// ✅ CORRECT - Iterate directly over workflow states (no extra lists in the combination)
ENTITY_WORKFLOW_STATES.each { wfEntry ->
    Map<String, Object> wfEntryMap = wfEntry as Map<String, Object>
    String targetState = wfEntryMap.state as String
    // ... create entity with single reference values
}
```

```groovy
// ⚠️ ACCEPTABLE - the skeleton's canonical form also wraps only ENTITY_WORKFLOW_STATES
// in .combinations(); what matters is that no NON-KEY ref list is ever added to the combination
List<List<Object>> combs = [
        ENTITY_WORKFLOW_STATES,
].combinations()
```

**Key differences from key property scenario:**

| Aspect | With Key Properties | No Key Property |
|--------|---------------------|-----------------|
| Fetch pattern | Key: `fetchCodes(URL)`, Non-key: `fetchCodes(URL, "limit(1)")` | All: `fetchCodes(URL, "limit(1)")` |
| Iteration | `.combinations()` over key properties | `.each()` over `ENTITY_WORKFLOW_STATES` |
| Reference values | Multiple values per entity | Single value per entity |

#### 6. **Missing Writable Property Updates**
```groovy
// ❌ WRONG - ignores writableByRole properties
TestHttp.updateWorkflowEntity(url, actionName, [:])
// no follow-up update

// ✅ CORRECT - updates writable properties
TestHttp.updateWorkflowEntity(url, actionName, [:])
List<String> newProps = writableByRole?.get(execRole) ?: []
if (newProps) {
    Map<String, Object> updateBody = [:]
    if (newProps.contains('writableProperty1')) {
        updateBody.writableProperty1 = 0.5
    }
    if (updateBody) {
        TestHttp.updateEntity(url, updateBody)
    }
}
```

#### 7. **AI Marker in Wrong Location**
```groovy
// ❌ WRONG - marker at end of file
class EntityConstructionTest {
    private static final TestBase BASE_TEST = new TestBase()
    // ... code ...
}

// Generated/modified by AI Kilo Code {version}, used model {model}

// ✅ CORRECT - marker as a comment near the top of the file
// Generated/modified by AI Kilo Code {version}, used model {model}

package com.gratex.bl.ai.construction.<group>

import com.gratex.bl.common.TestBase
// ... imports ...

class EntityConstructionTest {
    private static final TestBase BASE_TEST = new TestBase()
    // ... code ...
}
```

#### 8. **Date Properties Using `java.util.Date` Instead of `java.time`**
```groovy
// ❌ WRONG - date-type property set with java.util.Date
import java.util.Date
...
body.startDate = new Date()

// ✅ CORRECT - date-type property set with java.time.LocalDate
import java.time.LocalDate
...
body.startDate = LocalDate.now()
body.dueDate = LocalDate.now().plusDays(30)

// datetime-type → LocalDateTime, time-type → LocalTime
import java.time.LocalDateTime
import java.time.LocalTime
body.plannedStart = LocalDateTime.now()
body.openingTime = LocalTime.now()
```

---

## Quick Validation Script

To quickly validate a generated test file, run these checks:

```bash
FILE="<test_module>/com/gratex/bl/ai/construction/<group>/<EntityName>ConstructionTest.groovy"

# Check for AI thinking text (should be 0 matches)
echo "AI thinking text (should be 0):"
grep -c " thinking" "$FILE" || echo "0"

# Check for markdown code fences (should be 0 matches)
echo "Markdown code fences (should be 0):"
grep -c '^```' "$FILE" || echo "0"

# Check file ends with exactly one trailing newline (single empty line at EOF)
echo "Trailing bytes at EOF (should end with a single 0a):"
tail -c 2 "$FILE" | od -An -tx1

# Check for @CompileStatic
echo "Has @CompileStatic:"
grep -q "@CompileStatic" "$FILE" && echo "✓" || echo "✗"

# Check for the explicit private static final base test field (CONSTANT_CASE)
echo "Has explicit base test field:"
grep -q "private static final " "$FILE" && echo "✓" || echo "✗"

# Check which base test class is used (prints each declared base field)
echo "Base test class field(s):"
grep -n "private static final \(TestBase\|ProjectEntityTestBase\|RequestTestBase\)" "$FILE" || true

# Check for @BeforeAll
echo "Has @BeforeAll:"
grep -q "@BeforeAll" "$FILE" && echo "✓" || echo "✗"

# Check for @AfterAll
echo "Has @AfterAll:"
grep -q "@AfterAll" "$FILE" && echo "✓" || echo "✗"

# Check for @Test
echo "Has @Test:"
grep -q "@Test" "$FILE" && echo "✓" || echo "✗"

# Check for snapshot loading
echo "Has snapshot loading:"
grep -q "TestSnapshot.reloadTables" "$FILE" && echo "✓" || echo "✗"

# Check for cache release
echo "Has cache release:"
grep -q "'/cache/release'" "$FILE" && echo "✓" || echo "✗"

# Check for AI marker (comment near the top of the file)
echo "Has AI marker near top:"
head -10 "$FILE" | grep -q "Generated/modified by AI" && echo "✓" || echo "✗"

# Check for .first (should be .first())
echo "Incorrect .first usage (should be 0):"
grep -c "\.first[^(]" "$FILE" || echo "0"

# Check for TestHttp.createEntity
echo "Has TestHttp.createEntity:"
grep -q "TestHttp.createEntity" "$FILE" && echo "✓" || echo "✗"

# Check for TestHttp.updateWorkflowEntity
echo "Has TestHttp.updateWorkflowEntity:"
grep -q "TestHttp.updateWorkflowEntity" "$FILE" && echo "✓" || echo "✗"

# Check for ENTITY_WORKFLOW_STATES
echo "Has ENTITY_WORKFLOW_STATES:"
grep -q "ENTITY_WORKFLOW_STATES" "$FILE" && echo "✓" || echo "✗"

# Check for .combinations()
echo "Has .combinations():"
grep -q "\.combinations()" "$FILE" && echo "✓" || echo "✗"

# Check for key properties (fetchCodes without limit)
echo "Key properties (no limit):"
grep -E "fetchCodes\((['\"][^'\"]+['\"]|\w+)\)\s*$" "$FILE" | wc -l

# Check for non-key properties (fetchCodes with limit)
echo "Non-key properties (with limit):"
grep -E "fetchCodes\((['\"][^'\"]+['\"]|\w+),\s*'limit\(1\)'\)" "$FILE" | wc -l
```

### Key vs Non-Key Property Validation

When reviewing the generated test, verify the fetch pattern:

```bash
# Extract all fetchCodes calls and their patterns
echo "=== All fetchCodes calls ==="
grep "fetchCodes(" "$FILE" | sort | uniq

# Count key properties (no limit)
echo "=== Key properties (no limit) ==="
grep -E "fetchCodes\((['\"][^'\"]+['\"]|\w+)\)\s*$" "$FILE" | wc -l

# Count non-key properties (with limit)
echo "=== Non-key properties (with limit) ==="
grep -E "fetchCodes\((['\"][^'\"]+['\"]|\w+),\s*'limit\(1\)'\)" "$FILE" | wc -l
```

**Expected pattern in generated test:**

```groovy
// KEY PROPERTIES - used in .combinations()
// Accepts both URL constants and string literals
List<String> multiRefProperty1Codes = fetchCodes(CURRENCY_ENUM_URL)
List<String> multiRefProperty2Codes = fetchCodes('/api/multi-ref-2/')
List<String> multiRefProperty3Codes = fetchCodes(CLIENT_URL)
// ... more key properties without limit(1)

// NON-KEY PROPERTIES - single value per entity
List<String> singleRefProperty1Codes = fetchCodes(TASK_CATEGORY_URL, 'limit(1)')
List<String> singleRefProperty2Codes = fetchCodes('/api/single-ref-2/', 'limit(1)')
List<String> singleRefProperty3Codes = fetchCodes(CHR_STATUS_URL, 'limit(1)')
```

---

## Summary

The generated construction test should:

1. ✅ Include the AI marker as a comment near the top of the file (`Generated/modified by AI Kilo Code {version}, used model {model}`)
2. ✅ Be clean Groovy code with no AI reasoning text, no markdown code fences (opening
   ` ```groovy `/` ``` ` and closing ` ``` ` — stripped automatically by the script's
   `_clean_generated_code()`), and no leftover skeleton TODO placeholders
3. ✅ End with exactly one trailing newline (single empty line at EOF)
4. ✅ Use the correct explicit `private static final` base test field, with CONSTANT_CASE naming:
   - `pm/*` → `private static final ProjectEntityTestBase PROJECT_ENTITY_BASE_TEST = new ProjectEntityTestBase()`
   - `brq/*` → `private static final RequestTestBase REQUEST_BASE_TEST = new RequestTestBase()`
   - others → `private static final TestBase BASE_TEST = new TestBase()`
   and call all base-test capabilities through that field
5. ✅ Be written under the entity group folder `<test_module>/com/gratex/bl/ai/construction/<group>/` and declare
   `package com.gratex.bl.ai.construction.<group>`, where `<group>` is the entity baseUrl prefix (`pm`, `brq`, ...)
6. ✅ Load snapshots and warm caches
7. ✅ Fetch all values of key property data at runtime (not hardcoded)
8. ✅ Fetch only one value for non key property data at runtime (not hardcoded)
9. ✅ Bundle fetched reference values into one `refData` parameter object threaded through
   `entityBody()` — ALL body properties (required base fields, required refs, entity-specific
   fields) are set in that single method
10. ✅ Create entities using only creatable properties
11. ✅ Cover all workflow states and action sequences
12. ✅ Execute actions with correct user roles
13. ✅ Update writable properties after state transitions (only granted `writableByRole` properties; delete dead example branches)
14. ✅ Set date/time properties with `java.time` values — `LocalDate` for `date`-type,
    `LocalDateTime` for `datetime`-type, `LocalTime` for `time`-type (with matching
    `java.time.*` imports) — never `java.util.Date` / `new Date()`
15. ✅ Export snapshots for reuse
16. ✅ Fix any failed checklist item in place before reporting completion (remove unused imports/variables/constants/methods, stray AI text, and structural issues)

## Skill Memory
**MUST load before starting any operation**: [`references/memory.md`](references/memory.md)

## Who Am I
Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
