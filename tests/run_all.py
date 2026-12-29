#!/usr/bin/env python3
"""Run every hook test file. Exit code 1 if any test fails. No test framework needed."""
import glob
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
bad = 0
for path in sorted(glob.glob(os.path.join(here, "test_*.py"))):
    print("==", os.path.basename(path))
    bad += subprocess.run([sys.executable, path]).returncode != 0
print("ALL PASS" if not bad else "%d test file(s) failed" % bad)
sys.exit(1 if bad else 0)
