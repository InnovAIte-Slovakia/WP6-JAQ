# Formal Specification of the Construction Test Generation Algorithm

> Generated/modified by AI RooCode, used model google/claude-sonnet-4-6

---

## 1. Objective

The **Construction Test** is a systematic, data-driven test generation procedure whose primary objective is to produce a maximally representative dataset for a given domain entity $E$ within a target application $A$. The generated dataset must satisfy the following coverage criterion:

> **Workflow Coverage Criterion (WCC):** For every state $s \in S_E$ in the workflow automaton of entity $E$, there exists at least one generated entity instance $e_i$ such that $e_i$ terminates in state $s$.

When entity $E$ is not associated with a workflow automaton (i.e., $S_E = \emptyset$), the coverage criterion degenerates to:

> **CRUD Coverage Criterion (CCC):** The dataset must include entity instances produced by both creation and update operations, spanning a reasonably large subset of valid property combinations.

The generated dataset is persisted as a database snapshot $\Sigma$ and serves as the initial state for dependent test suites, thereby decoupling test execution from repeated data construction overhead.

### 1.1 Out-of-Scope Concerns

The following concerns are explicitly excluded from the scope of this test type:

- Validation of negative (error-path) scenarios.
- Assertion of exact computed/derived field values; only the existence of such values is verified.

---

## 2. Problem Decomposition: Test Dimensions

The combinatorial space of test data is decomposed into three orthogonal dimensions:

| Dimension | Symbol | Description |
|-----------|--------|-------------|
| States / Actions | $D_1$ | Workflow state-action sequences achieving full state coverage |
| Roles / Users | $D_2$ | Role-user assignments for each action execution |
| Property Values | $D_3$ | Payload property combinations for each operation |

### 2.1 Dimension $D_1$ — Workflow State-Action Coverage

Let the workflow of entity $E$ be modelled as a finite automaton:

$$\mathcal{W}_E = \langle S_E,\ A_E,\ \delta_E,\ s_0,\ F_E \rangle$$

where:
- $S_E$ — finite set of workflow states,
- $A_E$ — finite set of workflow actions (transitions),
- $\delta_E : S_E \times A_E \rightharpoonup S_E$ — partial transition function,
- $s_0 \in S_E$ — initial state,
- $F_E \subseteq S_E$ — set of terminal (sink) states.

A **coverage path** is a sequence $\pi = \langle (s_0, a_1), (s_1, a_2), \ldots, (s_{k-1}, a_k) \rangle$ such that $\delta_E(s_{i-1}, a_i) = s_i$ for all $i \in \{1,\ldots,k\}$.

The set of all required coverage paths $\Pi$ must satisfy:

$$\forall s \in S_E,\ \exists \pi \in \Pi : \text{terminal}(\pi) = s$$

where $\text{terminal}(\pi) = s_k$ denotes the final state reached by path $\pi$.

### 2.2 Dimension $D_2$ — Role-User Assignment

Let $R(a)$ denote the set of roles authorised to execute action $a \in A_E$, and let $U(r)$ denote the set of users assigned to role $r \in R(a)$.

For each action $a$ in a coverage path $\pi$, the executing user $u^*(a)$ is selected as:

$$u^*(a) = \text{RandomSelect}\!\left(\bigcup_{r \in R(a)} U(r)\right)$$

The full enumeration of all $(a, r)$ pairs is considered computationally intractable for the purposes of this test type; therefore, a single randomly sampled user per action is deemed sufficient.

### 2.3 Dimension $D_3$ — Property Value Sampling

Let $P_E = P_E^{\text{req}} \cup P_E^{\text{opt}}$ be the set of all properties of entity $E$, partitioned into mandatory ($P_E^{\text{req}}$) and optional ($P_E^{\text{opt}}$) subsets.

For a given operation context $(s, a, r)$, the payload $\phi$ is constructed as:

$$\phi(s, a, r) = \phi^{\text{req}}(s, a, r)\ \cup\ \phi^{\text{opt\_sample}}(s, a, r)$$

where:
- $\phi^{\text{req}}$ includes all properties in $P_E^{\text{req}}$ with values conforming to the metadata-defined constraints,
- $\phi^{\text{opt\_sample}} \subseteq P_E^{\text{opt}}$ is a randomly sampled subset of optional properties with LLM-generated values.

---

## 3. Input Specification

$$\text{Input} = \langle E,\ K \rangle$$

where:
- $E$ — entity name (uniquely identifies the metadata descriptor $\mathcal{M}_E$),
- $K = \{ (k_i,\ V_i) \mid i = 1,\ldots,n \}$ — set of key property descriptors, each consisting of a property name $k_i$ and its finite domain $V_i = \{v_{i,1}, v_{i,2}, \ldots, v_{i,m_i}\}$.

Key properties $k_i \in K$ are typically of enumeration or boolean type and govern entity categorisation and business rule branching.

---

## 4. Algorithm

The algorithm is partitioned between deterministic computation (executed by generated Python code, authorised by a human reviewer) and generative inference (executed by a Large Language Model).

```
Algorithm: ConstructionTestGeneration(E, K)

Input:
  E  : entity name
  K  : set of key property descriptors { (k_i, V_i) }

Output:
  T  : JUnit test class source code
  Σ  : database snapshot file

─────────────────────────────────────────────────────────────────────────────
Step 1 [Python]: Metadata Extraction
─────────────────────────────────────────────────────────────────────────────
  M_E ← ReadMetadataJson(E)
  // M_E contains: states S_E, actions A_E, transition function δ_E,
  //               property schema P_E, role-action mapping R: A_E → 2^Roles

─────────────────────────────────────────────────────────────────────────────
Step 2 [Python]: Workflow Coverage Path Generation
─────────────────────────────────────────────────────────────────────────────
  Π ← ∅
  for each s_target ∈ S_E do
      π ← FindCoveragePath(W_E, s_0, s_target)   // e.g. BFS/DFS on W_E
      Π ← Π ∪ { π }
  end for
  // Π is the minimal set of paths such that ∀ s ∈ S_E, ∃ π ∈ Π: terminal(π) = s

─────────────────────────────────────────────────────────────────────────────
Step 3 [Python]: Cartesian Product Expansion
─────────────────────────────────────────────────────────────────────────────
  V_all ← V_1 × V_2 × ... × V_n          // Cartesian product of key domains
  C ← Π × V_all                           // Full combination set
  // Each element c ∈ C is a tuple (π, v) where v = (v_1,...,v_n) ∈ V_all

─────────────────────────────────────────────────────────────────────────────
Step 4 [LLM]: Payload Generation for Entity Creation
─────────────────────────────────────────────────────────────────────────────
  for each (π, v) ∈ C do
      φ_create(π, v) ← GenerateCreatePayload(M_E, v)
      // Mandatory fields: all p ∈ P_E^req with constraint-conforming values
      // Key fields: k_i ← v_i  for all i
      // Optional fields: randomly sampled subset with LLM-generated values
  end for

─────────────────────────────────────────────────────────────────────────────
Step 5 [Python]: Transition Execution Plan with Role-User Assignment
─────────────────────────────────────────────────────────────────────────────
  for each (π, v) ∈ C do
      for each (s_i, a_i) ∈ π do
          R_i ← R(a_i)                              // authorised roles
          u_i ← RandomSelect( ⋃_{r ∈ R_i} U(r) )  // sampled user
          φ_trans(s_i, a_i, u_i) ← GenerateTransitionPayload(M_E, s_i, a_i)
      end for
  end for

─────────────────────────────────────────────────────────────────────────────
Step 6 [LLM]: JUnit Test Class Synthesis
─────────────────────────────────────────────────────────────────────────────
  T ← SynthesizeJUnitTest(C, {φ_create}, {φ_trans}, Σ_init)
  // Structure of T:
  //   @BeforeAll: load initial snapshot Σ_init from resources/snapshot/
  //   @Test:      for each (π, v) ∈ C:
  //                 1. POST create-entity with φ_create(π, v)
  //                 2. for each (s_i, a_i, u_i) in execution plan:
  //                      execute transition a_i as user u_i
  //   @AfterAll:  export resulting DB state to output snapshot Σ

return T, Σ
```

---

## 5. Complexity Considerations

Let:
- $|S_E|$ — number of workflow states,
- $|\Pi|$ — number of coverage paths (bounded by $|S_E|$),
- $\prod_{i=1}^{n} |V_i|$ — cardinality of the key property Cartesian product.

The total number of entity instances generated is:

$$N = |\Pi| \times \prod_{i=1}^{n} |V_i|$$

The number of transition executions is bounded by:

$$T_{\max} = N \times \max_{\pi \in \Pi} |\pi|$$

Full enumeration of the role-user dimension $D_2$ would yield a factor of $\sum_{a \in A_E} |R(a)|$ per transition, which is considered computationally intractable; hence the random sampling strategy in Step 5.

---

## 6. Limitations and Validity Constraints

1. **Single-entity scope:** The algorithm generates data for a single entity $E$ in isolation. Dependencies on related entities or external system integrations are not modelled; the generated test may require manual augmentation to achieve full executability.

2. **Partial code coverage:** The primary objective is combinatorial data coverage, not statement/branch coverage. Nevertheless, high code coverage is achieved as a secondary effect of full workflow traversal.

3. **Test structure constraint:** The construction test is generated as a single JUnit test class containing exactly one `@Test` method, encapsulating the complete data construction sequence.

4. **Snapshot dependency:** The test requires a valid initial database snapshot $\Sigma_{\text{init}}$ to be present in the `resources/snapshot/` directory prior to execution. The output snapshot $\Sigma$ produced by this test may serve as $\Sigma_{\text{init}}$ for dependent test suites.
