# brownfield-bench

A small **SWE-bench-style benchmark** built on a real, existing codebase:
[live-football-aws](https://github.com/JosephNgabo/live-football-aws), a real-time AWS system
(Kinesis, Lambda, DynamoDB, WebSockets, AWS SAM) that replays the 2022 World Cup final.

It answers one question: **can a solver (a person or an AI coding agent) fix real issues in a
brownfield repo without breaking anything?** Tests decide, not opinions.

## How a task works

```
pinned commit of live-football-aws
   + planted bug (or a missing feature)
      → solver gets the repo + an issue (task.md), nothing else
         → solver works: explore, reproduce, fix, test
            → grader adds hidden tests and runs everything
               FAIL_TO_PASS: hidden tests must now pass
               PASS_TO_PASS: the repo's own tests must still pass
```

Same rules as [SWE-bench](https://swebench.com/SWE-bench/): a fix only counts if the new
tests pass **and** nothing else broke.

## Tasks

| Task | Type | What it tests |
|---|---|---|
| `01-shots-on-target` | bug | Find a subtle logic bug the repo's own tests don't catch |
| `02-card-counts` | feature | Add a counter that stays correct when events arrive twice |
| `03-retry-forever` | infra | Fix an AWS SAM template so one bad record can't block a Kinesis stream |

## Run it

Needs Python 3.10+, git, and `pip install pyyaml`. No AWS account, no API keys.

```bash
python3 bench.py list                       # see the tasks
python3 bench.py setup 01                   # creates work/01-shots-on-target, prints the issue
# ...solve it in work/01-shots-on-target...
python3 bench.py grade 01 --solver human    # PASS / FAIL, saves the patch
python3 bench.py report                     # results/results.md
python3 bench.py check                      # prove every task is valid (CI runs this)
```

## Trajectories

`trajectories/` holds step-by-step records of how a task was solved: what was checked, why,
and how the fix was verified. This is the kind of data AI labs use to train coding models.
Start from `trajectories/TEMPLATE.md`.

## Results

See [`results/results.md`](results/results.md): human solver vs AI coding agent, per task.

## Design notes

- **Fresh git history per task:** the solver can't `git log` back to the original code.
- **Hidden tests are removed after grading:** they never stay in the solver's copy.
- **`check` guards the benchmark itself:** a task is valid only if its hidden tests fail at the
  start and pass with the reference solution. A test run that crashes counts as a broken task,
  not as a failure.
- Standard library only (plus PyYAML for the infrastructure task).

## License

MIT. Match data from StatsBomb Open Data, under its own terms (see the source repo).
