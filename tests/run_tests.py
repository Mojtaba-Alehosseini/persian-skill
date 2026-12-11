"""Run every test file. Usage: python tests/run_tests.py   (exit 1 on any failure)"""
import importlib
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness  # noqa: E402

MODULES = ["test_legacy", "test_battery", "test_regressions", "test_files", "test_lookup"]
for name in MODULES:
    try:
        importlib.import_module(name)
    except Exception:
        harness.FAILS.append(name + " crashed:\n" + traceback.format_exc(limit=3))

if harness.FAILS:
    print("FAILED %d of %d checks:" % (len(harness.FAILS), harness.COUNT[0]))
    for f in harness.FAILS:
        print(" -", f)
    sys.exit(1)
print("all %d checks passed" % harness.COUNT[0])
