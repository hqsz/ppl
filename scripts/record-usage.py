#!/usr/bin/env python3
"""Appends card usage records for one review to <project root>/.work/card-usage.jsonl.

Usage: record-usage.py <work folder> checked     after review.md is written
       record-usage.py <work folder> selected    after the reviewer has ticked items

Reads only files in the work folder. Each event is written once per review (marker files usage.checked / usage.selected).
"""
import datetime, json, os, re, sys

work, event = os.path.abspath(sys.argv[1]), sys.argv[2]
root = os.path.dirname(os.path.dirname(work))
out = os.path.join(root, ".work", "card-usage.jsonl")
marker = os.path.join(work, "usage." + event)
if os.path.exists(marker):
    sys.exit(0)
base = {"date": datetime.date.today().isoformat(), "project": os.path.basename(root),
        "review": os.path.basename(work).replace("review-", "", 1)}
REPORTS = {"robustness": "golem", "performance": "salamander", "convention": "gargoyle"}
ITEM = re.compile(r"^- \[([^\]]*)\] \*\*([RQM]\d+) \((critical|major|minor)\)\*\*(.*)$")
CARD = re.compile(r"(?:golem|salamander|gargoyle)/[\w-]+/[\w-]+\.md")

def items(path):
    """Yield (id, level, ticked, text) for each item of a review file; text runs to the next item or heading."""
    cur = None
    for line in open(path, encoding="utf-8"):
        m = ITEM.match(line)
        if m:
            if cur: yield cur
            cur = [m.group(2), m.group(3), m.group(1).strip() != "", m.group(4)]
        elif line.startswith("## "):
            if cur: yield cur
            cur = None
        elif cur:
            cur[3] += line
    if cur: yield cur

review = os.path.join(work, "review.md")
rows = []
if event == "checked":
    its = list(items(review))
    for name, agent in REPORTS.items():
        path = os.path.join(work, "reports", name + ".md")
        if not os.path.exists(path): continue
        text = open(path, encoding="utf-8").read()
        table = text.split("## Checklist", 1)[1] if "## Checklist" in text else ""
        for line in table.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 2 or not cells[0].endswith(".md"): continue
            card = cells[0].strip("`")
            card = card if card.startswith(agent + "/") else agent + "/" + card
            rows.append(dict(base, event="checked", card=card, result=cells[1].lower(),
                             items=[i for i, _, _, t in its if card in t]))
elif event == "selected":
    generated = os.path.join(work, "review.generated.md")
    known = {i for i, _, _, _ in items(generated)} if os.path.exists(generated) else None
    for i, level, ticked, text in items(review):
        if known is not None and i not in known:
            rows.append(dict(base, event="added-by-reviewer", item=i, text=text.strip()[:2000]))
        else:
            rows.append(dict(base, event="selected", item=i, level=level, selected=ticked,
                             cards=sorted(set(CARD.findall(text)))))
else:
    sys.exit("unknown event: " + event)
with open(out, "a", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
open(marker, "w").close()
print(f"{len(rows)} {event} records appended to {out}")
