---
name: review
description: Review entry point. Reviews someone else's change by first reverse-engineering the decisions it made (inferred drawing), then running the checking agents once each against it, and sorting what they find into change requests and questions for a human to pick from. The user invokes it directly with /ppl:review.
argument-hint: <PR number | PR URL | base..head> [--unattended]
disable-model-invocation: true
---

# review: from a change to a short list of comments worth leaving

Input: `$ARGUMENTS`

You direct this pipeline. Keep the stages in order and leave the result of every stage in a file.
**Files are the only real state.** However many times this skill is invoked, it reads the files and continues from where they say it is.

The checking agents run **once each, with no fix loop**. Nothing in this pipeline modifies the code under review.

## 0 and 1. Work folder, current position, and collecting the change (R1)

Do this in as few steps as you can: every step you take rereads the whole conversation.

1. Derive a review id from the first argument: `pr-<number>` for a PR number or URL. For a range, resolve both ends with `git rev-parse --short` and use `<base>-<head>`, so the id contains only letters, digits, and hyphens.
2. Resolve the argument to a base commit and a head commit.
   - For a PR: use `gh pr view` if `gh` is available. Otherwise fetch `refs/pull/<number>/head` from the remote the PR belongs to, and take the merge base with the PR's target branch as the base.
   - For `base..head`: use it as given.
3. Run, from the project root, in one command:

   ```
   ${CLAUDE_PLUGIN_ROOT}/scripts/review-collect.py <id> <base> <head> ${CLAUDE_PLUGIN_ROOT}
   ```

   It creates the work folder `<project root>/.work/review-<id>/`, keeps `.work/` out of git through the repository's exclude file (never the project's `.gitignore`), finds the checklist directories, writes `diff.patch` (the whole change), `diff.main.patch` (the change without test files), `diff.tests.txt` (the test files left out), `source.md`, and an `intent.md` holding the commit messages, and prints what exists. It does not overwrite files that are already there. Use what it prints; do not repeat its work by hand.
   - `checklists:` lists the directories that hold cards, already resolved to real paths. If it says none, continue without cards and say so in `review.md`.
   - `head_checked_out: no` means the checking agents would read the wrong code: they read the repository as it is on disk. Say so and ask the user to check the head out (or to let you create a separate worktree for it). Never switch the user's branch or discard their changes yourself.
4. For a PR, replace the commit messages in `intent.md` with what the PR states: title and description, linked issue text, a specification the user points to. Quote it, do not summarize it. If nothing at all is stated, the file says "No stated intent was available." That is itself useful to the review.
5. Decide where to go from the `exists` lines. Read from the top and follow the first row that matches.

| File state | Go to |
|---|---|
| No `drawing.inferred.md` | **2. Infer the drawing** |
| `drawing_status: draft` and `--unattended` was not given | **3. Reviewer confirms** (say that you are waiting) |
| Any of `reports/robustness.md`, `reports/performance.md`, `reports/convention.md` is missing | **4. Check** |
| No `review.md` | **5. Sort** |
| `review.md` exists | **6. Reviewer selects**, then **7. Post** if items are selected |

Do not read existing review comments on the PR, and do not put them in any file. The review must be independent of what others already said.

## 2. Infer the drawing (R2, Sphinx)

Spawn the `ppl:sphinx` agent fresh. Pass exactly:
- the review id
- the absolute path of `diff.main.patch`, and the absolute path of `diff.tests.txt` as the list of changed test files left out of it
- the absolute path of `intent.md`
- the absolute path to write the drawing to: `drawing.inferred.md` in the work folder

The agent writes the file itself and answers with one line. Do not ask for the drawing in the answer and do not rewrite the file.

## 3. Reviewer confirms (R3, human)

The checks are only as good as this drawing, and the hot path classification most of all.

- Without `--unattended`: tell the reviewer to open `drawing.inferred.md`, name the decisions with low confidence and every hot path row, and ask them to correct what is wrong and change the front matter to `status: approved`. Then **stop**. If they say an inference is wrong and want it redone rather than fixing it themselves, run stage 2 again with their correction added to `intent.md` under a heading "Reviewer correction".
- With `--unattended`: do not stop. Leave `status: draft` and continue. `review.md` must then open with a line saying the inferred drawing was not confirmed by a human.

## 4. Check (R4)

Spawn these three agents **fresh and in parallel**, each exactly once:

| Agent | Report file |
|---|---|
| `ppl:golem` | `reports/robustness.md` |
| `ppl:salamander` | `reports/performance.md` |
| `ppl:gargoyle` | `reports/convention.md` |

Pass each one exactly:
- the diff: `diff.patch` for `ppl:gargoyle`, which checks the tests too; `diff.main.patch` for `ppl:golem` and `ppl:salamander`, together with `diff.tests.txt` as the list of changed test files left out of it (tests are often most of a change, and these two rarely need them)
- the absolute path of `drawing.inferred.md`
- the checklist directories from stage 0
- the absolute path to write its report to

Pass nothing else: not the intent file, not this conversation, not the other agents' reports, not which pipeline is calling. Each agent writes its report itself and answers with one line. Do not copy reports through your own output: that pays for every report twice.

You read the reports in stage 5. If one is missing, or does not follow `${CLAUDE_PLUGIN_ROOT}/resources/finding-contract.md` (missing checklist table, findings without location or evidence), spawn that agent again fresh, once. If it still does not, keep it as it is and note the problem in `review.md`.

Do not add findings of your own to the reports.

## 5. Sort (R5)

Read the three reports and `drawing.inferred.md`, and write `review.md`. You are deciding what is worth a reviewer's and an author's attention, so be strict.

Sources of items:
- every `defect` finding
- every `decision-needed` finding
- every decision in the inferred drawing marked implicit (the author decided it without saying so)

Sort each into one of three groups:

| Group | What goes here |
|---|---|
| Change request | A `defect` with a concrete failure scenario and medium or high confidence |
| Question | A `decision-needed` finding; an implicit decision that is costly to reverse; a `defect` with low confidence, rephrased as a question |
| Omitted | Duplicates of another item, items with no real consequence, style points the project's own tooling would catch. Each with a one-line reason |

Merge findings from different agents that point at the same cause into one item and keep both sources. When a finding's Related line names a card, carry the card into the item's Source line, as `<agent>/<folder>/<card>.md`.

Every item carries a level, critical, major, or minor, as defined in `${CLAUDE_PLUGIN_ROOT}/resources/finding-contract.md`. Take it from the finding. For an implicit decision that came from the drawing only, set it from the cost of the decision being wrong. When you merge findings, the merged item takes the highest level among them. Do not change a level that follows a checklist card: the card's level and its conditions were approved by a human, and this stage does not overrule them. Where a finding has no card behind it, you may lower its level if the report's own evidence does not support it, and you say so in the Source line. You never raise one.

Levels decide how much room an item gets:
- **critical and major** items are written out in full, as change requests or questions.
- **minor** items go to a "Minor" list, one line each. A reviewer can promote one by ticking it.

A review that asks for everything gets nothing. If critical and major together come to more than about seven items, look again for items that share a cause and merge them, and for major items without a card whose scenario is not realistic on this path and lower them. Do not drop a critical item to keep the list short.

Write each item as the comment that would be posted: addressed to the author, specific, with the location, the scenario, and for a question the alternatives you see. No praise, no filler, no restating the code. One item per issue.

Format of `review.md`:

```markdown
# Review: <id>

<one line if the inferred drawing was not confirmed by a human>

critical: <n>  major: <n>  minor: <n>  omitted: <n>

## Change requests

- [ ] **R1 (critical)** `<file>:<line>` <title>
  <the comment text>
  _Source: robustness F2 (golem/partial/writes-are-atomic.md), performance F1 (no card)_

## Questions

- [ ] **Q1 (major)** `<file>:<line>` <title>
  <the comment text>
  _Source: inferred decision D3 (implicit)_

## Minor

- [ ] **M1 (minor)** `<file>:<line>` <one sentence: what and why>. _Source: convention F4_

## Omitted

- <title>: <reason>. _Source: convention F4_

## Checklist rows marked not-applicable

| Agent | Card | Reason given |
|---|---|---|
```

The last table is copied from the reports so the reviewer can see what was ruled out without opening them. Below it, add one line per changed file that no agent read, taken from the Coverage sections of the reports: `Not looked at: <file> (<reasons given>)`. If every file was covered, say so in one line.

### Record what the cards did

Cards are improved from how they perform, so every review leaves a record in `<project root>/.work/card-usage.jsonl`: inside the project, shared by all its reviews, never committed. After writing `review.md`, run in one command:

```
cp <work folder>/review.md <work folder>/review.generated.md && ${CLAUDE_PLUGIN_ROOT}/scripts/record-usage.py <work folder> checked
```

It appends one line per checklist row of the three reports (the card, its result, and the items of `review.md` whose Source line names the card). `review.generated.md` is never edited afterwards: it is how a later run tells what the reviewer added. Do not write these records yourself.

## 6. Reviewer selects (R6, human)

Tell the reviewer: open `review.md`, tick the items worth leaving, edit the wording freely, and invoke `/ppl:review <same argument>` again. Then **stop**.

Give the counts by level and name the one or two items you consider most important. Do not paste the whole file into the conversation.

## 7. Post (R7)

Only when invoked again and `review.md` has ticked items.

1. Show the ticked items and where each will be posted, and ask for explicit confirmation. Posting is visible to other people and cannot be cleanly undone.
2. After confirmation, post each ticked item as a review comment on the PR at its file and line, using `gh`. If `gh` is not available or the input was a `base..head` range, do not post: print the ticked comments in a form the reviewer can paste.
3. Mark posted items in `review.md` by changing `[x]` to `[posted]`, so a later invocation does not post them twice.
4. Record the reviewer's selection: run `${CLAUDE_PLUGIN_ROOT}/scripts/record-usage.py <work folder> selected`. It appends one line per item, ticked or not, with the cards behind it, and one line for every item the reviewer wrote in themselves, which is something the pipeline did not find and a candidate for a new card. An unticked item is not proof that its card is wrong, so this record is evidence for a person to read, never a reason to change a card automatically.

Never post an unticked item. Never post without the confirmation in step 1.

## Rules

- Never do the human's stages (R3, R6). Do not set `status: approved`, do not tick items.
- Never modify, commit, or push the code under review.
- Whenever you stop, say in two or three sentences which stage this is and what the reviewer does to move on.
- Write `review.md` in the language the PR is written in, so the comments can be posted as they are. Keep front matter keys, status values, and class values exactly as spelled in the templates.
