"""Shared helpers for the test files. Stdlib only. Run everything with: python tests/run_tests.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "persian", "scripts")
sys.path.insert(0, SCRIPTS)

import persian_lint as L  # noqa: E402
import lookup as K  # noqa: E402

Z = "‌"
FAILS = []
COUNT = [0]


def check(name, got, want):
    COUNT[0] += 1
    ok = got in want if isinstance(want, (set, frozenset)) else got == want
    if not ok:
        FAILS.append("%s\n   got:  %r\n   want: %r" % (name, got, want))


def fix(s, **kw):
    return L.normalize(s, **kw)[0]


def types(text, **kw):
    return [x["type"] for x in L.suggestions(text, **kw)]
