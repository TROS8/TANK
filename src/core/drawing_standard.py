from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ExecutiveSheetSpec:
    width_mm: float = 420.0
    height_mm: float = 297.0
    viewport_x_mm: float = 24.0
    viewport_y_mm: float = 36.0
    viewport_w_mm: float = 286.0
    viewport_h_mm: float = 222.0
    legend_x_mm: float = 318.0
    legend_y_mm: float = 247.0


@dataclass(frozen=True)
class ExecutiveHatchSpec:
    wall_ring_pattern: str = "ANSI31"
    wall_ring_scale: float = 7.5
    section_pattern: str = "ANSI32"
    section_scale: float = 8.0


@dataclass(frozen=True)
class ExecutiveRebarSpec:
    section_max_bars_per_family: int = 2
    section_keep_families: tuple[str, ...] = (
        "W-V",
        "W-H",
        "S-X",
        "S-Y",
        "R-X",
        "R-Y",
        "B-LONG-TOP",
        "B-LONG-BOT",
    )
    section_symbolic: bool = True


@dataclass(frozen=True)
class ExecutiveRenderSpec:
    color_policy: str = "COLOR"
    lineweight_scaling: float = 1.1
    min_lineweight: float = 0.12
    min_stroke_width: float = 0.18
    max_stroke_width: float = 0.65
    fixed_stroke_width: float = 0.26
    output_coordinate_space: int = 280000


@dataclass(frozen=True)
class ExecutiveDrawingStandard:
    code: str = "RC-EXEC-2026.05"
    profile: str = "executive_v1_presentable"
    description: str = "Plano ejecutivo 2D para tanque RC rectangular"
    sheet: ExecutiveSheetSpec = ExecutiveSheetSpec()
    hatch: ExecutiveHatchSpec = ExecutiveHatchSpec()
    rebar: ExecutiveRebarSpec = ExecutiveRebarSpec()
    render: ExecutiveRenderSpec = ExecutiveRenderSpec()

    def as_dict(self) -> dict:
        return asdict(self)


_STANDARD = ExecutiveDrawingStandard()


def get_executive_standard() -> ExecutiveDrawingStandard:
    return _STANDARD
