"""Run Ruff without writing the candidate to disk."""
import json
import logging
import subprocess


def check_ruff(code: str) -> list[str] | None:
    """Return diagnostics, [] for a clean check, or None if unavailable."""
    # The response parser strips the trailing newline from extracted snippets.
    if not code.endswith("\n"):
        code += "\n"
    try:
        process = subprocess.run(
            ["ruff", "check", "--isolated", "--no-cache", "--output-format=json",
             "--select=E,F,W,C90,N,Q,UP", "--ignore=F401,E501,E741",
             "--line-length=120", "-"],
            input=code, capture_output=True, encoding="utf-8", timeout=10,
        )
        if process.returncode not in (0, 1):
            logging.warning("Ruff exited %s: %s", process.returncode, process.stderr[:300])
            return None
        rows = json.loads(process.stdout)
        if not isinstance(rows, list) or bool(rows) != bool(process.returncode):
            raise ValueError("Ruff diagnostics disagree with exit status")
        return [f"{r['code']} at line {r['location']['row']}: {r['message']}" for r in rows]
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
        logging.warning("Ruff unavailable: %s", exc)
        return None
