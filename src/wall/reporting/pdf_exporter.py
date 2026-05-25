from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from wall.reporting.report_builder import WallTechnicalReport


def _line(c: canvas.Canvas, text: str, x: float, y: float, size: int = 10) -> float:
    c.setFont("Helvetica", size)
    c.drawString(x, y, text)
    return y - 5.5 * mm


def export_wall_report_pdf(report: WallTechnicalReport, output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    payload = report.data
    c = canvas.Canvas(str(out), pagesize=A4)
    width, height = A4
    x = 18 * mm
    y = height - 20 * mm

    c.setTitle("Reporte Tecnico de Muro")
    c.setFont("Helvetica-Bold", 14)
    c.drawString(x, y, "Reporte Tecnico - Muro de Tanque")
    y -= 8 * mm
    y = _line(c, f"Fecha: {datetime.now().isoformat(timespec='seconds')}", x, y)
    y = _line(c, f"Estado global: {payload.get('status_global', 'N/A')}", x, y, 11)
    y -= 2 * mm

    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Criterios")
    y -= 6 * mm
    criteria = payload.get("criteria", {})
    for k in ["entrada", "resistencia", "servicio", "durabilidad"]:
        y = _line(c, f"- {k.capitalize()}: {criteria.get(k, 'N/A')}", x, y)

    y -= 2 * mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Demanda Gobernante")
    y -= 6 * mm
    load = payload.get("load_summary", {})
    y = _line(c, f"- Caso M: {load.get('governing_m_case', 'N/A')}", x, y)
    y = _line(c, f"- Caso V: {load.get('governing_v_case', 'N/A')}", x, y)
    y = _line(c, f"- Mmax |kN*m/m|: {load.get('m_max_abs_knm_per_m', 'N/A')}", x, y)
    y = _line(c, f"- Vmax |kN/m|: {load.get('v_max_abs_kn_per_m', 'N/A')}", x, y)

    y -= 2 * mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Armado Adoptado (Por Cara)")
    y -= 6 * mm
    dsum = payload.get("design_summary", {})
    v = dsum.get("vertical_per_face", {})
    h = dsum.get("horizontal_per_face", {})
    y = _line(
        c,
        f"- Vertical: phi {v.get('bar_diameter_mm', 'N/A')} mm @ {v.get('spacing_m', 'N/A')} m",
        x,
        y,
    )
    y = _line(
        c,
        f"- Horizontal: phi {h.get('bar_diameter_mm', 'N/A')} mm @ {h.get('spacing_m', 'N/A')} m",
        x,
        y,
    )
    y = _line(c, f"- Asv req [mm2/m]: {dsum.get('as_vertical_req_mm2_per_m', 'N/A')}", x, y)
    y = _line(c, f"- Ash req [mm2/m]: {dsum.get('as_horizontal_req_mm2_per_m', 'N/A')}", x, y)

    y -= 2 * mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Recomendaciones")
    y -= 6 * mm
    recs = payload.get("recommendations", [])
    if not recs:
        y = _line(c, "- Sin recomendaciones para este caso.", x, y)
    else:
        for rec in recs[:8]:
            y = _line(c, f"- {rec}", x, y)
            if y < 20 * mm:
                c.showPage()
                y = height - 20 * mm

    c.showPage()
    c.save()
    return out
