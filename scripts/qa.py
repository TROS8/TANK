from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


def _run(cmd: list[str], env: dict[str, str]) -> None:
    print("[QA] " + " ".join(cmd))
    subprocess.run(cmd, check=True, env=env)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    python = root / ".venv" / "Scripts" / "python.exe"
    if not python.exists():
        raise FileNotFoundError(f"No se encontro .venv en {root}")

    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    out_dir = root / "artifacts" / "qa"
    out_dir.mkdir(parents=True, exist_ok=True)

    _run([str(python), "-m", "ruff", "check", "src", "tests"], env)
    _run([str(python), "-m", "black", "--check", "src", "tests"], env)
    _run([str(python), "-m", "mypy", "src"], env)
    _run([str(python), "-m", "pytest", "tests", "-q"], env)
    _run(
        [
            str(python),
            "-m",
            "interfaces.cli.run_wall_case",
            "--out",
            str(out_dir / "wall_report.json"),
            "--pdf-out",
            str(out_dir / "wall_report.pdf"),
            "--has-lateral-fill",
            "--has-waterstop",
            "--norm",
            "ACI_BASE",
        ],
        env,
    )
    print("[QA] OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

