from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from interfaces.api.app import app


def test_beam_regression_cases() -> None:
    path = Path("tests/fixtures/beam_cases_regression.json")
    cases = json.loads(path.read_text(encoding="utf-8"))
    client = TestClient(app)
    results: dict[str, dict] = {}
    for c in cases:
        res = client.post("/beam/evaluate", json=c["input"])
        assert res.status_code == 200
        results[c["name"]] = res.json()

    assert results["caso_base_cumple"]["criteria"]["entrada"] == "Cumple"
    assert results["falla_recubrimiento_quimico"]["criteria"]["durabilidad"] == "No cumple"
    assert (
        "Vu > phiVc" in " | ".join(results["falla_cortante"]["design_summary"]["messages"])
        or results["falla_cortante"]["design_summary"]["vu_kn"]
        > results["falla_cortante"]["design_summary"]["phi_vc_kn"]
    )
