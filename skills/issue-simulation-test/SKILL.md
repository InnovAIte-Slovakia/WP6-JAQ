---
name: issue-simulation-test
description: Analyzes issue reports from random tests and creates simulation tests that reproduce the issues through API call sequences. Includes root cause analysis, mitigation strategies, and fix recommendations.
---

> **IMPORTANT**: The **Lessons Learned** section at the bottom of this skill contains critical rules derived from past mistakes. Do NOT skip or ignore it — always read and apply every lesson before writing any simulation test.

# Issue Simulation Test Generator

## Purpose

This skill helps analyze issues discovered during random testing and creates comprehensive simulation tests that:

- Reproduce issues through exact API call sequences
- Provide root cause analysis
- Validate mitigation strategies
- Generate detailed bug documentation

## When to Use

Use this skill when:

- You have issue reports from random tests (e.g., TaskRandomTest_2)
- You need to understand what API calls trigger the issues
- You want to create reproducible test cases
- You need to validate fixes for concurrency issues
- You want to document issues for future reference

## Workflow

### Step 1: Analyze Issue Reports

Examine the issue report files (typically in `issues/` directory) to identify:

- Error message and assertion failures
- Stack trace showing code path
- API calls executed before the issue
- Iteration number and thread information
- Timestamp and context

### Step 2: Extract API Sequences

Document the exact API call sequence that triggers each issue:

```
1. GET /endpoint1?params → Status 200
2. POST /endpoint2 with body → Status 500
3. CRASH at specific location
```

### Step 3: Identify Root Cause

Analyze the issue to determine root cause:

- **Race condition**: Multi-threaded access without synchronization
- **Server error**: Business logic or constraint violation
- **Data state issue**: Invalid entity state preventing operation
- **Uninitialized resource**: Missing setup or initialization

### Step 4: Determine Snapshot

Choose the initial snapshot SQL file:

- **No Snapshot**: If the user specifies to not using snapshots, don't use it. User may want to simulate issue on the existing database where data are already prepared, migrated, etc.
- **Provided**: If the user specifies one → use it
- **Best match**: Try to find the best matching initial snapshot created by construction tests that matches the entity which is subject of test scenario. Try to find snapshot by file name or by looking into sql dump file where you should look for insert statements inserting into entity table name. 
- **Otherwise**: Use `emptyDump.sql` from `InitDump`class

### Step 5: Create Simulation Tests

Generate a test class with methods that:

1. **Reproduce each issue** - Exact API sequences. If no snapshot was requested you should use exactly the same entity Id or other conditions specified in the issue description. This is the case when we test on the same environment where issue was reported. If snapshot was loaded you have to find the test subject by issue description. Often you should generate RQL query that find test subject by issue description and then you continue with steps that caused the issue. Assume the database already contains the suitable entities where issue can be simulated.
2. **Test mitigations** - Validate proposed fixes
3. **Analyze root causes** - Investigate specific conditions
4. **Provide diagnostics** - Log detailed information

## Test File Structure

Create simulation tests in:

`gkov3/bl/src/test/groovy/com/gratex/bl/ai/simulation/<TestName>SimulationTest.groovy`

### Test Class Template

```groovy

package com.gratex.bl.ai.simulation

import com.gratex.bl.common.ProjectEntityBaseTest
import com.gratex.bl.test.ApiCallTracker
import com.gratex.bl.test.TestContext
import com.gratex.bl.test.TestHttp
import com.gratex.bl.test.TestSnapshot
import groovy.transform.CompileStatic
import io.restassured.response.Response
import org.junit.jupiter.api.BeforeAll
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.DisplayName
import org.slf4j.Logger
import org.slf4j.LoggerFactory

/**
 * Issue Simulation Test: [Brief Description]
 *
 * Reproduces issues discovered in [RandomTest]:
 * 1. Issue #1: [Error description]
 * 2. Issue #2: [Error description]
 */
@CompileStatic
class EntitySimulationTest {
    
    static ProjectEntityBaseTest BASE_TEST = new ProjectEntityTestBase()

    static final Logger LOG = LoggerFactory.getLogger(EntitySimulationTest)
    
    static final String ENTITY_URL = '/pm/entity/'
    static final String USER = 'user.login'
    static final String APP = 'gko'

    @BeforeAll
    static void setupTest() {
        BASE_TEST.init()

        TestContext.withUserAndApp(USER, APP, () -> {
            // Load snapshot and release cache if snapshot was requested
            File sqlFile = new File(AbstractBaseTest.getSnapshotRoot(<SnapshotSourceClass>), '<snapshotFile>.sql')
            TestSnapshot.reloadTables(sqlFile)

            TestHttp.post('/cache/release', null, [:])
        })
    }

    @Test
    @DisplayName('Issue 1: [Description]')
    void testIssue1_[IssueName]() {
        LOG.info('Testing Issue #1: [Description]')
        
        TestContext.withUserAndApp(USER, APP, {
            ApiCallTracker.clear()
            
            // Step 1: example API call that finds the subject of test - entity that matches the issue description
            def entity = TestHttp.getRqlEntity('/endpoint/', 'rql query')
            
            // Step 2: example API call that triggers issue
            TestHttp.updateEntity('/endpoint/' + entity.code , body)
        })
    }

    @Test
    @DisplayName('Mitigation: [Fix description]')
    void testMitigation_[FixName]() {
        log.info('Testing mitigation: [Fix description]')
        
        TestContext.withUserAndApp(USER, APP, {
            // Test that proposed fix works
            // Validate no errors occur
        })
    }

}

```

## Key Test Patterns

### Pattern 1: Race Condition Testing
```groovy
@Test
void testConcurrentAccess() {
    List<Thread> threads = []
    AtomicReference<Throwable> failure = new AtomicReference<>()
    
    (1..4).each { int i ->
        Thread thread = new Thread({
            try {
                TestContext.withUserAndApp(USER, APP, {
                    // Test code that may race
                })
            } catch (Exception e) {
                failure.compareAndSet(null, e)
            }
        })
        threads.add(thread)
    }
    
    threads.forEach { it.start() }
    threads.forEach { it.join() }
    
    if (failure.get() != null) throw failure.get()
}
```

### Pattern 2: Error Response Logging
```groovy
Response response = TestHttp.post(URL, null, body)
if (response.statusCode == 500) {
    LOG.error('Request failed with 500')
    LOG.error('Response: {}', response.body().asString())
    throw new AssertionError('Server error occurred')
}
```

### Pattern 3: API Sequence Reproduction
```groovy
// Step 1: Setup
Response setup = TestHttp.get(URL1)

// Step 2: Operation
Response operation = TestHttp.post(URL2, null, body)
// Check for bug here
```

## TestHttp Methods

- `TestHttp.get(url)` - GET request
- `TestHttp.post(url, auth, body)` - POST request
- `TestHttp.createEntity(url, body)` - Create entity, validates 201 response
- `TestHttp.updateEntity(url, body, expectedStatus)` - Update entity
- `TestHttp.updateWorkflowEntity(url, action, body, expectedStatus)` - Workflow action
- `TestHttp.getRql(url, query)` - RQL query

## ApiCallTracker Usage

Track API calls for debugging:
```groovy
ApiCallTracker.clear()  // Reset before test
// ... make API calls ...
ApiCallTracker.getHistory()  // Get all calls made
```

## Documentation Requirements

For each issue simulation test, document:

1. **Severity**: HIGH/CRITICAL/MEDIUM
2. **Type**: Race condition/Server error/Data state
3. **Location**: Code file and line number
4. **Root Cause**: Why the issue occurs
5. **API Sequence**: Steps that trigger issue
6. **Fix Strategy**: How to fix (short/medium/long-term)
7. **Test Coverage**: What each test method validates

## File Locations

### Test Files
- `gkov3/bl/src/test/groovy/com/gratex/bl/ai/simulation/<Name>SimulationTest.groovy`

### Original Issue Reports
- `gkov3/bl/src/test/groovy/com/gratex/bl/ai/random/issues/<TestName>/`

## Running Simulation Tests

```bash
# Run all simulation tests for an entity
./gradlew test --tests "com.gratex.bl.ai.simulation.*SimulationTest"

# Run specific bug test
./gradlew test --tests "com.gratex.bl.ai.simulation.*SimulationTest.testBug1_*"

# Run with detailed logging
./gradlew test --tests "com.gratex.bl.ai.simulation.*SimulationTest" -i
```

## Example Output

```
Testing Issue #1: getUsersInRole returns null
Step 1: GET /pm/task/?limit(10) - Fetch tasks
API Call: GET /pm/task/?limit(10) - Status: 200
Step 2: Attempting workflow action on task
Workflow action succeeded: status=201

Testing Issue #2: Task creation returns 500
Step 1: GET /pm/project/?limit(5) - Fetch projects
API Call: GET /pm/project/?limit(5) - Status: 200
Step 2: POST /pm/task/ - Create new task
ISSUE REPRODUCED: Task creation returned 500 error
```

## Best Practices

1. **Document API sequences exactly** - Include all parameters and status codes
2. **Use clear test names** - Describe what issue each test reproduces
3. **Add comprehensive logging** - Help future developers understand failures
4. **Test mitigations** - Validate that proposed fixes work
5. **Provide root cause analysis** - Help future developers prevent similar issues
6. **Create mitigation tests** - Show how to prevent the issue

## Lessons Learned

### Always use the snapshot mentioned in issue reports

Issue reports typically reference a specific snapshot that can be used to reproduce the issue. The issue report will include a suggested snapshot export command:

```groovy
// From issue report:
'gkov3/bl/src/test/resources/snapshot/TaskRandomTestDump/taskRandomTestDump_9.sql'
// or
'gkov3/bl/src/test/resources/snapshot/TaskRandomTest/taskRandomTestDump_9.sql'
```

When creating simulation tests, **always use the exact snapshot path mentioned in the issue report** for accurate reproduction:

```groovy
// CORRECT: Use snapshot from bug report
File sqlFile = new File(projectEntityBaseTest.getSnapshotRoot(TaskRandomTest_9SimulationTest),
    'TaskRandomTest/taskRandomTestDump_9.sql')
TestSnapshot.reloadTables(sqlFile)

// WRONG: Using construction test snapshot may not reproduce the bug
File sqlFile = new File(projectEntityBaseTest.getSnapshotRoot(ProjectEntitiesConstructionTest),
    'projectEntitiesConstructionDump.sql')
```

### Never include `_revision` in request bodies

When extracting API call sequences from issue reports, the recorded POST/PUT bodies may contain a `_revision` property (e.g., `"_revision":{"revisionId":"b477a60e-..."}"`). **Do not include this property in simulation test request bodies.**

The `_revision` field is a server-managed optimistic locking field returned in GET responses. Including it in POST/PUT bodies causes unexpected behavior and does not reflect how tests should construct requests.

**Example from issue report** (`issue_20260514_131200.md`):
```json
// Issue report recorded this POST body (DO NOT reproduce as-is):
{
  "dueDate": "2026-06-13",
  "taskPriority": "critical",
  "_revision": {"revisionId": "<uuid>"}
}
```

**Correct simulation test body (omit `_revision`)**:
```groovy
// Correct - strip _revision from the body:
def body = [
    dueDate: '2026-06-13',
    taskPriority: 'critical'
    // _revision intentionally omitted
]
TestHttp.updateEntity('/pm/task/TSK-...', body, [200, 201])
```

When reproducing issues, strip all `_revision` fields from any request body copied from the issue report's API call history.

### Lesson Learned: Type Casting with @CompileStatic

When writing simulation tests with `@CompileStatic` annotation, Groovy requires explicit type handling for List responses from REST API calls. The type `List<Object>` is returned by `response.body().as(List)` rather than `List<Map<String, Object>>`.

**Problem**:
```groovy
// This causes compile error with @CompileStatic:
List<Map<String, Object>> priorities = priorityResponse.body().as(List)
// Error: Cannot assign 'Object' to 'Map<String, Object>'
```

**Solution** - Use intermediate `List<Object>` and explicit casts:
```groovy
// Correct approach for @CompileStatic:
List<Object> prioritiesRaw = priorityResponse.body().as(List)
Map<String, Object> lowPriority = prioritiesRaw.find { ((Map<String, Object>)it).code == 'low' } as Map<String, Object>

// For iterating with proper typing:
List<Object> membersRaw = membersResponse.body().as(List)
List<Map<String, Object>> members = membersRaw.collect { it as Map<String, Object> }

// Use explicit casts in closures:
members.each { Map<String, Object> member ->
    Map<String, Object> user = member.user as Map<String, Object>
    Map<String, Object> role = member.role as Map<String, Object>
    // Use null-safe operators for optional fields:
    log.info('User: {}', user?.login)
}
```

**Key points**:
1. Always use `List<Object>` as intermediate type when receiving List responses
2. Use explicit casts with `as` operator or `it as Map<String, Object>`
3. Add null-safe operators (`?.`) for potentially null nested fields
4. For closures with type parameters, cast the parameter explicitly

### Use Correct Expected Status Codes from Issue Report

When creating simulation tests, the `expectedStatus` parameter in `TestHttp.updateEntity()` must match the `statusCode` from the issue report assertion, NOT what the server actually returned.

**From issue report assertion** (false positive test issue):
```
assert isStatusCodeMatch(response.getStatusCode(), statusCode)
       |                 |        |                |
       false             |        201              [403, 400]
```
- `statusCode` (what test expected): `[403, 400]`
- Server actually returned: `201`

The issue is: server returns 201 (success) when it should return 403/400 (validation error). The test incorrectly expects errors, so when server returns 201, it's a false positive.

**Correct simulation test**:
```groovy
// CORRECT: Use statusCode from bug report [403, 400]
// This reproduces the bug - test expects errors but server returns 201
Response updateResponse = TestHttp.updateEntity(TASK_URL + taskId, updateBody, [403, 400])
// Test will FAIL (bug) until server is fixed to return 403/400
```

The simulation test should expect `[403, 400]` to reproduce the bug. When the bug is fixed:
- Server will return 403 or 400
- Test will PASS (assertion succeeds)

### Correct usage of `TestHttp.updateWorkflowEntity`

When calling workflow actions in simulation tests, use the correct method signature:
- First parameter: base URL **without** `/action/...` (e.g., `/pm/task/{taskId}`)
- Second parameter: action name **only** (e.g., `restartWork`, not `/action/restartWork`)

**Incorrect** (from issue report API call history - DO NOT copy as-is):
```groovy
// Issue report shows: POST /pm/task/{taskId}/action/restartWork
// WRONG: Include /action/ in first parameter
TestHttp.updateWorkflowEntity(TASK_URL + taskId + '/action/restartWork', body, [403, 400])
```

**Correct**:
```groovy
// First param: base URL without /action/
// Second param: action name only
TestHttp.updateWorkflowEntity(TASK_URL + taskId, 'restartWork', body, [403, 400])
```

The method signature is:
```groovy
static Response updateWorkflowEntity(String location, String action, Map body, Object statusCode = 201)
```

Where:
- `location` - base entity URL (e.g., `/pm/task/{taskId}`)
- `action` - action name (e.g., `restartWork`, `cancel`, `complete`)
- `body` - request body map
- `statusCode` - expected status code(s)


## Related Skills

- `construction-test` - Create entity construction tests
- `random-test` - Create random/fuzz tests
- `issue-fixing` - Fix and validate tests

## References

- Test utilities: `shared/spring-boot-libs/core-test/src/main/groovy/com/gratex/bl/test/`
- Example simulation test: `gkov3/bl/src/test/groovy/com/gratex/bl/ai/simulation/TaskRandomTest_2SimulationTest.groovy`

## Skill Memory
**MUST load before starting any operation**: [`references/memory.md`](references/memory.md)

## Who Am I
Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
