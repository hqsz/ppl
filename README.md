# ppl: an AI development pipeline

From request to pull request. A human writes the intent (sketch) and approves the decisions (drawing). The AI finds the expensive decisions through an exploratory implementation, proposes them, and then implements and checks against the approved decision tests.

This is a Claude Code plugin.

## What exists

| Path | Role | State |
|---|---|---|
| `skills/review/SKILL.md` | Review entry point, `/ppl:review` | R1-R7 |
| `skills/build/SKILL.md` | Build entry point, `/ppl:build` | Decision layer only (E1-E12) |
| `agents/sphinx.md` | Sphinx, infers a drawing from a pull request | Done |
| `agents/golem.md` | Golem, robustness check | Done |
| `agents/salamander.md` | Salamander, performance check | Done |
| `agents/gargoyle.md` | Gargoyle, convention check | Done |
| `agents/wisp.md` | Wisp, exploratory implementation | Done |
| `resources/drawing-template.md` | Drawing template | Done |
| `resources/finding-contract.md` | Report format for checking agents | Done |
| `resources/checklist-format.md` | Checklist card format, where cards live, when a card is worth having | Done |
| `scripts/review-collect.py` | Sets up a review's work folder and collects the change in one call | Done |
| `scripts/record-usage.py` | Records what each card did in a review, and what the reviewer selected and added | Done |

Requirements: `git` and `python3` (standard library only). `gh` is optional, for reading and commenting on pull requests.

## What to expect from a review

Measured by running `/ppl:review --unattended` on about fifty merged pull requests of one large open-source project and comparing with what the human reviewers said and with what was fixed after the merge. One project and one model, so read these as a first picture, not as guarantees.

- **It finds real problems that reviewers pass over.** In 18 of 45 compared pull requests it raised something no reviewer mentioned and that was fixed after the merge.
- **It does this mostly without cards.** Of the problems fixed later, nearly all were raised with no card behind them, and when the same review was run again, nearly all were raised again. Cards are for the rest: see "A card must earn its place" in `resources/checklist-format.md`.
- **Two runs of the same review do not raise the same items.** The serious ones mostly repeat; levels, wording, and the minor list move. The Coverage section of each report shows where a run did not look.
- **It does not find a wrong calculation.** When the rule itself is implemented incorrectly (a formula off by one period, an amount left out of a total), nothing in the code says what the right answer is. That takes a stated specification or a test, which is what the drawing and the decision tests of `/ppl:build` are for.
- **It does not replace remarks about naming, structure, and scope.** Most of what human reviewers said and the pipeline did not were of this kind.
- **Cost.** A review runs four agents over the change. Golem, Salamander and Sphinx receive the change without its test files (`diff.main.patch`); only Gargoyle reads the tests. This lowered the cost on changes that are mostly tests and has been checked on two reviews only: if findings about test-dependent behaviour go missing, pass `diff.patch` to all agents in `skills/review/SKILL.md`.

## What does not exist yet (in build order)

1. `skills/improve/`: read the usage record (`.work/card-usage.jsonl`) and propose card changes to a person: items a reviewer wrote in themselves (the pipeline missed them), cards that never fire, cards whose findings are never selected
2. `agents/kobold.md` and the implementation layer of build (A, B, P, C, D)
3. `hooks/hooks.json` (block edits to decision tests, block progress on unapproved decisions)
4. `/ppl:build` still sets up its work folder step by step; it does not use the scripts yet

## Local use

```bash
# in the target project
claude --plugin-dir /path/to/ppl

# inside the session
/ppl:review 1234                      # a pull request of this repository
/ppl:review main..feature-branch      # any commit range
/ppl:build visit-cancel add a way to cancel a scheduled visit
```

After editing plugin files, run `/reload-plugins` in the session. Check the structure with `claude plugin validate /path/to/ppl`.

Work products go to `.work/<task-id>/` in the target project and are never committed.

## Checklist cards

The cards are the knowledge; the plugin is only the machinery. They live in a separate repository, mounted here as a git submodule at `checklists/`:

```bash
git clone --recursive <this repository>     # with access to the cards repository: cards included
git clone <this repository>                 # without: checklists/ stays empty and the plugin still works
```

Without the submodule, put your own cards in `$PPL_CHECKLISTS` (default `~/.ppl/checklists`), or in `.ppl/checklists` in the target project. See `resources/checklist-format.md` for the format.

## Naming

Things a human writes, reads, or reviews get plain words (build, drawing, return). Only the agents that run inside the AI get monster names (Wisp, Kobold, Golem, Salamander, Gargoyle, Sphinx).
