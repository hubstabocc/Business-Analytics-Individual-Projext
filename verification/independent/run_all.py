"""Run the full independent Phase A pipeline in dependency order."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

SCRIPTS = [
    "v01_audit.py",
    "v02_chronology.py",
    "v03_consistency.py",
    "v04_samples.py",
    "v05_descriptives.py",
    "v05b_outliers.py",
    "v06_models.py",
    "v07_categorical.py",
    "v08_survival.py",
    "v09_robustness.py",
    "v10_checks.py",
    "v11_feasibility.py",
]

for s in SCRIPTS:
    path = os.path.join(HERE, s)
    print(f"\n{'='*70}\nRUN {s}\n{'='*70}")
    r = subprocess.run([PY, path], cwd=os.path.dirname(os.path.dirname(HERE)),
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:])
        raise SystemExit(f"FAILED: {s} (exit {r.returncode})")
    print("ok")
print("\nALL SCRIPTS COMPLETED")
