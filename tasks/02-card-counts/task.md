# Feature: show yellow/red card counts per team

**Type:** feature

The dashboard shows score, shots and shots on target, but not cards.
Add two counters to the match state:

- `cards_home`: number of cards shown to the home team
- `cards_away`: number of cards shown to the away team

Rules:
- Count every event that has a `card` field (yellow or red).
- A card that arrives twice (a Kinesis re-send) must be counted **once**,
  like goals are today.
- Keep the existing CARD item on the timeline.

You don't need to change the dashboard HTML. The repo's own tests must still pass.
Run them with: `python3 -m unittest discover -s tests`
