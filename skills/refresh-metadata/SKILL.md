---
name: refresh-metadata
description: Refreshes the application metadata (entity structure JSON files) by executing the fetch-metadata-export.sh script. Use this skill when asked to refresh metadata, update metadata, fetch structure export, or when metadata needs to be up to date before testing or documentation tasks.
---

<!-- Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-6 -->

# Refresh Metadata Skill

**Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-6**

> **Configuration source:** Read app settings from the `## Agent Configuration` section in [`AGENTS.md`](../../../../AGENTS.md).

## Purpose

This skill refreshes the application metadata stored in the app's `meta_dir` directory.
The metadata consists of JSON files describing entity structures (fields, workflows, states, permissions)
exported from the running application via its public endpoint. These files are used by other tools and skills for:

- **Testing** — test generators read entity schemas to produce correct test data and RQL queries
- **Documentation** — documentation tools use the metadata to describe screens and business processes

## When to Use

Trigger this skill when:
- Metadata is stale or missing before running a test generation or documentation task
- The application model has changed (new entities, fields, workflow states)
- Explicitly asked to "refresh metadata", "update metadata", or "fetch structure export"

## Repo Settings

Before executing, read the `## Agent Configuration` section in [`AGENTS.md`](../../../../AGENTS.md).

Key fields used by this skill:

| Field | AGENTS.md location | Description |
|-------|-------------------|-------------|
| Local app URL | `local_url` column in Spring Applications table | Base URL of the locally running app |
| Server URL | `server_url` column in Spring Applications table | Base URL of the deployed/remote server |
| Meta directory | `meta_dir` column in Spring Applications table | Where to store downloaded JSON files |

Apply the **App Selection Rule** and **URL Selection Rule** defined in `AGENTS.md`.

## Prerequisites

- The selected app must be running locally
- No authentication required — the endpoint is public

## Execution

**Step 1 — Resolve app settings**

Read the `## Agent Configuration` section in [`AGENTS.md`](../../../../AGENTS.md) and apply the App Selection Rule and URL Selection Rule defined there.
From the selected app entry, determine:
- `app_url` — resolved from `local_url` or `server_url` per the URL selection rule
- `meta_dir` (e.g. `<app_name>/meta`)

**Step 2 — Run the fetch script**

Call the script from the repository root, passing `app_url` and `meta_dir` as arguments:

```bash
bash .kilo/skills/jaq/refresh-metadata/scripts/fetch-metadata-export.sh <app_url> <meta_dir>
```

**URL Resolution Strategy:**

Always use `local_url` to fetch metadata.

Example:
```bash
bash .kilo/skills/jaq/refresh-metadata/scripts/fetch-metadata-export.sh \
  <local_url> \
  <meta_dir>
```

where `<local_url>` and `<meta_dir>` are read from the `local_url` / `meta_dir` columns of the Spring Applications table in `AGENTS.md` for the selected app.

The script will:
1. Download the metadata export ZIP from `{local_url}/public/techdoc/metadata-export` (no auth required)
2. Create `{meta_dir}/` if it does not exist
3. Unzip all entity JSON files into `{meta_dir}/`
4. Remove the ZIP file after extraction

## Output

After successful execution, the `meta_dir` from `AGENTS.md` (e.g. `<app_name>/meta/metadataExport/`)
will contain up-to-date JSON files for all application entities, for example:

## Error Handling

| Error | Cause | Resolution |
|-------|-------|------------|
| `curl: (22) ... 404` on server_url | Endpoint not deployed on server | Fall back to `local_url` — the local server typically has the endpoint |
| `curl: (7) Failed to connect` | Application not running locally | Ensure the app is running on localhost; check app URL in `AGENTS.md` |
| `curl: (7) Failed to connect` to server | Network/remote server issues | Fall back to `local_url` |
| `unzip: cannot find zipfile` | Download silently failed | Check application logs; re-run with `bash -x` prefix |
| `Usage: ...` printed and exit | `local_url` or `meta_dir` argument missing | Ensure both arguments are passed from `AGENTS.md` |

## Who Am I

Load and use instructions in [`references/whoami.md`](references/whoami.md) file when the user asks any of:
- *"who are you"*, *"what can you do"*, *"what can you really do"*
- *"tell me about yourself"*, *"what is your experience"*, *"what have you done before"*
