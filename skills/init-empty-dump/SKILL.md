--- 
name: init-empty-dump
description: Creates test which creates empty dump snapshot
---

TEST_FOLDER: Use value from the `## Agent Configuration` section in `AGENTS.md` — read `test_module` from the Spring Applications table for the selected app.

<!-- Generated/modified by AI RooCode 3.51.1, used model google/claude-sonnet-4-6 -->

Creates test which creates empty dump snapshot in TEST_FOLDER/com/gratex/bl/init with name InitDump.

The file `InitDump.groovy` must be created with the following structure:

- **Package**: `com.gratex.bl.init`
- **Imports**:
  - `com.gratex.bl.common.TestBase`
  - `com.gratex.bl.config.EnvironmentConfig`
  - `com.gratex.bl.test.AbstractBaseTest`
  - `com.gratex.bl.test.TestContext`
  - `com.gratex.bl.test.TestSnapshot`
  - `org.junit.jupiter.api.Test`
  - `com.gratex.bl.test.TestHttp`
- **Class**: `InitDump` (not annotated with `@CompileStatic`, no `extends`)
  - Compose a `TestBase` instance: `TestBase TEST_BASE = new TestBase()`
  - **Method** `createEmptyDump()` annotated with `@Test`:
    1. Initializes the test context by calling `TEST_BASE.init()`
    2. Authenticates and warms up caches:
       ```groovy
        TestContext.withUserAndApp("<test-user-login>", '<app-code>', () -> {
           TestHttp.post('/cache/release', null, [:])
       })
       ```
    3. Resolves the snapshot root directory using `TEST_BASE.getSnapshotRoot("InitDump")`
    4. Defines output files:
       - `emptyDump.sql` inside the snapshot root
       - `emptyDump.json` inside the snapshot root
    5. Exports the current database state:
       - `TestSnapshot.exportSql(sqlFile)`
       - `TestSnapshot.exportJson(jsonFile)`

## Skill Memory
**MUST load before starting any operation**: [`references/memory.md`](references/memory.md)

## Who Am I
Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
