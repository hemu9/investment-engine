"""ENGINE_SPEC §82.4, the unambiguous direction only: the upstream research packages do not import `decision`,
`counterfactuals` or `portfolio` (public-maturity plan P2.3).

§82.4 binds eight packages: research, underwriting, forecasts, thesis, reference_class, change_discovery, repricing and
expectations ("no package in [them] imports `decision`, `counterfactuals`, or `portfolio`, in either direction";
docs/ARCHITECTURE_V2_4_RECONCILIATION.md §G).

What this file checks:
  1. No module in those packages imports the three downstream packages in any form: at module level, inside a
     function, under `if TYPE_CHECKING:`, relatively, or by `importlib.import_module("...")`.
  2. Importing every one of those modules loads none of the three at run time.
  3. Statically, including TYPE_CHECKING-only imports and following imports through other packages, they reach the
     three only through ONE known edge. `change_discovery.discovery_engine` imports the `thesis_watch` package under
     TYPE_CHECKING for one annotation, and that package's __init__ imports `thesis_watch.attention_queue`,
     `daily_brief` and `research_queue`, which import `decision`. The annotated class itself
     (`thesis_watch.caller_integration`) does not reach `decision`. Whether a type-only or transitive path through a
     package §82.4 does not list (`thesis_watch`) is within §82.4 is an open question for the owner. This test does
     not rule on it: it surfaces the edge and fails if any NEW path appears.

What this file does NOT establish:
  - Compliance. Import checks are necessary, not sufficient: a functional dependency can cross a package boundary
    through injected objects or shared data without any import (CLAUDE.md, "Architecture discipline").
  - Anything about the other direction. "In either direction" is ambiguous next to §82.4's own statement that
    downstream objectives "may consume upstream research"; that waits for the owner's ruling and is not tested here.

If a test here fails, surface the new edge to the owner. Do not widen KNOWN_UNRULED_EDGES to make it pass.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"
UPSTREAM = ("research", "underwriting", "forecasts", "thesis", "reference_class", "change_discovery", "repricing", "expectations")
DOWNSTREAM = ("decision", "counterfactuals", "portfolio")
KNOWN_UNRULED_EDGES = {("investment_engine.change_discovery.discovery_engine", "investment_engine.thesis_watch")}


def _modules():
    found = {}
    for path in SRC.joinpath("investment_engine").rglob("*.py"):
        parts = list(path.relative_to(SRC).with_suffix("").parts)
        is_package = parts[-1] == "__init__"
        found[".".join(parts[:-1] if is_package else parts)] = (path, is_package)
    return found


MODULES = _modules()


def _package(module: str) -> str:
    parts = module.split(".")
    return parts[1] if len(parts) > 1 else ""


def _resolve(name: str):
    while name and name not in MODULES:
        name = name.rpartition(".")[0]
    return name or None


def _imports(module: str) -> set:
    """Every investment_engine module `module` imports, in any form, anywhere in the file."""
    path, is_package = MODULES[module]
    package = module if is_package else module.rpartition(".")[0]
    targets = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                anchor = package.split(".")[: len(package.split(".")) - (node.level - 1)]
                base = ".".join(anchor + ([base] if base else []))
            names = [base] + [f"{base}.{alias.name}" for alias in node.names]
        elif (isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant)
              and isinstance(node.args[0].value, str)
              and getattr(node.func, "attr", getattr(node.func, "id", None)) in ("import_module", "__import__")):
            names = [node.args[0].value]
        for name in names:
            resolved = _resolve(name) if name.startswith("investment_engine") else None
            if resolved and resolved != module:
                targets.add(resolved)
    return targets


GRAPH = {module: _imports(module) for module in MODULES}
UPSTREAM_MODULES = sorted(m for m in MODULES if _package(m) in UPSTREAM)


def _reaches_downstream(start: str, skip_edges=frozenset()) -> dict:
    """Downstream modules reachable from `start`, each with the path that reaches it."""
    parent, stack = {start: None}, [start]
    while stack:
        current = stack.pop()
        for nxt in GRAPH[current]:
            if (current, nxt) not in skip_edges and nxt not in parent:
                parent[nxt] = current
                stack.append(nxt)
    reached = {}
    for module in parent:
        if _package(module) in DOWNSTREAM:
            path, cursor = [], module
            while cursor:
                path.append(cursor)
                cursor = parent[cursor]
            reached[module] = " -> ".join(reversed(path))
    return reached


class UpstreamPackageBoundaryTests(unittest.TestCase):
    def test_the_eight_upstream_packages_exist(self) -> None:
        self.assertEqual({_package(m) for m in UPSTREAM_MODULES}, set(UPSTREAM))

    def test_no_upstream_module_imports_decision_counterfactuals_or_portfolio(self) -> None:
        direct = sorted((m, t) for m in UPSTREAM_MODULES for t in GRAPH[m] if _package(t) in DOWNSTREAM)
        self.assertEqual(direct, [])

    def test_importing_every_upstream_module_loads_none_of_them_at_run_time(self) -> None:
        # Loading all of them in one interpreter checks the union of their closures, which is empty only if each is.
        code = ("import importlib, sys\n"
                f"for m in {UPSTREAM_MODULES!r}: importlib.import_module(m)\n"
                f"print(sorted(x for x in sys.modules if x.split('.')[1:2] and x.split('.')[1] in {DOWNSTREAM!r} "
                "and x.startswith('investment_engine.')))")
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(p for p in (str(SRC), os.environ.get("PYTHONPATH")) if p))
        run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=300)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), "[]")

    def test_statically_they_reach_them_only_through_the_known_unruled_edge(self) -> None:
        new_paths = {m: _reaches_downstream(m, frozenset(KNOWN_UNRULED_EDGES)) for m in UPSTREAM_MODULES}
        self.assertEqual({m: p for m, p in new_paths.items() if p}, {})

    def test_the_known_edge_is_still_type_checking_only(self) -> None:
        # If it became a run-time import, the run-time test above would also fail; this names the cause directly.
        (source, target), = KNOWN_UNRULED_EDGES
        tree = ast.parse(MODULES[source][0].read_text(encoding="utf-8"))
        runtime = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))
                   and any(_resolve(n) == target for n in ([a.name for a in node.names] if isinstance(node, ast.Import)
                                                           else [node.module or ""]))]
        self.assertEqual(runtime, [])


if __name__ == "__main__":
    unittest.main()
