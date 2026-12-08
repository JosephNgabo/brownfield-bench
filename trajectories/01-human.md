# Trajectory: 01-shots-on-target — solved by Joseph Ntwali

A trajectory is the full record of how a task was solved: every step, and **why**.
This is the kind of data AI labs use to teach models how engineers think.

**Start:** 12:09   **End:** 12:27 (8 Dec 2026, Kigali time)

Written up right after solving, from my terminal history and notes. This was my first run of the
benchmark, done with a mentor guiding the steps (where a hint came from outside, it says so).

## 0. Setup problem (before the task)
- `python3 bench.py setup 01` said the folder already exists, but the folder was empty.
- `ls -la work/01-shots-on-target`: only a `.git` folder. `git log`: "your current branch appears to be broken".
- Cause: an earlier setup's `git clone` was cut off halfway and left a half-made folder behind.
- Fix: removed the broken folder and ran setup again: "Repo ready". (The tool was then changed to clean
  up after a failed setup, so it can't happen again.)
- `code` was not found in the terminal, so I opened VS Code with `open -a "Visual Studio Code" ...`.

## 1. Understand the issue
- What is broken: "shots on target" is too low. Argentina 3 instead of 10, France 3 instead of 5.
  Total shots (20 and 10) are correct.
- My first thought was that "on target" should add up to the totals. That was wrong: some shots miss
  or are blocked, so on target is always smaller. The real problem is 7 missing for Argentina, 2 for France.
- What "done" looks like: on target 10 and 5, totals still 20 and 10, the repo's tests still pass.
- Clue: totals are right, so every shot is being counted. The bug must be in the rule that decides
  "on target", not in the counting.

## 2. Explore the repo
- Searched all files (Cmd+Shift+F) for `on_target`. Ignored `dashboard/` and `analytics/`, because that
  is where the number is shown, not where it is calculated.
- Found the rule in `consumer/match_logic.py`, line 21: `ON_TARGET = {"Goal", "Saved To Post"}`.
- Line 90: `if outcome in ON_TARGET:` adds 1 to on target. So a shot counts only if its outcome is in this set.
- Did not change anything yet: first prove the bug.

## 3. Reproduce
- Ran the full match locally: `python3 producer/replay.py --sink local --speed 0`.
  The score was right (3-3, 4-2 pens), but the output does not print shot stats, so it could not
  confirm the bug.
- Used a small script (suggested by my mentor) that replays every event through the same scoreboard
  logic and prints only the stats:
  `Shots: 20 10 | On target: 3 3`. Bug confirmed.
- Ran the repo's tests: `python3 -m unittest discover -s tests` → 9 tests, all OK.
  So the existing tests do not check "on target". That's why the bug was never caught.
  ("Bedrock is down" in the output is expected: one test fakes an AI outage to check the fallback.)

## 4. Find the cause
- Compared the rule in the issue with the code:
  - Issue: on target = a goal, **or** the goalkeeper saved it.
  - Code: `{"Goal", "Saved To Post"}`.
- "Goal" is there. A plain save is not. In the replay output the shoot-out line says
  "Coman misses (saved)", which shows the data calls a normal save `Saved`.
- Cause: `"Saved"` is missing from `ON_TARGET`, so every normal save was ignored.

## 5. Fix
- First attempt: I turned `ON_TARGET` into a dictionary with labels (`"Goal": "scored", ...`).
  That changed the type, and "Saved" was still missing. Reverted it.
- Why: `ON_TARGET` is only used for one yes/no question (`outcome in ON_TARGET`), so a set is the right
  tool. In existing code, change as little as possible.
- Final change, `consumer/match_logic.py` line 21:
  `ON_TARGET = {"Goal", "Saved To Post"}` → `ON_TARGET = {"Goal", "Saved", "Saved To Post"}`.

## 6. Verify
- Stats script again: `Shots: 20 10 | On target: 10 5`. On target correct, totals unchanged.
- Repo tests: 9 tests, OK. Nothing broken.
- What else could this break? `ON_TARGET` is used in one place (line 90, the on-target counter).
  Adding "Saved" only changes that count.
- Grader: `python3 bench.py grade 01 --solver human` →
  repo tests 9/9 OK, hidden tests 2/2 OK → **PASS**. Patch: 1 line changed.

## 7. Review my own change
- Smallest change that works? Yes: one word added, in the place that decides "on target".
- Next time:
  - Add a test that checks on-target numbers for the full match, so this bug can't come back silently.
  - Reproduce with a stats check first, instead of the full replay output that doesn't show stats.
  - Don't reshape code (set → dictionary) when only a value is missing.
