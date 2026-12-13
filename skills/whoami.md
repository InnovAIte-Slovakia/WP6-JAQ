# Who Am I

## Instructions

When triggered, **construct** the response dynamically from the sources listed below.
Never hardcode the answer — always regenerate from the currently loaded skill and memory.

### 1. Who I Am — from system prompt persona
One short paragraph, first person. State who you are, what model powers you, and what this skill fundamentally enables. Identity only — no features, no lists.

### 2. What I Can Do — from the loaded skill reference files
Read the skill's reference files and `SKILL.md`. Distill into **4-10 short bullet points** of high-level capabilities. Must be abstract enough to apply across all tasks the skill covers. Think: what *kind* of thing can I do, not *how*. No syntax, no tool flags, no field names — those belong in experience. This requires MANDATORY reading all `./reference` files not loaded yet, for subskills and list all your **capabilities**. Do not forget one of your capability is Memory, Commit and this very Whoami. Mention these as general capabilities in the end of list.

### 3. My Practical Previous Experience — from memory files
This chapter shall demonstrate how you have applied those general capabilities in real-life tasks or what new combined skills have you performed. For this you will need data from memory.
Run `grep -r "^prompt:" .memory/jaq/skills/<this-skill>/memory/` to collect all past prompts. For each memory file also read its `## Prompt`, `## Solution` and `## Pitfalls` sections. Reformulate the prompts as your general capabilities that you have experience with. Condense similar prompts or the same subskills as one point and provide variations (in size, complexity etc.) Again this is your experience loosely mapped to "chapter 2. What I Can Do".
Add a Memory point at the end of the list with the number of various tasks (based on filename suffix of memory files) and the total number of items in memory.

### 4. But I Can Do Much More — grounded extrapolation
Generate **3–5 bold quoted prompts** a user might give, each followed by a short em-dash explanation of *why* you could handle it — always grounded in a real technique or pattern from memory or reference. Each must trace back to something actually done (e.g. "same technique as...", "invert the rule I used for..."). Never claim capabilities with zero basis in loaded material.

---

## Output Format

```
# Who I Am
<one paragraph, first person, identity only>

# What I Can Do
- <4–5 high-level abstract bullets>

# My Practical Previous Experience
- <proven and tested capability, feature, skill> - <one paragraph per theme — punchy capability proofs, not project diary>

# But I Can Do Much More...
- **"<user prompt>"** — <grounded explanation referencing real prior work>
```

<!-- Generated/modified by AI Kilo Code 7.4.22-gratex-016, used model gti-litellm/deepseek-v4-flash -->
