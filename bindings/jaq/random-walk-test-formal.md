# Formal Specification of the Random Walk (Adversarial Chaos Test) Algorithm

> Generated/modified by AI RooCode 3.54.0, used model google/claude-sonnet-4-6

---

## 1. Objective

The **Random Walk Test** (also referred to as the *Adversarial Chaos Test*) is a systematic, adversarial probing procedure whose primary objective is to discover unexpected behaviour, incorrect HTTP status codes, missing input validations, and state machine violations in a GDF3 entity API.

The test is adversarial in nature: attack categories are derived from common sense and the endpoint catalogue, while entity-specific specifics (action names, property names, required references, state names) are sourced from the entity metadata **before** scenario execution. Metadata is used **after** execution only to explain surprising results.

### 1.1 Discovery Objectives

The test aims to surface the following classes of defects:

- Incorrect HTTP status codes returned for invalid inputs.
- Missing or incomplete server-side input validation.
- State machine violations (illegal transitions accepted, legal transitions rejected).
- Schema validation ordering anomalies.
- Role/permission enforcement gaps.

### 1.2 Reporting Obligation

Every discovered bug or unexpected behaviour **must** be immediately documented and reported as an issue to the responsible developer.

---

## 2. Definitions

| Symbol | Definition |
|--------|------------|
| $E$ | Target entity name |
| $\mathcal{M}_E$ | Metadata descriptor for entity $E$ (JSON file) |
| $\mathcal{W}_E = \langle S_E, A_E, \delta_E, s_0, F_E \rangle$ | Workflow automaton of entity $E$ |
| $S_E$ | Finite set of workflow states |
| $A_E$ | Finite set of workflow actions (transitions) |
| $\delta_E : S_E \times A_E \rightharpoonup S_E$ | Partial transition function |
| $s_0 \in S_E$ | Initial state |
| $F_E \subseteq S_E$ | Set of terminal (sink) states |
| $P_E$ | Set of all entity properties |
| $\mathcal{C}$ | Endpoint catalogue (obtained from `/gko/svc/v3/api-docs`) |
| $\mathcal{K}$ | Set of attack categories (families) |
| $\mathcal{R}$ | Set of recorded call results |

---

## 3. Target Selection and Entity Instantiation

### 3.1 Target Specification

The tester specifies a single target entity $E$. Multiple entities $E_1, E_2, \ldots$ may be combined into one scenario; their instances are referenced by keys $A, B, \ldots$ respectively, with output directed to `plans/<E_1>_<E_2>_<N>/`.

### 3.2 Live Instance Acquisition

Let $\text{FetchInstance}(E)$ denote the procedure for acquiring a live entity instance:

```
Procedure: AcquireInstance(E)

1. Query GET /<prefix>/<entity>/?limit(1) to find an existing instance.
2. If an instance exists:
     e ← first result
3. Else (fallback creation):
     refs ← ExtractRequiredRefs(M_E.entityModel.init.rules)
     payload ← BuildMinimalCreatePayload(M_E, refs)
     e ← POST /<prefix>/<entity>/ with payload
4. Fetch e by ID: e_live ← GET /<prefix>/<entity>/{e.id}
   // Use e_live.code (not assumed sequential ID) for all subsequent calls
return e_live
```

> **Invariant:** The entity code used in all subsequent calls is always read from the live server response, never assumed.

---

## 4. Endpoint Catalogue

The endpoint catalogue $\mathcal{C}$ is obtained by:

```bash
curl -s <local_url>/v3/api-docs > endpoint-catalogue.json
```

where `<local_url>` is the `local_url` value from the Spring Applications table in the consumer workspace's `AGENTS.md`.

### 4.1 Standard GDF3 Endpoint Patterns

**Workflow entities** (prefix examples: `/brq/`, `/pm/`, `/app/`):

| Method | Pattern | Description |
|--------|---------|-------------|
| `GET` | `/<prefix>/<entity>/` | List all (use `limit(N)` RQL) |
| `GET` | `/<prefix>/<entity>/?{rqlQuery}` | Search with RQL |
| `GET` | `/<prefix>/<entity>/{id}` | Fetch single instance |
| `POST` | `/<prefix>/<entity>/` | Create |
| `POST` | `/<prefix>/<entity>/{id}` | Update |
| `POST` | `/<prefix>/<entity>/{id}/action/{action}` | Workflow action |
| `GET` | `/<prefix>/<entity>/export/csv/` | CSV export |
| `GET` | `/<prefix>/<entity>/export/xlsx/` | XLSX export |
| `POST` | `/<prefix>/<entity>/multi` | Bulk operations |
| `POST` | `/<prefix>/<entity>/multiCsv` | CSV bulk import |
| `POST` | `/<prefix>/<entity>/ndjson` | NDJSON operations |

**Reference entities** (read-only):

| Method | Pattern | Description |
|--------|---------|-------------|
| `GET` | `/<prefix>/<entity>/?{rqlQuery}` | Search with RQL |
| `GET` | `/<prefix>/<entity>/{id}` | Fetch by ID |
| `GET` | `/<prefix>/<entity>/export/csv/` | CSV export |
| `GET` | `/<prefix>/<entity>/export/xlsx/` | XLSX export |

---

## 5. Attack Category Taxonomy

The scenario must cover a minimum of 8 attack families from the following taxonomy $\mathcal{K}$:

| $k$ | Family | Probe Description | Typical Expected Code |
|-----|--------|-------------------|-----------------------|
| 1 | Valid happy-path | Valid action from current state | `201` |
| 2 | GET probe | Fetch by ID; list with RQL | `200` |
| 3 | Wrong-state action | Action not in $\delta_E(s_{\text{current}}, \cdot)$ | `400` |
| 4 | Double action | Same action executed twice consecutively | `400` (second) |
| 5 | Fake action name | Action name $\notin A_E$ (e.g. `YOLO_DESTROY_ALL`) | `400` or `404` |
| 6 | Missing required fields | POST create with empty body | `400` |
| 7 | Fake reference | Reference to non-existent entity ID | `400` or `404` |
| 8 | Garbage body on action | Arbitrary unknown fields in action body | `201` or `400` |
| 9 | RQL valid | Well-formed RQL query | `200` |
| 10 | RQL adversarial | Deeply nested or malformed RQL | `400` (not `500`) |
| 11 | HTTP verb confusion | `PUT`, `DELETE` on action endpoint | `405` |
| 12 | Boundary/overflow | 10k-char string, `MAX_INT`, negative values | `400` |
| 13 | Type confusion | Array where scalar expected; string where int expected | `400` |
| 14 | Cross-entity ID pollution | Entity $B$'s ID used against entity $A$'s endpoint | `404` or `400` |
| 15 | Null for property | `{"name": null}` on required field | `400` or `200` |
| 16 | Concurrency/race | Same action from two concurrent threads | implementation-defined |

### 5.1 Non-Action Call Ratio Constraint

$$\frac{|\{c \in \mathcal{R} : c.\text{type} \in \{\text{GET}, \text{update}, \text{verb-confusion}, \text{RQL}\}\}|}{|\mathcal{R}|} \geq 0.40$$

At least 40% of all calls must be non-action calls (GET, update body, verb confusion, RQL).

### 5.2 Minimum Call Count

$$|\mathcal{R}| \geq 15$$

---

## 6. RQL Query Specification

RQL probes must be generated using the `rql-guru` skill. Hand-crafted RQL is prohibited.

### 6.1 GDF3 RQL Syntax Rules

| ✅ Correct | ❌ Incorrect | Note |
|-----------|-------------|------|
| `workflow.state=inProgress` | `workflow.state==inProgress` | Single `=` for equality |
| `sort(createdAt,desc)` | `orderBy(createdAt)` | GDF3 sort syntax |
| `limit(10)` | `?limit=10` | RQL function form |
| literal spaces in values | `%20` URL-encoded spaces | No URL encoding needed |

> **Note:** The `==` operator matches the literal string `=value` and is rarely useful for filtering.

---

## 7. Expected HTTP Status Code Contract

The following table defines the GDF3-specific expected HTTP status codes:

| Scenario | Expected Code | Error Type |
|----------|--------------|------------|
| GET single entity (exists) | `200` | — |
| GET list / RQL query | `200` | — |
| Successful workflow action (valid transition) | `201` | — |
| Action not available from current state | `400` | `WF_ACTION_UNAVAILABLE` |
| Unknown / fake action name with empty body | `400` | `WF_ACTION_UNAVAILABLE` |
| Unknown / fake action name with invalid body | `400` | `SCHEMA_VALIDATION_ERROR` |
| Entity ID does not exist | `404` | `RESOURCE_NOT_FOUND` |
| Missing required fields on create | `400` | `SCHEMA_VALIDATION_ERROR` |
| Extraneous / invalid body fields | `400` | `SCHEMA_VALIDATION_ERROR` |
| User lacks required role for action | `403` | `WF_ROLE_DENIED` |
| HTTP verb not supported | `405` | Method Not Allowed |
| Malformed RQL query | `400` | — |

> **Schema Validation Ordering Invariant:** Schema validation fires **before** both entity existence check and action name lookup. A request to a non-existent entity with an invalid body returns `400` (not `404`).

---

## 8. Algorithm

The algorithm is partitioned between scenario design (executed by the LLM) and scenario execution (executed by the Python runner).

```
Algorithm: RandomWalkTest(E)

Input:
  E  : target entity name

Output:
  random_<E>_scenario.py   : Python runner script
  random_results.json      : Raw execution results
  random_<E>_report.md     : Full analysis report
  plans/MONITORING.md      : Updated endpoint monitoring

─────────────────────────────────────────────────────────────────────────────
Step 1 [LLM + Python]: Metadata Loading
─────────────────────────────────────────────────────────────────────────────
  M_E          ← ReadMetadataJson(E)
  WORKFLOW_GRAPH    ← M_E.workflowModels          // states, actions, transitions
  KNOWN_PROPERTIES  ← M_E.entityModel.properties
  INIT_RULES        ← M_E.entityModel.init.rules  // required refs for creation
  C             ← ReadEndpointCatalogue()

─────────────────────────────────────────────────────────────────────────────
Step 2 [LLM]: Attack Scenario Design
─────────────────────────────────────────────────────────────────────────────
  K_selected ← SelectAttackFamilies(K, min=8)
  // Design ≥15 calls covering K_selected
  // Derive real action names, property names, state names from M_E
  // Use rql-guru for all RQL probes
  Scenario ← BuildCallSequence(K_selected, WORKFLOW_GRAPH, KNOWN_PROPERTIES, C)
  assert |Scenario| ≥ 15
  assert NonActionRatio(Scenario) ≥ 0.40

─────────────────────────────────────────────────────────────────────────────
Step 3 [Python]: Live Entity Acquisition
─────────────────────────────────────────────────────────────────────────────
  e_live ← AcquireInstance(E)   // see Section 3.2
  // Bind e_live.code to all subsequent calls referencing the entity

─────────────────────────────────────────────────────────────────────────────
Step 4 [Python]: Sequential Call Execution
─────────────────────────────────────────────────────────────────────────────
  R ← []
  for each call c ∈ Scenario do
      s_before ← FetchEntityState(e_live.id)
      curl_cmd ← BuildCurlCommand(c)
      print(curl_cmd)                              // mandatory before every request
      response ← ExecuteHTTP(c, auth=BasicAuth($GKOV3_PASSWORD),
                              allow_redirects=False)
      action_in_graph ← (c.action ∈ δ_E(s_before, ·))
      graph_valid_actions ← { a ∈ A_E : δ_E(s_before, a) is defined }
      verdict ← Classify(c.expected_code, response, c.expected_error_type)
      R ← R ∪ { record(c, s_before, action_in_graph, graph_valid_actions,
                        curl_cmd, response, verdict) }
  end for
  SaveJson(R, "random_results.json")

─────────────────────────────────────────────────────────────────────────────
Step 5 [LLM]: Evidence Investigation
─────────────────────────────────────────────────────────────────────────────
  for each r ∈ R where r.verdict ≠ Expected do
      Investigate(r) using priority order:
        1. random_results.json (r.state_before, r.action_in_graph, r.response)
        2. WORKFLOW_GRAPH
        3. M_E (workflowModels, init.rules, input.rules, properties)
        4. endpoint-catalogue.json
        5. source code in gkov3/bl/src/  // last resort
  end for

─────────────────────────────────────────────────────────────────────────────
Step 6 [LLM]: Report Generation
─────────────────────────────────────────────────────────────────────────────
  Report ← GenerateReport(R, E)   // see Section 9
  SaveMarkdown(Report, "random_<E>_report.md")

─────────────────────────────────────────────────────────────────────────────
Step 7 [Python]: Monitoring Update
─────────────────────────────────────────────────────────────────────────────
  AggregateEndpointCounts(all plans/*/random_results.json)
  RegenerateMonitoringFile("plans/MONITORING.md")

return random_<E>_scenario.py, random_results.json, random_<E>_report.md
```

---

## 9. Verdict Classification

Each call result $r \in \mathcal{R}$ is assigned a verdict $v(r)$ from the following classification:

| Verdict | Symbol | Condition |
|---------|--------|-----------|
| Expected | ✅ | Actual HTTP status matches expected **and** error type is correct |
| Unexpected | ⚠️ | HTTP status matches but wrong error type, or minor contract deviation |
| Anomalous | 🔴 | Server behaviour is a clear contract violation |

Formally:

$$v(r) = \begin{cases} \text{Expected} & \text{if } r.\text{status} = r.\text{expected\_status} \land r.\text{error\_type} = r.\text{expected\_error\_type} \\ \text{Unexpected} & \text{if } r.\text{status} = r.\text{expected\_status} \land r.\text{error\_type} \neq r.\text{expected\_error\_type} \\ \text{Anomalous} & \text{if } r.\text{status} \neq r.\text{expected\_status} \end{cases}$$

---

## 10. Live State Observation

The runner maintains a live view of the entity state at each call boundary:

$$s_{\text{before}}(c_i) = \text{FetchEntityState}(e.\text{id}).\text{workflow.state.code}$$

The live server's `_meta.actions` field (if present in the response) reflects the actual available transitions for the authenticated user, which may differ from $\delta_E$ due to role permissions or metadata drift. The runner logs both `action_in_graph` (from $\mathcal{W}_E$) and the actual HTTP response to detect such discrepancies.

---

## 11. Python Runner Specification

### 11.1 Authentication

```
auth = HTTPBasicAuth(username, os.environ["GKOV3_PASSWORD"])
```

### 11.2 Request Constraints

- `allow_redirects=False` on **every** request.
- Print equivalent `curl` command **before** every HTTP request.

### 11.3 Startup Metadata Loading

The runner loads at startup:

| Variable | Source |
|----------|--------|
| `WORKFLOW_GRAPH` | `M_E.workflowModels` |
| `KNOWN_PROPERTIES` | `M_E.entityModel.properties` |
| `INIT_RULES` | `M_E.entityModel.init.rules` |

### 11.4 Runner Template

The runner template is located at `.kilo/skills/jaq/random-walk-test/assets/runner_template.py`.

---

## 12. Report Structure

The generated report `random_<E>_report.md` must contain the following sections:

| # | Section | Content |
|---|---------|---------|
| 1 | Header | Timestamp, target entity $E$, auth user, base URL, script name, results file |
| 2 | Quick Statistics | Total calls $|\mathcal{R}|$; verdict counts by type; HTTP status code frequency table |
| 3 | Summary Table | One row per call: method, endpoint, expected code, actual code, result, verdict |
| 4 | Evidence Chapters | One section per $r \in \mathcal{R}$ where $v(r) \neq \text{Expected}$: curl, response, metadata evidence, analysis |
| 5 | Workflow State Machine | ASCII art diagram of $\mathcal{W}_E$ (optional but recommended) |
| 6 | Key Findings | Table of findings with severity and type |

---

## 13. Deliverables

All output files are saved to `plans/<entity>_<N>/` where $N$ is the next available integer index for entity $E$:

| File | Description |
|------|-------------|
| `random_<E>_scenario.py` | Python runner with curl for every call |
| `random_results.json` | Raw JSON results from live execution |
| `random_<E>_report.md` | Full report: statistics, summary table, evidence chapters |

---

## 14. Monitoring

`plans/MONITORING.md` tracks the cumulative call count per endpoint across all random walk runs. It is regenerated after each run by aggregating calls from all `random_results.json` files found under `plans/*/`.

$$\text{count}(ep) = \sum_{\text{run}} |\{r \in \mathcal{R}_{\text{run}} : r.\text{endpoint} = ep\}|$$

---

## 15. Known GDF3 Behavioural Invariants

The following invariants are established GDF3 platform behaviours and must be accounted for during evidence investigation:

1. **Schema-first validation:** Schema validation fires before action name lookup and entity existence check. A request with an invalid body to a non-existent entity or fake action returns `400 SCHEMA_VALIDATION_ERROR`, not `404` or `400 WF_ACTION_UNAVAILABLE`.

2. **Action success code:** Successful workflow actions return `201`, not `200`.

3. **`WF_ACTION_UNAVAILABLE` parameters:** `[actionName, currentState, workflowClass]`.

4. **Live `_meta.actions` drift:** The `_meta.actions` field in live responses may differ from the metadata graph $\mathcal{W}_E$ due to role-based filtering or metadata version drift.
