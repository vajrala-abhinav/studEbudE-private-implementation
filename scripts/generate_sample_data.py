from pathlib import Path

from studebude.sample_data import generate_students, students_to_frame


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

datasets = {
    "sample_students_32.csv": generate_students(32, seed=10),
    "sample_students_64.csv": generate_students(64, seed=20),
    "sample_students_96.csv": generate_students(96, seed=30),
    "challenging_students_37.csv": generate_students(37, seed=40, challenging=True),
}

for filename, students in datasets.items():
    students_to_frame(students).to_csv(DATA / filename, index=False)
    print(DATA / filename)

