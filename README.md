# studEbudE Group Matcher Demo

This project contains a student quiz, an instructor matching dashboard, a reusable Python matching API, four sample datasets, automated tests, and a Jupyter demonstration notebook.

## What it does

The matcher uses a strict priority order:

1. Require common availability, meeting format, and location where possible.
2. Prefer groups with multiple shared meeting blocks.
3. Balance subject experience between groups.
4. Prefer at least one willing coordinator in each group.
5. Use VARK learning preference only as a final tie-breaker.

If all hard constraints cannot be satisfied, the algorithm returns the best partition it found and flags every violation for instructor review.

## Run locally

Python 3.10–3.12 is recommended.

### Windows Command Prompt

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts\generate_sample_data.py
.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/generate_sample_data.py
python -m streamlit run app.py
```

Streamlit will print a local URL, normally `http://localhost:8501`.

## Run the notebook

Install Jupyter if it is not already available:

```bash
python -m pip install jupyterlab
python -m jupyter lab notebooks/studebude_pi_demo.ipynb
```

The notebook loads a 32-student cohort by default so it runs quickly during a PI meeting. The `data` folder also includes cohorts of 64 and 96 students and a deliberately difficult 37-student scenario.

## Use only the matching function

```python
import pandas as pd
from studebude import MatchConfig, match_students
from studebude.sample_data import frame_to_students

frame = pd.read_csv("data/sample_students_64.csv")
students = frame_to_students(frame)

result = match_students(
    students,
    MatchConfig(group_size=4, required_common_slots=1, random_seed=42),
)

print(result.assignment)
print(result.groups[0].explanation)
```

The core package has no dependency on Streamlit. A teammate can copy `src/studebude` into another repository or install this project as an editable dependency.

## Input columns

Each row represents one student. Structured fields can be Python values or JSON strings.

| Field | Meaning |
| --- | --- |
| `student_id` | Unique stable identifier |
| `name` | Display name |
| `availability` | Mapping from time slot to 0–3 |
| `meeting_formats` | Mapping from format to 0–2 |
| `locations` | List of acceptable locations |
| `min_meeting_minutes` | Minimum useful meeting duration |
| `experience` | 0–3 subject experience |
| `comfort` | 0–3 prerequisite comfort |
| `leadership` | Preferred leadership role |
| `rotate_roles` | Whether rotating responsibilities is acceptable |
| `vark` | Zero, one, or two VARK preferences |
| `diagnostic_score` | Optional future score; ignored by default |

Availability values are `0 = unavailable`, `1 = if needed`, `2 = available`, and `3 = preferred`. Format values are `0 = unacceptable`, `1 = acceptable`, and `2 = preferred`.

## Tests

```bash
python -m pytest -q
```

## Optional deployment

The simplest deployment target is Streamlit Community Cloud:

1. Push this folder to a GitHub repository.
2. Create a Streamlit Community Cloud app from that repository.
3. Set the entry point to `app.py`.

Vercel is optimized for JavaScript and serverless web frameworks rather than a persistent Streamlit process, so Streamlit Community Cloud is the cleaner host for this version.

## Important interpretation note

VARK is retained because it is part of the proposed quiz, but it receives only a one-percent soft score and is last in the objective order. It cannot override schedule, format, location, experience balance, or leadership coverage.

