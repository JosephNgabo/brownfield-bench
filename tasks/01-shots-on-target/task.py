TITLE = "Shots on target are under-counted"
KIND = "bug"

# Plant the bug: saved shots no longer count as on target.
INJECT = [
    ("consumer/match_logic.py",
     'ON_TARGET = {"Goal", "Saved", "Saved To Post"}',
     'ON_TARGET = {"Goal", "Saved To Post"}'),
]

# Reference fix, applied after INJECT by `bench.py check`.
SOLUTION = [
    ("consumer/match_logic.py",
     'ON_TARGET = {"Goal", "Saved To Post"}',
     'ON_TARGET = {"Goal", "Saved", "Saved To Post"}'),
]
