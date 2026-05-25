from __future__ import annotations

import argparse
from pathlib import Path

from core.norm_catalog import get_norm_preset, list_norm_presets
from wall.checks.durability_check import check_durability
from wall.checks.service_check import check_serviceability
from wall.domain.models import ExposureClass, JointType, NormRules, TopSupport, WallInput, WallType
from wall.engines.design_engine import design_wall_rebar
from wall.engines.load_engine import build_wall_load_envelope
from wall.reporting.pdf_exporter import export_wall_report_pdf
from wall.reporting.report_builder import build_wall_technical_report
from wall.validation.rules import validate_wall_input


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ejecuta un caso de muro y exporta reporte JSON.")
    parser.add_argument(
        "--out", default="wall_report.json", help="Ruta de salida del reporte JSON."
    )
    parser.add_argument("--wall-height", type=float, default=4.0)
    parser.add_argument("--water-max", type=float, default=3.8)
    parser.add_argument("--water-min", type=float, default=0.0)
    parser.add_argument("--panel-length", type=float, default=6.0)
    parser.add_argument("--thickness", type=float, default=0.30)
    parser.add_argument("--fc", type=float, default=28.0, help="f'c en MPa")
    parser.add_argument("--fy", type=float, default=420.0, help="fy en MPa")
    parser.add_argument("--cover-inner", type=float, default=0.05)
    parser.add_argument("--cover-outer", type=float, default=0.05)
    parser.add_argument("--ext-gwt", type=float, default=1.0, help="Nivel freatico exterior (m)")
    parser.add_argument("--surcharge", type=float, default=0.0, help="Sobrecarga lateral (kPa)")
    parser.add_argument("--has-lateral-fill", action="store_true")
    parser.add_argument("--has-waterstop", action="store_true")
    parser.add_argument(
        "--joint-type", choices=["construccion", "expansion"], default="construccion"
    )
    parser.add_argument(
        "--top-support", choices=["libre", "articulado", "empotrado"], default="libre"
    )
    parser.add_argument("--exposure", choices=["normal", "sulfatos", "quimica"], default="normal")
    parser.add_argument("--norm", choices=list_norm_presets(), default="ACI_BASE")
    parser.add_argument("--pdf-out", default="", help="Ruta opcional para exportar PDF tecnico.")
    return parser.parse_args()


def _build_input(args: argparse.Namespace) -> WallInput:
    norm: NormRules = get_norm_preset(args.norm)
    return WallInput(
        wall_type=WallType.LONGITUDINAL,
        wall_height_m=args.wall_height,
        water_height_max_m=args.water_max,
        water_height_min_m=args.water_min,
        panel_length_m=args.panel_length,
        thickness_m=args.thickness,
        top_support=TopSupport(args.top_support),
        f_c_mpa=args.fc,
        fy_mpa=args.fy,
        cover_inner_m=args.cover_inner,
        cover_outer_m=args.cover_outer,
        has_lateral_fill=args.has_lateral_fill,
        has_surcharge=args.surcharge > 0.0,
        surcharge_kpa=args.surcharge,
        ext_groundwater_height_m=args.ext_gwt,
        joint_spacing_m=min(4.0, args.panel_length),
        joint_type=JointType(args.joint_type),
        has_waterstop=args.has_waterstop,
        exposure=ExposureClass(args.exposure),
        norm=norm,
    )


def main() -> int:
    args = _parse_args()
    data = _build_input(args)

    validation = validate_wall_input(data)
    envelope = build_wall_load_envelope(data)
    design = design_wall_rebar(data, envelope)
    service = check_serviceability(data, design)
    durability = check_durability(data, design)

    report = build_wall_technical_report(data, validation, envelope, design, service, durability)
    output_path = Path(args.out)
    output_path.write_text(report.to_json(), encoding="utf-8")
    if args.pdf_out:
        pdf_path = export_wall_report_pdf(report, args.pdf_out)
        print(f"PDF generado: {pdf_path.resolve()}")

    print(f"Reporte generado: {output_path.resolve()}")
    print(f"Estado global: {report.data['status_global']}")
    print(f"Entrada: {report.data['criteria']['entrada']}")
    print(f"Resistencia: {report.data['criteria']['resistencia']}")
    print(f"Servicio: {report.data['criteria']['servicio']}")
    print(f"Durabilidad: {report.data['criteria']['durabilidad']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
