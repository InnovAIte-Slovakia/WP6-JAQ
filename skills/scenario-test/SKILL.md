---
name: scenario-test
description: Generates a scenario (workflow/integration) test for a given business scenario described in natural language. Use this skill when asked to create a scenario test, workflow test, integration test, or end-to-end test that follows a specific business process across one or more entities (e.g., create slachr → accept → set solver → start task → approve task → check slachr state).
---

<!-- Generated/modified by AI RooCode 3.52.1, used model google/claude-sonnet-4-6 -->
<!-- Step 2 updated to delegate to metadata-guru skill — Generated/modified by AI RooCode 3.52.1, used model google/claude-sonnet-4-6 -->

# Scenario Test Generator Skill

**"Generated/modified by AI RooCode 3.52.1, used model google/claude-sonnet-4-6"**

> ⚠️ **CRITICAL RULE — Strict Prompt Adherence:**
> Generate **only** the steps explicitly described in the user's prompt.
> Do **NOT** add, infer, or assume extra workflow transitions or steps that are not mentioned.
> If a state transition is described as happening automatically by the system (e.g., "slaChr moves to solutionInProgress automatically when task is approved"), do **NOT** add a manual workflow action call for it — only add the final assertion to verify the automatic transition occurred.

## Purpose

This skill generates a JUnit5 GDF3 framework **scenario test** — a workflow/integration test
that follows a specific business process described in natural language by the user.

Unlike construction tests (which create entities in all states), scenario tests:
- Follow a **single linear business scenario** step by step
- Assert the **correct state** after each workflow transition
- Verify **cross-entity effects** (e.g., parent entity state after child entity transitions)
- Are written **manually by the agent** (no Python script needed)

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

Collect the following from the user before generating:

| Parameter        | Type   | Description                                                                                      |
|------------------|--------|--------------------------------------------------------------------------------------------------|
| `scenario`       | string | Natural language description of the business scenario (e.g., "create slachr, accept it, set solver, start task, find task, move to approved, check slachr state") |
| `entities`       | string | Comma-separated list of entity names involved (e.g., `slaChr,task`)                             |
| `app`            | string | App name from the Spring Applications table in `AGENTS.md` (e.g., `gko` or `sla`)               |
| `snapshot`       | string | Optional: Name of the snapshot SQL file to load as initial DB state (e.g., `slaChrConstructionDump.sql`). If not provided, use `emptyDump.sql` from `InitDump` class. |

## Workflow

### Step 1: Read AGENTS.md Configuration

Read the `## Agent Configuration` section in [`AGENTS.md`](../../../../AGENTS.md) to get:
- `test_module` — where to write the test file
- `meta_dir` — where entity metadata JSON files are stored
- `local_url` — base URL for RQL queries

### Step 2: Read Entity Metadata

> **Delegate this step to the `metadata-guru` skill.**
>
> Use the `skill` tool to invoke `metadata-guru` for each entity in the scenario:
>
> ```
> skill("metadata-guru", args="For entity <entityName>: get controller.baseUrl, all workflow states with their available actions, required creation properties (non-calculated), and reference properties")
> ```
>
> Repeat for each entity involved in the scenario.

**Key metadata facts to extract (via metadata-guru):**
- Entity base URL (`controller.baseUrl`) → REST API URL prefix (e.g., `pm/sla-chr` → `/pm/sla-chr/`)
- Workflow state graph (state → actions → target state) from `workflowModels`
- Required properties for creation (look for `"required": true` without `"calculated": true`) from `entityModel.properties`
- Reference properties (look for `"ref"` key) — these return **Map objects** from the API, not plain strings

### Step 3: Map Business Terms to Workflow Actions

The user describes the scenario in business terms. Map each step to actual API calls:

| Business Term | Actual Action |
|--------------|---------------|
| "create X" | POST to `/{baseUrl}/` with required fields |
| "accept X" / "register X" | `register` workflow action |
| "set solver" | PUT to `/{baseUrl}/{id}` with `solver` field |
| "start task" / "move to progress" | `solutionToProgress` or `startWork` workflow action |
| "approve" | `approve` workflow action |
| "complete" | `complete` workflow action |
| "find X" | RQL query: `TestHttp.getRql(URL, "eq(code,${id})")` |
| "check state" | `assertEquals(expectedState, ((entity.workflow as Map)?.state as Map)?.code)` |

**Important:** Always verify action names against the actual metadata workflow graph before using them.

### Step 4: Determine Snapshot

Choose the initial snapshot SQL file:
- If the user specifies one → use it
- Try to find the best matching initial snapshot created by construction tests that matches the entity which is subject of test scenario. Try to find snapshot by file name or by looking into sql dump file where you should look for insert statements inserting into entity table name. 
- Otherwise → use `emptyDump.sql` from `InitDump`class

### Step 5: Generate the Test File

Write the Groovy test file to:
```
<test_module>/com/gratex/bl/ai/scenario/<ScenarioName>Test.groovy
```

Use the template below.

## Test File Template

```groovy
// Generated/modified by AI RooCode {version}, used model {model}
package com.gratex.bl.ai.workflow

import com.gratex.bl.ai.construction.<SnapshotSourceClass>
import com.gratex.bl.common.ProjectEntityBaseTest
import com.gratex.bl.test.AbstractBaseTest
import com.gratex.bl.test.TestContext
import com.gratex.bl.test.TestHttp
import com.gratex.bl.test.TestSnapshot
import groovy.transform.CompileStatic
import io.restassured.response.Response
import org.junit.jupiter.api.BeforeAll
import org.junit.jupiter.api.Test
import org.slf4j.Logger
import org.slf4j.LoggerFactory

import static org.junit.jupiter.api.Assertions.assertEquals
import static org.junit.jupiter.api.Assertions.assertNotNull

/**
 * Scenario test: <one-line description of the business scenario>
 *  1. <Step 1 description>
 *  2. <Step 2 description>
 *  ...
 */
@CompileStatic
class <ScenarioName>Test {

    private static ProjectEntityBaseTest PROJECT_ENTITY_BASE_TEST = new ProjectEntityBaseTest()

    private static final Logger LOG = LoggerFactory.getLogger(<ScenarioName>Test)

    private static final String ENTITY_URL = '/<baseUrl>/'
    // ... more URL constants

    @BeforeAll
    static void snapshotLoad() {
        PROJECT_ENTITY_BASE_TEST.init()
        TestContext.withUserAndApp(TestContext.getRandomUserInRole('TEST_ROLE'), '<app>', () -> {
            File sqlFile = new File(AbstractBaseTest.getSnapshotRoot(<SnapshotSourceClass>), '<snapshotFile>.sql')
            TestSnapshot.reloadTables(sqlFile)
            TestHttp.post('/cache/release', null, [:])
        })
    }

    @Test
    void <scenarioMethodName>() {
        // ── Step 1: <description> ──────────────────────────────────────────────
        // ... implementation

        // ── Step 2: <description> ──────────────────────────────────────────────
        // ... implementation
    }

}

```

## Critical Rules for Generated Tests

### 1. Workflow State Assertions

**ALWAYS** use this pattern to check workflow state — `workflow.state` is a **Map**, not a String:

```groovy
// ✅ CORRECT
assertEquals('registered', ((entity.workflow as Map)?.state as Map)?.code,
        'Entity should be in registered state')

// ❌ WRONG — workflow.state is a Map, not a String
assertEquals('registered', (entity.workflow as Map)?.state as String, ...)
```

### 2. Reference Field Assertions

Reference fields (solver, approver, analyst, tester, domainExpert, etc.) are returned as **Map objects**, not plain strings:

```groovy
// ✅ CORRECT — extract .code from the reference Map
assertEquals(solverUser, (entity.solver as Map)?.code as String,
        'Solver should be set')

// ❌ WRONG — solver is a Map, not a String
assertEquals(solverUser, entity.solver as String, ...)
```

### 3. User Resolution from Project Members

Always resolve role-specific users from project members, not hardcoded:

```groovy
List<Map<String, Object>> projectMembers = TestContext.withUserAndApp(
        TestContext.getRandomUserInRole('TEST_ROLE'), '<app>', () -> {
    TestHttp.getRql(PROJECT_MEMBER_URL, "eq(project,${projectCode})")
})
String solverUser = (projectMembers.find { it.solver as boolean }?.user as Map)?.code as String
String approverUser = (projectMembers.find { it.approver as boolean }?.user as Map)?.code as String
// Fall back to first member if no role-specific user found
if (!solverUser && !projectMembers.isEmpty()) {
    solverUser = (projectMembers.first().user as Map)?.code as String
}
```

### 4. Entity Creation Pattern

```groovy
String entityId = TestContext.withUserAndApp(
        TestContext.getRandomUserInRole('TEST_ROLE'), '<app>', () -> {
    Map<String, Object> body = [
            name      : 'Test Entity Name',
            parentItem: parentCode,
            solver    : solverUser,
            // ... other required fields
    ] as Map<String, Object>
    Response response = TestHttp.createEntity(ENTITY_URL, body)
    TestHttp.id(response)
})
assertNotNull(entityId, 'Entity creation failed')
```

### 5. Workflow Transition Pattern

```groovy
TestContext.withUserAndApp(TestContext.getRandomUserInRole('TEST_ROLE'), '<app>', () -> {
    TestHttp.updateWorkflowEntity("${ENTITY_URL}${entityId}", 'actionName', [:])
})
// Verify state after transition
Map<String, Object> entity = TestContext.withUserAndApp(
        TestContext.getRandomUserInRole('TEST_ROLE'), '<app>', () -> {
    TestHttp.getEntityMap("${ENTITY_URL}${entityId}")
})
assertEquals('expectedState', ((entity.workflow as Map)?.state as Map)?.code,
        'Entity should be in expectedState after actionName')
```

### 6. Finding Entities via RQL

```groovy
List<Map<String, Object>> results = TestContext.withUserAndApp(
        TestContext.getRandomUserInRole('TEST_ROLE'), '<app>', () -> {
    TestHttp.getRql(ENTITY_URL, "eq(code,${entityId})")
})
assert !results.isEmpty(), "Entity ${entityId} not found via RQL"
Map<String, Object> entity = results.first()
```

### 7. Class Structure

- Use `@Delegate static ProjectEntityBaseTest projectEntityBaseTest = new ProjectEntityBaseTest()` for `pm/*` entities
- Call `projectEntityBaseTest.init()` at the start of `@BeforeAll`
- Use `@CompileStatic` annotation
- Place test in `com.gratex.bl.ai.scenario` package
- File goes in `<test_module>/com/gratex/bl/ai/scenario/`

### 8. Step Comments

Use clear step comments to document the business scenario:

```groovy
// ── Step 1: Create slaChr (initial state) ────────────────────────────────
// ── Step 2: Accept slaChr (register → registered) ───────────────────────
// ── Step 3: Set solver ───────────────────────────────────────────────────
// ── Step 4: Create task with slaChr as parentItem ────────────────────────
// ── Step 5: Find task via RQL ────────────────────────────────────────────
// ── Step 6: Move task to approved state ──────────────────────────────────
// ── Step 7: Check slaChr state (automatic transition, no manual action) ──
```

## Illustrative Example: Parent → Child Entity Pair

The example below is a representative scenario built from a typical GDF3 parent-child entity relationship (here: a SLA-change-like parent entity driving a task-like child entity). Substitute the actual entities and states from your app's metadata:

**Business scenario:** "create the parent entity, accept it, set solver, start the child entity (typical apps create the child with the parent as `parentItem`), find the child and move to approved state, check if the parent reached its final state"

**Mapping:**

| Business Step | Actual Implementation |
|--------------|----------------------|
| create slachr | POST `/pm/sla-chr/` → `initial` state |
| accept it | `register` action → `registered` state |
| set solver | PUT `/pm/sla-chr/{id}` with `solver` field |
| create task with slachr parent | POST `/pm/task/` with `parentItem: slaChrId` |
| find task | `TestHttp.getRql(TASK_URL, "eq(code,${taskId})")` |
| move to approved | `startWork` → `complete` → `approve` → `approved` state |
| check slachr state | `assertEquals('solutionInProgress', ((slaChr.workflow as Map)?.state as Map)?.code)` — automatic transition, no manual action needed |

> **Note:** The slaChr transitions to `solutionInProgress` **automatically** when the task is approved.
> The test only asserts this final state — it does **not** call `solutionToProgress` manually.

## Post-Generation Validation Checklist

After generating the test file, verify:

- [ ] AI generation marker at start of file: `// Generated/modified by AI RooCode {version}, used model {model}`
- [ ] Package: `package com.gratex.bl.ai.scenario`
- [ ] `@CompileStatic` annotation present
- [ ] `@Delegate static ProjectEntityBaseTest projectEntityBaseTest = new ProjectEntityBaseTest()` for `pm/*` entities
- [ ] `@BeforeAll` calls `projectEntityBaseTest.init()` first
- [ ] Snapshot loaded with `TestSnapshot.reloadTables(sqlFile)`
- [ ] Cache released with `TestHttp.post('/cache/release', null, [:])`
- [ ] All workflow state assertions use `((entity.workflow as Map)?.state as Map)?.code` pattern
- [ ] All reference field assertions use `(entity.field as Map)?.code as String` pattern
- [ ] Users resolved from project members (not hardcoded)
- [ ] Each step has a clear comment
- [ ] `assertNotNull` after entity creation
- [ ] `assertEquals` after each workflow transition to verify state

## Skill Memory
**MUST load before starting any operation**: [`references/memory.md`](references/memory.md)

## Who Am I
Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
