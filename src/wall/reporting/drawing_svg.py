from __future__ import annotations

from wall.domain.models import WallInput
from wall.engines.design_engine import WallDesignResult


def _svg_header(width: int, height: int) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">'
    )


def _rebar_label(design: WallDesignResult) -> tuple[str, str]:
    v = design.vertical
    h = design.horizontal
    v_label = f"M1 phi{v.bar_diameter_mm}@{int(round(v.spacing_m * 100))}cm"
    h_label = f"L1 phi{h.bar_diameter_mm}@{int(round(h.spacing_m * 100))}cm"
    return v_label, h_label


def build_wall_drawings_svg(data: WallInput, design: WallDesignResult) -> dict[str, str]:
    return {
        "elevacion": _draw_elevacion_svg(data, design),
        "planta": _draw_planta_svg(data, design),
        "corte": _draw_corte_svg(data, design),
    }


def _draw_elevacion_svg(data: WallInput, design: WallDesignResult) -> str:
    width, height = 980, 420
    x0, y0 = 90, 70
    draw_w = 760
    draw_h = 260
    t_px = max(10, min(40, int(round(data.thickness_m * 70))))
    inner_w = draw_w - 2 * t_px
    inner_h = draw_h - 2 * t_px
    water_h = int(
        round(inner_h * min(1.0, data.water_height_max_m / max(data.wall_height_m, 0.001)))
    )
    water_y = y0 + t_px + (inner_h - water_h)
    m1, l1 = _rebar_label(design)

    return (
        _svg_header(width, height)
        + f"""
<rect width="{width}" height="{height}" fill="#f5f6f8"/>
<rect x="{x0}" y="{y0}" width="{draw_w}" height="{draw_h}" fill="#d7d7d7" stroke="#4b4b4b" stroke-width="2"/>
<rect x="{x0+t_px}" y="{y0+t_px}" width="{inner_w}" height="{inner_h}" fill="#ffffff" stroke="#75808a" stroke-width="1.5"/>
<rect x="{x0+t_px}" y="{water_y}" width="{inner_w}" height="{water_h}" fill="#b8d8ea" stroke="#4a6b7c" stroke-width="1"/>
<text x="{width//2}" y="{water_y+max(20, water_h//2)}" text-anchor="middle" fill="#214356" font-size="28" font-weight="700">WATER</text>
<line x1="{x0}" y1="{y0+draw_h+35}" x2="{x0+draw_w}" y2="{y0+draw_h+35}" stroke="#d03939" stroke-width="1.5"/>
<text x="{width//2}" y="{y0+draw_h+30}" text-anchor="middle" fill="#d03939" font-size="16">L_losa = {data.panel_length_m:.2f} m</text>
<text x="{width//2}" y="{y0+draw_h+56}" text-anchor="middle" fill="#d03939" font-size="16">L_tot = {data.panel_length_m + 2 * data.thickness_m:.2f} m</text>
<line x1="{x0-35}" y1="{y0}" x2="{x0-35}" y2="{y0+draw_h}" stroke="#d03939" stroke-width="1.5"/>
<text x="{x0-48}" y="{y0+draw_h//2}" transform="rotate(-90 {x0-48} {y0+draw_h//2})" fill="#d03939" font-size="16">H = {data.wall_height_m:.2f} m</text>
<text x="{x0+20}" y="{y0+draw_h+18}" fill="#b53a2d" font-size="14">e_muro = {data.thickness_m:.2f} m</text>
<text x="{x0+t_px+20}" y="{y0+24}" fill="#b53a2d" font-size="14">{m1}</text>
<text x="{x0+t_px+20}" y="{y0+draw_h-12}" fill="#b53a2d" font-size="14">{l1}</text>
</svg>
"""
    )


def _draw_planta_svg(data: WallInput, design: WallDesignResult) -> str:
    width, height = 980, 420
    x0, y0 = 120, 90
    draw_w = 700
    draw_h = 180
    t_px = max(10, min(40, int(round(data.thickness_m * 80))))
    inner_w = draw_w - 2 * t_px
    inner_h = draw_h - 2 * t_px
    m1, l1 = _rebar_label(design)

    return (
        _svg_header(width, height)
        + f"""
<rect width="{width}" height="{height}" fill="#f5f6f8"/>
<rect x="{x0}" y="{y0}" width="{draw_w}" height="{draw_h}" fill="#d7d7d7" stroke="#4b4b4b" stroke-width="2"/>
<rect x="{x0+t_px}" y="{y0+t_px}" width="{inner_w}" height="{inner_h}" fill="#b8d8ea" stroke="#75808a" stroke-width="1.5"/>
<text x="{width//2}" y="{y0+draw_h//2+8}" text-anchor="middle" fill="#214356" font-size="24" font-weight="700">PLANTA</text>
<line x1="{x0}" y1="{y0+draw_h+40}" x2="{x0+draw_w}" y2="{y0+draw_h+40}" stroke="#d03939" stroke-width="1.5"/>
<text x="{width//2}" y="{y0+draw_h+34}" text-anchor="middle" fill="#d03939" font-size="16">L_tot = {data.panel_length_m + 2 * data.thickness_m:.2f} m</text>
<line x1="{x0-40}" y1="{y0}" x2="{x0-40}" y2="{y0+draw_h}" stroke="#d03939" stroke-width="1.5"/>
<text x="{x0-54}" y="{y0+draw_h//2}" transform="rotate(-90 {x0-54} {y0+draw_h//2})" fill="#d03939" font-size="16">e_muro = {data.thickness_m:.2f} m</text>
<text x="{x0+t_px+10}" y="{y0+26}" fill="#b53a2d" font-size="14">{m1}</text>
<text x="{x0+t_px+10}" y="{y0+draw_h-10}" fill="#b53a2d" font-size="14">{l1}</text>
</svg>
"""
    )


def _draw_corte_svg(data: WallInput, design: WallDesignResult) -> str:
    width, height = 980, 420
    x0, y0 = 180, 60
    wall_h = 280
    slab_t = max(18, min(50, int(round(data.thickness_m * 120))))
    wall_t = max(16, min(44, int(round(data.thickness_m * 110))))
    water_h = int(
        round(wall_h * min(1.0, data.water_height_max_m / max(data.wall_height_m, 0.001)))
    )
    water_y = y0 + wall_h - water_h
    m1, l1 = _rebar_label(design)

    return (
        _svg_header(width, height)
        + f"""
<rect width="{width}" height="{height}" fill="#f5f6f8"/>
<rect x="{x0}" y="{y0}" width="{wall_t}" height="{wall_h}" fill="#d7d7d7" stroke="#4b4b4b" stroke-width="2"/>
<rect x="{x0+wall_t}" y="{y0+wall_h-slab_t}" width="520" height="{slab_t}" fill="#d7d7d7" stroke="#4b4b4b" stroke-width="2"/>
<rect x="{x0+wall_t}" y="{water_y}" width="500" height="{water_h}" fill="#b8d8ea" stroke="#4a6b7c" stroke-width="1"/>
<text x="{x0+wall_t+250}" y="{water_y+max(20, water_h//2)}" text-anchor="middle" fill="#214356" font-size="24" font-weight="700">CORTE</text>
<line x1="{x0-35}" y1="{y0}" x2="{x0-35}" y2="{y0+wall_h}" stroke="#d03939" stroke-width="1.5"/>
<text x="{x0-48}" y="{y0+wall_h//2}" transform="rotate(-90 {x0-48} {y0+wall_h//2})" fill="#d03939" font-size="16">H = {data.wall_height_m:.2f} m</text>
<line x1="{x0+wall_t+520}" y1="{y0+wall_h-slab_t}" x2="{x0+wall_t+520}" y2="{y0+wall_h}" stroke="#d03939" stroke-width="1.5"/>
<text x="{x0+wall_t+536}" y="{y0+wall_h-2}" transform="rotate(-90 {x0+wall_t+536} {y0+wall_h-2})" fill="#d03939" font-size="16">e_losa = {data.thickness_m:.2f} m</text>
<text x="{x0+8}" y="{y0+20}" fill="#b53a2d" font-size="14">{m1}</text>
<text x="{x0+wall_t+20}" y="{y0+wall_h-slab_t-8}" fill="#b53a2d" font-size="14">{l1}</text>
</svg>
"""
    )
