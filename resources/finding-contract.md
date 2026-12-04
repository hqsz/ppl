# Finding contract

Written by the checking agents (Golem, Salamander, Gargoyle). Read by the skills (build, review).
A checking agent does not know which entry point called it. So it records what it found, never how the finding should be handled.

## Input

A checking agent receives the following and nothing else. It does not receive the caller's conversation.

1. **Code**: the diff to check, plus read access to the repository when needed
2. **Drawing**: one with `status: approved`, or one with `source: inferred`
3. **Checklist directories**: zero or more folders of cards. The agent reads only `<agent>/` inside each and applies the cards whose triggers match
4. Optionally, **a list of changed test files** left out of the diff (the caller may give Golem and Salamander the change without its tests), and **the path to write the report to**

## Output

One report file. The first line names the agent that wrote it. The structure is fixed.

```markdown
<!-- agent: golem | salamander | gargoyle -->
# <report name>

## Findings

### F1. <one-line title>
- Class: defect | decision-needed
- Level: critical | major | minor
- Location: <file>:<line>
- Evidence: <why this is a problem; concrete reproduction conditions or failure scenario>
- Related: <decision or boundary number in the drawing, or a card path relative to its checklist directory>
- Confidence: high | medium | low

## Checklist

| Card | Result | Reason or finding number |
|---|---|---|
| slow-or-down/timeout.md | defect | F1 |
| partial/writes-are-atomic.md | pass | both writes run in one transaction, entered through the proxy |
| repeated/safe-to-run-twice.md | not-applicable | this code cannot run twice for the same input |

## Coverage

Changed files read: 14 of 16.

| Changed file not read | Reason |
|---|---|
| src/test/.../LoanServiceTest.java | test file, outside this agent's question |
| docs/loans.adoc | documentation only |
```

## What the levels mean

The level says how bad the consequence is if the finding is real. It is judged from the failure scenario of this finding, in this code, on this path. It does not say how sure you are: that is Confidence.

| Level | Consequence | Examples |
|---|---|---|
| critical | Wrong results, lost or corrupted data, a broken contract, an outage | a query that fails at runtime, money applied twice, a response that violates the API specification |
| major | Real cost under realistic conditions, with correct results | query count growing with data on a hot path, a transaction held open across a network call |
| minor | The code works; it is harder to read, change, or trust | a misleading name, duplicated logic, a test that cannot fail |

A card states the level its failure usually has, and may state under Level when to raise or lower it. Follow the card. If you set a different level for a reason the card does not give, say why in one sentence under Evidence.

## What the classes mean

| Class | Meaning | Test |
|---|---|---|
| defect | Fixing the code settles it | The drawing and the cards alone decide right from wrong |
| decision-needed | What is right has not been decided | The drawing has no answer, or the drawing looks wrong |
| pass | The card's trigger matched and its checks hold | Checklist only. A reason is always required |
| not-applicable | The card does not apply to this change | Checklist only. A reason is always required |

When the class is unclear, use **decision-needed**. Misfiling it as a defect lets Kobold invent policy without a human decision.

## Rules

- **Do not fix.** Checking agents are read-only. If a fix comes to mind, leave the code alone and mention it in one line under Evidence.
- **No finding without evidence.** If you cannot give a location and a failure scenario, it is not a finding.
- **Every matched card appears in the checklist.** Record pass and not-applicable too. Humans always review the not-applicable rows.
- **Report problems no card covers.** Write "no card" under Related, so a reader can tell what was found without one.
- **Say what you did not cover.** The Coverage section gives the number of changed files you read (whole or by their changed hunks) and lists only the ones you did not read, each with the reason. Two runs of the same check do not look at the same places with the same care; this list is what shows a reader where a run did not look. Read every changed file that bears on your question before you write the report: "no time" is not a reason.
- **Do not grade.** No overall verdicts such as "looks good overall".

## Handling per entry point (for reference; checking agents do not need this)

| Class | Build pipeline | Review pipeline |
|---|---|---|
| defect | Kobold fixes it | change request |
| decision-needed | recorded as an assumption in return.md | question to the author |
| not-applicable | reason stays in the report | listed with its reason at the end of review.md |
