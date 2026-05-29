#!/usr/bin/env python3
"""APFlow Guardian — Pre-release safety guard for APFlow invoice automation.

Usage:
    python scripts/guardian.py --mode commit
    python scripts/guardian.py --mode merge
    python scripts/guardian.py --mode deploy

Protects:
- Invoice extraction pipeline
- Approval workflow engine
- GL coding logic
- Auth and audit trails
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

CRITICAL_FILES = {
    "backend/app/services/invoice_extraction.py": "AI invoice extraction",
    "backend/app/services/approval_workflow.py": "Approval workflow engine",
    "backend/app/services/gl_coding.py": "GL coding engine",
    "backend/app/routers/auth.py": "Authentication",
    "backend/app/models/invoice.py": "Invoice data model",
}


def _run(command: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(
        command,
        cwd=str(cwd or REPO_ROOT),
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


def get_changed_files() -> list[str]:
    rc, out, _ = _run(["git", "status", "--short"])
    if rc != 0:
        return []
    files = []
    for line in out.splitlines():
        if not line.strip():
            continue
        path = line[3:].strip().replace("\\", "/")
        files.append(path)
    return files


def get_branch() -> str:
    rc, out, _ = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    return out.strip() if rc == 0 else "unknown"


def check_critical_preservation(files: list[str]) -> list[str]:
    issues = []
    for f in files:
        for critical, desc in CRITICAL_FILES.items():
            if f == critical:
                rc, out, _ = _run(["git", "diff", "HEAD", "--", f])
                if "deleted file mode" in out:
                    issues.append(f"CRITICAL: {desc} ({f}) is being DELETED")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="APFlow Guardian")
    parser.add_argument("--mode", choices=["commit", "merge", "deploy"], default="commit")
    args = parser.parse_args()

    print("\n[F] APFLOW GUARDIAN")
    print(f"Mode: {args.mode}\n")

    branch = get_branch()
    files = get_changed_files()
    failures = []

    if files:
        failures.extend(check_critical_preservation(files))

    if args.mode in ("merge", "deploy") and branch == "main":
        failures.append("Current branch is 'main'")

    if args.mode == "deploy" and files:
        failures.append("Worktree is not clean")

    if failures:
        print("!!! GUARDIAN BLOCKED:")
        for f in failures:
            print(f"   - {f}")
        return 1

    print("OK GUARDIAN APPROVED\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
