from __future__ import annotations

from dataclasses import replace
import math
import random
from statistics import mean, pstdev
from typing import Iterable

from .models import GroupResult, MatchConfig, MatchResult, Student


LEADERS = {"prefer_to_coordinate", "prefer", "willing", "willing_to_coordinate"}


def _balanced_sizes(count: int, target: int) -> list[int]:
    if count < 2:
        raise ValueError("At least two students are required")
    if target < 2:
        raise ValueError("group_size must be at least 2")
    group_count = max(1, math.ceil(count / target))
    small = count // group_count
    remainder = count % group_count
    return [small + (1 if i < remainder else 0) for i in range(group_count)]


def _common_positive(maps: Iterable[dict[str, int]]) -> set[str]:
    maps = list(maps)
    if not maps:
        return set()
    common = {key for key, value in maps[0].items() if value > 0}
    for mapping in maps[1:]:
        common &= {key for key, value in mapping.items() if value > 0}
    return common


def _pairwise_vark(students: list[Student]) -> float:
    values: list[float] = []
    for i, left in enumerate(students):
        for right in students[i + 1 :]:
            if not left.vark or not right.vark:
                values.append(0.5)
                continue
            union = left.vark | right.vark
            values.append(len(left.vark & right.vark) / len(union))
    return mean(values) if values else 0.5


def _cohort_values(students: list[Student], config: MatchConfig) -> tuple[float, float | None]:
    experience_mean = mean(student.experience for student in students)
    diagnostics = [student.diagnostic_score for student in students if student.diagnostic_score is not None]
    diagnostic_mean = mean(diagnostics) if config.use_diagnostic and diagnostics else None
    return experience_mean, diagnostic_mean


def evaluate_group(
    students: list[Student],
    *,
    cohort_experience_mean: float | None = None,
    cohort_diagnostic_mean: float | None = None,
    config: MatchConfig | None = None,
    group_id: int = 0,
) -> GroupResult:
    """Score one proposed group. This function is independently reusable."""
    if not students:
        raise ValueError("Cannot evaluate an empty group")
    config = config or MatchConfig()
    cohort_experience_mean = (
        mean(student.experience for student in students)
        if cohort_experience_mean is None
        else cohort_experience_mean
    )

    common_slots = sorted(_common_positive(student.availability for student in students))
    common_formats = sorted(_common_positive(student.meeting_formats for student in students))
    common_locations = sorted(set.intersection(*(student.locations for student in students)))
    max_required_minutes = max(student.min_meeting_minutes for student in students)

    violations: list[str] = []
    if len(common_slots) < config.required_common_slots or config.slot_minutes < max_required_minutes:
        violations.append("No sufficient common meeting time")
    if not common_formats:
        violations.append("No mutually acceptable meeting format")
    if not common_locations:
        violations.append("No mutually acceptable meeting location")

    if common_slots:
        slot_quality = mean(
            min(student.availability.get(slot, 0) for student in students) / 3
            for slot in common_slots
        )
    else:
        slot_quality = 0.0
    schedule_slack = min(1.0, len(common_slots) / max(2, config.required_common_slots + 2))
    schedule_score = 0.65 * schedule_slack + 0.35 * slot_quality

    if common_formats:
        format_score = max(
            min(student.meeting_formats.get(mode, 0) for student in students) / 2
            for mode in common_formats
        )
    else:
        format_score = 0.0
    location_score = 1.0 if common_locations else 0.0

    experience_mean = mean(student.experience for student in students)
    experience_score = max(0.0, 1 - abs(experience_mean - cohort_experience_mean) / 3)
    if all(student.experience <= 1 for student in students):
        experience_score *= 0.7

    diagnostic_values = [student.diagnostic_score for student in students if student.diagnostic_score is not None]
    diagnostic_mean = mean(diagnostic_values) if diagnostic_values else None
    diagnostic_score = 1.0
    if config.use_diagnostic and cohort_diagnostic_mean is not None and diagnostic_mean is not None:
        diagnostic_score = max(0.0, 1 - abs(diagnostic_mean - cohort_diagnostic_mean) / 100)

    leadership_covered = any(student.leadership in LEADERS for student in students)
    leadership_score = 1.0 if leadership_covered else 0.0
    vark_score = _pairwise_vark(students) if config.use_vark_tiebreaker else 0.5

    group_score = (
        0.35 * schedule_score
        + 0.15 * format_score
        + 0.05 * location_score
        + 0.29 * experience_score
        + 0.15 * leadership_score
        + 0.01 * vark_score
    )
    if config.use_diagnostic:
        group_score = 0.85 * group_score + 0.15 * diagnostic_score

    explanation = []
    if common_slots:
        explanation.append(f"{len(common_slots)} shared meeting block(s)")
    if common_formats:
        explanation.append("Shared format: " + ", ".join(common_formats))
    if common_locations:
        explanation.append("Shared location: " + ", ".join(common_locations))
    explanation.append(f"Experience mean {experience_mean:.2f}")
    explanation.append("Leadership coverage present" if leadership_covered else "No willing coordinator identified")
    if config.use_vark_tiebreaker:
        explanation.append(f"VARK tie-break score {vark_score:.2f}")

    return GroupResult(
        group_id=group_id,
        student_ids=[student.student_id for student in students],
        student_names=[student.name for student in students],
        feasible=not violations,
        violations=violations,
        common_slots=common_slots,
        common_formats=common_formats,
        common_locations=common_locations,
        experience_mean=experience_mean,
        diagnostic_mean=diagnostic_mean,
        leadership_covered=leadership_covered,
        vark_score=vark_score,
        schedule_score=schedule_score,
        group_score=group_score,
        explanation=explanation,
    )


def _score_partition(
    groups: list[list[Student]],
    config: MatchConfig,
    cohort_experience_mean: float,
    cohort_diagnostic_mean: float | None,
) -> tuple[tuple[float, ...], list[GroupResult]]:
    results = [
        evaluate_group(
            group,
            cohort_experience_mean=cohort_experience_mean,
            cohort_diagnostic_mean=cohort_diagnostic_mean,
            config=config,
            group_id=index + 1,
        )
        for index, group in enumerate(groups)
    ]
    violations = sum(len(result.violations) for result in results)
    group_scores = [result.group_score for result in results]
    experience_spread = pstdev(result.experience_mean for result in results) if len(results) > 1 else 0.0
    common_slot_total = sum(len(result.common_slots) for result in results)
    vark_total = sum(result.vark_score for result in results)
    key = (
        -float(violations),
        min(group_scores),
        mean(group_scores),
        -experience_spread,
        float(common_slot_total),
        vark_total if config.use_vark_tiebreaker else 0.0,
    )
    return key, results


def _greedy_partition(
    students: list[Student],
    sizes: list[int],
    config: MatchConfig,
    rng: random.Random,
    cohort_experience_mean: float,
    cohort_diagnostic_mean: float | None,
) -> list[list[Student]]:
    constrained = sorted(
        students,
        key=lambda student: (
            sum(value > 0 for value in student.availability.values()),
            sum(value > 0 for value in student.meeting_formats.values()),
            len(student.locations),
            rng.random(),
        ),
    )
    groups: list[list[Student]] = [[] for _ in sizes]
    for student in constrained:
        options: list[tuple[tuple[float, ...], int]] = []
        for index, (group, capacity) in enumerate(zip(groups, sizes)):
            if len(group) >= capacity:
                continue
            candidate = group + [student]
            result = evaluate_group(
                candidate,
                cohort_experience_mean=cohort_experience_mean,
                cohort_diagnostic_mean=cohort_diagnostic_mean,
                config=config,
            )
            fill_pressure = len(candidate) / capacity
            key = (
                -float(len(result.violations)),
                result.group_score,
                fill_pressure,
                rng.random() * 0.05,
            )
            options.append((key, index))
        if not options:
            raise RuntimeError("No group capacity remained during assignment")
        _, selected = max(options, key=lambda item: item[0])
        groups[selected].append(student)
    return groups


def _local_search(
    groups: list[list[Student]],
    config: MatchConfig,
    rng: random.Random,
    cohort_experience_mean: float,
    cohort_diagnostic_mean: float | None,
) -> tuple[list[list[Student]], tuple[float, ...], list[GroupResult]]:
    current_key, current_results = _score_partition(
        groups, config, cohort_experience_mean, cohort_diagnostic_mean
    )
    for _ in range(config.local_search_steps):
        left, right = rng.sample(range(len(groups)), 2)
        if not groups[left] or not groups[right]:
            continue
        i = rng.randrange(len(groups[left]))
        j = rng.randrange(len(groups[right]))
        groups[left][i], groups[right][j] = groups[right][j], groups[left][i]
        candidate_key, candidate_results = _score_partition(
            groups, config, cohort_experience_mean, cohort_diagnostic_mean
        )
        if candidate_key > current_key:
            current_key, current_results = candidate_key, candidate_results
        else:
            groups[left][i], groups[right][j] = groups[right][j], groups[left][i]
    return groups, current_key, current_results


def match_students(
    students: Iterable[Student | dict], config: MatchConfig | None = None
) -> MatchResult:
    """Create balanced study groups and return auditable group-level metrics.

    Hard feasibility is optimized before every soft preference. If no fully
    feasible partition is found, the best partition is returned with explicit
    warnings and group-level violations for instructor review.
    """
    config = config or MatchConfig()
    normalized = [student if isinstance(student, Student) else Student.from_dict(student) for student in students]
    if len({student.student_id for student in normalized}) != len(normalized):
        raise ValueError("student_id values must be unique")
    sizes = _balanced_sizes(len(normalized), config.group_size)
    cohort_experience_mean, cohort_diagnostic_mean = _cohort_values(normalized, config)
    master_rng = random.Random(config.random_seed)

    best_groups: list[list[Student]] | None = None
    best_key: tuple[float, ...] | None = None
    best_results: list[GroupResult] | None = None
    for _ in range(config.restarts):
        seed = master_rng.randrange(2**32)
        rng = random.Random(seed)
        groups = _greedy_partition(
            normalized,
            sizes,
            config,
            rng,
            cohort_experience_mean,
            cohort_diagnostic_mean,
        )
        groups, key, results = _local_search(
            groups,
            config,
            rng,
            cohort_experience_mean,
            cohort_diagnostic_mean,
        )
        if best_key is None or key > best_key:
            best_groups, best_key, best_results = [list(group) for group in groups], key, results

    assert best_groups is not None and best_key is not None and best_results is not None
    assignment = {
        student.student_id: group_index + 1
        for group_index, group in enumerate(best_groups)
        for student in group
    }
    total_violations = sum(len(group.violations) for group in best_results)
    warnings: list[str] = []
    if total_violations:
        warnings.append(
            "A fully feasible partition was not found. Review the flagged groups or relax constraints explicitly."
        )
    if any(len(group) < config.group_size for group in best_groups):
        warnings.append("Class size required one or more groups smaller than the target size.")
    if config.use_diagnostic and any(student.diagnostic_score is None for student in normalized):
        warnings.append("Diagnostic balancing used only the students who supplied optional scores.")

    return MatchResult(
        groups=best_results,
        assignment=assignment,
        feasible=total_violations == 0,
        total_violations=total_violations,
        objective=best_key,
        warnings=warnings,
        config=replace(config),
    )

