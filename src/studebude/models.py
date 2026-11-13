from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from typing import Any


AVAILABILITY_LEVELS = {
    "unavailable": 0,
    "x": 0,
    "if needed": 1,
    "available if needed": 1,
    "n": 1,
    "available": 2,
    "a": 2,
    "preferred": 3,
    "p": 3,
}

FORMAT_LEVELS = {
    "unacceptable": 0,
    "acceptable": 1,
    "preferred": 2,
}

VALID_VARK = {"visual", "aural", "read/write", "kinesthetic"}


def _maybe_json(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            return json.loads(stripped)
    return value


def _normalize_numeric_map(value: Any, levels: dict[str, int]) -> dict[str, int]:
    value = _maybe_json(value) or {}
    output: dict[str, int] = {}
    for key, raw in dict(value).items():
        if isinstance(raw, str):
            output[str(key)] = levels[raw.strip().lower()]
        else:
            output[str(key)] = int(raw)
    return output


@dataclass(slots=True)
class Student:
    student_id: str
    name: str
    availability: dict[str, int]
    meeting_formats: dict[str, int]
    locations: set[str]
    min_meeting_minutes: int = 60
    experience: int = 1
    comfort: int = 1
    leadership: str = "no_preference"
    rotate_roles: bool = True
    vark: set[str] = field(default_factory=set)
    diagnostic_score: float | None = None

    def __post_init__(self) -> None:
        self.student_id = str(self.student_id)
        self.name = str(self.name)
        self.experience = int(self.experience)
        self.comfort = int(self.comfort)
        self.min_meeting_minutes = int(self.min_meeting_minutes)
        self.leadership = str(self.leadership).lower().strip().replace(" ", "_")
        self.locations = {str(item) for item in self.locations}
        self.vark = {str(item).lower() for item in self.vark if str(item).lower() in VALID_VARK}
        if not 0 <= self.experience <= 3:
            raise ValueError("experience must be between 0 and 3")
        if not 0 <= self.comfort <= 3:
            raise ValueError("comfort must be between 0 and 3")

    @classmethod
    def from_dict(cls, record: dict[str, Any]) -> "Student":
        locations = _maybe_json(record.get("locations", [])) or []
        vark = _maybe_json(record.get("vark", [])) or []
        diagnostic = record.get("diagnostic_score")
        if diagnostic in (None, "", "null"):
            diagnostic = None
        else:
            diagnostic = float(diagnostic)
        rotate = record.get("rotate_roles", True)
        if isinstance(rotate, str):
            rotate = rotate.strip().lower() in {"true", "1", "yes", "usually"}
        return cls(
            student_id=record["student_id"],
            name=record.get("name", record["student_id"]),
            availability=_normalize_numeric_map(record.get("availability", {}), AVAILABILITY_LEVELS),
            meeting_formats=_normalize_numeric_map(record.get("meeting_formats", {}), FORMAT_LEVELS),
            locations=set(locations),
            min_meeting_minutes=int(record.get("min_meeting_minutes", 60)),
            experience=int(record.get("experience", 1)),
            comfort=int(record.get("comfort", 1)),
            leadership=record.get("leadership", "no_preference"),
            rotate_roles=bool(rotate),
            vark=set(vark),
            diagnostic_score=diagnostic,
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["locations"] = sorted(self.locations)
        data["vark"] = sorted(self.vark)
        return data


@dataclass(slots=True)
class MatchConfig:
    group_size: int = 4
    required_common_slots: int = 1
    slot_minutes: int = 120
    restarts: int = 60
    local_search_steps: int = 500
    random_seed: int = 42
    use_diagnostic: bool = False
    use_vark_tiebreaker: bool = True


@dataclass(slots=True)
class GroupResult:
    group_id: int
    student_ids: list[str]
    student_names: list[str]
    feasible: bool
    violations: list[str]
    common_slots: list[str]
    common_formats: list[str]
    common_locations: list[str]
    experience_mean: float
    diagnostic_mean: float | None
    leadership_covered: bool
    vark_score: float
    schedule_score: float
    group_score: float
    explanation: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class MatchResult:
    groups: list[GroupResult]
    assignment: dict[str, int]
    feasible: bool
    total_violations: int
    objective: tuple[float, ...]
    warnings: list[str]
    config: MatchConfig

    def to_dict(self) -> dict[str, Any]:
        return {
            "groups": [group.to_dict() for group in self.groups],
            "assignment": self.assignment,
            "feasible": self.feasible,
            "total_violations": self.total_violations,
            "objective": list(self.objective),
            "warnings": self.warnings,
            "config": asdict(self.config),
        }

