TITLE = "Add card counts per team"
KIND = "feature"

INJECT = []  # nothing planted: the feature just doesn't exist yet

SOLUTION = [
    ("consumer/match_logic.py",
     '''    if ev.get("card"):
        item = timeline("CARD", f"{ev['card']} for {player}", team)''',
     '''    if ev.get("card"):
        add[f"cards_{s}"] = add.get(f"cards_{s}", 0) + 1
        item = timeline("CARD", f"{ev['card']} for {player}", team)'''),
]
