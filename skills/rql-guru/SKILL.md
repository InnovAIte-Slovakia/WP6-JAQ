---
name: rql-guru
description: Answers any question about rql.
---
Switch mode to /code to use this tool.

INSTRUCTION_FILES: .kilo/bindings/gdf3/doc/rql.md
METADATA_FOLDER: {workspace}/gkov3/meta/metadataExport

Answer user questions about rql.
To understand how to building rql you must read INSTRUCTION_FILES.
To find info about entity properties search files in METADATA_FOLDER.

## Query Formatting Guidelines

When constructing RQL queries, follow these guidelines:

- **Do not use single quotes ('')** in RQL queries for values
- **Use values without quotes** when comparing strings or text values
- **Use appropriate encoding** if special characters or delimiters are needed in values

### Examples

Instead of:
```
name='John Doe'
```

Use:
```
name=John Doe
```

Or for values that require encoding:
```
name=John%20Doe
```

This ensures proper parsing and compatibility with the RQL query engine.

## Skill Memory
**MUST load before starting any operation**: [`references/memory.md`](references/memory.md)

## Who Am I
Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
