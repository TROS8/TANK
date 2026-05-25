from pathlib import Path
import json
import os
import subprocess
import sys


def test_cli_generates_report_file(tmp_path: Path) -> None:
    out = tmp_path / "report.json"
    cmd = [
        sys.executable,
        "-m",
        "interfaces.cli.run_wall_case",
        "--out",
        str(out),
        "--has-lateral-fill",
        "--has-waterstop",
    ]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path.cwd() / "src")
    res = subprocess.run(cmd, check=True, capture_output=True, text=True, env=env)
    assert out.exists()
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert "status_global" in payload
    assert "criteria" in payload
    assert "Reporte generado" in res.stdout


def test_cli_uses_selected_norm_preset(tmp_path: Path) -> None:
    out = tmp_path / "report_norm.json"
    cmd = [
        sys.executable,
        "-m",
        "interfaces.cli.run_wall_case",
        "--out",
        str(out),
        "--has-lateral-fill",
        "--has-waterstop",
        "--norm",
        "ACI_QUIMICO",
    ]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path.cwd() / "src")
    subprocess.run(cmd, check=True, capture_output=True, text=True, env=env)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["input_summary"]["norm"] == "ACI_QUIMICO_v1"


def test_cli_generates_pdf_when_requested(tmp_path: Path) -> None:
    out_json = tmp_path / "report.json"
    out_pdf = tmp_path / "report.pdf"
    cmd = [
        sys.executable,
        "-m",
        "interfaces.cli.run_wall_case",
        "--out",
        str(out_json),
        "--pdf-out",
        str(out_pdf),
        "--has-lateral-fill",
        "--has-waterstop",
    ]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path.cwd() / "src")
    res = subprocess.run(cmd, check=True, capture_output=True, text=True, env=env)
    assert out_pdf.exists()
    assert out_pdf.stat().st_size > 0
    assert "PDF generado" in res.stdout
