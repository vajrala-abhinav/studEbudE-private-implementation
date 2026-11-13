from studebude import MatchConfig, generate_students, match_students


def test_every_student_assigned_exactly_once():
    students = generate_students(24, seed=7)
    result = match_students(students, MatchConfig(restarts=8, local_search_steps=80))
    assigned = [student_id for group in result.groups for student_id in group.student_ids]
    assert sorted(assigned) == sorted(student.student_id for student in students)
    assert len(assigned) == len(set(assigned))


def test_balanced_group_sizes():
    students = generate_students(26, seed=8)
    result = match_students(
        students,
        MatchConfig(group_size=4, restarts=8, local_search_steps=80),
    )
    sizes = [len(group.student_ids) for group in result.groups]
    assert max(sizes) - min(sizes) <= 1
    assert max(sizes) <= 4


def test_output_is_reproducible():
    students = generate_students(20, seed=9)
    config = MatchConfig(random_seed=99, restarts=6, local_search_steps=60)
    first = match_students(students, config)
    second = match_students(students, config)
    assert first.assignment == second.assignment


def test_optional_diagnostic_path_runs():
    students = generate_students(16, seed=11)
    result = match_students(
        students,
        MatchConfig(use_diagnostic=True, restarts=5, local_search_steps=50),
    )
    assert all(group.diagnostic_mean is not None for group in result.groups)

