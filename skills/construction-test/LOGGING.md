# File-Based Logging for Construction Test Skill

## Overview

The `skill.py` script now includes comprehensive file-based logging that captures all LLM invocations, workflow steps, and execution details. Logs are automatically saved to the file system for debugging, auditing, and monitoring purposes.

**Generated/modified by AI RooCode 3.52.1, used model google/claude-haiku-4-5**

**Generated/modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash** (base test class names updated to TestBase/RequestTestBase/ProjectEntityTestBase)

## Log Location

Logs are stored in:
```
skills/construction-test/logs/skill_YYYYMMDD_HHMMSS.log
```

Each execution creates a new timestamped log file, preventing overwrites and allowing you to track multiple runs.

## Logging Configuration

### Setup Function: `setup_file_logging()`

Located at the top of `skill.py`, this function:

1. **Creates log directory** - Automatically creates `skills/construction-test/logs/` if it doesn't exist
2. **Generates timestamped log file** - Format: `skill_YYYYMMDD_HHMMSS.log`
3. **Configures dual handlers**:
   - **File Handler**: DEBUG level (detailed, all messages)
   - **Console Handler**: INFO level (less verbose, stderr output)
4. **Sets up formatters**:
   - **File format**: `YYYY-MM-DD HH:MM:SS | LEVEL | function:line | message`
   - **Console format**: `LEVEL: message`

### Logger Access: `get_logger()`

A module-level singleton that ensures the same logger instance is used throughout the script:

```python
logger = get_logger()
logger.info("Message here")
logger.debug("Detailed debug info")
```

## What Gets Logged

### 1. **Initialization & Configuration**
```
[run] Starting construction test generation
[run] Entity names: <entity1>,<entity2>
[run] App name: <app>
[run] Properties: ref:taskType,boolean:isActive
[run] App config loaded: test_module=/path/to/test
```

### 2. **LLM Invocations with Complete Prompts and Responses**

#### createCommand() - Mode-switch LLM calls
```
[createCommand] Invoking LLM with model=<model>, mode=architect
[createCommand] === LLM INPUT START ===
[createCommand] System Instruction:
You are a technical architect. Focus on high-level structure and design patterns.
[createCommand] Human Message:
1. Resolved entity metadata from `gkov3/meta/metadataExport/`:
   - `<entity>`: metadata at `gkov3/meta/metadataExport/<entity>.json`, baseUrl=`<entity>/`
   ...
[createCommand] === LLM INPUT END ===
[createCommand] === LLM OUTPUT START ===
[createCommand] Response:
The construction test should cover the following aspects...
[createCommand] === LLM OUTPUT END ===
```

#### save_construction_test() - Test generation LLM calls
```
[save_construction_test] Starting test generation for entity: <entity>
[save_construction_test] Using model: <model>
[save_construction_test] === LLM INPUT START ===
[save_construction_test] System Instruction:
You are a senior Groovy developer. Output only valid Groovy source code.
[save_construction_test] Human Message (Generation Prompt):
You are a senior Groovy developer. Based on the following construction plan and
the EXACT workflow state data below, generate the complete Groovy test class source code.

EXACT WORKFLOW STATE DATA (use these state names, action sequences, ref IDs, and rules verbatim):
Entity `task` (baseUrl=`/task/`):
  Base test class: `TestBase` (import: `com.gratex.bl.common.TestBase`, var: `baseTest`)
  Required properties: name, description
  ...
[save_construction_test] === LLM INPUT END ===
[save_construction_test] Generation prompt length: 5432 chars
[save_construction_test] Invoking LLM for Groovy code generation...
[save_construction_test] === LLM OUTPUT START ===
[save_construction_test] Response:
@CompileStatic
class <Entity>ConstructionTest extends TestBase {
    @BeforeAll
    static void snapshotLoad() {
        File sqlFile = new File(getSnapshotRoot(<Entity>ConstructionTest), "<entity>InitialDump.sql")
        TestSnapshot.reloadTables(sqlFile)
        TestContext.withUserAndApp("<user>", '<app>', () -> {
            TestHttp.post('/cache/release', null, [:])
        })
    }
    
    @Test
    void testTaskConstruction() {
        // Test implementation...
    }
}
[save_construction_test] === LLM OUTPUT END ===
[save_construction_test] Generated test code length: 3210 chars
[save_construction_test] Test file written to: /path/to/<Entity>ConstructionTest.groovy
```

### 4. **Workflow Execution**
```
[run] Invoking workflow graph...
[run] Workflow completed successfully
[run] Generated test length: 3210 chars
```

### 5. **Error Handling**
```
ERROR: Missing required environment variables
ERROR: Skill execution failed with error: ...
```

## Log Levels

| Level | Usage | Example |
|-------|-------|---------|
| **DEBUG** | Detailed diagnostic info | LLM response lengths, prompt previews, routing decisions |
| **INFO** | General informational messages | Workflow steps, file writes, configuration loaded |
| **WARNING** | Warning messages | (Currently not used, available for future) |
| **ERROR** | Error conditions | Missing env vars, execution failures |

## Example Log File

Abbreviated log of a typical run, showing the full lifecycle. Every line of the file log follows
`YYYY-MM-DD HH:MM:SS | LEVEL | function:line | message`; the console only receives the shorter
`LEVEL: message` form. Values such as `<entity>`, `<app>`, `<model>`, timestamps, line numbers,
and character counts vary per run and are illustrative here.

```
YYYY-MM-DD HH:MM:SS | INFO    | __main__:1024 | ================================================================================
YYYY-MM-DD HH:MM:SS | INFO    | __main__:1025 | Construction Test Skill Started
YYYY-MM-DD HH:MM:SS | INFO    | __main__:1026 | ================================================================================
YYYY-MM-DD HH:MM:SS | INFO    | __main__:1035 | All required environment variables are set
YYYY-MM-DD HH:MM:SS | INFO    | __main__:1050 | Command-line arguments parsed: entities=<entity>, app=<app>, properties=(none)
YYYY-MM-DD HH:MM:SS | INFO    | setup_file_logging:75 | Logging initialized. Log file: skills/construction-test/logs/skill_YYYYMMDD_HHMMSS.log
YYYY-MM-DD HH:MM:SS | INFO    | run:932 | [run] Starting construction test generation
YYYY-MM-DD HH:MM:SS | INFO    | run:933 | [run] Entity names: <entity>
YYYY-MM-DD HH:MM:SS | INFO    | run:934 | [run] App name: <app>
YYYY-MM-DD HH:MM:SS | DEBUG   | run:938 | [run] App config loaded: test_module=<workspace_root>/gkov3/bl/src/test/groovy
YYYY-MM-DD HH:MM:SS | INFO    | run:942 | [run] Invoking workflow graph...
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:290 | [createCommand] Invoking LLM with model=<model>, mode=architect
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:292 | [createCommand] === LLM INPUT START ===
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:293 | [createCommand] System Instruction:
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:294 | [createCommand] Human Message:
... (resolved metadata, construction-plan prompt) ...
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:295 | [createCommand] === LLM INPUT END ===
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:300 | [createCommand] === LLM OUTPUT START ===
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:301 | [createCommand] Response:
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:301 | The construction test should cover the following aspects...
YYYY-MM-DD HH:MM:SS | INFO    | createCommand:302 | [createCommand] === LLM OUTPUT END ===
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:837 | [save_construction_test] Starting test generation for entity: <entity>
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:838 | [save_construction_test] Using model: <model>
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:841 | [save_construction_test] === LLM INPUT START ===
... (generation prompt with the exact workflow-state data) ...
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:846 | [save_construction_test] === LLM INPUT END ===
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:848 | [save_construction_test] Generation prompt length: 5432 chars
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:850 | [save_construction_test] Invoking LLM for Groovy code generation...
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:857 | [save_construction_test] === LLM OUTPUT START ===
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:859 | [save_construction_test] Response:
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:859 | <generated Groovy source for class <Entity>ConstructionTest, abridged here>
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:860 | [save_construction_test] === LLM OUTPUT END ===
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:863 | [save_construction_test] Generated test code length: 3210 chars
YYYY-MM-DD HH:MM:SS | INFO    | save_construction_test:870 | [save_construction_test] Test file written to: <test_module>/com/gratex/bl/ai/construction/<group>/<Entity>ConstructionTest.groovy
YYYY-MM-DD HH:MM:SS | INFO    | run:960 | [run] Workflow completed successfully
YYYY-MM-DD HH:MM:SS | INFO    | run:961 | [run] Generated test length: 3210 chars
YYYY-MM-DD HH:MM:SS | INFO    | __main__:1053 | Skill execution completed successfully
```

## Accessing Logs

### View Latest Log
```bash
ls -lt skills/construction-test/logs/ | head -1
tail -f skills/construction-test/logs/skill_*.log
```

### Search Logs for LLM Calls
```bash
grep "Invoking LLM" skills/construction-test/logs/skill_*.log
```

### View All DEBUG Messages
```bash
grep "DEBUG" skills/construction-test/logs/skill_*.log
```

### View Errors Only
```bash
grep "ERROR" skills/construction-test/logs/skill_*.log
```

### Monitor Real-Time Execution
```bash
tail -f skills/construction-test/logs/skill_*.log | grep -E "INFO|ERROR"
```

## Integration with Langfuse

The script uses **both** file-based logging and Langfuse:

- **File Logging**: Local, immediate, always available, no external dependencies
- **Langfuse**: Remote tracing, performance metrics, collaborative debugging

Both systems work independently and complement each other:
- File logs capture everything locally
- Langfuse provides cloud-based tracing and analytics

## Customization

### Change Log Directory

Modify the `setup_file_logging()` call in `__main__`:

```python
logger = setup_file_logging(log_dir="/custom/path/to/logs")
```

### Change Log Level

Modify the handler levels in `setup_file_logging()`:

```python
file_handler.setLevel(logging.INFO)  # Change from DEBUG to INFO
console_handler.setLevel(logging.DEBUG)  # Change from INFO to DEBUG
```

### Add Custom Logging

In any function, use:

```python
logger = get_logger()
logger.info("Your message here")
logger.debug("Detailed debug info")
logger.error("Error message")
```

## Troubleshooting

### Logs Not Being Created

1. Check directory permissions:
   ```bash
   ls -la skills/construction-test/
   ```

2. Ensure the logs directory is writable:
   ```bash
   mkdir -p skills/construction-test/logs
   chmod 755 skills/construction-test/logs
   ```

### Logs Not Showing LLM Calls

- Ensure the model is being invoked (check for `[createCommand]` or `[save_construction_test]` messages)
- Check that the log level is set to DEBUG for detailed information
- Verify environment variables are set correctly

### Log File Too Large

Implement log rotation by modifying `setup_file_logging()`:

```python
from logging.handlers import RotatingFileHandler

file_handler = RotatingFileHandler(
    log_file,
    maxBytes=10*1024*1024,  # 10 MB
    backupCount=5,
    encoding="utf-8"
)
```

## Summary

The logging system provides:

✅ **Automatic file-based logging** - No manual setup required  
✅ **Timestamped log files** - Each run has its own log  
✅ **Dual output** - File (detailed) + Console (summary)  
✅ **LLM invocation tracking** - See all model calls and responses  
✅ **Workflow step logging** - Track execution progress  
✅ **Error capture** - Full exception details logged  
✅ **Easy debugging** - Search and filter logs easily  

All logs are stored in `skills/construction-test/logs/` and can be reviewed at any time.
