---
name: build
description: Build entry point. Starts from a sketch (intent), finds the expensive decisions through an exploratory implementation, writes the drawing (decision document) and the decision tests, and gets human approval. The user invokes it directly with /ppl:build.
argument-hint: <task-id> [one-line description]
disable-model-invocation: true
---

# build: from request to approved decisions

Input: `$ARGUMENTS`

You direct this pipeline. Keep the stages in order and leave the result of every stage in a file.
**Files are the only real state.** Things said in the conversation are not state. However many times this skill is invoked, it must read the files and continue from where they say it is.

> This version implements **the decision layer only (E1-E12)**. Once the drawing is approved it stops and says so.
> The implementation layer (A, B, P, C, D) does not exist yet.

## 0. Work folder and current position

1. The first word of `$ARGUMENTS` is the task id. Use it as given: any short name without spaces works. If it is missing, ask the user once.
2. The work folder is `<project root>/.work/<task-id>/`. Create it if it does not exist.
3. `.work/` is never committed. If `git check-ignore -q .work` fails, add the line `.work/` to the file that `git rev-parse --git-path info/exclude` prints (in a linked worktree this is in the main checkout, not under `.git/`). If writing there is refused, say so and go on. Do not touch the project's `.gitignore`.
4. Use this table to decide where to start. Read from the top and follow the first row that matches.

| File state | Go to |
|---|---|
| No `sketch.md` | **1. Intent** |
| No `drawing.md` | **2. Exploration** |
| `drawing.md` has `status: draft` and no decision tests exist yet | **4. Decision tests** |
| `drawing.md` has `status: draft` | **5. Human review** (say that you are waiting) |
| `drawing.md` has `status: approved` | **6. Freeze** |

## 1. Intent (S1, human)

A human writes the sketch. You do not write it for them.

- If `sketch.md` is missing, create `.work/<task-id>/sketch.md` from the empty form below, ask the user to fill it in, and **stop**.
- If the user has already stated the intent well enough in `$ARGUMENTS` or in the conversation, copy their words into the form as they are and only ask them to confirm it. Do not invent content they did not state. An empty section stays empty.

```markdown
# sketch: <one-line task name>

## What
## Why
## Scope
## Out of scope
```

The sketch does not change during implementation. If it has to change, stop and let the human rewrite it.

## 2. Exploration (E1, Wisp)

Spawn the `ppl:wisp` agent **fresh**. Never continue a previous exploration.

Pass exactly two things:
- The full content of `sketch.md`
- How to build and run tests in this repository (from the project's own instructions or README; if you do not know, say so)

Pass nothing else from this conversation. When Wisp's report comes back, save it unchanged to `.work/<task-id>/exploration.md`.
Do not bring over any code Wisp wrote.

## 3. Draft the decisions (E2-E6, AI)

Read `${CLAUDE_PLUGIN_ROOT}/resources/drawing-template.md` and write `.work/<task-id>/drawing.md` in exactly that form.
Front matter: `status: draft`, `source: authored`.

- **E2 Extract the expensive decisions**: keep only the candidates from Wisp that are costly to reverse. List the ones you dropped under "Not raised as decisions", each with a one-line reason, so a human can say "this one should be a decision".
- **E3 Draft**: for each decision fill in choice, alternatives, evidence, and cost if wrong. Do not simply adopt Wisp's temporary choice: check the evidence yourself in the repository before proposing. Every status is `proposed`.
- **E4 Boundaries**: events, APIs, external calls, DB. Decision tests may use only what is listed here, so leave nothing out.
- **E5 State names**: only those observable from outside.
- **E6 Hot paths**: every classification states its call volume evidence. Without a measurement, write `estimate: <reason>`. Never present an estimate as a fact.

Where you could not verify something, say so. The human approves this document on trust.

## 4. Decision tests (E7-E8, AI)

- **E7**: for each decision, write a test in the project's test location that checks the decision holds. Tests use only the boundaries in the drawing, through drivers. They do not depend on internal class structure: if the implementation changes and the decision does not, the test must not need to change.
- **E8**: create empty drivers (thin shells that call the boundaries) so the tests compile. Put no implementation in them. At this point the tests **should fail**.
- Run the tests and confirm they compile and fail. If you cannot run them, write the reason under the decision tests table in the drawing.
- Fill in "5. Decision tests" in the drawing (test, decision number, boundary).

## 5. Human review (E9-E12, human)

Tell the user the following and **stop**. Approval is never taken in conversation.

- Files to read: `.work/<task-id>/drawing.md` and the paths of the decision test files
- What deserves attention: low-confidence decisions, hot paths marked as estimates, the "Not raised as decisions" list
- How to approve: set each decision's status to `approved` or `rejected`; when all are settled, change the front matter to `status: approved` and invoke `/ppl:build <task-id>` again
- Any environment or access the implementation will need (E11)

If you are invoked again and it is still `status: draft` but some decisions are `rejected` or the user left comments:
- A decision was rejected: redo **3. Draft the decisions** for that decision, taking the reason into account
- A decision test expresses the decision wrongly: redo only that test in **4. Decision tests**

## 6. Freeze (after E12)

When `status: approved`:

1. Confirm every decision has status `approved`. If any `proposed` or `rejected` remains, it is not approved: say which ones remain and stop.
2. Set the status column of the decision tests table to `approved`.
3. Tell the user that the decisions and decision tests are now frozen, and that this plugin has no implementation layer yet.

## Rules

- Never do the human's stages (S1, E9-E12). Do not invent a sketch. Do not change `status` to `approved` yourself.
- Never skip a stage. A file existing does not mean it is filled in: read it and check.
- Whenever you stop, say in two or three sentences which stage this is and what the user does to move to the next one.
- Write `.work/` documents in the language the user wrote the sketch in. Keep front matter keys and the status and class values exactly as spelled in the templates.
