"""CI only: import every module of the installed package (run with `python -W error`).

Catches import-time errors and warnings (deprecations, syntax warnings) on
each supported Python version, including modules no test imports.
"""

import importlib
import pkgutil
import sys

import investment_engine

names = [m.name for m in pkgutil.walk_packages(investment_engine.__path__, prefix="investment_engine.")]
failed = []
for name in names:
    try:
        importlib.import_module(name)
    except Exception as exc:  # report every failure, not only the first
        failed.append(f"{name}: {type(exc).__name__}: {exc}")
print(f"imported {len(names) - len(failed)} of {len(names)} modules")
for line in failed:
    print("FAILED", line)
sys.exit(1 if failed else 0)
