from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def _line(c: canvas.Canvas, text: str, x: float, y: float, size: int = 10) -> float:
    c.setFont("Helvetica", size)
    c.drawString(x, y, text)
    return y - 5.5 * mm


def export_project_report_pdf(project_report: dict, output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(out), pagesize=A4)
    w, h = A4
    x = 18 * mm
    y = h - 20 * mm

    c.setTitle("Reporte Tecnico Integrado")
    c.setFont("Helvetica-Bold", 14)
    c.drawString(x, y, "Reporte Tecnico Integrado - Muro + Losa + Tapa + Viga")
    y -= 8 * mm
    y = _line(c, f"Fecha: {datetime.now().isoformat(timespec='seconds')}", x, y)
    y = _line(c, f"Estado global: {project_report.get('status_global', 'N/A')}", x, y, 11)
    y -= 2 * mm

    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Criterios Por Modulo")
    y -= 6 * mm
    for k, v in (project_report.get("criteria") or {}).items():
        y = _line(c, f"- {k.capitalize()}: {v}", x, y)

    y -= 2 * mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Proxy Acero Requerido")
    y -= 6 * mm
    for k, v in (project_report.get("steel_proxy") or {}).items():
        if isinstance(v, (int, float)):
            y = _line(c, f"- {k}: {v:.3f}", x, y)

    sched = project_report.get("schedule") or {}
    totals = sched.get("totals") or {}
    y -= 2 * mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Despiece Consolidado (Totales)")
    y -= 6 * mm
    y = _line(c, f"- Peso total [kg]: {float(totals.get('weight_total_kg', 0.0)):.2f}", x, y)
    by_elem = totals.get("by_element_kg") or {}
    if by_elem:
        y = _line(
            c,
            "- Por elemento: " + " | ".join(f"{k}: {float(v):.2f} kg" for k, v in by_elem.items()),
            x,
            y,
        )
    by_dia = totals.get("by_diameter_kg") or {}
    if by_dia:
        y = _line(
            c,
            "- Por diametro: " + " | ".join(f"{k}: {float(v):.2f} kg" for k, v in by_dia.items()),
            x,
            y,
        )

    interaction = project_report.get("interaction_trace") or {}
    beam_c = interaction.get("beam_coupling") or {}
    supp_c = interaction.get("support_coupling") or {}
    y -= 2 * mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Interaction Trace (M30)")
    y -= 6 * mm
    y = _line(c, f"- Norma acople: {interaction.get('norm_preset', 'N/A')}", x, y)
    y = _line(
        c,
        f"- Apoyo muro: {interaction.get('wall_top_support_initial', 'N/A')} -> "
        f"{interaction.get('wall_top_support_effective', 'N/A')}",
        x,
        y,
    )
    y = _line(
        c,
        f"- Carga viga [kN/m]: in={float(interaction.get('beam_wall_line_load_input', 0.0)):.3f} | "
        f"eff={float(interaction.get('beam_wall_line_load_effective', 0.0)):.3f}",
        x,
        y,
    )
    y = _line(
        c,
        f"- Acople carga: modo={beam_c.get('mode', 'N/A')} | fac_base={float(beam_c.get('beam_type_base_factor', 0.0)):.3f} | "
        f"mult_apoyo={float(beam_c.get('support_load_multiplier', 0.0)):.3f} | fac_eff={float(beam_c.get('effective_factor', 0.0)):.3f}",
        x,
        y,
    )
    y = _line(
        c,
        f"- Rigidez: idx_eff={float(supp_c.get('effective_stiffness_index', 0.0)):.6f} | "
        f"thr_art={float(supp_c.get('threshold_articulado', 0.0)):.6f} | "
        f"thr_emp={float(supp_c.get('threshold_empotrado', 0.0)):.6f}",
        x,
        y,
    )
    y = _line(
        c,
        f"- Acople aplicado: {'Si' if bool(interaction.get('coupling_applied', False)) else 'No'}",
        x,
        y,
    )

    y -= 2 * mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Primeras Familias")
    y -= 6 * mm
    for it in (sched.get("items") or [])[:10]:
        y = _line(
            c,
            f"- {it.get('item_id')} | {it.get('element')} | {it.get('diameter_mm')} mm @ "
            f"{float(it.get('spacing_m', 0.0)):.3f} m | {float(it.get('weight_total_kg', 0.0)):.2f} kg",
            x,
            y,
        )
        if y < 20 * mm:
            c.showPage()
            y = h - 20 * mm

    c.showPage()
    c.save()
    return out
