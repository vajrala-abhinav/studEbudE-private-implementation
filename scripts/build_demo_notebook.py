from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "notebooks" / "studebude_pi_demo.ipynb"
OUTPUT.parent.mkdir(exist_ok=True)


def markdown(source: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.splitlines(keepends=True),
    }


cells = [
    markdown(
        """# studEbudE Group Matching Demo

This notebook demonstrates the same reusable matcher used by the Streamlit dashboard. The algorithm prioritizes feasible meeting logistics, then balances subject experience, covers leadership, and uses VARK only as a final tie-breaker."""
    ),
    code(
        """from pathlib import Path
import sys
import pandas as pd

PROJECT_ROOT = Path.cwd().resolve()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from studebude import MatchConfig, match_students
from studebude.sample_data import frame_to_students"""
    ),
    markdown("## 1. Load a sample class"),
    code(
        """data_path = PROJECT_ROOT / "data" / "sample_students_32.csv"
frame = pd.read_csv(data_path)
students = frame_to_students(frame)

print(f"Students loaded: {len(students)}")
frame[["student_id", "name", "experience", "leadership", "vark"]].head(10)"""
    ),
    markdown("## 2. Run the feasibility-first matcher"),
    code(
        """config = MatchConfig(
    group_size=4,
    required_common_slots=1,
    restarts=40,
    local_search_steps=300,
    random_seed=42,
    use_diagnostic=False,
    use_vark_tiebreaker=True,
)

result = match_students(students, config)
print("Fully feasible:", result.feasible)
print("Constraint violations:", result.total_violations)
print("Warnings:", result.warnings)"""
    ),
    markdown("## 3. Inspect the generated groups"),
    code(
        """summary = pd.DataFrame([
    {
        "group": group.group_id,
        "members": ", ".join(group.student_names),
        "feasible": group.feasible,
        "shared_slots": len(group.common_slots),
        "formats": ", ".join(group.common_formats),
        "locations": ", ".join(group.common_locations),
        "experience_mean": round(group.experience_mean, 2),
        "leadership": group.leadership_covered,
        "vark_tiebreak": round(group.vark_score, 2),
        "score": round(group.group_score, 3),
    }
    for group in result.groups
])
summary"""
    ),
    markdown("## 4. Show one explainable group"),
    code(
        """group = result.groups[0]
print("Members:", group.student_names)
print("Common times:", group.common_slots)
print("Explanation:")
for reason in group.explanation:
    print(" -", reason)
if group.violations:
    print("Instructor review:", group.violations)"""
    ),
    markdown("## 5. Check experience balance across groups"),
    code(
        """summary.plot.bar(
    x="group",
    y="experience_mean",
    ylim=(0, 3),
    title="Mean subject experience by matched group",
    legend=False,
);"""
    ),
    markdown("## 6. Sensitivity check: remove the VARK tie-breaker"),
    code(
        """without_vark = match_students(
    students,
    MatchConfig(
        group_size=4,
        restarts=40,
        local_search_steps=300,
        random_seed=42,
        use_vark_tiebreaker=False,
    ),
)

comparison = pd.DataFrame({
    "setting": ["VARK tie-break enabled", "VARK disabled"],
    "violations": [result.total_violations, without_vark.total_violations],
    "minimum_group_score": [result.objective[1], without_vark.objective[1]],
    "mean_group_score": [result.objective[2], without_vark.objective[2]],
})
comparison"""
    ),
    markdown(
        """## 7. Optional future diagnostic

The data schema already supports `diagnostic_score`, but the main quiz does not collect it and the default configuration ignores it. A future optional diagnostic button can populate the field, after which `use_diagnostic=True` activates private diagnostic balancing."""
    ),
    code(
        """diagnostic_demo = match_students(
    students,
    MatchConfig(
        group_size=4,
        restarts=20,
        local_search_steps=150,
        random_seed=42,
        use_diagnostic=True,
    ),
)
pd.DataFrame({
    "group": [group.group_id for group in diagnostic_demo.groups],
    "diagnostic_mean": [group.diagnostic_mean for group in diagnostic_demo.groups],
})"""
    ),
    markdown(
        """## Discussion points for the PI

- Hard logistical requirements are optimized before preferences.
- Experience is balanced across groups rather than maximally diversified.
- Leadership is treated as coverage, not a permanent role assignment.
- VARK is deliberately limited to a final tie-breaker.
- Impossible cases are flagged for review instead of being hidden.
- The output includes enough detail to audit why every group was created."""
    ),
]

notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

OUTPUT.write_text(json.dumps(notebook, indent=2), encoding="utf-8")
print(OUTPUT)

