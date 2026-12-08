import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "consumer"), str(ROOT / "producer")]

from match_logic import MemoryStore, process_event  # noqa: E402
from replay import DEFAULT_FILE, load_match  # noqa: E402

KEY = "hidden-02"


def run(events):
    store = MemoryStore()
    for ev in events:
        process_event(store, ev)
    return store


class CardCounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events, *_ = load_match(DEFAULT_FILE, KEY)

    def test_full_match(self):
        st = run(self.events).state(KEY)
        # StatsBomb data for the final: Argentina 5 yellows, France 3.
        self.assertEqual((st.get("cards_home"), st.get("cards_away")), (5, 3))

    def test_resent_cards_count_once(self):
        doubled = [ev for ev in self.events for _ in (0, 1)]
        st = run(doubled).state(KEY)
        self.assertEqual((st.get("cards_home"), st.get("cards_away")), (5, 3))

    def test_card_still_on_timeline(self):
        cards = [t for t in run(self.events).timeline(KEY) if t["kind"] == "CARD"]
        self.assertEqual(len(cards), 8)


if __name__ == "__main__":
    unittest.main()
