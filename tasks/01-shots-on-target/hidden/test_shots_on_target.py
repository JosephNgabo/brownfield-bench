import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "consumer"), str(ROOT / "producer")]

from match_logic import MemoryStore, process_event  # noqa: E402
from replay import DEFAULT_FILE, load_match  # noqa: E402

KEY = "hidden-01"


class ShotsOnTarget(unittest.TestCase):
    def test_full_match_stats(self):
        events, *_ = load_match(DEFAULT_FILE, KEY)
        store = MemoryStore()
        for ev in events:
            process_event(store, ev)
        st = store.state(KEY)
        self.assertEqual((st["shots_home"], st["shots_away"]), (20, 10))
        self.assertEqual((st["on_target_home"], st["on_target_away"]), (10, 5))

    def test_single_saved_shot_is_on_target(self):
        ev = {"match_key": KEY, "home": "A", "away": "B", "team": "B", "period": 1,
              "minute": 3, "second": 0, "index": 10, "timestamp": "00:03:00.000",
              "type": "Shot", "player_short": "X",
              "shot": {"outcome": "Saved", "type": "Open Play"}}
        store = MemoryStore()
        process_event(store, ev)
        self.assertEqual(store.state(KEY).get("on_target_away"), 1)


if __name__ == "__main__":
    unittest.main()
