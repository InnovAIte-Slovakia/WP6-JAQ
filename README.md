# JAQ — Metadata-Driven Integration Test Generation

JAQ is a reusable, project-agnostic skill suite and agent for AI-assisted **integration testing of enterprise application REST services**. It is built for [Kilo Code](https://kilo.ai), targets Spring Boot business applications implemented on the GDF3 framework, and works from the **entity metadata** such an application exports (`bindings/gdf3/doc/metadata.md`):

- the entity data model;
- the workflow states and actions;
- the business rules, validations and predicates;
- the REST controller permissions.

From that metadata the skills derive test data, workflow paths and access-control combinations, instead of hand-writing them.

> **Status:** Prototype toolkit, developed within work package 6 of the [INNOVAITE Slovakia project](https://www.innovaite.sk).

## Installation

JAQ is distributed as a Node CLI package (`package.json` → `bin: ./install/init.js`) and is run straight from Git with npx — no publishing step required. Run it from the root of the application workspace you want to equip:

```bash
# From the JAQ repository
npx github:InnovAIte-Slovakia/WP6-JAQ

# Or from a local checkout
# npx $HOME/workspaces/jaq
```

By default the installer **copies** the JAQ contents into the workspace, so the workspace owns its installed files. In-tree symlinks (the per-skill `references/` links to the shared memory protocol) are mirrored as relative symlinks, so identical layouts exist in both link and copy mode:

- Copies `skills/` → `.kilo/skills/jaq/`
- Copies `agents/` → `.kilo/agents/jaq/`
- Copies `bindings/` → `.kilo/bindings/` (always at this path — the skills reference it verbatim)
- Copies `.memory/jaq/` → `.memory/jaq/` (the persistent skill memory)

Flags:

- `--link` — install with symlinks into the JAQ repository instead of copying (a regular copy stands in where symlink creation fails, e.g. cross-device mounts); `--copy` forces the default copy mode back on
- `--flat` — install skills/agents/actions directly under `.kilo/<kind>`
- `--as-subfolders` — the default placement under `.kilo/<kind>/jaq` (the reverse flag of `--flat`)
- `--migrate` — relocate the memory of workspaces created with the older installer: `.jaq-memory/skills/<skill>/memory/` → `.memory/jaq/skills/<skill>/memory/`. The legacy folder is left in place; remove it once verified
- `--remove-legacy` — same as `--migrate`, then deletes `.jaq-memory` — but only after every entry is verified to exist in `.memory/jaq/skills`. A resolvable link pointing outside the legacy tree blocks the deletion, and a symlinked `.jaq-memory` is never followed

Installer artifacts are excluded from the copy: `.venv` and `__pycache__` runtime folders, and symlink entries whose target is missing or outside the copied tree.

### Requirements

- [Kilo Code](https://kilo.ai) for using the skills and the agent, and Node.js for the installer.
- A model available in your Kilo Code setup: the agent front matter (`agents/jaq.md` → `model:`) names one model and is meant to be repointed to your own provider before first use.
- A GDF3-based Spring Boot application with its metadata export and its Groovy/JUnit 5 test helpers.
- Python 3 for the helper scripts:
  - `construction-test` is a uv project (Python ≥ 3.12, `skills/construction-test/scripts/pyproject.toml`). It needs an OpenAI-compatible LLM endpoint (`LITELLM_BASE_URL`, `LITELLM_API_KEY`) and Langfuse tracing (`LANGFUSE_URL`, `LANGFUSE_PUBLIC`, `LANGFUSE_SECRET`).
  - `random-walk-test` runners use `requests` and `PyYAML`.
- A [Kroki](https://kroki.io/) server for diagram rendering in `generate-techdoc`.

### Agent Configuration

Every skill reads its application settings from the `## Agent Configuration` section of the workspace's `AGENTS.md`: module path, context path, local and server URLs, test module, metadata and techdoc directories, and the Kroki server. The section is the single source of truth for the agent's **app selection rule** (prompt if more than one app is configured) and **URL selection rule** (`local_url` vs `server_url`).

## What It Does

Given a task, JAQ loads exactly one of its 10 skills (every other skill is denied by the agent) and executes the workflow the skill defines. The generated tests follow the project conventions — JUnit 5 with `@CompileStatic` Groovy, the `TestBase` base class, and the snapshot system — and combine the metadata dimensions any enterprise integration test has to solve at once ([`bindings/jaq/overview.md`](bindings/jaq/overview.md) describes them in detail):

- authentication and authorization;
- the business-process state;
- the business data that may change in that state;
- value domains;
- references between entities.

Out-of-the-box test templates:

- **Construction tests** — create synthetic data in as many variations as the metadata allows, across all workflow states, and finish by creating a reusable snapshot file; a variant works from customer-provided migration data
- **Scenario tests** — generate a workflow/integration test from a business scenario described in natural language ("create order → approve → check state")
- **Issue simulation tests** — turn issue reports from external sources into API-call-sequence tests that reproduce the issue, with root-cause analysis and fix recommendations
- **Random-walk tests** — adversarial probing of edge cases, boundary violations, wrong-state transitions, type confusion, RQL injection and HTTP verb abuse

## How It Works

- **Metadata first.** The `refresh-metadata` skill downloads the application's metadata export (entity structure JSON files); skills then size their context from this verified, human-authorized metadata instead of re-reading the codebase.
- **Formal specifications.** Each test-generation procedure is formally specified in `bindings/jaq/*-formal.md`; the skills implement these procedures.
- **Anchored generation.** Code generation is anchored on canonical templates — e.g. `construction-test` passes the full skeleton (`assets/EntityConstructionTestSkeleton.groovy`) into every LLM prompt and drives the workflow with a LangGraph script rather than free prompting.
- **Validate and fix.** Generated tests are validated and fixed against the metadata by `test-fixing`.
- **Learn from experience.** After a user-approved task, skills record what worked and what went wrong in the skill memory (see below) and consult it before the next task.

## Architecture

| Component | Location | Purpose |
|-----------|----------|---------|
| Skills | `skills/` | The 10 skills, one folder each (`SKILL.md`, scripts, assets, references) |
| Agent | `agents/jaq.md` | The `jaq` agent — an allow-listed primary agent that may use only the JAQ skills |
| Formal bindings | `bindings/jaq/` | Problem overview and formal specifications of each test-generation procedure |
| GDF3 documentation | `bindings/gdf3/doc/` | The entity metadata format, the RQL query language, and how the skills use them |
| Installer | `install/` | CLI bootstrap (`install/init.js`) |
| Skill memory | `.memory/jaq/` | Curated past-session knowledge, one `memory/` folder per skill |

### Skills

| Skill | Purpose |
|---|---|
| `refresh-metadata` | Downloads the application's metadata export (entity structure JSON files) |
| `metadata-guru` | Answers questions about entity metadata |
| `rql-guru` | Answers questions about the RQL query language |
| `generate-techdoc` | Generates technical documentation from the metadata: PlantUML class diagrams, Mermaid workflow diagrams (rendered by Kroki), Markdown tables |
| `init-empty-dump` | Creates the test that produces the empty database snapshot the other tests start from |
| `construction-test` | Generates construction tests that create test data for the given entities across their workflow states |
| `scenario-test` | Generates a workflow/integration test from a business scenario described in natural language |
| `random-walk-test` | Generates and runs an adversarial (chaos) API test from the endpoint catalogue and the metadata |
| `issue-simulation-test` | Turns issue reports into simulation tests that reproduce the issue through API calls, with root-cause analysis |
| `test-fixing` | Validates construction tests against the metadata and fixes them |

### Custom Agent

While the skills work with any coding agent, JAQ ships a dedicated `jaq` agent (`agents/jaq.md`) with an explicit skill permission block: the 10 JAQ skills are allowed, everything else is denied, and the agent must not improvise workflows a loaded skill already defines. It enforces the JAQ working rhythm: load the skill first, then read the skill's memory protocol and consult past sessions before starting any operation.

## Skill Memory

JAQ implements a **per-skill memory** — a design specific to JAQ, distinct from per-agent or per-workspace memory approaches. After a user-approved task, skills record what worked and what went wrong in `.memory/jaq/skills/<skill>/memory/` — outside the `.kilo/` permission-protected area, and committed to git — then consult those records before the next task. Memory is plain Markdown with YAML front matter (a grepable one-line `prompt:` field), human-readable and directly editable.

Key conventions:

- **When to write:** a mandatory checklist (skipped files, warnings, errors, significant scope, user-specific guidance, or zero previous records) decides write-or-skip; when in doubt, write.
- **Sharing across skills:** when a session spans multiple skills, the canonical file is written into the skill that contributed most, and relative symlinks expose it in the other skills' memory folders.
- **Portability guard rails:** memory files stay machine-independent — no absolute paths, `$HOME` for user-home paths, repo-relative paths for in-repo references.

The full protocol is described in [`skills/memory.md`](skills/memory.md), and every skill exposes its accumulated experience through the shared `whoami` self-description (`skills/whoami.md`).

## Adapting to Your Project

To reuse this toolkit:

1. **Install** — `npx github:InnovAIte-Slovakia/WP6-JAQ` in the application workspace.
2. **Configure** — add the `## Agent Configuration` section to `AGENTS.md` (apps, URLs, test module, metadata and techdoc directories, Kroki server).
3. **Refresh metadata** — run `refresh-metadata` to download the current metadata export.
4. **Bootstrap tests** — create the empty snapshot test with `init-empty-dump`, then generate construction tests for your core entities.
5. **Grow the memory** — review the memory entries the skills write; commit them so the whole team shares the accumulated experience.

---

## License

Unless otherwise indicated, the original project materials in this package are licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).

Third-party materials and externally linked datasets, models and dependencies remain subject to their respective licences and notices.

## Use and responsibility

The materials are provided "AS IS", without warranties or conditions of any kind, to the extent permitted by applicable law. They do not constitute legal advice, certification or assurance of compliance.

Users are responsible for their own due diligence, assessing suitability, validating any adaptations and ensuring that their use complies with applicable laws and third-party rights.

The warranty disclaimer and limitation of liability in Sections 7 and 8 of the Apache License 2.0 apply. This guidance does not modify the licence or impose additional restrictions.

## Funding

Funded by the EU NextGenerationEU through the Recovery and Resilience Plan for Slovakia under the project No. 09I02-03-V01-00029.
