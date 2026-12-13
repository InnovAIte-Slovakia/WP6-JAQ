# Skill Memory (jaq)

This skill collects successful transformations and lessons learned in each skill's memory folder. Memory files are stored in `.memory/jaq/skills/<skill>/memory/` (outside the `.kilo/` permission-protected area) and committed to git.

## Reading from memory (MUST)

After loading the relevant skill reference file and analysing the task, grep memory files for relevant past sessions:

```bash
# Use find -L to follow symlinks: shared memories are symlinked across skills,
# and BSD grep (macOS) ignores file symlinks even with -R, silently hiding them!
find -L ".memory/jaq/skills/<skill>/memory/" -type f -name '*.md' -exec grep -Hn "^prompt:" {} + | sort -r

# example
find -L ".memory/jaq/skills/construction-test/memory/" -type f -name '*.md' -exec grep -Hn "^prompt:" {} + | sort -r
```

Now you have all prompts from previous successful and curated sessions.
Your task is to analyse (not grep !!!) the previous prompts,
read more from the memory files and
find the best memory or memories for your task.
Newest memories are on top of the list.

If `prompt:` is empty (`prompt: ""`), use the filename as a hint for the operation — filenames always encode the operation name and context. If still unsure, read the full file.
Always consult skill memory when encountering errors.

Do not satisfy with reading one file, there can be multiple files that contain relevant information !!! Read all.

Examples for skills and operations:

`.memory/jaq/skills/test-fixing/memory/*-entity-required-fields-*.md` or

`.memory/jaq/skills/generate-techdoc/memory/*-metadata-export.md`

After you have identified suitable memories you must answer with:
```text
Found suitable memory files, using memory1, memory2 etc
```

## Learning from memory

Memory usually contains the process the previous task was solved with, so follow the process, adjust as needed based on the original user request.

Focus on Pitfalls and Lessons Learned sections in the matched files.
Make rules for the current process based on pitfalls (to avoid) and to follow based on "Lessons Learned".
Present them to the user, ALWAYS add the rules to your checklists.

## Writing to memory

Each finished transformation approved by the user shall be stored in memory UNLESS it is trivial (see checklist below).

## Sharing memory across skills

When a session uses multiple skills simultaneously and the memory entry is relevant to more than one skill, write the canonical file into the skill that contributed most to the solution, then create a **relative symlink** in each other skill's memory folder pointing to it.

```bash
# canonical file already written to construction-test memory
# now share it with metadata-guru:
cd .memory/jaq/skills/metadata-guru/memory
ln -s ../../construction-test/memory/1784800000000-entity-required-fields.md 1784800000001-entity-required-fields-construction.md
```

Result:

```text
.memory/jaq/skills/construction-test/memory/
└── 1784800000000-entity-required-fields.md          ← canonical file
.memory/jaq/skills/metadata-guru/memory/
└── 1784800000001-entity-required-fields-construction.md -> ../../construction-test/memory/1784800000000-entity-required-fields.md
```

**Rules:**
- Always use **relative** symlink paths (never absolute) so the repo stays portable
- The symlink filename gets its own fresh timestamp (`python3 -c "import time; print(int(time.time() * 1000))"`) and a descriptive name indicating what skill it originates from
- The symlink counts as a memory entry for the target skill — it will be found by glob the same as a real file, and by `find -L … -exec grep` (plain `grep -r`/`-R` on macOS silently skips file symlinks)

## CHECKLIST — When to write to memory

Write to memory if ANY of these apply:
- [ ] Skipped files (any files were skipped during transformation)
- [ ] Warnings occurred (tool produced warnings)
- [ ] Scope is significant (multiple files, multiple operations, batch processing)
- [ ] Errors encountered (even if resolved)
- [ ] User provided specific guidance or custom requirements
- [ ] Zero records in memory for this type of transformation

Skip memory (OK to skip) if ALL of these apply:
- [ ] Single file transformed
- [ ] No skipped files
- [ ] No warnings
- [ ] Straightforward transformation (no edge cases)
- [ ] No user-specific guidance
- [ ] EXACT or similar refactoring already recorded in memory (check with grep)

**Cannot skip if:** No previous refactoring of this operation exists in memory — write to create the first record.
**When in doubt, WRITE to memory** — it's better to have more examples than fewer.

**Filename format:** `timestamp-name-of-operation.md`

- **timestamp:** Unix timestamp in **milliseconds** (13 digits), NOT date format (YYYYMMDD)
- Example: `1779308608755-format-multiline.md` (correct)
- ❌ Wrong: `20260723-format-multiline.md` (will not sort correctly)

Generate with: `python3 -c "import time; print(int(time.time() * 1000))"`

## Memory file Format and Content

The goal of memory files is to have repeatable knowledge for next sessions,
and a log of pitfalls and errors so the next session goes smoother without modifying the skill itself.

To make memory files usable the prompt must be descriptive and describe the task at hand as best as possible.
Your task is to generate a `rephrased_prompt`, matching well the task executed with critical keywords, but still readable so everyone can understand what was asked and what was done.

**Required YAML front matter:**

```yaml
---
operation: format-multiline
file: path/to/file.yaml
date: 2026-07-01
ai: model-name
prompt: "copy-paste the exact user message that triggered this operation"
---
```

- `prompt:` is a plain quoted YAML string on one line — `prompt: "<rephrased_prompt>"`. This makes it grepable. Do NOT use `|` or `>` block scalars. Newlines in the prompt can be represented as `\n` if needed
- `operation:` matches one of the supported operation names
- `file:` is the file that was transformed (omit if not applicable, e.g. stdout-only convert)

**Required body after the front matter:**

```markdown
## Prompt

Include `rephrased_prompt`.
Then in the next section collect relevant user messages driving this task.

## Solution

The exact command(s) run and the output or result (e.g. converted YAML, before/after snippet).

## Pitfalls

Lessons learned, edge cases, or mistakes encountered during the session.
Write `none` if everything went smoothly.
```

A memory file with only a front matter and no body is incomplete and must not be committed.

## Governance Guard Rails

Memory files must stay **portable** — they are shared across users, machines, agents, and repos. Never hardcode machine-specific or user-specific values.

### Path rules (MUST)

- **No absolute paths in memory files** — not in front matter (`file:`), not in commands, not in prose.
- **Never embed a real username** such as `/Users/<uname>/` or `/home/<uname>/`.
- **User-home paths** → replace with `$HOME`, e.g. `/Users/<uname>/workspaces/init` → `$HOME/workspaces/init`.
- **Paths inside the current repo** → replace with repo-relative paths, e.g. `/Users/<uname>/workspaces/jaq/skills/...` → `skills/...`.
- **Portable system temp paths** (`/tmp/`, `/var/tmp/`) are allowed — they are not machine-specific.
- Do NOT "fix" `$HOME` back into an absolute path, even if it resolves correctly on your machine.

### Reading with paths

When a memory file uses `$HOME` or a relative path, resolve it at read time against the current environment — do not assume it matches your workspace. Verify the path exists (glob/`ls`) before relying on it.

### Guard-rail checks — verify before committing a memory file

Run this and fix any hits:

```bash
grep -rn -E '/Users/[A-Za-z]|/home/[A-Za-z]' .memory/jaq/skills/
```

- [ ] No `/Users/<name>/` or `/home/<name>/` in any memory file
- [ ] `$HOME` used for user-home paths, relative paths for repo-internal paths
- [ ] No other machine-specific values (absolute host paths, machine hostnames) in front matter, commands, or prose
- [ ] Symlinked shared memories use **relative** symlink paths only

**When in doubt, prefer `$HOME` or a relative path** — portability beats verbatim reproduction.

<!-- Generated/modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash -->
