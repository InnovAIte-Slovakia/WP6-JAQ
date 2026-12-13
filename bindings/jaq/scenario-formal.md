# Formal Specification of the Scenario-Based Test Generation Algorithm

> Generated/modified by AI RooCode, used model google/claude-sonnet-4-6

---

## 1. Objective

The **Scenario Test** is a natural-language-driven test generation procedure that transforms a business scenario $\sigma$, expressed in unrestricted natural language, into an executable JUnit test $T_\sigma$. The generated test $T_\sigma$ faithfully enacts the sequence of web-service operations prescribed by $\sigma$ against one or more target applications.

The primary motivations for this test type are:

1. **Customer-specified acceptance criteria:** Stakeholders supply textual business scenarios and require their automated realisation as part of the delivered solution.
2. **Integration verification:** Scenarios that span multiple integrated systems must validate both nominal behaviour and fault-tolerance under simulated unavailability or failure of integrated parties.
3. **Regression and feature validation:** Bug simulation and new-feature verification scenarios are expressed and executed through this mechanism.

### 1.1 Translation Pipeline

The generation process follows a two-phase translation:

$$\sigma \xrightarrow{\text{LLM}} \Pi_\sigma \xrightarrow{\text{LLM}} T_\sigma$$

where:
- $\sigma$ — natural-language business scenario (input),
- $\Pi_\sigma$ — structured execution plan (intermediate representation), consisting of an ordered sequence of primitive operations drawn from the **Operation Vocabulary** $\mathcal{O}$ (defined in Section 3),
- $T_\sigma$ — JUnit test class (output).

The intermediate plan $\Pi_\sigma$ is human-reviewable and may be manually adjusted prior to code generation, providing a correction point when the LLM translation is imperfect.

---

## 2. Contextual Resolution

### 2.1 Operation Context

Each primitive operation $o \in \Pi_\sigma$ must be resolved to a fully specified execution context:

$$\text{ctx}(o) = \langle \mathcal{A},\ E,\ u \rangle$$

where:
- $\mathcal{A} \in \mathbb{A}$ — the target application, selected from the set of registered applications $\mathbb{A}$ declared in `AGENTS.md`,
- $E \in \mathbb{E}_\mathcal{A}$ — the domain entity, selected from the entity registry $\mathbb{E}_\mathcal{A}$ of application $\mathcal{A}$ by matching entity names and descriptions against the natural-language scenario $\sigma$,
- $u \in \mathbb{U}$ — the executing user, resolved as described in Section 2.2.

A scenario $\sigma$ may involve a set of applications $\{\mathcal{A}_1, \ldots, \mathcal{A}_k\} \subseteq \mathbb{A}$; each operation $o$ is bound to exactly one application.

The application registry entry for $\mathcal{A}$ provides:
- Web-service endpoint base URL $\text{url}(\mathcal{A})$,
- Available deployment environments $\text{envs}(\mathcal{A})$,
- Metadata location $\text{meta}(\mathcal{A})$.

### 2.2 Authentication and User Resolution

Authentication is treated as a solved sub-problem encapsulated within the test library. The library maintains a session cache:

$$\mathcal{C} : \mathcal{A} \times \mathbb{U} \rightarrow \text{SessionToken}$$

User resolution for an operation $o$ requiring role set $R(o) \subseteq \mathbb{R}$ proceeds as:

$$u^*(o) = \begin{cases}
u_\sigma & \text{if } \sigma \text{ specifies a concrete user } u_\sigma \\
\text{RandomSelect}\!\left(\bigcup_{r \in R(o)} U(r)\right) & \text{otherwise}
\end{cases}$$

where $U(r)$ denotes the set of users assigned to role $r$.

---

## 3. Operation Vocabulary $\mathcal{O}$

The execution plan $\Pi_\sigma = \langle o_1, o_2, \ldots, o_n \rangle$ is an ordered sequence of primitive operations drawn from the following vocabulary:

| Operation | Symbol | Signature | Description |
|-----------|--------|-----------|-------------|
| Load Snapshot | $\text{LoadSnap}$ | $\text{LoadSnap}(\Sigma)$ | Loads database snapshot $\Sigma$ as initial test state |
| Entity Metadata | $\text{Meta}$ | $\text{Meta}(E)$ | Retrieves structural metadata $\mathcal{M}_E$ for entity $E$ (workflow excluded) |
| Workflow Metadata | $\text{WfMeta}$ | $\text{WfMeta}(E, w)$ | Retrieves workflow metadata $\mathcal{W}_{E,w}$ for entity $E$ and workflow $w$ |
| Data Search | $\text{Search}$ | $\text{Search}(E, q)$ | Retrieves entity instances matching RQL query $q$ |
| Data Retrieval | $\text{Get}$ | $\text{Get}(E, \text{id})$ | Retrieves a single entity instance by identifier |
| Create | $\text{Create}$ | $\text{Create}(E, \phi)$ | Creates a new entity instance with payload $\phi$ |
| Update | $\text{Update}$ | $\text{Update}(E, \text{id}, \phi)$ | Updates entity instance $\text{id}$ with payload $\phi$ |
| Delete | $\text{Delete}$ | $\text{Delete}(E, \text{id})$ | Deletes entity instance $\text{id}$ |
| Workflow Transition | $\text{Transit}$ | $\text{Transit}(E, \text{id}, a, \phi)$ | Executes action $a$ on entity instance $\text{id}$ with optional payload $\phi$ |
| Go To State | $\text{GoTo}$ | $\text{GoTo}(E, \text{id}, s_A, s_B)$ | Executes the minimal action sequence $\pi(s_A, s_B)$ to move entity from state $s_A$ to state $s_B$ |

### 3.1 Snapshot Resolution

The snapshot $\Sigma$ for operation $\text{LoadSnap}(\Sigma)$ is resolved according to the following precedence rule:

$$\Sigma = \begin{cases}
\Sigma_\sigma & \text{if } \sigma \text{ explicitly names a snapshot} \\
\Sigma(\mathcal{A}, E) & \text{otherwise, derived from application and entity context}
\end{cases}$$

The snapshot must be identified and loaded from the available snapshot registry prior to the execution of any other operation in $\Pi_\sigma$.

### 3.2 RQL Query Generation

For operation $\text{Search}(E, q)$, the RQL query $q$ is generated by the LLM from the natural-language description of the search intent in $\sigma$, constrained by the structural metadata $\mathcal{M}_E$.

### 3.3 Go-To-State Path Computation

For operation $\text{GoTo}(E, \text{id}, s_A, s_B)$, the action sequence is computed by a Python helper function:

$$\pi(s_A, s_B) = \text{ShortestPath}(\mathcal{W}_E, s_A, s_B)$$

yielding an ordered sequence $\langle (s_A, a_1), (s_1, a_2), \ldots, (s_{k-1}, a_k) \rangle$ such that $\delta_E(s_{i-1}, a_i) = s_i$ and $s_k = s_B$. For each action $a_i$ in the path, the authorised role set $R(a_i)$ is also returned, enabling user resolution per Section 2.2.

---

## 4. Algorithm

```
Algorithm: ScenarioTestGeneration(σ)

Input:
  σ  : natural-language business scenario

Output:
  T_σ : JUnit test class source code

─────────────────────────────────────────────────────────────────────────────
Step 1 [LLM]: Scenario Parsing and Execution Plan Generation
─────────────────────────────────────────────────────────────────────────────
  Π_σ ← TranslateToExecutionPlan(σ)
  // Π_σ = ⟨o_1, o_2, ..., o_n⟩  where each o_i ∈ O
  // Human review and optional manual adjustment of Π_σ

─────────────────────────────────────────────────────────────────────────────
Step 2 [LLM + Python]: Context Resolution
─────────────────────────────────────────────────────────────────────────────
  for each o_i ∈ Π_σ do
      A_i  ← ResolveApplication(σ, o_i, AGENTS.md)
      E_i  ← ResolveEntity(σ, o_i, Meta(A_i))
      u_i  ← ResolveUser(σ, o_i, R(o_i))       // per Section 2.2
      ctx(o_i) ← ⟨A_i, E_i, u_i⟩
  end for

─────────────────────────────────────────────────────────────────────────────
Step 3 [Python]: Snapshot Identification
─────────────────────────────────────────────────────────────────────────────
  Σ ← ResolveSnapshot(σ, ctx(o_1))
  // Σ must be resolved before any other operation executes

─────────────────────────────────────────────────────────────────────────────
Step 4 [LLM]: Payload and Query Generation
─────────────────────────────────────────────────────────────────────────────
  for each o_i ∈ Π_σ do
      if o_i = Create(E_i, ·) or o_i = Update(E_i, id, ·) then
          φ_i ← GeneratePayload(σ, M_{E_i}, o_i)
      else if o_i = Search(E_i, ·) then
          q_i ← GenerateRqlQuery(σ, M_{E_i}, o_i)
      else if o_i = GoTo(E_i, id, s_A, s_B) then
          π_i ← ShortestPath(W_{E_i}, s_A, s_B)   // Python
      end if
  end for

─────────────────────────────────────────────────────────────────────────────
Step 5 [LLM]: JUnit Test Class Synthesis
─────────────────────────────────────────────────────────────────────────────
  T_σ ← SynthesizeJUnitTest(Π_σ, {ctx(o_i)}, {φ_i}, {q_i}, {π_i}, Σ)
  // Structure of T_σ:
  //   @BeforeAll: LoadSnap(Σ)
  //   @Test:      for each o_i ∈ Π_σ (in order):
  //                 execute o_i in context ctx(o_i) with resolved parameters

return T_σ
```

---

## 5. Structural Properties

**Ordering constraint:** The execution plan $\Pi_\sigma$ is a totally ordered sequence; operations must be executed in the order $o_1, o_2, \ldots, o_n$ to preserve data dependencies introduced by preceding operations (e.g., entity identifiers returned by $\text{Create}$ are consumed by subsequent $\text{Transit}$ or $\text{Update}$ operations).

**Multi-application scope:** The context resolution in Step 2 permits $\mathcal{A}_i \neq \mathcal{A}_j$ for $i \neq j$, enabling cross-application integration scenarios within a single test.

**Snapshot precondition:** The invariant $o_1 = \text{LoadSnap}(\Sigma)$ must hold; the snapshot load is always the first operation in $\Pi_\sigma$.

---

## 6. Limitations

1. **LLM translation fidelity:** The quality of $\Pi_\sigma$ is contingent on the LLM's ability to correctly parse $\sigma$. The intermediate plan $\Pi_\sigma$ is exposed for human review precisely to mitigate translation errors.
2. **Integration fault simulation:** Simulation of integrated-party unavailability requires additional test-library support (e.g., mock injection or network-level fault injection) and is not fully captured by the operation vocabulary $\mathcal{O}$ alone.
3. **Snapshot availability:** The test assumes that a suitable snapshot $\Sigma$ exists in the snapshot registry. If no applicable snapshot is available, the test cannot be initialised without prior execution of a construction test or manual data preparation.
