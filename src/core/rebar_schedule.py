from __future__ import annotations

from dataclasses import asdict, dataclass

from core.constructive_rules import development_length_m, hook_length_m, lap_length_m
from core.geometry_builder import build_project_geometry


@dataclass(frozen=True)
class RebarItem:
    item_id: str
    mark: str
    element: str
    diameter_mm: int
    spacing_m: float
    length_m: float
    quantity: int
    total_length_m: float
    weight_unit_kg_m: float
    weight_total_kg: float
    hook_length_m: float
    lap_length_m: float
    development_length_m: float
    constructive_length_m: float


def _kg_m(d_mm: int) -> float:
    return (d_mm**2) / 162.0


def build_project_schedule_from_geometry(geometry: dict, project_report: dict) -> dict:
    modules = project_report.get("modules", {})
    wall_in = (modules.get("wall") or {}).get("input_summary", {})
    beam_in = (modules.get("beam") or {}).get("input_summary", {})
    slab_in = (modules.get("slab") or {}).get("input_summary", {})
    roof_in = (modules.get("roof") or {}).get("input_summary", {})
    items: list[RebarItem] = []
    for fam in geometry["rebars"]:
        unit = _kg_m(int(fam["diameter_mm"]))
        dia = int(fam["diameter_mm"])
        qty = int(fam["quantity"])
        bar_len = float(fam["bar_length_m"])
        element = str(fam["element"])
        if element == "muro":
            exposure = wall_in.get("exposure")
            norm = wall_in.get("norm")
        elif element == "viga":
            exposure = beam_in.get("exposure")
            norm = beam_in.get("norm")
        elif element == "losa":
            exposure = "normal"
            norm = slab_in.get("norm")
        else:
            exposure = "normal"
            norm = roof_in.get("norm")
        hook = hook_length_m(dia, exposure=exposure, norm=norm)
        lap = lap_length_m(dia, exposure=exposure, norm=norm)
        dev = development_length_m(dia, exposure=exposure, norm=norm)
        # Beam stirrups include two hooks by default; linear bars include one development + one lap as prelim.
        if str(fam["family_id"]) == "B-EST":
            constructive_bar_len = bar_len + 2.0 * hook
        else:
            constructive_bar_len = bar_len + dev + lap
        total_len = constructive_bar_len * qty
        items.append(
            RebarItem(
                item_id=str(fam["family_id"]),
                mark=str(fam.get("mark", fam["family_id"])),
                element=str(fam["element"]),
                diameter_mm=dia,
                spacing_m=float(fam["spacing_m"]),
                length_m=bar_len,
                quantity=qty,
                total_length_m=total_len,
                weight_unit_kg_m=unit,
                weight_total_kg=unit * total_len,
                hook_length_m=hook,
                lap_length_m=lap,
                development_length_m=dev,
                constructive_length_m=constructive_bar_len,
            )
        )

    by_element: dict[str, float] = {}
    by_diameter: dict[str, float] = {}
    total_weight = 0.0
    for it in items:
        total_weight += it.weight_total_kg
        by_element[it.element] = by_element.get(it.element, 0.0) + it.weight_total_kg
        dkey = f"{it.diameter_mm}mm"
        by_diameter[dkey] = by_diameter.get(dkey, 0.0) + it.weight_total_kg

    return {
        "items": [asdict(i) for i in items],
        "totals": {
            "weight_total_kg": total_weight,
            "by_element_kg": by_element,
            "by_diameter_kg": by_diameter,
        },
    }


def build_project_schedule(project_report: dict) -> dict:
    geometry = build_project_geometry(project_report)
    return build_project_schedule_from_geometry(geometry, project_report)
