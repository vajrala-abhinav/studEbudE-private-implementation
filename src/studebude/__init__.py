"""Public API for the studEbudE group matcher."""

from .matcher import evaluate_group, match_students
from .models import MatchConfig, MatchResult, Student
from .sample_data import generate_students

__all__ = [
    "Student",
    "MatchConfig",
    "MatchResult",
    "match_students",
    "evaluate_group",
    "generate_students",
]

