# Checklist card format

One card is one thing to check. Checking agents pick the cards whose trigger matches the change, check each one, and record the result in the checklist table of their report (see `finding-contract.md`).

Cards live at `<agent>/<folder>/<card>.md` inside a checklist directory. Folders exist for the people who maintain the cards: agents read every card of theirs whatever folder it is in. Split the folders under one agent along a single axis, so that every card has exactly one home, and do not use technology as the axis: a card's trigger already says where it applies.

## Where cards live

Cards are knowledge that belongs to whoever uses the plugin, so they are kept in repositories of their own, not in the plugin's history. The review skill looks in three places (through `scripts/review-collect.py`) and passes every directory that has cards to the checking agents, which apply all of them:

| Location | For |
|---|---|
| `checklists/` in the plugin root | Cards mounted into the plugin as a git submodule. Empty for anyone without access to that repository |
| `$PPL_CHECKLISTS`, or `~/.ppl/checklists` when the variable is not set | Your own cards, when you use the plugin without the submodule |
| `<project root>/.ppl/checklists` | Cards specific to one project, versioned with it |

There is no precedence between them: every card found applies.

## Card format

```markdown
---
trigger: <plain-language condition on the change; the agent reads the diff and decides whether it holds>
level: <critical | major | minor: the level a failure of this check usually has; see finding-contract.md>
---

# <what must be true>

## Check
<what to look for, in the order to look>

## Failure scenario
<the concrete sequence of events that goes wrong when the check fails>

## Not applicable when
<optional. Only for cases where the trigger holds and the check can still be skipped, such as a size bounded by a small constant. Leave the section out when it would only restate the trigger in the negative.>

## Level
<optional. Only when the level depends on the situation: when to raise it and when to lower it, one line each. Leave the section out when the level in the front matter always holds.>
```

## Rules for cards

- **One card, one question.** If the checks ask about two different failures, split the card.
- **A card holds only what is specific to its check.** How findings are classified, levelled, and reported is the same for every card and lives in `finding-contract.md` and the agent definitions. Do not repeat it.
- **No check restates the title.** Each check tells the agent something it would otherwise skip: where to look, what is easy to miss, what counts as an exception.
- **The failure scenario is required, and it describes a mechanism, not a business case.** "One method performs two writes" rather than "a repayment records a transaction and reduces a balance". A domain example pulls the agent toward code that looks like the example.
- **A card must earn its place.** The cards worth having are for problems that a reviewer also misses, that really break later, and that the checking agent finds in some runs and not in others: a card turns "sometimes found" into "always checked". What the agent already reports every time needs no card, and neither does a remark about taste or tidiness that changes nothing about how the code behaves. A card for those only adds to what must be read and approved.
- **Narrow beats broad.** Write the card for the case a real review showed, where the answer is found by comparing two things in the code, not by judging. "A query method's name matches what it returns" rather than "names describe behavior". When a neighboring case turns up, write another narrow card.
- **Keep it short.** A card is read by a person who has to approve it. Add a check when a real review shows the card missed something.
- **A check must be answerable** from the diff, the drawing, and the repository. "Is the code good?" is not a card.
- **The level in the front matter is the usual case.** When the right level depends on the situation, as it mostly does for performance, the card says when to raise it and when to lower it under Level. Those conditions are a judgment the team owns, so they are approved like the rest of the card.
- **A card with a `level` line has been approved by a human; a card without one is a draft.** Cards change only with human approval, given per card on its final text.

## Proposing a card

A card is proposed from evidence, and shown to the person who approves it only after it has been tried.

1. **Start from a real miss.** The best source is an item a reviewer added to `review.md` by hand: the pipeline did not find it, and a person thought it worth saying. The usage record keeps these (`added-by-reviewer` in `.work/card-usage.jsonl`). A later bug fix on code the pipeline reviewed without raising the problem is the other source.
2. **Read the case itself, not a summary of it.** Say by which path the problem arose and what one would have had to compare to see it. Cases that look alike in one line ("a null value") often have different causes, and a card written for the summary comes out as advice everyone already knows.
3. **Write the card for that cause**, in a draft location outside the checklist directories, with no `level` line.
4. **Try it.** Run the review on the change the case came from, at least twice without the draft and at least once with it (add its directory through `PPL_CHECKLISTS`). If the problem is raised every time without the card, the card is not needed. If it is not raised with the card, the card does not work. Run it on one unrelated change to see what it raises there.
5. **Show the person** the final text, the case, and what the runs showed. Approval adds the `level` line.

How often reviewers make a remark is not a reason for a card, and neither is the fact that the pipeline found a problem once: what it finds without a card it will mostly find again.
