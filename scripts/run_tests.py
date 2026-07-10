#!/usr/bin/env python3
"""Run BruceOS offline tests with one command.

This runner intentionally uses only the Python standard library. It runs the
checked-in offline test scripts as subprocesses so each test gets a clean import
state and failures produce normal script output.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


OFFLINE_TESTS = (
    Path("agents/bitunix/test_accounting_core.py"),
    Path("agents/bitunix/test_telegram_report.py"),
    Path("agents/bitunix/test_account_history_diagnostics.py"),
    Path("agents/bitunix/test_account_history_normalizer.py"),
    Path("agents/bitunix/test_account_history_storage.py"),
    Path("agents/bitunix/test_account_history_report.py"),
)


def run_test(repo_root: Path, test_path: Path) -> int:
    print(f"==> {test_path}")
    result = subprocess.run(
        [sys.executable, str(repo_root / test_path)],
        cwd=repo_root,
        check=False,
    )
    if result.returncode == 0:
        print(f"PASS {test_path}\n")
    else:
        print(f"FAIL {test_path} (exit {result.returncode})\n")
    return result.returncode


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    failures: list[Path] = []

    print("Running BruceOS offline tests\n")
    for test_path in OFFLINE_TESTS:
        if not (repo_root / test_path).exists():
            print(f"FAIL {test_path} (missing file)\n")
            failures.append(test_path)
            continue
        if run_test(repo_root, test_path) != 0:
            failures.append(test_path)

    if failures:
        print("Offline test run failed:")
        for test_path in failures:
            print(f"- {test_path}")
        return 1

    print("All offline tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
