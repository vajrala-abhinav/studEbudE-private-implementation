from __future__ import annotations

import json
import random
from typing import Iterable

import pandas as pd

from .models import Student


DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BLOCKS = ["8-10 AM", "10 AM-12 PM", "12-2 PM", "2-4 PM", "4-6 PM", "6-8 PM", "8-10 PM"]
SLOTS = [f"{day} {block}" for day in DAYS for block in BLOCKS]

SCHEDULE_ARCHETYPES = [
    {"Mon 4-6 PM", "Wed 4-6 PM", "Fri 4-6 PM", "Tue 6-8 PM"},
    {"Tue 4-6 PM", "Thu 4-6 PM", "Tue 6-8 PM", "Thu 6-8 PM"},
    {"Mon 6-8 PM", "Wed 6-8 PM", "Fri 6-8 PM", "Sat 10 AM-12 PM"},
    {"Tue 8-10 PM", "Thu 8-10 PM", "Sun 2-4 PM", "Wed 8-10 PM"},
]

NAMES = [
    "Avery", "Jordan", "Taylor", "Morgan", "Riley", "Casey", "Cameron", "Skyler",
    "Quinn", "Reese", "Parker", "Rowan", "Jamie", "Drew", "Alex", "Sam",
    "Nora", "Maya", "Liam", "Ethan", "Zoe", "Leah", "Noah", "Iris",
    "Aria", "Milo", "Theo", "Jules", "Sasha", "Emery", "Kai", "Remy",
]


def generate_students(count: int = 64, seed: int = 42, challenging: bool = False) -> list[Student]:
    rng = random.Random(seed)
    students: list[Student] = []
    vark_options = ["visual", "aural", "read/write", "kinesthetic"]
    for index in range(count):
        archetype = index % len(SCHEDULE_ARCHETYPES)
        availability = {slot: 0 for slot in SLOTS}
        for slot in SCHEDULE_ARCHETYPES[archetype]:
            availability[slot] = rng.choice([2, 2, 3])
        for slot in rng.sample(SLOTS, k=8 if not challenging else 4):
            availability[slot] = max(availability[slot], rng.choice([1, 2, 2, 3]))

        mode_profile = archetype % 3
        if mode_profile == 0:
            formats = {"In person": 2, "Online": 1, "Hybrid": 1}
            locations = {"Main campus", "Campus library", "Student center"}
        elif mode_profile == 1:
            formats = {"In person": 1, "Online": 2, "Hybrid": 1}
            locations = {"Online", "Campus library"}
        else:
            formats = {"In person": 1, "Online": 1, "Hybrid": 2}
            locations = {"Online", "Main campus", "Campus library"}
        if challenging and index % 11 == 0:
            formats = {"In person": 0, "Online": 2, "Hybrid": 0}
            locations = {"Online"}

        leadership = rng.choices(
            ["prefer_to_coordinate", "willing", "supporting_role", "no_preference"],
            weights=[18, 34, 32, 16],
            k=1,
        )[0]
        primary = vark_options[index % 4]
        vark = {primary}
        if rng.random() < 0.42:
            vark.add(rng.choice([option for option in vark_options if option != primary]))

        students.append(
            Student(
                student_id=f"S{index + 1:03d}",
                name=f"{NAMES[index % len(NAMES)]} {index + 1}",
                availability=availability,
                meeting_formats=formats,
                locations=locations,
                min_meeting_minutes=rng.choice([60, 60, 60, 90, 120]),
                experience=index % 4,
                comfort=max(0, min(3, (index % 4) + rng.choice([-1, 0, 0, 1]))),
                leadership=leadership,
                rotate_roles=rng.random() < 0.85,
                vark=vark,
                diagnostic_score=round(45 + (index % 4) * 14 + rng.gauss(0, 7), 1),
            )
        )
    rng.shuffle(students)
    return students


def students_to_frame(students: Iterable[Student]) -> pd.DataFrame:
    records = []
    for student in students:
        data = student.to_dict()
        for field in ("availability", "meeting_formats", "locations", "vark"):
            data[field] = json.dumps(data[field])
        records.append(data)
    return pd.DataFrame(records)


def frame_to_students(frame: pd.DataFrame) -> list[Student]:
    cleaned = frame.where(pd.notna(frame), None)
    return [Student.from_dict(record) for record in cleaned.to_dict(orient="records")]

