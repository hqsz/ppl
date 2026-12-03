---
# Hooks and skills read this front matter. Do not change the spelling of the values.
task: <task-id>           # Same as the folder name under .work/
status: draft             # draft | approved   <- a human changes this to approved
source: authored          # authored (for building, written after Wisp explores) | inferred (for review, reverse-engineered from a PR by Sphinx)
sketch: ./sketch.md       # The intent document, or a link to wherever the intent lives
---

# drawing: <one-line task name>

> This document records only the decisions that are expensive to get wrong. Anything that settles itself during implementation does not belong here.
> Once `status: approved`, the implementation layer only reads it. Changes go up through return.md.

## 1. Decisions

One block per decision. Numbers (D1, D2, ...) never change once assigned: decision tests and reports refer to them.

### D1. <the decision in one sentence>

- **Status**: proposed | approved | rejected
- **Choice**: what was chosen
- **Alternatives**: the options dropped and why (one line each)
- **Evidence**: what in the exploration led here (file:line, measurements, anything checkable)
- **Cost if wrong**: what has to be redone to reverse this later
- **Confidence**: high | medium | low (required when `source: inferred`; a human confirms every low)

## 2. Boundaries

Where this work touches the outside. Decision tests use only the boundaries listed here, through drivers.

| No. | Kind | Name | Direction | Contract (request, response, payload in brief) | On failure |
|---|---|---|---|---|---|
| B1 | API / event / external call / DB | | inbound / outbound | | decision number, or "undecided" |

## 3. Externally visible state names

Only states observable from outside: API responses, events, DB columns. Internal implementation states do not belong here.

| Subject | State name | Meaning | Transitions in | Transitions out |
|---|---|---|---|---|
| | | | | |

## 4. Hot path classification

Salamander sets its strictness from this table. Every classification needs evidence.

| Path (entry point -> main calls) | Class | Call volume evidence | Budget (query count, external call count, ...) |
|---|---|---|---|
| | hot / not hot | measurement, logs, batch schedule, or "estimate: reason" | |

## 5. Decision tests

Tests that check an approved decision holds. After approval Kobold cannot edit them (a hook blocks it).
If a test looks wrong, do not fix it: raise it as an assumption in return.md.

| Test (file::name) | Decision checked | Boundary used | Status |
|---|---|---|---|
| | D1 | B1 | proposed / approved |

## 6. Not raised as decisions

Candidates from the exploration that were judged cheap to reverse. A human can promote any of them.

| Candidate | Why it is not a decision |
|---|---|
| | |

## 7. Return history

Items the implementation layer sent up through return.md and that were decided again. Newest last.

| Date | Assumption raised | Human verdict | Decisions affected | Stage restarted from |
|---|---|---|---|---|
| | | approved / rejected | | |
