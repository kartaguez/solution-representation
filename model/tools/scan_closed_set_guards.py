#!/usr/bin/env python3
"""Generic, language-agnostic static scanner detecting closed-set contract tests
('tests de registre fermé' locking exact sets of HTTP routes, modules, migrations,
or test counts) in any repository without LLM calls."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

# Generic patterns catching closed-set assertions across Java, Python, and JS/TS test files
CLOSED_SET_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "HTTP_ROUTE_REGISTRY",
        re.compile(r"(expectedRoutes|EXPECTED_ROUTES|expected_routes|assertEqual\s*\(\s*set\(|Set\.of\s*\([^)]*\"/api/)", re.IGNORECASE),
        "Verrouille un ensemble fermé de routes HTTP exposées.",
    ),
    (
        "MODULE_OR_EDGE_REGISTRY",
        re.compile(r"(expectedModules|EXPECTED_MODULES|expectedEdges|moduleCatalogue|expected_modules)", re.IGNORECASE),
        "Verrouille un catalogue fermé de modules ou d'arêtes de dépendances.",
    ),
    (
        "MIGRATION_OR_SCHEMA_REGISTRY",
        re.compile(r"(expectedMigrations|EXPECTED_MIGRATIONS|sqlArtefacts|migrationCount)", re.IGNORECASE),
        "Verrouille la liste fermée des migrations ou artefacts SQL.",
    ),
    (
        "TEST_COUNT_REGISTRY",
        re.compile(r"(expected_count|expectedCount|assertEqual\s*\(\s*len\(.*tests)", re.IGNORECASE),
        "Verrouille le nombre exact de tests attendus dans une campagne.",
    ),
]

TEST_FILE_RE = re.compile(r"(Test\.java|IT\.java|test_.*\.py|.*_test\.py|.*\.test\.[cm]?[jt]s)$")
EXCLUDED_DIRS = {".git", ".worktrees", "target", "node_modules", "build", "dist", "__pycache__", ".venv"}


def scan_repository(repo_root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if not TEST_FILE_RE.search(path.name):
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue

        rel = str(path.relative_to(repo_root)).replace("\\", "/")
        matched_kinds: set[str] = set()
        for idx, line in enumerate(lines, 1):
            for kind, regex, desc in CLOSED_SET_PATTERNS:
                if kind in matched_kinds:
                    continue
                if regex.search(line):
                    matched_kinds.add(kind)
                    findings.append(
                        {
                            "guardKind": kind,
                            "path": rel,
                            "line": idx,
                            "excerpt": line.strip()[:140],
                            "description": desc,
                        }
                    )
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan a repository for closed-set contract tests.")
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    guards = scan_repository(args.repo_root.resolve())
    payload = {
        "repoRoot": str(args.repo_root.resolve()),
        "closedSetGuardCount": len(guards),
        "guards": guards,
    }
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
