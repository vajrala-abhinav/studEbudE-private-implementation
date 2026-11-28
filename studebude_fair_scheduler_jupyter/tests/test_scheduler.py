import tempfile
import unittest
from pathlib import Path

from src.scheduler import Slot, enumerate_candidates, load_availability, recommend


def grid(raw):
    return {
        student: {
            Slot(day, hour * 60 + minute): score
            for (day, hour, minute), score in slots.items()
        }
        for student, slots in raw.items()
    }


class SchedulerTests(unittest.TestCase):
    def test_prefers_strict_over_if_needed(self):
        availability = grid(
            {
                "Ana": {("Mon", 9, 0): 1, ("Mon", 10, 0): 2},
                "Ben": {("Mon", 9, 0): 3, ("Mon", 10, 0): 2},
            }
        )
        result = recommend(availability, meeting_minutes=60, slot_minutes=60)
        self.assertEqual(result["status"], "strict")
        self.assertEqual(result["recommendations"][0]["start"], "10:00")

    def test_never_uses_hard_unavailability(self):
        availability = grid(
            {
                "Ana": {("Tue", 9, 0): 0},
                "Ben": {("Tue", 9, 0): 3},
            }
        )
        result = recommend(availability, meeting_minutes=60, slot_minutes=60)
        self.assertEqual(result["status"], "infeasible")

    def test_uses_if_needed_only_as_fallback(self):
        availability = grid(
            {
                "Ana": {("Wed", 14, 0): 1},
                "Ben": {("Wed", 14, 0): 2},
                "Chen": {("Wed", 14, 0): 3},
            }
        )
        result = recommend(availability, meeting_minutes=60, slot_minutes=60)
        self.assertEqual(result["status"], "flexible")
        self.assertEqual(result["recommendations"][0]["if_needed_count"], 1)

    def test_requires_contiguous_intervals(self):
        availability = grid(
            {
                "Ana": {
                    ("Thu", 9, 0): 3,
                    ("Thu", 9, 30): 3,
                    ("Thu", 10, 30): 3,
                },
                "Ben": {
                    ("Thu", 9, 0): 2,
                    ("Thu", 9, 30): 2,
                    ("Thu", 10, 30): 2,
                },
            }
        )
        candidates = enumerate_candidates(
            availability, meeting_minutes=60, slot_minutes=30
        )
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].start, "09:00")

    def test_prior_burden_breaks_equal_preference_tie(self):
        availability = grid(
            {
                "Ana": {("Fri", 9, 0): 2, ("Fri", 10, 0): 3},
                "Ben": {("Fri", 9, 0): 3, ("Fri", 10, 0): 2},
            }
        )
        result = recommend(
            availability,
            meeting_minutes=60,
            slot_minutes=60,
            prior_burden={"Ana": 4, "Ben": 0},
        )
        self.assertEqual(result["recommendations"][0]["start"], "10:00")

    def test_load_rejects_invalid_status(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            path.write_text(
                "student,day,time,status\nAna,Mon,09:00,maybe\nBen,Mon,09:00,available\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "invalid status"):
                load_availability(path)


if __name__ == "__main__":
    unittest.main()
