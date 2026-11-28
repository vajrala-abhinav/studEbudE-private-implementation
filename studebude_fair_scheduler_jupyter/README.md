# studEbudE Fair Meeting Scheduler — Notebook Starter

This notebook-first project recommends meeting times for a fixed student group. It separates hard unavailability from convenience preferences and ranks candidate blocks with explicit fairness rules. The notebooks are for exploration and demonstration; the reusable algorithm remains in `src/` and the automated checks remain in `tests/`.

## Folder layout

```text
studebude_fair_scheduler/
├── data/                         # Sample input files
├── docs/                         # Literature-review notes
├── notebooks/
│   ├── 01_scheduler_walkthrough.ipynb
│   └── 02_local_validation.ipynb
├── src/                          # Reusable scheduling code
├── tests/                        # Automated unit tests
├── README.md
└── requirements.txt
```

## Set up Jupyter locally

You need Python 3.10 or newer. In a terminal opened in this folder, run:

### Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m jupyter lab
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m jupyter lab
```

Jupyter will open in your browser. Open `notebooks/01_scheduler_walkthrough.ipynb`, then choose **Run > Run All Cells**. Use `02_local_validation.ipynb` to run the test suite and simple performance checks.

## Input format

`data/sample_availability.csv` uses one row per student and grid interval:

```text
student,day,time,status
Ana,Mon,09:00,available
Ana,Mon,09:30,preferred
```

Accepted statuses are:

- `unavailable`: hard conflict; the algorithm will never recommend this interval
- `if_needed`: possible only as a fallback
- `available`: ordinary feasible time
- `preferred`: best time for the student

Every student should have an explicit row for every time interval shown in the interface. Missing intervals are treated as absent data and cannot form a candidate meeting block.

## Run without Jupyter

Open a terminal in this folder and run:

```bash
python -m src.scheduler data/sample_availability.csv --meeting-minutes 60 --slot-minutes 30
```

To include accumulated inconvenience from earlier meetings:

```bash
python -m src.scheduler data/sample_availability.csv --meeting-minutes 60 --slot-minutes 30 --burden data/sample_burden.json
```

To save the recommendations:

```bash
python -m src.scheduler data/sample_availability.csv --output recommendations.json
```

On Windows, use `py` instead of `python` if that is how Python is registered.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

The tests verify that the scheduler:

1. Prefers fully acceptable times over `if_needed` times
2. Never overrides hard unavailability
3. Uses `if_needed` only when no strict candidate exists
4. Requires contiguous intervals for longer meetings
5. Uses prior burden to resolve otherwise equal choices
6. Rejects malformed input

## Ranking logic

Candidate blocks are ranked lexicographically in this order:

1. Strict block before flexible fallback
2. Fewer `if_needed` concessions
3. Higher minimum student utility
4. Lower maximum projected cumulative burden
5. Higher total group utility
6. Earlier day and time as a deterministic final tie-break

Because the criteria are lexicographic, a large total preference score cannot compensate for hard unavailability or additional student concessions.

## Recommended development sequence

1. Confirm the status labels and meeting interval size with the project lead.
2. Replace the sample CSV with anonymized pilot schedules.
3. Add baseline algorithms in a separate evaluation module.
4. Compare feasibility, minimum satisfaction, mean satisfaction and burden inequality.
5. Connect the tested function to the studEbudE interface or API.
6. Add group reassignment only after the fixed-group scheduler is stable.

This prototype uses exhaustive enumeration. For a group of four to six students and a weekly grid containing a few hundred intervals, enumeration is exact, transparent and fast. A constraint solver becomes useful when group formation and meeting scheduling are optimized jointly across an entire class.
