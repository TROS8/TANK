from __future__ import annotations

from core.drafting_svg import (
    LAYER_AXIS,
    LAYER_BEAM,
    LAYER_CONCRETE,
    LAYER_DIMS,
    LAYER_FRAME,
    LAYER_NOTES,
    LAYER_REBAR,
    LAYER_WATER,
    compose_svg,
    sheet_template,
)
from core.drawing_standard import get_executive_standard


def _get_dim(geometry: dict, name: str, default: float = 0.0) -> float:
    for d in geometry.get("dimensions", []):
        if d.get("name") == name:
            return float(d.get("value_m", default))
    return default


def _find_part(geometry: dict, part_id: str) -> dict | None:
    return next((p for p in geometry.get("concrete", []) if p.get("part_id") == part_id), None)


def _find_rebar_family(geometry: dict, family_id: str) -> dict | None:
    return next((f for f in geometry.get("rebars", []) if str(f.get("family_id")) == family_id), None)


def _legend_for_item(geometry: dict, item_id: str, fallback: str) -> str:
    for e in geometry.get("legend", []):
        if str(e.get("item_id")) == item_id:
            return f"[{e.get('tag', '?')}] {e.get('desc', fallback)}"
    return fallback


def _fit_scale(model_w: float, model_h: float, draw_w: float, draw_h: float) -> float:
    return min(draw_w / max(model_w, 1e-6), draw_h / max(model_h, 1e-6))


def _presentation_scale(model_w: float, model_h: float, draw_w: float, draw_h: float, target_px_per_m: float = 92.0) -> float:
    # Keep a mostly fixed drawing scale so projects with different dimensions
    # do not look artificially identical; only shrink when they do not fit.
    fit = _fit_scale(model_w, model_h, draw_w, draw_h) * 0.985
    return min(target_px_per_m, fit)


def _dim_h(x1: float, x2: float, y: float, label: str) -> str:
    tx = (x1 + x2) * 0.5
    return (
        f'<line x1="{x1:.2f}" y1="{y:.2f}" x2="{x2:.2f}" y2="{y:.2f}" class="dim" marker-start="url(#arrowRed)" marker-end="url(#arrowRed)"/>'
        f'<line x1="{x1:.2f}" y1="{y-6:.2f}" x2="{x1:.2f}" y2="{y+6:.2f}" class="dim"/>'
        f'<line x1="{x2:.2f}" y1="{y-6:.2f}" x2="{x2:.2f}" y2="{y+6:.2f}" class="dim"/>'
        f'<text x="{tx:.2f}" y="{y-8:.2f}" text-anchor="middle" class="dim">{label}</text>'
    )


def _dim_v(y1: float, y2: float, x: float, label: str) -> str:
    ty = (y1 + y2) * 0.5
    return (
        f'<line x1="{x:.2f}" y1="{y1:.2f}" x2="{x:.2f}" y2="{y2:.2f}" class="dim" marker-start="url(#arrowRed)" marker-end="url(#arrowRed)"/>'
        f'<line x1="{x-6:.2f}" y1="{y1:.2f}" x2="{x+6:.2f}" y2="{y1:.2f}" class="dim"/>'
        f'<line x1="{x-6:.2f}" y1="{y2:.2f}" x2="{x+6:.2f}" y2="{y2:.2f}" class="dim"/>'
        f'<text x="{x-9:.2f}" y="{ty:.2f}" text-anchor="middle" class="dim" transform="rotate(-90 {x-9:.2f} {ty:.2f})">{label}</text>'
    )


def _axis(x1: float, y1: float, x2: float, y2: float, label: str, tx: float, ty: float) -> str:
    return (
        f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" class="axis"/>'
        f'<text x="{tx:.2f}" y="{ty:.2f}" class="txt-sm">{label}</text>'
    )


def _points_on_segment(x1: float, y1: float, x2: float, y2: float, n: int, r: float = 1.6) -> str:
    if n <= 0:
        return ""
    pts: list[str] = []
    cap = max(4, min(140, n))
    for i in range(cap + 1):
        t = i / max(1, cap)
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        pts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" class="rebar-dot"/>')
    return "".join(pts)


def _n_from_spacing(length_m: float, spacing_m: float) -> int:
    return max(4, int(round(length_m / max(spacing_m, 1e-6))))


def _wall_double_curtain_dots(
    x_out0: float,
    x_out1: float,
    x_in0: float,
    x_in1: float,
    y_top: float,
    y_bot: float,
    n: int,
    r: float = 1.8,
    curtains: int = 2,
) -> str:
    # Rows per wall face for section views (left and right walls).
    curtains = 2 if int(curtains) >= 2 else 1
    tw_l = max(0.0, x_in0 - x_out0)
    tw_r = max(0.0, x_out1 - x_in1)
    if curtains == 1:
        x_left = [x_out0 + 0.50 * tw_l]
        x_right = [x_in1 + 0.50 * tw_r]
    else:
        x_left = [x_out0 + 0.30 * tw_l, x_out0 + 0.70 * tw_l]
        x_right = [x_in1 + 0.30 * tw_r, x_in1 + 0.70 * tw_r]
    out = ""
    for x in x_left + x_right:
        out += _points_on_segment(x, y_top, x, y_bot, n, r=r)
    return out


def _plan_wall_curtain_dots(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    ix0: float,
    iy0: float,
    ix1: float,
    iy1: float,
    n_l: int,
    n_b: int,
    curtains: int = 2,
    reference_exact: bool = False,
) -> str:
    # Rows of dots parallel to each wall edge; avoids diagonal visual drift.
    curtains = 2 if (reference_exact or int(curtains) >= 2) else 1
    tw = max(0.0, ix0 - x0)
    if reference_exact:
        offs = [max(2.8, tw * 0.28), max(2.8, tw * 0.72)]
    elif curtains == 1:
        offs = [max(2.8, tw * 0.50)]
    else:
        offs = [max(2.8, tw * 0.30), max(2.8, tw * 0.70)]

    # Trim ends so points remain visually inside each wall strip.
    trim = max(2.2, tw * (0.15 if reference_exact else 0.18))
    dot_r = 1.78 if reference_exact else 1.70
    out = ""
    for off in offs:
        out += _points_on_segment(x0 + trim, y0 + off, x1 - trim, y0 + off, n_l, r=dot_r)  # top wall
        out += _points_on_segment(x0 + trim, y1 - off, x1 - trim, y1 - off, n_l, r=dot_r)  # bottom wall
        out += _points_on_segment(x0 + off, y0 + trim, x0 + off, y1 - trim, n_b, r=dot_r)  # left wall
        out += _points_on_segment(x1 - off, y0 + trim, x1 - off, y1 - trim, n_b, r=dot_r)  # right wall
    return out


def _plan_corner_m3_bars(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    ix0: float,
    iy0: float,
    ix1: float,
    iy1: float,
    s: float,
    e_wall_m: float,
    fam_corner: dict | None,
    visible_per_corner: int = 2,
    leg_override_m: float | None = None,
    corner_return_profile: str = "obra",
    reference_exact: bool = False,
) -> str:
    if not fam_corner:
        return ""
    qty = max(1, int(fam_corner.get("quantity", 4)))
    spacing_m = max(0.05, float(fam_corner.get("spacing_m", 0.2)))
    arm_sched_m = max(0.10, float(fam_corner.get("bar_length_m", 0.6)) * 0.5)
    # Explicit user control (1..5) keeps drawing predictable and fully editable.
    n_per_corner = max(1, min(int(visible_per_corner), 5, max(1, qty // 4)))
    if reference_exact:
        n_per_corner = max(3, n_per_corner)
    # Use constructive leg for plan readability; clamp to realistic range.
    arm_m = leg_override_m if (leg_override_m is not None and leg_override_m > 0) else max(0.18, 1.00 * e_wall_m)
    arm_m = max(0.16, min(0.55, arm_m, arm_sched_m))
    profile = str(corner_return_profile or "obra").strip().lower()
    arm_px_nom = max(12.0, min(42.0, arm_m * s))
    if profile == "obra":
        arm_px_nom = min(46.0, arm_px_nom * 1.12)
    if reference_exact:
        arm_px_nom = max(16.0, min(44.0, arm_px_nom))
    parts: list[str] = []
    tw = max(6.0, ix0 - x0)
    clear = max(1.4, min(3.0, 0.08 * tw))
    max_leg = max(8.0, tw - clear * 2.0)
    leg_px = max(8.0, min(arm_px_nom, max_leg))
    fillet = max(1.6, min(4.8, 0.20 * leg_px))
    if n_per_corner <= 1:
        d_values = [clear]
    else:
        span = max(0.0, tw - clear * 2.0 - leg_px)
        step = span / max(1, n_per_corner - 1)
        d_values = [clear + i * step for i in range(n_per_corner)]

    # For tank wall-slab joint representation in plan, show M3 only at bottom nodes.
    corners = (
        (ix1, iy1, +1.0, +1.0),  # bottom-right
        (ix0, iy1, -1.0, +1.0),  # bottom-left
    )
    for cx, cy, sx, sy in corners:
        for d in d_values:
            p0x = cx + sx * (d + leg_px)
            p0y = cy + sy * d
            p1x = cx + sx * (d + fillet)
            p1y = cy + sy * d
            pkx = cx + sx * d
            pky = cy + sy * d
            p2x = cx + sx * d
            p2y = cy + sy * (d + fillet)
            p3x = cx + sx * d
            p3y = cy + sy * (d + leg_px)
            parts.append(
                f'<path d="M {p0x:.2f},{p0y:.2f} L {p1x:.2f},{p1y:.2f} Q {pkx:.2f},{pky:.2f} {p2x:.2f},{p2y:.2f} L {p3x:.2f},{p3y:.2f}" class="joint-link corner-main"/>'
            )
            # For "obra" profile, show paired constructive bar from medium density.
            # For "conservador", keep pairing only at high densities.
            add_pair = reference_exact or (profile == "obra" and n_per_corner >= 2) or (profile != "obra" and n_per_corner >= 4)
            if add_pair:
                pair_gap = max(0.8, min(1.7, spacing_m * s * 0.42))
                d2 = min(d + pair_gap, tw - clear - fillet)
                q0x = cx + sx * (d2 + leg_px * 0.84)
                q0y = cy + sy * d2
                q1x = cx + sx * (d2 + fillet * 0.88)
                q1y = cy + sy * d2
                qkx = cx + sx * d2
                qky = cy + sy * d2
                q2x = cx + sx * d2
                q2y = cy + sy * (d2 + fillet * 0.88)
                q3x = cx + sx * d2
                q3y = cy + sy * (d2 + leg_px * 0.84)
                parts.append(
                    f'<path d="M {q0x:.2f},{q0y:.2f} L {q1x:.2f},{q1y:.2f} Q {qkx:.2f},{qky:.2f} {q2x:.2f},{q2y:.2f} L {q3x:.2f},{q3y:.2f}" class="joint-link corner-main"/>'
                )
            # Dot marker of constructive node per visible bar.
            dot_r = 1.30 if reference_exact else (1.20 if profile == "obra" else 1.00)
            parts.append(f'<circle cx="{pkx:.2f}" cy="{pky:.2f}" r="{dot_r:.2f}" class="rebar-dot"/>')
    return "".join(parts)


def _plan_perimeter_joint_paths(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    ix0: float,
    iy0: float,
    ix1: float,
    iy1: float,
    curtains: int,
    spacing_m: float | None = None,
    corner_return_profile: str = "obra",
    reference_exact: bool = False,
) -> str:
    # Constructive traces around full wall perimeter (top, bottom, and both sides).
    tw = max(6.0, ix0 - x0)
    profile = str(corner_return_profile or "obra").strip().lower()
    n_paths = 2 if (reference_exact or int(curtains) >= 2) else 1
    if n_paths == 1:
        rels = [0.50]
    else:
        # Keep traces aligned with wall curtain rows so orange lines and dots read as one system.
        rels = [0.28, 0.72] if (reference_exact or profile == "obra") else [0.30, 0.70]
        if (reference_exact or profile == "obra") and spacing_m is not None and spacing_m <= 0.12:
            rels.append(0.50)
    parts: list[str] = []
    for rel in rels:
        off = max(1.4, min(tw - 1.4, tw * rel))
        xa = x0 + off
        ya = y0 + off
        xb = x1 - off
        yb = y1 - off
        if xb - xa <= 10.0 or yb - ya <= 10.0:
            continue
        rr = max(2.0, min(4.4 if (reference_exact or profile == "obra") else 3.4, off * (0.16 if (reference_exact or profile == "obra") else 0.12)))
        parts.append(
            f'<path d="M {xa+rr:.2f},{ya:.2f} L {xb-rr:.2f},{ya:.2f} '
            f'Q {xb:.2f},{ya:.2f} {xb:.2f},{ya+rr:.2f} '
            f'L {xb:.2f},{yb-rr:.2f} Q {xb:.2f},{yb:.2f} {xb-rr:.2f},{yb:.2f} '
            f'L {xa+rr:.2f},{yb:.2f} Q {xa:.2f},{yb:.2f} {xa:.2f},{yb-rr:.2f} '
            f'L {xa:.2f},{ya+rr:.2f} Q {xa:.2f},{ya:.2f} {xa+rr:.2f},{ya:.2f}" class="corner-perim"/>'
        )
        if reference_exact or profile == "obra":
            hk = max(6.0, min(14.0, off * 0.45))
            parts.append(
                f'<path d="M {xb-rr:.2f},{yb:.2f} L {xb-rr-hk:.2f},{yb:.2f} M {xb:.2f},{yb-rr:.2f} L {xb:.2f},{yb-rr-hk:.2f} '
                f'M {xa+rr:.2f},{yb:.2f} L {xa+rr+hk:.2f},{yb:.2f} M {xa:.2f},{yb-rr:.2f} L {xa:.2f},{yb-rr-hk:.2f}" class="corner-perim"/>'
            )
    return "".join(parts)


def _plan_bottom_corner_node_symbols(
    ix0: float,
    iy1: float,
    ix1: float,
    e_wall_s: float,
    has_ws: bool,
    corner_return_profile: str = "obra",
    reference_exact: bool = False,
) -> str:
    # Constructive corner node marks at wall-slab joint (bottom corners), like technical reference.
    if not reference_exact and str(corner_return_profile or "obra").strip().lower() != "obra":
        return ""
    ch = max(11.0, min(24.0, e_wall_s * 1.05))
    tw = max(8.0, e_wall_s)
    run = max(9.0, min(20.0, ch * 0.72))
    parts: list[str] = []
    for sx, x_ref in ((1.0, ix0), (-1.0, ix1)):
        # Two L-bars in the node.
        for off in (3.0, 7.0):
            x0 = x_ref + sx * off
            xh = x_ref + sx * (off + run)
            y0 = iy1 - 1.2
            yv = iy1 - (off + run)
            parts.append(
                f'<path d="M {xh:.2f},{y0:.2f} L {x0 + sx*2.0:.2f},{y0:.2f} Q {x0:.2f},{y0:.2f} {x0:.2f},{y0-2.0:.2f} L {x0:.2f},{yv:.2f}" class="joint-link corner-main"/>'
            )
        # Waterstop symbol near interface.
        if has_ws:
            wsx = x_ref - sx * max(7.0, min(11.0, tw * 0.36))
            for j in range(4):
                parts.append(f'<circle cx="{wsx:.2f}" cy="{(iy1-3.0-j*3.2):.2f}" r="1.55" class="rebar-dot"/>')
            parts.append(
                f'<polyline points="{wsx-2.6*sx:.2f},{iy1-15.0:.2f} {wsx+2.6*sx:.2f},{iy1-11.8:.2f} {wsx-2.6*sx:.2f},{iy1-8.6:.2f} {wsx+2.6*sx:.2f},{iy1-5.4:.2f}" class="joint-link" style="stroke:#111827;stroke-width:1.0;"/>'
            )
    return "".join(parts)


def _plan_reference_exact_corner_glyphs(
    ix0: float,
    iy0: float,
    ix1: float,
    iy1: float,
    e_wall_s: float,
    has_ws: bool,
) -> str:
    # High-clarity corner symbols anchored to actual perimeter row intersections.
    tw = max(10.0, e_wall_s)
    offs = [tw * 0.72, tw * 0.28]  # same families as perimeter rows (inner and outer)
    leg1 = max(10.0, min(20.0, tw * 0.52))
    leg2 = max(7.0, min(15.0, tw * 0.36))
    r1 = max(1.8, min(3.8, leg1 * 0.20))
    r2 = max(1.6, min(3.2, leg2 * 0.22))
    parts: list[str] = []
    for sx, x_ref in ((1.0, ix0), (-1.0, ix1)):
        # Build two connected node symbols, one per perimeter row.
        for off in offs:
            x_ref_i = x_ref - sx * (tw - off)
            y_ref_i = iy1 + (tw - off)
            for leg, rr in ((leg1, r1), (leg2, r2)):
                p1x = x_ref_i + sx * leg
                p1y = y_ref_i
                p2x = x_ref_i + sx * rr
                p2y = y_ref_i
                p3x = x_ref_i
                p3y = y_ref_i - rr
                p4x = x_ref_i
                p4y = y_ref_i - leg
                parts.append(
                    f'<path d="M {p1x:.2f},{p1y:.2f} L {p2x:.2f},{p2y:.2f} Q {x_ref_i:.2f},{y_ref_i:.2f} {p3x:.2f},{p3y:.2f} L {p4x:.2f},{p4y:.2f}" class="joint-link corner-main"/>'
                )
            for dx in (2.8, 5.8):
                xv = x_ref_i + sx * dx
                parts.append(
                    f'<line x1="{xv:.2f}" y1="{(y_ref_i-1.6):.2f}" x2="{xv:.2f}" y2="{(y_ref_i-leg1+1.8):.2f}" class="corner-main"/>'
                )
        # Waterstop sign close to corner, between inner and outer row symbols.
        if has_ws:
            wsx = x_ref - sx * max(6.0, min(9.0, tw * 0.31))
            wsy = iy1 + tw * 0.46
            for j in range(4):
                parts.append(f'<circle cx="{wsx:.2f}" cy="{(wsy-1.0-j*3.0):.2f}" r="1.55" class="rebar-dot"/>')
            parts.append(
                f'<polyline points="{wsx-2.4*sx:.2f},{wsy-12.0:.2f} {wsx+2.4*sx:.2f},{wsy-9.0:.2f} {wsx-2.4*sx:.2f},{wsy-6.0:.2f} {wsx+2.4*sx:.2f},{wsy-3.0:.2f}" class="joint-link" style="stroke:#111827;stroke-width:1.0;"/>'
            )
    return "".join(parts)


def _rebar_xyz(rb: dict) -> list[tuple[float, float, float]]:
    src = rb.get("polyline") or [rb.get("start"), rb.get("end")]
    out: list[tuple[float, float, float]] = []
    for p in src:
        if not p or len(p) < 3:
            continue
        out.append((float(p[0]), float(p[1]), float(p[2])))
    return out


def _draw3d_rebars_svg(
    draw3d_rebars: list[dict],
    view: str,
    map_xy,
) -> str:
    if not draw3d_rebars:
        return ""
    allowed = {
        "plan": {"W-H", "W-CORNER", "S-X", "S-Y", "R-X", "R-Y", "B-LONG-TOP", "B-LONG-BOT", "B-EST"},
        "corte_l": {"W-V", "W-H", "W-CORNER", "S-X", "R-X", "B-LONG-TOP", "B-LONG-BOT", "B-EST"},
        "corte_b": {"W-V", "W-H", "W-CORNER", "S-Y", "R-Y", "B-LONG-TOP", "B-LONG-BOT", "B-EST"},
    }.get(view, set())
    parts: list[str] = []
    for rb in draw3d_rebars:
        fam = str(rb.get("family", rb.get("item_id", "")))
        if fam not in allowed:
            continue
        pts3 = _rebar_xyz(rb)
        if len(pts3) < 2:
            continue
        pts2: list[tuple[float, float]] = []
        for x, y, z in pts3:
            if view == "plan":
                pts2.append(map_xy(x, y, z))
            elif view == "corte_l":
                pts2.append(map_xy(x, y, z))
            else:
                pts2.append(map_xy(x, y, z))
        if len(pts2) < 2:
            continue
        ptxt = " ".join(f"{px:.2f},{py:.2f}" for px, py in pts2)
        if fam == "W-CORNER":
            parts.append(f'<polyline points="{ptxt}" class="joint-link" style="stroke:#b91c1c;stroke-width:1.55;"/>')
        else:
            parts.append(f'<polyline points="{ptxt}" class="joint-link"/>')
    return "".join(parts)


def _draw3d_m3_plan_svg(draw3d_rebars: list[dict], map_plan) -> str:
    groups: dict[str, list[tuple[float, str]]] = {"LT": [], "RT": [], "RB": [], "LB": []}
    mids: list[tuple[float, float]] = []
    bars: list[tuple[tuple[float, float], str]] = []
    for rb in draw3d_rebars:
        fam = str(rb.get("family", rb.get("item_id", "")))
        if fam != "W-CORNER":
            continue
        pts3 = _rebar_xyz(rb)
        if len(pts3) < 2:
            continue
        pts2 = [map_plan(x, y, z) for x, y, z in pts3]
        if len(pts2) < 2:
            continue
        mid = pts2[1] if len(pts2) >= 3 else pts2[0]
        mids.append(mid)
        ptxt = " ".join(f"{px:.2f},{py:.2f}" for px, py in pts2)
        bars.append((mid, ptxt))
    if not bars:
        return ""
    cx = sum(p[0] for p in mids) / max(1, len(mids))
    cy = sum(p[1] for p in mids) / max(1, len(mids))
    for (mx, my), ptxt in bars:
        key = ("L" if mx < cx else "R") + ("T" if my < cy else "B")
        dist = (mx - cx) ** 2 + (my - cy) ** 2
        groups[key].append((dist, ptxt))
    parts: list[str] = []
    for key in ("LT", "RT", "RB", "LB"):
        arr = sorted(groups[key], key=lambda t: t[0], reverse=True)
        for _dist, ptxt in arr[:2]:
            parts.append(f'<polyline points="{ptxt}" class="joint-link corner-main"/>')
    return "".join(parts)


def _draw3d_m3_cut_svg(draw3d_rebars: list[dict], map_cut, z_limit_m: float) -> str:
    left: list[tuple[float, str]] = []
    right: list[tuple[float, str]] = []
    mids: list[float] = []
    bars: list[tuple[float, str]] = []
    for rb in draw3d_rebars:
        fam = str(rb.get("family", rb.get("item_id", "")))
        if fam != "W-CORNER":
            continue
        pts3 = _rebar_xyz(rb)
        if len(pts3) < 2:
            continue
        # Keep corner bars close to wall-slab joint for readable section callouts.
        if min(p[2] for p in pts3) > z_limit_m:
            continue
        pts2 = [map_cut(x, y, z) for x, y, z in pts3]
        if len(pts2) < 2:
            continue
        mx = pts2[1][0] if len(pts2) >= 3 else pts2[0][0]
        mids.append(mx)
        ptxt = " ".join(f"{px:.2f},{py:.2f}" for px, py in pts2)
        bars.append((mx, ptxt))
    if not bars:
        return ""
    cx = sum(mids) / max(1, len(mids))
    for mx, ptxt in bars:
        side = left if mx < cx else right
        side.append((abs(mx - cx), ptxt))
    parts: list[str] = []
    for side in (left, right):
        for _dx, ptxt in sorted(side, key=lambda t: t[0], reverse=True)[:3]:
            parts.append(f'<polyline points="{ptxt}" class="joint-link corner-main"/>')
    return "".join(parts)


def _corner_joint_symbols(ix0: float, ix1: float, y_slab_top: float, ch: float, has_ws: bool) -> str:
    m3_run = max(14.0, min(34.0, ch * 1.05))
    parts: list[str] = []
    for x_dir, x_ref in ((1.0, ix0), (-1.0, ix1)):
        # Two representative constructive L-bars at each corner (preview).
        for off in (4.0, 10.0, 16.0):
            x0 = x_ref + x_dir * off
            xk = x_ref + x_dir * 2.5
            xh = x_ref + x_dir * (m3_run - 1.5)
            y0 = y_slab_top - 1.4
            yk = y_slab_top - 7.0
            yv = y_slab_top - (m3_run - 2.0)
            parts.append(
                f'<path d="M {xh:.2f},{y0:.2f} L {xk:.2f},{y0:.2f} Q {x_ref + x_dir*1.1:.2f},{y0:.2f} {x_ref + x_dir*1.1:.2f},{yk:.2f} L {x_ref + x_dir*1.1:.2f},{yv:.2f}" '
                'class="joint-link corner-main"/>'
            )
        # Waterstop symbol near the wall-slab interface.
        if has_ws:
            wsx = x_ref - x_dir * 12.0
            for j in range(4):
                parts.append(f'<circle cx="{wsx:.2f}" cy="{(y_slab_top-4.0-j*4.0):.2f}" r="1.7" class="rebar-dot"/>')
            parts.append(
                f'<polyline points="{wsx-3*x_dir:.2f},{y_slab_top-18.0:.2f} {wsx+3*x_dir:.2f},{y_slab_top-14.0:.2f} {wsx-3*x_dir:.2f},{y_slab_top-10.0:.2f} {wsx+3*x_dir:.2f},{y_slab_top-6.0:.2f}" class="joint-link" style="stroke:#111827;stroke-width:1.0;"/>'
            )
    return "".join(parts)


def _detail_corner_box(
    x: float,
    y: float,
    label: str,
    subtitle: str = "",
    flip_x: int = 1,
    waterstop_width_cm: int = 20,
    has_waterstop: bool = True,
    curtains: int = 2,
) -> str:
    sc = 0.92
    w = 138.0 * sc
    h = 92.0 * sc
    sx = 1.0 if flip_x >= 0 else -1.0
    x_left = x if sx > 0 else x - w
    x_box = x_left + 8.0 * sc
    y_box = y + 28.0 * sc
    w_box = w - 16.0 * sc
    h_box = h - 36.0 * sc
    wall_w = max(16.0 * sc, min(26.0 * sc, w_box * 0.30))
    slab_h = max(14.0 * sc, min(24.0 * sc, h_box * 0.30))
    c_u = wall_w
    c_v = h_box - slab_h
    cart = max(7.0 * sc, min(14.0 * sc, min(wall_w, slab_h) * 0.92))

    def mx(u: float) -> float:
        return (x_box + u) if sx > 0 else (x_box + w_box - u)

    def pt(u: float, v: float) -> str:
        return f"{mx(u):.2f},{(y_box + v):.2f}"

    ws_text = f"WS {waterstop_width_cm}cm" if has_waterstop and waterstop_width_cm > 0 else "SIN WS"
    parts: list[str] = [
        f'<rect x="{x_left:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" class="note-box"/>',
        f'<text x="{x_left+(8.0*sc):.2f}" y="{y+(14.0*sc):.2f}" class="txt-sm" style="font-weight:700;">{label}</text>',
    ]
    if subtitle:
        parts.append(f'<text x="{x_left+(8.0*sc):.2f}" y="{y+(24.0*sc):.2f}" class="txt-sm">{subtitle}</text>')

    parts.extend(
        [
            f'<rect x="{x_box:.2f}" y="{y_box:.2f}" width="{w_box:.2f}" height="{h_box:.2f}" class="detail-hatch"/>',
            f'<rect x="{(mx(wall_w) if sx < 0 else x_box):.2f}" y="{y_box:.2f}" width="{wall_w:.2f}" height="{h_box:.2f}" class="wall-hatch"/>',
            f'<rect x="{x_box:.2f}" y="{(y_box+c_v):.2f}" width="{w_box:.2f}" height="{slab_h:.2f}" class="wall-hatch"/>',
            f'<line x1="{mx(c_u):.2f}" y1="{y_box:.2f}" x2="{mx(c_u):.2f}" y2="{(y_box+h_box):.2f}" class="frame"/>',
            f'<line x1="{mx(0.0):.2f}" y1="{(y_box+c_v):.2f}" x2="{mx(w_box):.2f}" y2="{(y_box+c_v):.2f}" class="frame"/>',
            f'<path d="M {pt(c_u, c_v)} L {pt(c_u + cart, c_v)} L {pt(c_u, c_v - cart)} Z" class="corner-cartela"/>',
        ]
    )

    # M3 constructive bars (L-shape) around the corner node.
    for off in (1.7 * sc, 5.6 * sc):
        p0 = pt(c_u + 19.0 * sc + off, c_v + off)
        p1 = pt(c_u + 4.5 * sc + off, c_v + off)
        p2 = pt(c_u + off, c_v + 0.3 * sc + off)
        p3 = pt(c_u + off, c_v - 15.0 * sc - off)
        parts.append(f'<path d="M {p0} L {p1} Q {p2} {p3}" class="joint-link corner-main"/>')

    # Rebar dots for wall/slab curtains in the detail.
    cur = 2 if int(curtains) >= 2 else 1
    cols = [wall_w * 0.55] if cur == 1 else [wall_w * 0.33, wall_w * 0.74]
    for u in cols:
        parts.append(_points_on_segment(mx(u), y_box + 4.0 * sc, mx(u), y_box + h_box - 4.0 * sc, 5, r=1.05))
    rows = [c_v + slab_h * 0.54] if cur == 1 else [c_v + slab_h * 0.33, c_v + slab_h * 0.74]
    for v in rows:
        parts.append(_points_on_segment(mx(4.0 * sc), y_box + v, mx(w_box - 4.0 * sc), y_box + v, 8, r=1.05))

    # Waterstop marker at muro-losa interface.
    if has_waterstop:
        ws_u = c_u - 3.0 * sc
        for j in range(4):
            parts.append(f'<circle cx="{mx(ws_u):.2f}" cy="{(y_box + c_v - 11.0*sc + j*3.0*sc):.2f}" r="{1.25*sc:.2f}" class="rebar-dot"/>')
        parts.append(
            f'<polyline points="{pt(ws_u-3.0*sc, c_v-13.0*sc)} {pt(ws_u+3.0*sc, c_v-10.0*sc)} {pt(ws_u-3.0*sc, c_v-7.0*sc)} {pt(ws_u+3.0*sc, c_v-4.0*sc)}" class="joint-link" style="stroke:#111827;stroke-width:1.0;"/>'
        )

    parts.extend(
        [
            f'<text x="{x_left+w-(56.0*sc):.2f}" y="{y+h-(20.0*sc):.2f}" class="txt-sm">{ws_text}</text>',
            f'<text x="{x_left+(10.0*sc):.2f}" y="{y+h-(8.0*sc):.2f}" class="txt-sm">cortinas + M3 + cartela</text>',
        ]
    )
    return "".join(parts)


def _legend(
    geometry: dict, x: float, y: float, n: int = 12, include_roof: bool = True, include_beam: bool = True
) -> str:
    groups = {"M": "MURO", "L": "LOSA"}
    if include_beam:
        groups["B"] = "VIGA"
    if include_roof:
        groups["T"] = "TAPA"
    rows: list[tuple[str, str]] = []
    for pfx, gname in groups.items():
        rows.append(("header", gname))
        for item in geometry.get("legend", []):
            tag = str(item.get("tag", "?"))
            if tag.startswith(pfx):
                rows.append(("item", f"[{tag}] {str(item.get('desc', '-'))}"))
    rows = rows[: max(4, n + 4)]
    box_h = 34 + 16 * len(rows)
    parts: list[str] = [
        f'<rect x="{x-10:.2f}" y="{y-22:.2f}" width="286" height="{box_h:.2f}" class="panel"/>',
        f'<text x="{x:.2f}" y="{y-6:.2f}" class="txt">LEYENDA ACERO</text>',
    ]
    yy = y + 10
    for kind, txt in rows:
        if kind == "header":
            parts.append(f'<text x="{x:.2f}" y="{yy:.2f}" class="txt-sm" style="font-weight:700;">{txt}</text>')
            yy += 15
        else:
            parts.append(f'<text x="{x+8:.2f}" y="{yy:.2f}" class="call">{txt}</text>')
            yy += 15
    return "".join(parts)


def _fmt_bool(v: object) -> str:
    return "SI" if bool(v) else "NO"


def _wall_joint_meta(geometry: dict) -> tuple[str, bool, int, str]:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    wall = req_t.get("wall", {}) if isinstance(req_t, dict) and req_t.get("wall") else (t.get("wall", {}) if isinstance(t, dict) else {})
    jt_raw = str(wall.get("joint_type", "construccion")).strip().lower()
    has_ws = bool(wall.get("has_waterstop", True))
    ws_cm = int(round(float(wall.get("waterstop_width_cm", 20.0)))) if has_ws else 0
    jt_lbl = "Junta de expansion" if jt_raw == "expansion" else "Junta de construccion"
    ws_lbl = f"WS {ws_cm}cm" if has_ws and ws_cm > 0 else "sin WS"
    return jt_lbl, has_ws, ws_cm, ws_lbl


def _wall_draw_options(geometry: dict) -> tuple[int, float | None, str, str]:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    wall = req_t.get("wall", {}) if isinstance(req_t, dict) and req_t.get("wall") else (t.get("wall", {}) if isinstance(t, dict) else {})
    curtains = int(wall.get("draw_wall_curtains_2d", 2))
    curtains = 2 if curtains >= 2 else 1
    spacing = wall.get("draw_wall_point_spacing_m", None)
    try:
        spacing_m = float(spacing) if spacing is not None else None
    except (TypeError, ValueError):
        spacing_m = None
    if spacing_m is not None and spacing_m <= 0:
        spacing_m = None
    profile = str(wall.get("draw_corner_return_profile", "obra")).strip().lower()
    if profile not in {"obra", "conservador"}:
        profile = "obra"
    mode = str(wall.get("draw_reference_mode", "referencia_exacta")).strip().lower()
    if mode not in {"referencia_exacta", "normal"}:
        mode = "referencia_exacta"
    return curtains, spacing_m, profile, mode


def _corner_m3_draw_options(geometry: dict) -> tuple[int, float | None]:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    wall = req_t.get("wall", {}) if isinstance(req_t, dict) and req_t.get("wall") else (t.get("wall", {}) if isinstance(t, dict) else {})
    n = int(wall.get("draw_corner_m3_visible_per_corner", 3))
    n = max(1, min(5, n))
    raw_leg = wall.get("draw_corner_m3_leg_m", None)
    try:
        leg_m = float(raw_leg) if raw_leg is not None else None
    except (TypeError, ValueError):
        leg_m = None
    if leg_m is not None and leg_m <= 0:
        leg_m = None
    return n, leg_m


def _show_roof_in_drawings(geometry: dict) -> bool:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    roof = req_t.get("roof", {}) if isinstance(req_t, dict) and req_t.get("roof") else (t.get("roof", {}) if isinstance(t, dict) else {})
    for k in ("show_roof_on_drawings", "show_roof", "mostrar_tapa"):
        if k in roof:
            return bool(roof.get(k))
    return True


def _show_beam_in_drawings(geometry: dict) -> bool:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    beam = req_t.get("beam", {}) if isinstance(req_t, dict) and req_t.get("beam") else (t.get("beam", {}) if isinstance(t, dict) else {})
    for k in ("show_beam_on_drawings", "show_beam", "mostrar_viga"):
        if k in beam:
            return bool(beam.get(k))
    return True


def _traceability_panel(geometry: dict, x: float, y: float, w: float = 500.0) -> str:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    wall = req_t.get("wall", {}) if isinstance(req_t, dict) and req_t.get("wall") else (t.get("wall", {}) if isinstance(t, dict) else {})
    slab = req_t.get("slab", {}) if isinstance(req_t, dict) and req_t.get("slab") else (t.get("slab", {}) if isinstance(t, dict) else {})
    roof = req_t.get("roof", {}) if isinstance(req_t, dict) and req_t.get("roof") else (t.get("roof", {}) if isinstance(t, dict) else {})
    beam = req_t.get("beam", {}) if isinstance(req_t, dict) and req_t.get("beam") else (t.get("beam", {}) if isinstance(t, dict) else {})
    lines = [
        f"wall_type={wall.get('wall_type', '-')}, top_support={wall.get('top_support', '-')}, cover_outer={wall.get('cover_outer_m', '-')}",
        f"lateral_fill={_fmt_bool(wall.get('has_lateral_fill'))}, surcharge_on={_fmt_bool(wall.get('has_surcharge'))}, surcharge={wall.get('surcharge_kpa', '-')}",
        f"gw_ext={wall.get('ext_groundwater_height_m', '-')}, joint_spacing={wall.get('joint_spacing_m', '-')}, joint_type={wall.get('joint_type', '-')}, waterstop={_fmt_bool(wall.get('has_waterstop'))}",
        f"slab_fc={slab.get('f_c_mpa', '-')}, slab_cover_top={slab.get('cover_top_m', '-')}, slab_soil={slab.get('soil_condition', '-')}",
        f"roof_fc={roof.get('f_c_mpa', '-')}, roof_cover_bottom={roof.get('cover_bottom_m', '-')}",
        f"beam_fc={beam.get('f_c_mpa', '-')}, beam_joint={beam.get('joint_type', '-')}, beam_waterstop={_fmt_bool(beam.get('has_waterstop_at_joint'))}",
    ]
    h = 24.0 + 14.0 * len(lines)
    parts = [
        f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" class="panel"/>',
        f'<text x="{x+8:.2f}" y="{y+14:.2f}" class="txt-sm" style="font-weight:700;">TRAZABILIDAD INPUT->DIBUJO</text>',
    ]
    yy = y + 30.0
    for ln in lines:
        parts.append(f'<text x="{x+8:.2f}" y="{yy:.2f}" class="txt-sm">{ln}</text>')
        yy += 14.0
    return "".join(parts)


def _wall_hatch_ring(x0: float, y0: float, x1: float, y1: float, ix0: float, iy0: float, ix1: float, iy1: float) -> str:
    return (
        f'<rect x="{x0:.2f}" y="{y0:.2f}" width="{(x1-x0):.2f}" height="{(iy0-y0):.2f}" class="wall-hatch"/>'
        f'<rect x="{x0:.2f}" y="{iy1:.2f}" width="{(x1-x0):.2f}" height="{(y1-iy1):.2f}" class="wall-hatch"/>'
        f'<rect x="{x0:.2f}" y="{iy0:.2f}" width="{(ix0-x0):.2f}" height="{(iy1-iy0):.2f}" class="wall-hatch"/>'
        f'<rect x="{ix1:.2f}" y="{iy0:.2f}" width="{(x1-ix1):.2f}" height="{(iy1-iy0):.2f}" class="wall-hatch"/>'
    )


def _plan_corner_cartelas(ix0: float, iy0: float, ix1: float, iy1: float, e_wall_s: float) -> str:
    # Triangular haunch markers (cartelas) at the four inside corners.
    c = max(11.0, min(24.0, e_wall_s * 0.70))
    return (
        f'<path d="M {ix0:.2f},{iy0:.2f} L {ix0+c:.2f},{iy0:.2f} L {ix0:.2f},{iy0+c:.2f} Z" class="corner-cartela"/>'
        f'<path d="M {ix1:.2f},{iy0:.2f} L {ix1-c:.2f},{iy0:.2f} L {ix1:.2f},{iy0+c:.2f} Z" class="corner-cartela"/>'
        f'<path d="M {ix1:.2f},{iy1:.2f} L {ix1-c:.2f},{iy1:.2f} L {ix1:.2f},{iy1-c:.2f} Z" class="corner-cartela"/>'
        f'<path d="M {ix0:.2f},{iy1:.2f} L {ix0+c:.2f},{iy1:.2f} L {ix0:.2f},{iy1-c:.2f} Z" class="corner-cartela"/>'
    )


def _draw_plan(
    geometry: dict,
    l_ext: float,
    b_ext: float,
    e_wall: float,
    h_water: float,
    beam: dict | None,
    draw3d_rebars: list[dict],
    show_roof: bool,
    show_beam: bool,
) -> str:
    w, h = 1320, 860
    pad_l, pad_t = 72.0, 84.0
    draw_w, draw_h = 980.0, 620.0
    s = _presentation_scale(l_ext, b_ext, draw_w, draw_h)
    scale_text = f"1:{max(1, int(round(1.0 / s * 100))) if s > 0 else 100}"
    ox = pad_l + (draw_w - l_ext * s) * 0.5
    oy = pad_t + (draw_h - b_ext * s) * 0.5
    l_int = max(0.0, l_ext - 2.0 * e_wall)
    b_int = max(0.0, b_ext - 2.0 * e_wall)

    x0, y0 = ox, oy
    x1, y1 = ox + l_ext * s, oy + b_ext * s
    ix0, iy0 = ox + e_wall * s, oy + e_wall * s
    ix1, iy1 = ox + (l_ext - e_wall) * s, oy + (b_ext - e_wall) * s

    concrete = (
        f'<rect x="{x0:.2f}" y="{y0:.2f}" width="{(x1-x0):.2f}" height="{(y1-y0):.2f}" class="conc"/>'
        + _wall_hatch_ring(x0, y0, x1, y1, ix0, iy0, ix1, iy1)
        + _plan_corner_cartelas(ix0, iy0, ix1, iy1, e_wall * s)
    )
    has_water = h_water > 1e-6
    water = (
        f'<rect x="{ix0:.2f}" y="{iy0:.2f}" width="{(ix1-ix0):.2f}" height="{(iy1-iy0):.2f}" class="water"/>'
        if has_water
        else ""
    )

    beam_layer = ""
    if beam:
        bx, by, _bz = [float(v) for v in beam.get("origin_m", [0.0, 0.0, 0.0])]
        bl, bw, _bh = [float(v) for v in beam.get("dims_m", [0.0, 0.0, 0.0])]
        b1 = _legend_for_item(geometry, "B-LONG-TOP", "viga")
        b2 = _legend_for_item(geometry, "B-LONG-BOT", "viga")
        beam_layer = (
            f'<rect x="{ox + bx * s:.2f}" y="{oy + by * s:.2f}" width="{bl * s:.2f}" height="{bw * s:.2f}" class="beam"/>'
            f'<text x="{ox + bx * s + 4:.2f}" y="{oy + by * s - 6:.2f}" class="call">VIGA CORONACION b={bw:.2f}m</text>'
            f'<text x="{ox + bx * s + 4:.2f}" y="{oy + by * s + bw * s + 16:.2f}" class="call">{b1} / {b2}</text>'
        )

    fv = _find_rebar_family(geometry, "W-V")
    fc = _find_rebar_family(geometry, "W-CORNER")
    jt_lbl, has_ws, ws_cm, ws_lbl = _wall_joint_meta(geometry)
    curtains, spacing_override, corner_profile, draw_mode = _wall_draw_options(geometry)
    reference_exact = draw_mode == "referencia_exacta"
    if reference_exact:
        curtains = 2
    spacing_wall = float(fv.get("spacing_m", 0.2)) if fv else 0.2
    spacing_plot = spacing_override if spacing_override is not None else spacing_wall
    n_l = _n_from_spacing(l_int, spacing_plot)
    n_b = _n_from_spacing(b_int, spacing_plot)
    def _map_plan(px: float, py: float, _pz: float) -> tuple[float, float]:
        return (ox + px * s, oy + py * s)
    m3_visible, m3_leg_m = _corner_m3_draw_options(geometry)
    perimeter_m3 = _plan_perimeter_joint_paths(
        x0,
        y0,
        x1,
        y1,
        ix0,
        iy0,
        ix1,
        iy1,
        curtains=curtains,
        spacing_m=spacing_plot,
        corner_return_profile=corner_profile,
        reference_exact=reference_exact,
    )
    corner_nodes = _plan_bottom_corner_node_symbols(
        ix0,
        iy1,
        ix1,
        e_wall * s,
        has_ws=has_ws,
        corner_return_profile=corner_profile,
        reference_exact=reference_exact,
    )
    corner_m3 = _plan_corner_m3_bars(
        x0,
        y0,
        x1,
        y1,
        ix0,
        iy0,
        ix1,
        iy1,
        s,
        e_wall,
        fc,
        visible_per_corner=m3_visible,
        leg_override_m=m3_leg_m,
        corner_return_profile=corner_profile,
        reference_exact=reference_exact,
    )
    # Plan view must show constructive corner symbols in a clear 2D convention.
    if reference_exact:
        corner_guide = _plan_reference_exact_corner_glyphs(ix0, iy0, ix1, iy1, e_wall * s, has_ws=has_ws)
        rebar = (
            _plan_wall_curtain_dots(
                x0, y0, x1, y1, ix0, iy0, ix1, iy1, n_l, n_b, curtains=2, reference_exact=True
            )
            + perimeter_m3
            + corner_guide
        )
    else:
        rebar = (
            _plan_wall_curtain_dots(
                x0, y0, x1, y1, ix0, iy0, ix1, iy1, n_l, n_b, curtains=curtains, reference_exact=False
            )
            + perimeter_m3
            + corner_nodes
            + corner_m3
        )

    m3_label = _legend_for_item(geometry, "W-CORNER", "esquina M3")
    pj = _get_dim(geometry, "P_junta_muro_losa", 2.0 * (l_int + b_int))
    m3_s_cm = int(round(float(fc.get("spacing_m", 0.2)) * 100.0)) if fc else 0
    m3_n = int(fc.get("quantity", 0)) if fc else 0
    caras_lbl = "2 caras" if curtains >= 2 else "1 cara"
    axis = (
        _axis((x0 + x1) / 2, y0 - 22, (x0 + x1) / 2, y1 + 20, "EJE X-X", (x0 + x1) / 2 + 6, y0 - 28)
        + _axis(x0 - 22, (y0 + y1) / 2, x1 + 20, (y0 + y1) / 2, "EJE Y-Y", x1 + 24, (y0 + y1) / 2 - 4)
    )
    dims = (
        _dim_h(x0, x1, y1 + 40, f"L_ext = {l_ext:.2f} m")
        + _dim_h(ix0, ix1, y1 + 62, f"L_int = {l_int:.2f} m")
        + _dim_v(y0, y1, x0 - 48, f"B_ext = {b_ext:.2f} m")
        + _dim_v(iy0, iy1, x0 - 70, f"B_int = {b_int:.2f} m")
        + _dim_h(x0, ix0, y0 - 20, f"e={e_wall:.2f}m")
        + _dim_h(ix1, x1, y0 - 20, f"e={e_wall:.2f}m")
    )
    notes = (
        f'<text x="{(ix0+ix1)/2:.2f}" y="{(iy0+iy1)/2+8:.2f}" text-anchor="middle" class="txt" style="font-size:34px;font-weight:700;fill:#0b3a5c;opacity:0.86;">{"WATER" if has_water else "SIN AGUA"}</text>'
        + f'<circle cx="{x0+10:.2f}" cy="{y1+12:.2f}" r="10" fill="#fff" stroke="#7f1d1d" stroke-width="1.2"/>'
        + f'<text x="{x0+10:.2f}" y="{y1+16:.2f}" text-anchor="middle" class="call">D1</text>'
        + f'<line x1="{x0+18:.2f}" y1="{y1+8:.2f}" x2="{ix0+3:.2f}" y2="{iy1-3:.2f}" class="leader"/>'
        + f'<circle cx="{x1-10:.2f}" cy="{y1+12:.2f}" r="10" fill="#fff" stroke="#7f1d1d" stroke-width="1.2"/>'
        + f'<text x="{x1-10:.2f}" y="{y1+16:.2f}" text-anchor="middle" class="call">D2</text>'
        + f'<line x1="{x1-18:.2f}" y1="{y1+8:.2f}" x2="{ix1-3:.2f}" y2="{iy1-3:.2f}" class="leader"/>'
        + f'<text x="{ix0+10:.2f}" y="{iy0+18:.2f}" class="call">{_legend_for_item(geometry, "W-V", "muro")} ({caras_lbl})</text>'
        + f'<text x="{ix0+10:.2f}" y="{iy0+34:.2f}" class="call">{_legend_for_item(geometry, "W-H", "muro")} ({caras_lbl})</text>'
        + f'<text x="{x0+14:.2f}" y="{y1+90:.2f}" class="txt-sm">Nudo: {m3_label} | {ws_lbl}</text>'
        + f'<text x="{x0+14:.2f}" y="{y1+108:.2f}" class="txt-sm">{jt_lbl} | Pj={pj:.2f}m, s={m3_s_cm}cm, N={m3_n}</text>'
        + f'<text x="{ix0+8:.2f}" y="{iy1-8:.2f}" class="call">{m3_label}</text>'
        + _detail_corner_box(
            x0 + 18,
            min(h - 116.0, y1 + 124.0),
            "DETALLE D1",
            "Nudo izq.",
            waterstop_width_cm=ws_cm,
            has_waterstop=has_ws,
            curtains=curtains,
        )
        + _detail_corner_box(
            x1 - 18,
            min(h - 116.0, y1 + 124.0),
            "DETALLE D2",
            "Nudo der.",
            flip_x=-1,
            waterstop_width_cm=ws_cm,
            has_waterstop=has_ws,
            curtains=curtains,
        )
        + _legend(geometry, x1 + 18, y0 + 138, include_roof=show_roof, include_beam=show_beam)
    )
    frame = sheet_template(w, h, "PLANTA", "Plano tecnico parametrico", scale_text)

    return compose_svg(
        w,
        h,
        [
            (LAYER_FRAME, frame),
            (LAYER_CONCRETE, concrete),
            (LAYER_WATER, water),
            (LAYER_REBAR, rebar),
            (LAYER_BEAM, beam_layer),
            (LAYER_AXIS, axis),
            (LAYER_DIMS, dims),
            (LAYER_NOTES, notes),
        ],
    )


def _draw_elevation(
    geometry: dict,
    l_ext: float,
    h_wall: float,
    e_wall: float,
    t_slab: float,
    t_roof: float,
    h_water: float,
    beam: dict | None,
    draw3d_rebars: list[dict],
    show_roof: bool,
    show_beam: bool,
) -> str:
    w, h = 1320, 780
    pad_l, pad_t = 72.0, 84.0
    draw_w, draw_h = 980.0, 590.0
    t_roof_vis = t_roof if show_roof else 0.0
    z_top = t_slab + h_wall + t_roof_vis
    if beam:
        _bx, _by, bz = [float(v) for v in beam.get("origin_m", [0.0, 0.0, 0.0])]
        _bl, _bw, bh = [float(v) for v in beam.get("dims_m", [0.0, 0.0, 0.0])]
        z_top = max(z_top, bz + bh)
    s = _presentation_scale(l_ext, z_top, draw_w, draw_h)
    scale_text = f"1:{max(1, int(round(1.0 / s * 100))) if s > 0 else 100}"
    ox = pad_l + (draw_w - l_ext * s) * 0.5
    oy = pad_t + (draw_h - z_top * s) * 0.5
    l_int = max(0.0, l_ext - 2.0 * e_wall)

    def x_map(x: float) -> float:
        return ox + x * s

    def y_map(z: float) -> float:
        return oy + (z_top - z) * s

    x0, x1 = x_map(0.0), x_map(l_ext)
    yb, yt = y_map(0.0), y_map(z_top)
    ix0, ix1 = x_map(e_wall), x_map(l_ext - e_wall)
    y_slab_top = y_map(t_slab)
    y_wall_top = y_map(t_slab + h_wall)
    y_roof_top = y_map(t_slab + h_wall + t_roof_vis)
    ch = max(14.0, min(34.0, e_wall * s * 1.05))

    side_env = 56.0
    concrete = (
        f'<rect x="{x0-side_env:.2f}" y="{yt:.2f}" width="{side_env-4:.2f}" height="{(yb-yt):.2f}" class="wall-hatch"/>'
        f'<rect x="{x1+4:.2f}" y="{yt:.2f}" width="{side_env-4:.2f}" height="{(yb-yt):.2f}" class="wall-hatch"/>'
        f'<rect x="{x0:.2f}" y="{yt:.2f}" width="{(x1-x0):.2f}" height="{(yb-yt):.2f}" class="conc"/>'
        f'<rect x="{x0:.2f}" y="{y_slab_top:.2f}" width="{(x1-x0):.2f}" height="{(yb-y_slab_top):.2f}" class="conc-strong"/>'
        + (f'<rect x="{x0:.2f}" y="{yt:.2f}" width="{(x1-x0):.2f}" height="{(y_roof_top-yt):.2f}" class="beam"/>' if show_roof else "")
        + f'<rect x="{x0:.2f}" y="{y_slab_top:.2f}" width="{(x1-x0):.2f}" height="{(yb-y_slab_top):.2f}" class="wall-hatch"/>'
        + f'<polygon points="{ix0:.2f},{y_slab_top:.2f} {ix0+ch:.2f},{y_slab_top:.2f} {ix0:.2f},{y_slab_top-ch:.2f}" class="conc-strong"/>'
        + f'<polygon points="{ix1:.2f},{y_slab_top:.2f} {ix1-ch:.2f},{y_slab_top:.2f} {ix1:.2f},{y_slab_top-ch:.2f}" class="conc-strong"/>'
        + f'<line x1="{ix0:.2f}" y1="{y_slab_top:.2f}" x2="{ix0+26:.2f}" y2="{y_slab_top-26:.2f}" class="joint-link"/>'
        + f'<line x1="{ix1:.2f}" y1="{y_slab_top:.2f}" x2="{ix1-26:.2f}" y2="{y_slab_top-26:.2f}" class="joint-link"/>'
    )
    h_agua = max(0.0, min(h_water, h_wall))
    y_water_top = y_map(t_slab + h_agua)
    water = (
        f'<rect x="{ix0:.2f}" y="{y_water_top:.2f}" width="{(ix1-ix0):.2f}" height="{(y_slab_top-y_water_top):.2f}" class="water"/>'
        + f'<line x1="{ix0:.2f}" y1="{y_water_top:.2f}" x2="{ix1:.2f}" y2="{y_water_top:.2f}" class="axis"/>'
        if h_agua > 1e-6
        else ""
    )

    beam_layer = ""
    if beam:
        bx, _by, bz = [float(v) for v in beam.get("origin_m", [0.0, 0.0, 0.0])]
        bl, _bw, bh = [float(v) for v in beam.get("dims_m", [0.0, 0.0, 0.0])]
        beam_layer = (
            f'<rect x="{x_map(bx):.2f}" y="{y_map(bz + bh):.2f}" width="{bl * s:.2f}" height="{bh * s:.2f}" class="beam"/>'
            f'<text x="{x_map(bx)+6:.2f}" y="{y_map(bz + bh)-6:.2f}" class="call">VIGA h={bh:.2f}m</text>'
        )

    fv = _find_rebar_family(geometry, "W-V")
    fc = _find_rebar_family(geometry, "W-CORNER")
    jt_lbl, has_ws, ws_cm, ws_lbl = _wall_joint_meta(geometry)
    curtains, spacing_override, _corner_profile, _draw_mode = _wall_draw_options(geometry)
    spacing_v = float(fv.get("spacing_m", 0.2)) if fv else 0.2
    spacing_plot = spacing_override if spacing_override is not None else spacing_v
    n_h = _n_from_spacing(h_wall, spacing_plot)
    wall_dots = _wall_double_curtain_dots(x0, x1, ix0, ix1, y_wall_top, y_slab_top, n_h, r=1.85, curtains=curtains)
    corner_sig = _corner_joint_symbols(ix0, ix1, y_slab_top, ch, has_ws=has_ws)
    def _map_elev(px: float, _py: float, pz: float) -> tuple[float, float]:
        return (x_map(px), y_map(pz))
    m3_from_3d = _draw3d_m3_cut_svg(draw3d_rebars, _map_elev, z_limit_m=t_slab + min(0.55, h_wall * 0.25))
    rebar = (
        f'<line x1="{ix0:.2f}" y1="{y_wall_top+18:.2f}" x2="{ix1:.2f}" y2="{y_wall_top+18:.2f}" class="joint-link"/>'
        + f'<line x1="{ix0:.2f}" y1="{y_slab_top-18:.2f}" x2="{ix1:.2f}" y2="{y_slab_top-18:.2f}" class="joint-link"/>'
        + wall_dots
        + (m3_from_3d or "")
        + corner_sig
        + f'<circle cx="{ix0+8:.2f}" cy="{y_slab_top-6:.2f}" r="2.3" class="rebar-dot"/>'
        + f'<circle cx="{ix0+8:.2f}" cy="{y_slab_top-12:.2f}" r="2.3" class="rebar-dot"/>'
        + f'<circle cx="{ix1-8:.2f}" cy="{y_slab_top-6:.2f}" r="2.3" class="rebar-dot"/>'
        + f'<circle cx="{ix1-8:.2f}" cy="{y_slab_top-12:.2f}" r="2.3" class="rebar-dot"/>'
        + f'<text x="{ix1+10:.2f}" y="{(y_wall_top+y_slab_top)/2:.2f}" class="call">{_legend_for_item(geometry, "W-V", "muro")}</text>'
    )

    axis = _axis((x0 + x1) / 2, yt - 22, (x0 + x1) / 2, yb + 20, "EJE X-X", (x0 + x1) / 2 + 6, yt - 28)
    y_detail = min(h - 126.0, yb + 16.0)
    pj = _get_dim(geometry, "P_junta_muro_losa", 2.0 * l_int)
    m3_s_cm = int(round(float(fc.get("spacing_m", 0.2)) * 100.0)) if fc else 0
    m3_n = int(fc.get("quantity", 0)) if fc else 0
    dims = (
        _dim_h(x0, x1, yb + 40, f"L_ext = {l_ext:.2f} m")
        + _dim_h(ix0, ix1, yb + 62, f"L_int = {l_int:.2f} m")
        + _dim_v(yt, yb, x0 - 48, f"H_total = {z_top:.2f} m")
        + _dim_v(y_wall_top, y_slab_top, x0 - 70, f"H_muro = {h_wall:.2f} m")
        + _dim_v(y_slab_top, yb, x1 + 36, f"e_losa = {t_slab:.2f} m")
        + (_dim_v(yt, y_roof_top, x1 + 58, f"e_tapa = {t_roof:.2f} m") if show_roof else "")
    )
    caras_lbl = "2 caras" if curtains >= 2 else "1 cara"
    notes = (
        f'<text x="{(ix0+ix1)/2:.2f}" y="{(y_water_top+y_slab_top)/2:.2f}" text-anchor="middle" class="txt" style="font-size:22px;font-weight:700;fill:#0b3a5c;">{"WATER" if h_agua > 1e-6 else "SIN AGUA"}</text>'
        + f'<text x="{ix0+6:.2f}" y="{(y_wall_top+y_slab_top)/2-28:.2f}" class="call">{_legend_for_item(geometry, "W-V", "muro")} ({caras_lbl})</text>'
        + f'<text x="{ix0+6:.2f}" y="{(y_wall_top+y_slab_top)/2-10:.2f}" class="call">{_legend_for_item(geometry, "W-H", "muro")} ({caras_lbl})</text>'
        + f'<text x="{(ix0+ix1)/2-18:.2f}" y="{y_slab_top-8:.2f}" class="call">{_legend_for_item(geometry, "S-X", "losa")}</text>'
        + f'<text x="{(ix0+ix1)/2-18:.2f}" y="{y_slab_top-24:.2f}" class="call">{_legend_for_item(geometry, "S-Y", "losa")}</text>'
        + (f'<text x="{(ix0+ix1)/2-20:.2f}" y="{yt+16:.2f}" class="call">{_legend_for_item(geometry, "R-X", "tapa")}</text>' if show_roof else "")
        + (f'<text x="{(ix0+ix1)/2-20:.2f}" y="{yt+34:.2f}" class="call">{_legend_for_item(geometry, "R-Y", "tapa")}</text>' if show_roof else "")
        + f'<text x="{x0+10:.2f}" y="{yb+14:.2f}" class="call">D1 nudo izq: M3 + {ws_lbl}</text>'
        + f'<text x="{x1-10:.2f}" y="{yb+14:.2f}" text-anchor="end" class="call">D2 nudo der: M3 + {ws_lbl}</text>'
        + f'<text x="{x0+10:.2f}" y="{yb+30:.2f}" class="txt-sm">{jt_lbl} | M3: Pj={pj:.2f}m, s={m3_s_cm}cm, N={m3_n}</text>'
        + _detail_corner_box(
            x0 + 18,
            y_detail,
            "DETALLE D1",
            "Nudo izquierda",
            waterstop_width_cm=ws_cm,
            has_waterstop=has_ws,
            curtains=curtains,
        )
        + _detail_corner_box(
            x1 - 18,
            y_detail,
            "DETALLE D2",
            "Nudo derecha",
            flip_x=-1,
            waterstop_width_cm=ws_cm,
            has_waterstop=has_ws,
            curtains=curtains,
        )
        + _legend(geometry, x1 + 18, yt + 138, include_roof=show_roof, include_beam=show_beam)
    )
    frame = sheet_template(w, h, "CORTE LONGITUDINAL", "Plano tecnico parametrico", scale_text)

    return compose_svg(
        w,
        h,
        [
            (LAYER_FRAME, frame),
            (LAYER_CONCRETE, concrete),
            (LAYER_WATER, water),
            (LAYER_REBAR, rebar),
            (LAYER_BEAM, beam_layer),
            (LAYER_AXIS, axis),
            (LAYER_DIMS, dims),
            (LAYER_NOTES, notes),
        ],
    )


def _draw_section(
    geometry: dict,
    b_ext: float,
    h_wall: float,
    e_wall: float,
    t_slab: float,
    t_roof: float,
    h_water: float,
    beam: dict | None,
    draw3d_rebars: list[dict],
    show_roof: bool,
    show_beam: bool,
) -> str:
    w, h = 1320, 780
    pad_l, pad_t = 72.0, 84.0
    draw_w, draw_h = 980.0, 590.0
    t_roof_vis = t_roof if show_roof else 0.0
    z_top = t_slab + h_wall + t_roof_vis
    if beam:
        _bx, _by, bz = [float(v) for v in beam.get("origin_m", [0.0, 0.0, 0.0])]
        _bl, _bw, bh = [float(v) for v in beam.get("dims_m", [0.0, 0.0, 0.0])]
        z_top = max(z_top, bz + bh)
    s = _presentation_scale(b_ext, z_top, draw_w, draw_h)
    scale_text = f"1:{max(1, int(round(1.0 / s * 100))) if s > 0 else 100}"
    ox = pad_l + (draw_w - b_ext * s) * 0.5
    oy = pad_t + (draw_h - z_top * s) * 0.5
    b_int = max(0.0, b_ext - 2.0 * e_wall)

    def x_map(y: float) -> float:
        return ox + y * s

    def y_map(z: float) -> float:
        return oy + (z_top - z) * s

    x0, x1 = x_map(0.0), x_map(b_ext)
    yb, yt = y_map(0.0), y_map(z_top)
    ix0, ix1 = x_map(e_wall), x_map(b_ext - e_wall)
    y_slab_top = y_map(t_slab)
    y_wall_top = y_map(t_slab + h_wall)
    y_roof_top = y_map(t_slab + h_wall + t_roof_vis)
    ch = max(14.0, min(34.0, e_wall * s * 1.05))

    side_env = 56.0
    concrete = (
        f'<rect x="{x0-side_env:.2f}" y="{yt:.2f}" width="{side_env-4:.2f}" height="{(yb-yt):.2f}" class="wall-hatch"/>'
        f'<rect x="{x1+4:.2f}" y="{yt:.2f}" width="{side_env-4:.2f}" height="{(yb-yt):.2f}" class="wall-hatch"/>'
        f'<rect x="{x0:.2f}" y="{yt:.2f}" width="{(x1-x0):.2f}" height="{(yb-yt):.2f}" class="conc"/>'
        f'<rect x="{x0:.2f}" y="{y_slab_top:.2f}" width="{(x1-x0):.2f}" height="{(yb-y_slab_top):.2f}" class="conc-strong"/>'
        + (f'<rect x="{x0:.2f}" y="{yt:.2f}" width="{(x1-x0):.2f}" height="{(y_roof_top-yt):.2f}" class="beam"/>' if show_roof else "")
        + f'<rect x="{x0:.2f}" y="{y_slab_top:.2f}" width="{(x1-x0):.2f}" height="{(yb-y_slab_top):.2f}" class="wall-hatch"/>'
        + f'<polygon points="{ix0:.2f},{y_slab_top:.2f} {ix0+ch:.2f},{y_slab_top:.2f} {ix0:.2f},{y_slab_top-ch:.2f}" class="conc-strong"/>'
        + f'<polygon points="{ix1:.2f},{y_slab_top:.2f} {ix1-ch:.2f},{y_slab_top:.2f} {ix1:.2f},{y_slab_top-ch:.2f}" class="conc-strong"/>'
        + f'<line x1="{ix0:.2f}" y1="{y_slab_top:.2f}" x2="{ix0+22:.2f}" y2="{y_slab_top-22:.2f}" class="joint-link"/>'
        + f'<line x1="{ix1:.2f}" y1="{y_slab_top:.2f}" x2="{ix1-22:.2f}" y2="{y_slab_top-22:.2f}" class="joint-link"/>'
    )
    h_agua = max(0.0, min(h_water, h_wall))
    y_water_top = y_map(t_slab + h_agua)
    water = (
        f'<rect x="{ix0:.2f}" y="{y_water_top:.2f}" width="{(ix1-ix0):.2f}" height="{(y_slab_top-y_water_top):.2f}" class="water"/>'
        + f'<line x1="{ix0:.2f}" y1="{y_water_top:.2f}" x2="{ix1:.2f}" y2="{y_water_top:.2f}" class="axis"/>'
        if h_agua > 1e-6
        else ""
    )

    beam_layer = ""
    if beam:
        _bx, by, bz = [float(v) for v in beam.get("origin_m", [0.0, 0.0, 0.0])]
        _bl, bw, bh = [float(v) for v in beam.get("dims_m", [0.0, 0.0, 0.0])]
        beam_layer = f'<rect x="{x_map(by):.2f}" y="{y_map(bz + bh):.2f}" width="{bw * s:.2f}" height="{bh * s:.2f}" class="beam"/>'

    fv = _find_rebar_family(geometry, "W-V")
    fc = _find_rebar_family(geometry, "W-CORNER")
    jt_lbl, has_ws, ws_cm, ws_lbl = _wall_joint_meta(geometry)
    curtains, spacing_override, _corner_profile, _draw_mode = _wall_draw_options(geometry)
    spacing_v = float(fv.get("spacing_m", 0.2)) if fv else 0.2
    spacing_plot = spacing_override if spacing_override is not None else spacing_v
    n_h = _n_from_spacing(h_wall, spacing_plot)
    wall_dots = _wall_double_curtain_dots(x0, x1, ix0, ix1, y_wall_top, y_slab_top, n_h, r=1.85, curtains=curtains)
    corner_sig = _corner_joint_symbols(ix0, ix1, y_slab_top, ch, has_ws=has_ws)
    def _map_sec(_px: float, py: float, pz: float) -> tuple[float, float]:
        return (x_map(py), y_map(pz))
    m3_from_3d = _draw3d_m3_cut_svg(draw3d_rebars, _map_sec, z_limit_m=t_slab + min(0.55, h_wall * 0.25))
    rebar = (
        f'<line x1="{ix0:.2f}" y1="{y_wall_top+18:.2f}" x2="{ix1:.2f}" y2="{y_wall_top+18:.2f}" class="joint-link"/>'
        + f'<line x1="{ix0:.2f}" y1="{y_slab_top-18:.2f}" x2="{ix1:.2f}" y2="{y_slab_top-18:.2f}" class="joint-link"/>'
        + wall_dots
        + (m3_from_3d or "")
        + corner_sig
        + f'<circle cx="{ix0+8:.2f}" cy="{y_slab_top-6:.2f}" r="2.3" class="rebar-dot"/>'
        + f'<circle cx="{ix0+8:.2f}" cy="{y_slab_top-12:.2f}" r="2.3" class="rebar-dot"/>'
        + f'<circle cx="{ix1-8:.2f}" cy="{y_slab_top-6:.2f}" r="2.3" class="rebar-dot"/>'
        + f'<circle cx="{ix1-8:.2f}" cy="{y_slab_top-12:.2f}" r="2.3" class="rebar-dot"/>'
        + f'<text x="{ix1+10:.2f}" y="{(y_wall_top+y_slab_top)/2:.2f}" class="call">{_legend_for_item(geometry, "W-V", "muro")}</text>'
    )

    axis = _axis((x0 + x1) / 2, yt - 22, (x0 + x1) / 2, yb + 20, "EJE Y-Y", (x0 + x1) / 2 + 6, yt - 28)
    y_detail = min(h - 126.0, yb + 16.0)
    pj = _get_dim(geometry, "P_junta_muro_losa", 2.0 * b_int)
    m3_s_cm = int(round(float(fc.get("spacing_m", 0.2)) * 100.0)) if fc else 0
    m3_n = int(fc.get("quantity", 0)) if fc else 0
    dims = (
        _dim_h(x0, x1, yb + 40, f"B_ext = {b_ext:.2f} m")
        + _dim_h(ix0, ix1, yb + 62, f"B_int = {b_int:.2f} m")
        + _dim_v(yt, yb, x0 - 48, f"H_total = {z_top:.2f} m")
        + _dim_v(y_slab_top, yb, x1 + 36, f"e_losa = {t_slab:.2f} m")
        + (_dim_v(yt, y_roof_top, x1 + 58, f"e_tapa = {t_roof:.2f} m") if show_roof else "")
    )
    caras_lbl = "2 caras" if curtains >= 2 else "1 cara"
    notes = (
        f'<text x="{(ix0+ix1)/2:.2f}" y="{(y_water_top+y_slab_top)/2:.2f}" text-anchor="middle" class="txt" style="font-size:22px;font-weight:700;fill:#0b3a5c;">{"WATER" if h_agua > 1e-6 else "SIN AGUA"}</text>'
        + f'<text x="{ix0+6:.2f}" y="{(y_wall_top+y_slab_top)/2-28:.2f}" class="call">{_legend_for_item(geometry, "W-V", "muro")} ({caras_lbl})</text>'
        + f'<text x="{ix0+6:.2f}" y="{(y_wall_top+y_slab_top)/2-10:.2f}" class="call">{_legend_for_item(geometry, "W-H", "muro")} ({caras_lbl})</text>'
        + f'<text x="{(ix0+ix1)/2-18:.2f}" y="{y_slab_top-8:.2f}" class="call">{_legend_for_item(geometry, "S-X", "losa")}</text>'
        + f'<text x="{(ix0+ix1)/2-18:.2f}" y="{y_slab_top-24:.2f}" class="call">{_legend_for_item(geometry, "S-Y", "losa")}</text>'
        + (f'<text x="{(ix0+ix1)/2-20:.2f}" y="{yt+16:.2f}" class="call">{_legend_for_item(geometry, "R-X", "tapa")}</text>' if show_roof else "")
        + (f'<text x="{(ix0+ix1)/2-20:.2f}" y="{yt+34:.2f}" class="call">{_legend_for_item(geometry, "R-Y", "tapa")}</text>' if show_roof else "")
        + f'<text x="{x0+10:.2f}" y="{yb+14:.2f}" class="call">D1 nudo izq: M3 + {ws_lbl}</text>'
        + f'<text x="{x1-10:.2f}" y="{yb+14:.2f}" text-anchor="end" class="call">D2 nudo der: M3 + {ws_lbl}</text>'
        + f'<text x="{x0+10:.2f}" y="{yb+30:.2f}" class="txt-sm">{jt_lbl} | M3: Pj={pj:.2f}m, s={m3_s_cm}cm, N={m3_n}</text>'
        + _detail_corner_box(
            x0 + 18,
            y_detail,
            "DETALLE D1",
            "Nudo izquierda",
            waterstop_width_cm=ws_cm,
            has_waterstop=has_ws,
            curtains=curtains,
        )
        + _detail_corner_box(
            x1 - 18,
            y_detail,
            "DETALLE D2",
            "Nudo derecha",
            flip_x=-1,
            waterstop_width_cm=ws_cm,
            has_waterstop=has_ws,
            curtains=curtains,
        )
        + _legend(geometry, x1 + 18, yt + 138, include_roof=show_roof, include_beam=show_beam)
    )
    frame = sheet_template(w, h, "CORTE TRANSVERSAL", "Plano tecnico parametrico", scale_text)

    return compose_svg(
        w,
        h,
        [
            (LAYER_FRAME, frame),
            (LAYER_CONCRETE, concrete),
            (LAYER_WATER, water),
            (LAYER_REBAR, rebar),
            (LAYER_BEAM, beam_layer),
            (LAYER_AXIS, axis),
            (LAYER_DIMS, dims),
            (LAYER_NOTES, notes),
        ],
    )


def _draw_despiece(geometry: dict, schedule: dict | None) -> str:
    w, h = 1320, 780
    frame = sheet_template(w, h, "DESPIECE DE ACERO", "Cuadro de barras del proyecto", "NTS")
    items = list((schedule or {}).get("items", []))
    if not items:
        items = [
            {
                "item_id": str(e.get("item_id", "-")),
                "mark": str(e.get("tag", "-")),
                "element": str(e.get("desc", "-")),
                "diameter_mm": 0.0,
                "spacing_m": 0.0,
                "length_m": 0.0,
                "quantity": 0,
                "total_length_m": 0.0,
                "constructive_length_m": 0.0,
                "weight_unit_kg_m": 0.0,
                "weight_total_kg": 0.0,
            }
            for e in geometry.get("legend", [])
        ]

    def _bar_num(d_mm: float) -> str:
        pairs = [(9.5, "#3"), (12.7, "#4"), (15.9, "#5"), (19.1, "#6"), (22.2, "#7"), (25.4, "#8")]
        if d_mm <= 0.0:
            return "-"
        return min(pairs, key=lambda t: abs(t[0] - d_mm))[1]

    order = {"M": 0, "L": 1, "T": 2, "B": 3, "C": 4, "W": 5}

    def _row_key(it: dict) -> tuple[int, str]:
        mark = str(it.get("mark", "-"))
        return (order.get(mark[:1].upper(), 9), mark)

    rows = sorted(items, key=_row_key)[:12]
    n_rows = max(1, len(rows))

    x_left = 36.0
    y0 = 86.0
    left_w = 500.0
    table_x = 560.0
    table_w = 660.0
    row_h = 38.0
    head_h = 38.0
    table_h = head_h + row_h * (n_rows + 1)

    cols = [
        ("ID", 70.0),
        ("Elemento", 110.0),
        ("#N", 50.0),
        ("Ø (mm)", 70.0),
        ("L (cm)", 70.0),
        ("s (cm)", 65.0),
        ("Cant.", 65.0),
        ("kg/u", 65.0),
        ("Peso (kg)", 95.0),
    ]

    concrete = (
        f'<rect x="{x_left:.2f}" y="{y0:.2f}" width="{left_w:.2f}" height="{table_h:.2f}" class="panel"/>'
        f'<rect x="{x_left:.2f}" y="{y0:.2f}" width="{left_w:.2f}" height="{head_h:.2f}" class="beam"/>'
        f'<rect x="{table_x:.2f}" y="{y0:.2f}" width="{table_w:.2f}" height="{table_h:.2f}" class="panel"/>'
        f'<rect x="{table_x:.2f}" y="{y0:.2f}" width="{table_w:.2f}" height="{head_h:.2f}" class="beam"/>'
        f'<rect x="{table_x:.2f}" y="{y0 + head_h + n_rows * row_h:.2f}" width="{table_w:.2f}" height="{row_h:.2f}" class="beam"/>'
    )

    grid_parts: list[str] = []
    xx = table_x
    for _name, cw in cols:
        grid_parts.append(f'<line x1="{xx:.2f}" y1="{y0:.2f}" x2="{xx:.2f}" y2="{y0 + table_h:.2f}" class="frame"/>')
        xx += cw
    grid_parts.append(f'<line x1="{table_x + table_w:.2f}" y1="{y0:.2f}" x2="{table_x + table_w:.2f}" y2="{y0 + table_h:.2f}" class="frame"/>')
    grid_parts.append(f'<line x1="{table_x:.2f}" y1="{y0 + head_h:.2f}" x2="{table_x + table_w:.2f}" y2="{y0 + head_h:.2f}" class="frame"/>')
    for i in range(n_rows + 2):
        yy = y0 + head_h + i * row_h
        grid_parts.append(f'<line x1="{table_x:.2f}" y1="{yy:.2f}" x2="{table_x + table_w:.2f}" y2="{yy:.2f}" class="frame"/>')
    grid_parts.append(f'<line x1="{x_left:.2f}" y1="{y0 + head_h:.2f}" x2="{x_left + left_w:.2f}" y2="{y0 + head_h:.2f}" class="frame"/>')
    for i in range(n_rows + 1):
        yy = y0 + head_h + i * row_h
        grid_parts.append(f'<line x1="{x_left:.2f}" y1="{yy:.2f}" x2="{x_left + left_w:.2f}" y2="{yy:.2f}" class="frame"/>')
    grid = "".join(grid_parts)

    notes_parts: list[str] = []
    notes_parts.append(f'<text x="{x_left+12:.2f}" y="{y0+24:.2f}" class="txt" style="font-weight:700;">BARRAS (ESQUEMA)</text>')
    notes_parts.append(f'<text x="{x_left+230:.2f}" y="{y0+24:.2f}" class="txt-sm">L de corte (cm)</text>')

    xx = table_x
    for name, cw in cols:
        notes_parts.append(f'<text x="{xx + cw/2:.2f}" y="{y0+22:.2f}" text-anchor="middle" class="txt" style="font-weight:700;">{name}</text>')
        xx += cw

    for i, it in enumerate(rows):
        yc = y0 + head_h + i * row_h + 20
        yb = y0 + head_h + i * row_h + row_h / 2
        dia = float(it.get("diameter_mm", 0.0))
        len_cm = float(it.get("constructive_length_m", it.get("length_m", 0.0))) * 100.0
        s_cm = float(it.get("spacing_m", 0.0)) * 100.0
        qty = int(it.get("quantity", 0))
        wt_total = float(it.get("weight_total_kg", 0.0))
        kg_u = (wt_total / qty) if qty > 0 else 0.0

        x1s = x_left + 86.0
        x2s = x_left + left_w - 26.0
        y1s = yb + 8.0
        ytop = yb - 10.0
        notes_parts.append(f'<text x="{x_left+10:.2f}" y="{yc:.2f}" class="txt-sm">[{it.get("mark", "-")}] {str(it.get("element", "-")).capitalize()}</text>')
        notes_parts.append(f'<line x1="{x1s:.2f}" y1="{y1s:.2f}" x2="{x2s:.2f}" y2="{y1s:.2f}" class="dim" marker-start="url(#arrowRed)" marker-end="url(#arrowRed)"/>')
        notes_parts.append(
            f'<line x1="{x1s:.2f}" y1="{y1s:.2f}" x2="{x1s:.2f}" y2="{ytop:.2f}" class="joint-link"/>'
            f'<line x1="{x2s:.2f}" y1="{y1s:.2f}" x2="{x2s:.2f}" y2="{ytop:.2f}" class="joint-link"/>'
            f'<line x1="{x1s:.2f}" y1="{ytop:.2f}" x2="{x2s:.2f}" y2="{ytop:.2f}" class="joint-link"/>'
        )
        notes_parts.append(f'<text x="{(x1s+x2s)/2:.2f}" y="{y1s-8:.2f}" text-anchor="middle" class="dim">L = {len_cm:.0f} cm</text>')

        vals = [
            str(it.get("item_id", "-")),
            str(it.get("element", "-")).upper(),
            _bar_num(dia),
            f"{dia:.1f}",
            f"{len_cm:.0f}",
            f"{s_cm:.0f}" if s_cm > 0 else "-",
            f"{qty}",
            f"{kg_u:.2f}",
            f"{wt_total:.1f}",
        ]
        xx = table_x
        for j, (_name, cw) in enumerate(cols):
            anchor = "middle" if j >= 2 else "start"
            tx = xx + (cw / 2 if anchor == "middle" else 8)
            notes_parts.append(f'<text x="{tx:.2f}" y="{yc:.2f}" text-anchor="{anchor}" class="txt-sm">{vals[j]}</text>')
            xx += cw

    totals = (schedule or {}).get("totals", {})
    wt = float(totals.get("weight_total_kg", 0.0))
    y_total = y0 + head_h + n_rows * row_h + 24
    notes_parts.append(f'<text x="{table_x + 8:.2f}" y="{y_total:.2f}" class="txt" style="font-weight:700;">TOTAL</text>')
    notes_parts.append(f'<text x="{table_x + table_w - 10:.2f}" y="{y_total:.2f}" text-anchor="end" class="txt" style="font-weight:700;">{wt:.1f}</text>')
    notes_parts.append(f'<text x="{x_left:.2f}" y="{y0 + table_h + 24:.2f}" class="txt-sm">Notas: L(cm) usa longitud constructiva (incluye desarrollo/traslape o ganchos segun familia).</text>')
    notes_parts.append(_traceability_panel(geometry, x_left, y0 + table_h + 34.0, w=table_x + table_w - x_left))
    notes = "".join(notes_parts)

    return compose_svg(
        w,
        h,
        [
            (LAYER_FRAME, frame),
            (LAYER_CONCRETE, concrete),
            (LAYER_AXIS, grid),
            (LAYER_NOTES, notes),
        ],
    )
def build_project_draw2d(geometry: dict, draw3d: dict | None = None, schedule: dict | None = None) -> dict:
    draw3d_rebars = list((draw3d or {}).get("rebars", []))
    l_ext = _get_dim(geometry, "L_ext", 6.6)
    b_ext = _get_dim(geometry, "B_ext", 4.6)
    h_wall = _get_dim(geometry, "H", 4.0)
    h_water = _get_dim(geometry, "H_agua_max", h_wall)
    e_wall = _get_dim(geometry, "e_muro", 0.3)
    t_slab = _get_dim(geometry, "e_losa", 0.3)
    t_roof = _get_dim(geometry, "e_tapa", 0.2)
    show_roof = _show_roof_in_drawings(geometry)
    show_beam = _show_beam_in_drawings(geometry)
    beam = _find_part(geometry, "beam") if show_beam else None
    if not show_beam:
        draw3d_rebars = [rb for rb in draw3d_rebars if not str(rb.get("family", rb.get("item_id", ""))).startswith("B-")]
    schedule_view = dict(schedule or {})
    sched_items = list((schedule or {}).get("items", []))
    if not show_roof:
        sched_items = [it for it in sched_items if str(it.get("element", "")).lower() != "tapa"]
    if not show_beam:
        sched_items = [it for it in sched_items if str(it.get("element", "")).lower() != "viga"]
    schedule_view["items"] = sched_items
    return {
        "planta": _draw_plan(geometry, l_ext, b_ext, e_wall, h_water, beam, draw3d_rebars, show_roof, show_beam),
        "corte_l": _draw_elevation(
            geometry, l_ext, h_wall, e_wall, t_slab, t_roof, h_water, beam, draw3d_rebars, show_roof, show_beam
        ),
        "corte_b": _draw_section(
            geometry, b_ext, h_wall, e_wall, t_slab, t_roof, h_water, beam, draw3d_rebars, show_roof, show_beam
        ),
        "despiece": _draw_despiece(geometry, schedule_view),
    }


def get_draw2d_standard_metadata() -> dict:
    std = get_executive_standard()
    return std.as_dict()


def build_draw2d_qc(geometry: dict, views: dict) -> dict:
    required_views = {"planta", "corte_l", "corte_b", "despiece"}
    found_views = {k for k, v in views.items() if isinstance(v, str) and "<svg" in v}
    dims = {str(d.get("name", "")) for d in geometry.get("dimensions", [])}
    dim_ok = {"L_ext", "B_ext", "H", "e_muro", "e_losa", "e_tapa"}.issubset(dims)
    svg_sizes = {k: len(str(v)) for k, v in views.items()}
    return {
        "standard_code": get_executive_standard().code,
        "checks": {
            "has_four_views": required_views.issubset(found_views),
            "has_required_dimensions": dim_ok,
            "svg_size_reasonable": all(2000 <= int(svg_sizes.get(v, 0)) <= 250000 for v in required_views),
        },
        "svg_sizes": svg_sizes,
    }


