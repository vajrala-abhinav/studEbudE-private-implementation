"""Fair recurring meeting scheduler for fixed student groups.

The scheduler searches every contiguous meeting block in a weekly grid. It
never treats a hard-unavailable interval as feasible. Candidate blocks are
ranked lexicographically so one score cannot silently compensate for a more
important constraint.
"""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Sequence, Tuple


STATUS_SCORE = {
    "unavailable": 0,
    "if_needed": 1,
    "available": 2,
    "preferred": 3,
}

DAY_ORDER = {
    "Mon": 0,
    "Tue": 1,
    "Wed": 2,
    "Thu": 3,
    "Fri": 4,
    "Sat": 5,
    "Sun": 6,
}


@dataclass(frozen=True)
class Slot:
    day: str
    minute: int

    @property
    def label(self) -> str:
        return f"{self.day} {minutes_to_clock(self.minute)}"


@dataclass(frozen=True)
class Candidate:
    day: str
    start: str
    end: str
    strict: bool
    if_needed_count: int
    minimum_utility: int
    total_utility: int
    projected_max_burden: int
    student_utilities: Dict[str, int]
    rank: Tuple[int, int, int, int, int]


def clock_to_minutes(value: str) -> int:
    try:
        hour_text, minute_text = value.split(":", 1)
        hour, minute = int(hour_text), int(minute_text)
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"Invalid time {value!r}; use HH:MM") from exc
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Invalid time {value!r}; use HH:MM")
    return hour * 60 + minute


def minutes_to_clock(value: int) -> str:
    hour, minute = divmod(value, 60)
    return f"{hour:02d}:{minute:02d}"


def load_availability(path: Path) -> Dict[str, Dict[Slot, int]]:
    """Load long-form availability CSV.

    Required columns are student, day, time, and status. Each row represents
    one grid interval, such as Monday at 09:30.
    """
    availability: Dict[str, Dict[Slot, int]] = {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"student", "day", "time", "status"}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")

        for row_number, row in enumerate(reader, start=2):
            student = row["student"].strip()
            day = row["day"].strip().title()[:3]
            status = row["status"].strip().lower()
            if not student:
                raise ValueError(f"Row {row_number}: student is blank")
            if day not in DAY_ORDER:
                raise ValueError(f"Row {row_number}: invalid day {row['day']!r}")
            if status not in STATUS_SCORE:
                choices = ", ".join(STATUS_SCORE)
                raise ValueError(
                    f"Row {row_number}: invalid status {status!r}; use {choices}"
                )
            slot = Slot(day, clock_to_minutes(row["time"].strip()))
            student_slots = availability.setdefault(student, {})
            if slot in student_slots:
                raise ValueError(
                    f"Row {row_number}: duplicate entry for {student} at {slot.label}"
                )
            student_slots[slot] = STATUS_SCORE[status]

    if len(availability) < 2:
        raise ValueError("At least two students are required")
    return availability


def load_burden(path: Path | None, students: Iterable[str]) -> Dict[str, int]:
    burden = {student: 0 for student in students}
    if path is None:
        return burden
    with path.open(encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, dict):
        raise ValueError("Burden file must contain a JSON object")
    for student, value in raw.items():
        if student not in burden:
            raise ValueError(f"Burden file contains unknown student {student!r}")
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"Burden for {student!r} must be a nonnegative integer")
        burden[student] = value
    return burden


def _candidate_starts(
    availability: Mapping[str, Mapping[Slot, int]],
) -> List[Slot]:
    slots = set()
    for student_slots in availability.values():
        slots.update(student_slots)
    return sorted(slots, key=lambda slot: (DAY_ORDER[slot.day], slot.minute))


def _block_utility(
    student_slots: Mapping[Slot, int],
    start: Slot,
    intervals: int,
    slot_minutes: int,
) -> int | None:
    scores = []
    for offset in range(intervals):
        slot = Slot(start.day, start.minute + offset * slot_minutes)
        if slot not in student_slots:
            return None
        scores.append(student_slots[slot])
    return min(scores)


def enumerate_candidates(
    availability: Mapping[str, Mapping[Slot, int]],
    meeting_minutes: int,
    slot_minutes: int,
    prior_burden: Mapping[str, int] | None = None,
) -> List[Candidate]:
    if meeting_minutes <= 0 or slot_minutes <= 0:
        raise ValueError("Meeting and slot lengths must be positive")
    if meeting_minutes % slot_minutes != 0:
        raise ValueError("Meeting length must be divisible by slot length")

    students = sorted(availability)
    burden = {student: 0 for student in students}
    if prior_burden:
        burden.update(prior_burden)
    intervals = meeting_minutes // slot_minutes
    candidates: List[Candidate] = []

    for start in _candidate_starts(availability):
        utilities: Dict[str, int] = {}
        complete = True
        for student in students:
            utility = _block_utility(
                availability[student], start, intervals, slot_minutes
            )
            if utility is None:
                complete = False
                break
            utilities[student] = utility
        if not complete or any(score == 0 for score in utilities.values()):
            continue

        if_needed_count = sum(score == 1 for score in utilities.values())
        strict = if_needed_count == 0
        minimum_utility = min(utilities.values())
        total_utility = sum(utilities.values())
        projected_max_burden = max(
            burden[student] + (3 - utility)
            for student, utility in utilities.items()
        )

        # Larger tuples rank higher. Strict feasibility is considered before
        # concessions, individual fairness, cumulative burden, and total utility.
        rank = (
            int(strict),
            -if_needed_count,
            minimum_utility,
            -projected_max_burden,
            total_utility,
        )
        candidates.append(
            Candidate(
                day=start.day,
                start=minutes_to_clock(start.minute),
                end=minutes_to_clock(start.minute + meeting_minutes),
                strict=strict,
                if_needed_count=if_needed_count,
                minimum_utility=minimum_utility,
                total_utility=total_utility,
                projected_max_burden=projected_max_burden,
                student_utilities=utilities,
                rank=rank,
            )
        )

    return sorted(
        candidates,
        key=lambda candidate: (
            candidate.rank,
            -DAY_ORDER[candidate.day],
            -clock_to_minutes(candidate.start),
        ),
        reverse=True,
    )


def recommend(
    availability: Mapping[str, Mapping[Slot, int]],
    meeting_minutes: int = 60,
    slot_minutes: int = 30,
    prior_burden: Mapping[str, int] | None = None,
    limit: int = 3,
) -> Dict[str, object]:
    candidates = enumerate_candidates(
        availability,
        meeting_minutes=meeting_minutes,
        slot_minutes=slot_minutes,
        prior_burden=prior_burden,
    )
    strict = [candidate for candidate in candidates if candidate.strict]
    flexible = [candidate for candidate in candidates if not candidate.strict]
    selected_pool = strict if strict else flexible
    if not selected_pool:
        return {
            "status": "infeasible",
            "message": (
                "No block avoids hard unavailability. Expand the time window, "
                "change meeting length or modality, or reconsider group membership."
            ),
            "recommendations": [],
        }
    status = "strict" if strict else "flexible"
    return {
        "status": status,
        "message": (
            "All recommended blocks use available or preferred time."
            if strict
            else "No strict block exists; recommendations use if-needed time but never hard-unavailable time."
        ),
        "recommendations": [asdict(item) for item in selected_pool[:limit]],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Recommend fair meeting times from long-form availability CSV."
    )
    parser.add_argument("availability", type=Path, help="Path to availability CSV")
    parser.add_argument("--meeting-minutes", type=int, default=60)
    parser.add_argument("--slot-minutes", type=int, default=30)
    parser.add_argument("--burden", type=Path, help="Optional prior burden JSON")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--output", type=Path, help="Optional JSON output path")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    availability = load_availability(args.availability)
    burden = load_burden(args.burden, availability)
    result = recommend(
        availability,
        meeting_minutes=args.meeting_minutes,
        slot_minutes=args.slot_minutes,
        prior_burden=burden,
        limit=args.limit,
    )
    rendered = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if result["status"] != "infeasible" else 2


if __name__ == "__main__":
    raise SystemExit(main())
