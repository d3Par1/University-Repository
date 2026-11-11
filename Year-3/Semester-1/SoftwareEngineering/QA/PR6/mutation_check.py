"""Sensitivity check of the database tests.

Plants one defect at a time into the SQL scripts, reruns the suite and reports which tests
notice it. A defect that no test notices shows a gap in the tests. The scripts in db/ are
restored after every run.

Usage: python mutation_check.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DEFECTS = [    # script, correct fragment, defective fragment, what is broken
    ("01_schema.sql", "uav_count BETWEEN 1 AND 50", "uav_count BETWEEN 0 AND 50",
     "experiment may have 0 UAVs"),
    ("01_schema.sql", "    CONSTRAINT run_seed_unique     UNIQUE (experiment_id, seed),\n", "",
     "seed may repeat within an experiment"),
    ("01_schema.sql", "REFERENCES run ON DELETE CASCADE", "REFERENCES run",
     "UAVs are not deleted with their run"),
    ("01_schema.sql", "battery_level BETWEEN 0 AND 100),\n    recharges", "battery_level <= 100),\n    recharges",
     "negative battery level of a UAV is accepted"),
    ("02_logic.sql", "100.0 * targets_found", "100 * targets_found",
     "success rate uses integer division"),
    ("02_logic.sql", "WHERE r.status = 'finished'\n     GROUP BY", "WHERE r.status <> 'running'\n     GROUP BY",
     "summary counts failed runs"),
    ("02_logic.sql", "IF OLD.status <> 'running' THEN", "IF OLD.status = 'failed' THEN",
     "finished run can be changed"),
    ("02_logic.sql", "IF v_count >= v_limit THEN", "IF v_count > v_limit THEN",
     "one UAV above the limit is accepted"),
    ("02_logic.sql", "IF NEW.step < v_last_step THEN", "IF NEW.step <= v_last_step THEN",
     "two events at the same step are rejected"),
    ("02_logic.sql", "IF NEW.step > v_max_steps THEN", "IF NEW.step >= v_max_steps THEN",
     "event at the last allowed step is rejected"),
    ("02_logic.sql", "WHEN 'charged'          THEN 100\n", "",
     "charging does not restore the battery level"),
    ("02_logic.sql", "IF p_steps > v_max_steps THEN", "IF p_steps > v_max_steps + 1 THEN",
     "run may finish one step above the limit"),
]


def failing_tests() -> list[str]:
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-o", "addopts=", "-p", "no:cacheprovider"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         env={**os.environ, "PYTHONUTF8": "1"})
    lines = [line for line in run.stdout.splitlines() if line.startswith(("FAILED", "ERROR"))]
    return sorted({line.split("::")[1].split("[")[0].split(" ")[0] for line in lines})


if failing_tests():
    sys.exit("the suite must pass on the unchanged scripts before the check (is Docker running?)")

detected = 0
for number, (script, good, bad, title) in enumerate(DEFECTS, 1):
    path = ROOT / "db" / script
    original = path.read_bytes()
    assert original.count(good.encode()) == 1, f"fragment is not unique: {good!r}"
    path.write_bytes(original.replace(good.encode(), bad.encode()))
    try:
        failed = failing_tests()
    finally:
        path.write_bytes(original)
    detected += bool(failed)
    print(f"{number:2}. {title}: " + (f"{len(failed)} - " + ", ".join(failed) if failed else "NOT DETECTED"))
print(f"detected {detected} of {len(DEFECTS)} defects")
