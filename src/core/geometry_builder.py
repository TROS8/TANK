from __future__ import annotations

from dataclasses import asdict, dataclass
from math import ceil


@dataclass(frozen=True)
class ConcretePart:
    part_id: str
    kind: str
    dims_m: tuple[float, float, float]
    origin_m: tuple[float, float, float]
    inner_dims_m: tuple[float, float, float] | None = None
    inner_origin_m: tuple[float, float, float] | None = None


@dataclass(frozen=True)
class RebarFamily:
    family_id: str
    mark: str
    element: str
    diameter_mm: int
    spacing_m: float
    run_length_m: float
    bar_length_m: float
    quantity: int


def _qty(run_length_m: float, spacing_m: float) -> int:
    return max(1, ceil(run_length_m / max(spacing_m, 1e-6)) + 1)


def _beam_origin(
    beam_type: str, l_ext: float, b_ext: float, t_wall: float, t_slab: float, h_wall: float, b_in: dict
) -> tuple[float, float, float]:
    span = float(b_in["span_m"])
    b_sec = float(b_in["section_b_m"])
    h_sec = float(b_in["section_h_m"])
    x0 = max(0.0, min((l_ext - span) / 2.0, l_ext - span))
    y0 = max(0.0, min((b_ext - b_sec) / 2.0, b_ext - b_sec))
    # Integrada en el volumen del muro; no desplazada fuera del tanque.
    y0 = max(t_wall * 0.5, min(y0, b_ext - b_sec - t_wall * 0.5))
    if beam_type == "basal":
        z0 = t_slab
    elif beam_type == "intermedia":
        z0 = t_slab + max(0.0, (h_wall - h_sec) * 0.5)
    else:  # coronacion
        z0 = t_slab + max(0.0, h_wall - h_sec)
    return (x0, y0, z0)


def _beam_type_key(raw: object) -> str:
    if hasattr(raw, "value"):
        try:
            return str(getattr(raw, "value")).strip().lower()
        except Exception:
            pass
    s = str(raw).strip().lower()
    if "." in s:
        tail = s.split(".")[-1]
        aliases = {"top": "coronacion", "base": "basal", "mid": "intermedia"}
        return aliases.get(tail, tail)
    aliases = {
        "beamtype.top": "coronacion",
        "beamtype.base": "basal",
        "beamtype.mid": "intermedia",
        "top": "coronacion",
        "base": "basal",
        "mid": "intermedia",
    }
    return aliases.get(s, s)


def build_project_geometry(project_report: dict) -> dict:
    wall = project_report["modules"]["wall"]
    slab = project_report["modules"]["slab"]
    roof = project_report["modules"]["roof"]
    beam = project_report["modules"]["beam"]

    w_in = wall["input_summary"]
    w_d = wall["design_summary"]
    s_in = slab["input_summary"]
    s_d = slab["design_summary"]
    r_in = roof["input_summary"]
    r_d = roof["design_summary"]
    b_in = beam["input_summary"]
    b_d = beam["design_summary"]
    beam_type = _beam_type_key(b_in.get("beam_type", "coronacion"))

    l_int = float(w_in.get("panel_length_m", s_in.get("span_x_m", 6.0)))
    b_int = float(s_in.get("span_y_m", r_in.get("span_y_m", 4.0)))
    h_wall = float(w_in.get("wall_height_m", 4.0))
    h_water_max = max(0.0, min(float(w_in.get("water_height_max_m", h_wall)), h_wall))
    t_wall = float(w_in.get("thickness_m", 0.30))
    t_slab = float(s_in.get("thickness_m", 0.30))
    t_roof = float(r_in.get("thickness_m", 0.20))

    l_ext = l_int + 2.0 * t_wall
    b_ext = b_int + 2.0 * t_wall
    h_tot = h_wall + t_slab + t_roof
    corner_arm = max(0.30, min(0.80, 0.35 * min(l_ext, b_ext)))
    joint_perimeter = 2.0 * (l_int + b_int)
    corner_spacing = float(w_d["horizontal_per_face"]["spacing_m"])
    corner_qty = max(4, _qty(joint_perimeter, corner_spacing))

    beam_origin = _beam_origin(beam_type, l_ext, b_ext, t_wall, t_slab, h_wall, b_in)
    inner_origin = (t_wall, t_wall, t_slab)
    inner_dims = (l_int, b_int, h_wall)
    concrete = [
        ConcretePart(
            "tank_shell",
            "shell",
            (l_ext, b_ext, h_wall),
            (0.0, 0.0, t_slab),
            inner_dims_m=inner_dims,
            inner_origin_m=inner_origin,
        ),
        ConcretePart("wall_south", "wall", (l_ext, t_wall, h_wall), (0.0, 0.0, t_slab)),
        ConcretePart("wall_north", "wall", (l_ext, t_wall, h_wall), (0.0, b_ext - t_wall, t_slab)),
        ConcretePart("wall_west", "wall", (t_wall, b_int, h_wall), (0.0, t_wall, t_slab)),
        ConcretePart("wall_east", "wall", (t_wall, b_int, h_wall), (l_ext - t_wall, t_wall, t_slab)),
        ConcretePart("slab", "slab", (l_ext, b_ext, t_slab), (0.0, 0.0, 0.0)),
        ConcretePart("roof", "roof", (l_ext, b_ext, t_roof), (0.0, 0.0, t_slab + h_wall)),
        ConcretePart(
            "beam",
            "beam",
            (float(b_in["span_m"]), float(b_in["section_b_m"]), float(b_in["section_h_m"])),
            beam_origin,
        ),
    ]
    if h_water_max > 0.0:
        concrete.append(ConcretePart("water", "water", (l_int, b_int, h_water_max), inner_origin))

    marks = {
        "W-V": "M1",
        "W-H": "M2",
        "W-CORNER": "M3",
        "S-X": "L1",
        "S-Y": "L2",
        "R-X": "T1",
        "R-Y": "T2",
        "B-LONG-TOP": "B1",
        "B-LONG-BOT": "B2",
        "B-EST": "B3",
    }

    families = [
        RebarFamily(
            "W-V",
            marks["W-V"],
            "muro",
            int(w_d["vertical_per_face"]["bar_diameter_mm"]),
            float(w_d["vertical_per_face"]["spacing_m"]),
            l_int,
            h_wall,
            _qty(l_int, float(w_d["vertical_per_face"]["spacing_m"])),
        ),
        RebarFamily(
            "W-H",
            marks["W-H"],
            "muro",
            int(w_d["horizontal_per_face"]["bar_diameter_mm"]),
            float(w_d["horizontal_per_face"]["spacing_m"]),
            h_wall,
            l_int,
            _qty(h_wall, float(w_d["horizontal_per_face"]["spacing_m"])),
        ),
        RebarFamily(
            "W-CORNER",
            marks["W-CORNER"],
            "muro",
            max(
                int(w_d["vertical_per_face"]["bar_diameter_mm"]),
                int(w_d["horizontal_per_face"]["bar_diameter_mm"]),
            ),
            corner_spacing,
            joint_perimeter,
            2.0 * corner_arm,
            corner_qty,
        ),
        RebarFamily(
            "S-X",
            marks["S-X"],
            "losa",
            int(s_d["bottom_x"]["diameter_mm"]),
            float(s_d["bottom_x"]["spacing_m"]),
            float(s_in["span_y_m"]),
            float(s_in["span_x_m"]),
            _qty(float(s_in["span_y_m"]), float(s_d["bottom_x"]["spacing_m"])),
        ),
        RebarFamily(
            "S-Y",
            marks["S-Y"],
            "losa",
            int(s_d["bottom_y"]["diameter_mm"]),
            float(s_d["bottom_y"]["spacing_m"]),
            float(s_in["span_x_m"]),
            float(s_in["span_y_m"]),
            _qty(float(s_in["span_x_m"]), float(s_d["bottom_y"]["spacing_m"])),
        ),
        RebarFamily(
            "R-X",
            marks["R-X"],
            "tapa",
            int(r_d["top_x"]["diameter_mm"]),
            float(r_d["top_x"]["spacing_m"]),
            float(r_in["span_y_m"]),
            float(r_in["span_x_m"]),
            _qty(float(r_in["span_y_m"]), float(r_d["top_x"]["spacing_m"])),
        ),
        RebarFamily(
            "R-Y",
            marks["R-Y"],
            "tapa",
            int(r_d["top_y"]["diameter_mm"]),
            float(r_d["top_y"]["spacing_m"]),
            float(r_in["span_x_m"]),
            float(r_in["span_y_m"]),
            _qty(float(r_in["span_x_m"]), float(r_d["top_y"]["spacing_m"])),
        ),
        RebarFamily(
            "B-LONG-TOP",
            marks["B-LONG-TOP"],
            "viga",
            int(b_d["longitudinal_top"]["diameter_mm"]),
            1.0 / max(1, int(b_d["longitudinal_top"]["bars"])),
            float(b_in["span_m"]),
            float(b_in["span_m"]),
            int(b_d["longitudinal_top"]["bars"]),
        ),
        RebarFamily(
            "B-LONG-BOT",
            marks["B-LONG-BOT"],
            "viga",
            int(b_d["longitudinal_bottom"]["diameter_mm"]),
            1.0 / max(1, int(b_d["longitudinal_bottom"]["bars"])),
            float(b_in["span_m"]),
            float(b_in["span_m"]),
            int(b_d["longitudinal_bottom"]["bars"]),
        ),
        RebarFamily(
            "B-EST",
            marks["B-EST"],
            "viga",
            int(b_d["stirrups"]["diameter_mm"]),
            float(b_d["stirrups"]["spacing_m"]),
            float(b_in["span_m"]),
            2.0 * (float(b_in["section_b_m"]) + float(b_in["section_h_m"])),
            _qty(float(b_in["span_m"]), float(b_d["stirrups"]["spacing_m"])),
        ),
    ]

    legend = [
        {
            "tag": f.mark,
            "item_id": f.family_id,
            "desc": f"{f.element} phi{f.diameter_mm}@{(f.spacing_m*100):.0f}cm",
        }
        for f in families
    ]

    dimensions = [
        {"name": "L_int", "value_m": l_int},
        {"name": "B_int", "value_m": b_int},
        {"name": "H", "value_m": h_wall},
        {"name": "e_muro", "value_m": t_wall},
        {"name": "e_losa", "value_m": t_slab},
        {"name": "e_tapa", "value_m": t_roof},
        {"name": "L_ext", "value_m": l_ext},
        {"name": "B_ext", "value_m": b_ext},
        {"name": "H_total", "value_m": h_tot},
        {"name": "H_agua_max", "value_m": h_water_max},
        {"name": "P_junta_muro_losa", "value_m": joint_perimeter},
        {"name": "N_m3_junta", "value_m": float(corner_qty)},
        {"name": "beam_z", "value_m": beam_origin[2]},
        {"name": "beam_type", "value": beam_type},
    ]

    return {
        "concrete": [asdict(c) for c in concrete],
        "rebars": [asdict(f) for f in families],
        "legend": legend,
        "dimensions": dimensions,
        "input_trace": {
            "wall": dict(w_in),
            "slab": dict(s_in),
            "roof": dict(r_in),
            "beam": dict(b_in),
        },
        "covers": {
            "wall_inner_m": float(w_in.get("cover_inner_m", 0.05)),
            "wall_outer_m": float(w_in.get("cover_outer_m", 0.05)),
            "slab_bottom_m": float(s_in.get("cover_bottom_m", 0.05)),
            "slab_top_m": float(s_in.get("cover_top_m", 0.05)),
            "roof_top_m": float(r_in.get("cover_top_m", 0.04)),
            "roof_bottom_m": float(r_in.get("cover_bottom_m", 0.04)),
            "beam_top_m": float(b_in.get("cover_top_m", 0.05)),
            "beam_bottom_m": float(b_in.get("cover_bottom_m", 0.05)),
        },
    }
