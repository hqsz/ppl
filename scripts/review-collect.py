#!/usr/bin/env python3
"""Stage 0 and 1 of /ppl:review in one call, so the directing session does not spend a turn per step.

Usage: review-collect.py <review id> <base commit> <head commit> <plugin root>

Run from inside the project. Creates <project root>/.work/review-<id>/, keeps .work/ out of git, finds the
checklist directories, and writes diff.patch, diff.main.patch, diff.tests.txt, source.md and intent.md.
Files that already exist are left alone. Prints the facts the skill needs, one "key: value" per line.
"""
import datetime
import os
import subprocess
import sys

# Tests are often most of a diff, and only the convention check has to read them in full.
TEST_PATHS = [
    "**/src/test/**", "**/test/**", "**/tests/**", "**/__tests__/**",
    "**/*[Tt]est.*", "**/*[Tt]ests.*", "**/*_test.*", "**/test_*.*", "**/*.spec.*", "**/*.test.*",
    "**/*.feature", "**/*integration-test*/**", "**/*e2e*/**",
]
OUTPUTS = ["drawing.inferred.md", "reports/robustness.md", "reports/performance.md",
           "reports/convention.md", "review.md"]


def git(*args, check=True):
    done = subprocess.run(["git", *args], capture_output=True, text=True, errors="replace")
    if check and done.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout


def filled(path):
    return os.path.isfile(path) and os.path.getsize(path) > 0


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    review_id, base, head, plugin = sys.argv[1:]
    root = git("rev-parse", "--show-toplevel").strip()
    os.chdir(root)
    work = os.path.join(root, ".work", f"review-{review_id}")
    os.makedirs(os.path.join(work, "reports"), exist_ok=True)

    if subprocess.run(["git", "check-ignore", "-q", ".work"]).returncode != 0:
        exclude = os.path.abspath(git("rev-parse", "--git-path", "info/exclude").strip())
        try:
            os.makedirs(os.path.dirname(exclude), exist_ok=True)
            with open(exclude, "a", encoding="utf-8") as f:
                f.write(".work/\n")
            print(f"ignore: added .work/ to {exclude}")
        except OSError as e:
            print(f"ignore: FAILED to write {exclude} ({e.strerror}); .work/ is not ignored")

    candidates = [os.path.join(plugin, "checklists"),
                  os.environ.get("PPL_CHECKLISTS") or os.path.expanduser("~/.ppl/checklists"),
                  os.path.join(root, ".ppl", "checklists")]
    dirs = []
    for c in candidates:
        real = os.path.realpath(c)
        if not os.path.isdir(real) or real in dirs:
            continue
        # a card lives at <agent>/<folder>/<card>.md
        has_card = any(name.endswith(".md") and os.path.relpath(cur, real).count(os.sep) >= 1
                       for cur, _, names in os.walk(real) if ".git" not in cur.split(os.sep)
                       for name in names)
        if has_card:
            dirs.append(real)

    rng = f"{base}...{head}"
    diff = os.path.join(work, "diff.patch")
    if not filled(diff):
        write(diff, git("diff", rng))
        write(os.path.join(work, "source.md"),
              "# Source\n\n"
              f"- base: {git('rev-parse', base).strip()}\n"
              f"- head: {git('rev-parse', head).strip()}\n"
              "- diff: git diff base...head\n"
              f"- collected: {datetime.date.today().isoformat()}\n")
    main_diff = os.path.join(work, "diff.main.patch")
    tests_list = os.path.join(work, "diff.tests.txt")
    if not os.path.exists(main_diff):
        write(main_diff, git("diff", rng, "--", ".", *[f":(exclude,glob){p}" for p in TEST_PATHS]))
        lines = ["# Changed test files, left out of diff.main.patch (the full change is in diff.patch)", ""]
        for row in git("diff", "--numstat", rng, "--", *[f":(glob){p}" for p in TEST_PATHS]).splitlines():
            added, removed, path = row.split("\t", 2)
            lines.append(f"- {path} (+{added} -{removed})")
        write(tests_list, "\n".join(lines) + "\n")
    intent = os.path.join(work, "intent.md")
    if not filled(intent):
        body = git("log", "--format=%B%x00", f"{base}..{head}")
        quoted = []
        for message in body.split("\x00"):
            message = message.strip()
            if message:
                quoted.append("\n".join("> " + line if line else ">" for line in message.splitlines()))
        write(intent, "# Stated intent\n\nCommit messages of the change, quoted in full:\n\n"
              + ("\n\n".join(quoted) if quoted else "No stated intent was available.") + "\n")

    def count(path, prefix=None):
        with open(path, encoding="utf-8", errors="replace") as f:
            return sum(1 for line in f if prefix is None or line.startswith(prefix))

    print(f"work: {work}")
    print("checklists: " + (" ".join(dirs) if dirs else "(none)"))
    print(f"diff_lines: {count(diff)}")
    print(f"diff_main_lines: {count(main_diff)}")
    print(f"test_files_left_out: {count(tests_list, '- ')}")
    same = git("rev-parse", "HEAD").strip() == git("rev-parse", head).strip()
    print(f"head_checked_out: {'yes' if same else 'no'}")
    for name in OUTPUTS:
        print(f"exists {name}: {'yes' if filled(os.path.join(work, name)) else 'no'}")
    drawing = os.path.join(work, "drawing.inferred.md")
    if filled(drawing):
        with open(drawing, encoding="utf-8", errors="replace") as f:
            status = next((line.split(":", 1)[1].strip() for line in f if line.startswith("status:")), "unknown")
        print(f"drawing_status: {status}")


if __name__ == "__main__":
    main()
