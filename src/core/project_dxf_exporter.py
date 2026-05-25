from __future__ import annotations

import os
from pathlib import Path
from math import ceil
from typing import Iterable
from datetime import datetime


def _prepare_ezdxf_cache() -> None:
    cache_home = Path.cwd() / ".cache"
    cache_home.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("XDG_CACHE_HOME", str(cache_home))


def _find_dim(geometry: dict, name: str, default: float = 0.0) -> float:
    for d in geometry.get("dimensions", []):
        if d.get("name") == name:
            return float(d.get("value_m", default))
    return default


def _find_part(geometry: dict, part_id: str) -> dict | None:
    return next((p for p in geometry.get("concrete", []) if p.get("part_id") == part_id), None)


def _wall_joint_meta(geometry: dict) -> tuple[str, bool, int, str]:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    wall = req_t.get("wall", {}) if isinstance(req_t, dict) and req_t.get("wall") else (t.get("wall", {}) if isinstance(t, dict) else {})
    jt_raw = str(wall.get("joint_type", "construccion")).strip().lower()
    has_ws = bool(wall.get("has_waterstop", True))
    ws_cm = int(round(float(wall.get("waterstop_width_cm", 20.0)))) if has_ws else 0
    jt_lbl = "EXPANSION" if jt_raw == "expansion" else "CONSTRUCCION"
    ws_lbl = f"WS {ws_cm}cm" if has_ws and ws_cm > 0 else "SIN WS"
    return jt_lbl, has_ws, ws_cm, ws_lbl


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


def _add_rect(msp, x: float, y: float, w: float, h: float, layer: str) -> None:
    pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    msp.add_lwpolyline(pts, dxfattribs={"layer": layer})


def _ensure_layer(doc, name: str, color: int, lineweight: int, linetype: str = "CONTINUOUS") -> None:
    if name in doc.layers:
        layer = doc.layers.get(name)
    else:
        layer = doc.layers.add(name, color=color, linetype=linetype)
    layer.dxf.color = color
    layer.dxf.lineweight = lineweight
    layer.dxf.linetype = linetype


def _ensure_text_style(doc, name: str, font: str = "OpenSans-Regular.ttf", width: float = 1.0) -> None:
    if name in doc.styles:
        sty = doc.styles.get(name)
    else:
        sty = doc.styles.new(name, dxfattribs={"font": font})
    sty.dxf.width = width


def _txt(msp, text: str, x: float, y: float, h: float, layer: str = "TEXTO", style: str = "RC_NOTE") -> None:
    msp.add_text(text, dxfattribs={"height": h, "layer": layer, "style": style}).set_placement((x, y))


def _add_linear_dim(
    msp, p1: tuple[float, float], p2: tuple[float, float], base: tuple[float, float], angle: float, dimstyle: str = "RC_DIM"
) -> None:
    try:
        dim = msp.add_linear_dim(
            base=base,
            p1=p1,
            p2=p2,
            angle=angle,
            dimstyle=dimstyle,
            dxfattribs={"layer": "COTAS"},
        )
        dim.render()
    except Exception:
        # Keep DXF export resilient across environments/CAD setups.
        pass


def _hatch_rect(msp, x: float, y: float, w: float, h: float, layer: str, pattern: str = "ANSI31", scale: float = 0.22) -> None:
    if w <= 0.0 or h <= 0.0:
        return
    try:
        hatch = msp.add_hatch(color=8, dxfattribs={"layer": layer})
        hatch.set_pattern_fill(pattern, scale=scale, angle=45)
        hatch.paths.add_polyline_path([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], is_closed=True)
    except Exception:
        pass


def _polyline_len2d(pts: list[tuple[float, float]]) -> float:
    if len(pts) < 2:
        return 0.0
    acc = 0.0
    for i in range(1, len(pts)):
        dx = pts[i][0] - pts[i - 1][0]
        dy = pts[i][1] - pts[i - 1][1]
        acc += (dx * dx + dy * dy) ** 0.5
    return acc


def _should_draw_in_view(rb: dict, view: str) -> bool:
    fam = str(rb.get("family", ""))
    # Filter by family for cleaner executive drawings.
    if view == "plan":
        return fam in {"W-H", "W-CORNER", "S-X", "S-Y", "R-X", "R-Y", "B-LONG-TOP", "B-LONG-BOT"}
    if view == "elev":
        return fam in {"W-V", "W-H", "S-X", "R-X", "B-LONG-TOP", "B-LONG-BOT", "B-EST"}
    if view == "sec":
        return fam in {"W-V", "W-H", "S-Y", "R-Y", "B-LONG-TOP", "B-LONG-BOT", "B-EST"}
    return False


def _is_beam_family(fam: str) -> bool:
    return fam in {"B-LONG-TOP", "B-LONG-BOT", "B-EST"}


def _project_pts(pts: list, view: str, ox: float, oy: float) -> list[tuple[float, float]]:
    if view == "plan":
        return [(ox + float(p[0]), oy + float(p[1])) for p in pts if p]
    if view == "elev":
        return [(ox + float(p[0]), oy + float(p[2])) for p in pts if p]
    return [(ox + float(p[1]), oy + float(p[2])) for p in pts if p]


def _bar_num(d_mm: float) -> str:
    pairs = [(9.5, "#3"), (12.7, "#4"), (15.9, "#5"), (19.1, "#6"), (22.2, "#7"), (25.4, "#8")]
    if d_mm <= 0.0:
        return "-"
    return min(pairs, key=lambda t: abs(t[0] - d_mm))[1]


def _schedule_specs(schedule: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for it in schedule.get("items", []):
        item_id = str(it.get("item_id", ""))
        if not item_id:
            continue
        dia = float(it.get("diameter_mm", 0.0))
        spacing_cm = int(round(float(it.get("spacing_m", 0.0)) * 100.0))
        out[item_id] = {
            "mark": str(it.get("mark", item_id)),
            "element": str(it.get("element", "")),
            "dia": dia,
            "spacing_cm": spacing_cm,
            "bar_num": _bar_num(dia),
            "len_cm": float(it.get("constructive_length_m", it.get("length_m", 0.0))) * 100.0,
        }
    return out


def _add_view_box(msp, x: float, y: float, w: float, h: float, title: str) -> None:
    _add_rect(msp, x - 0.25, y - 0.25, w + 0.50, h + 0.50, "MARCO")
    _txt(msp, title, x, y + h + 0.30, 0.16, style="RC_TITLE")


def _sample_for_iso(rebars: list[dict], max_total: int = 220) -> list[dict]:
    if len(rebars) <= max_total:
        return rebars
    by_family: dict[str, list[dict]] = {}
    for rb in rebars:
        fam = str(rb.get("family", rb.get("item_id", "")))
        by_family.setdefault(fam, []).append(rb)
    selected: list[dict] = []
    for fam, items in by_family.items():
        max_family = 36 if fam != "B-EST" else 16
        step = max(1, int(ceil(len(items) / max_family)))
        selected.extend(items[::step])
    return selected[:max_total]


def _iso_project(p: list[float]) -> tuple[float, float]:
    # Cabinet-style projection for a readable wireframe box.
    x = float(p[0]) - 0.42 * float(p[1])
    y = float(p[2]) + 0.24 * float(p[1])
    return (x, y)


def _draw_iso_wireframe(msp, rebars: Iterable[dict], x: float, y: float, w: float, h: float) -> None:
    segs: list[tuple[list[tuple[float, float]], str]] = []
    min_x = 1e9
    min_y = 1e9
    max_x = -1e9
    max_y = -1e9
    for rb in rebars:
        pts = rb.get("polyline") or [rb.get("start"), rb.get("end")]
        if not pts:
            continue
        layer = str(rb.get("layer", "ACERO_MURO"))
        out_pts: list[tuple[float, float]] = []
        for p in pts:
            if not p:
                continue
            q = _iso_project([float(p[0]), float(p[1]), float(p[2])])
            out_pts.append(q)
            min_x = min(min_x, q[0])
            min_y = min(min_y, q[1])
            max_x = max(max_x, q[0])
            max_y = max(max_y, q[1])
        if len(out_pts) >= 2:
            segs.append((out_pts, layer))
    if not segs:
        return
    dx = max(1e-6, max_x - min_x)
    dy = max(1e-6, max_y - min_y)
    s = min((w - 0.40) / dx, (h - 0.40) / dy)
    tx = x + 0.20 - min_x * s + ((w - 0.40) - dx * s) * 0.5
    ty = y + 0.20 - min_y * s + ((h - 0.40) - dy * s) * 0.5
    for pts, layer in segs:
        p2 = [(tx + px * s, ty + py * s) for px, py in pts]
        msp.add_lwpolyline(p2, dxfattribs={"layer": layer})


def _draw_cut_list(msp, schedule: dict, x: float, y: float, w: float) -> None:
    specs = _schedule_specs(schedule)
    order = ["W-V", "W-H", "W-CORNER", "S-X", "S-Y", "R-X", "R-Y", "B-LONG-TOP"]
    rows = [k for k in order if k in specs]
    if not rows:
        return
    _txt(msp, "DESPIECE BARRAS", x, y + 0.25, 0.16, style="RC_TITLE")
    yy = y - 0.25
    for fam in rows[:8]:
        sp = specs[fam]
        mark = sp["mark"]
        lab = f"[{mark}] {sp['element']} {sp['bar_num']}@{sp['spacing_cm']}cm"
        l_cm = int(round(float(sp["len_cm"])))
        x1 = x + 0.35
        x2 = x + w - 0.20
        yb = yy
        yt = yy + 0.13
        # Bracket + baseline, style similar to hand-made despiece references.
        msp.add_line((x1, yb), (x1, yt), dxfattribs={"layer": "ACERO_VIGA"})
        msp.add_line((x1, yt), (x2, yt), dxfattribs={"layer": "ACERO_VIGA"})
        msp.add_line((x1, yb), (x2, yb), dxfattribs={"layer": "TEXTO"})
        _txt(msp, lab, x, yy + 0.18, 0.12)
        _txt(msp, f"L={l_cm} cm", x + 2.75, yy + 0.02, 0.12)
        yy -= 0.55


def _draw_schedule_table(msp, schedule: dict, x: float, y_top: float) -> None:
    items = list(schedule.get("items", []))[:10]
    cols: list[tuple[str, float]] = [
        ("ID", 0.70),
        ("Elem", 0.90),
        ("#N", 0.55),
        ("O(mm)", 0.75),
        ("L(cm)", 0.80),
        ("s(cm)", 0.75),
        ("Cant", 0.80),
        ("kg/u", 0.80),
        ("Peso", 0.95),
    ]
    row_h = 0.34
    head_h = 0.38
    w = sum(cw for _, cw in cols)
    h = head_h + row_h * (len(items) + 1)
    y = y_top - h
    _add_rect(msp, x, y, w, h, "MARCO")
    msp.add_line((x, y_top - head_h), (x + w, y_top - head_h), dxfattribs={"layer": "MARCO"})
    xx = x
    for name, cw in cols:
        msp.add_line((xx, y), (xx, y_top), dxfattribs={"layer": "MARCO"})
        _txt(msp, name, xx + 0.06, y_top - 0.24, 0.12, style="RC_TITLE")
        xx += cw
    msp.add_line((x + w, y), (x + w, y_top), dxfattribs={"layer": "MARCO"})
    yy = y_top - head_h
    for _ in range(len(items) + 1):
        msp.add_line((x, yy), (x + w, yy), dxfattribs={"layer": "MARCO"})
        yy -= row_h
    for i, it in enumerate(items):
        yy = y_top - head_h - i * row_h - 0.24
        dia = float(it.get("diameter_mm", 0.0))
        qty = int(it.get("quantity", 0))
        wt = float(it.get("weight_total_kg", 0.0))
        kg_u = wt / qty if qty > 0 else 0.0
        vals = [
            str(it.get("mark", it.get("item_id", "-"))),
            str(it.get("element", "-"))[:6].upper(),
            _bar_num(dia),
            f"{dia:.1f}",
            f"{float(it.get('constructive_length_m', it.get('length_m', 0.0))*100.0):.0f}",
            f"{float(it.get('spacing_m', 0.0)*100.0):.0f}",
            f"{qty}",
            f"{kg_u:.2f}",
            f"{wt:.1f}",
        ]
        xx = x + 0.06
        for (_, cw), val in zip(cols, vals):
            _txt(msp, val, xx, yy, 0.11)
            xx += cw
    _txt(msp, "TABLA DE ACERO", x, y_top + 0.18, 0.14, style="RC_TITLE")


def _draw_title_block(msp, x: float, y: float, w: float, h: float, scale_text: str) -> None:
    _add_rect(msp, x, y, w, h, "MARCO")
    y1 = y + h * 0.55
    y2 = y + h * 0.30
    msp.add_line((x, y1), (x + w, y1), dxfattribs={"layer": "MARCO"})
    msp.add_line((x, y2), (x + w, y2), dxfattribs={"layer": "MARCO"})
    x_mid = x + w * 0.62
    msp.add_line((x_mid, y), (x_mid, y1), dxfattribs={"layer": "MARCO"})
    _txt(msp, "TANQUE RC - RECTANGULAR", x + 0.10, y + h - 0.22, 0.14, style="RC_TITLE")
    _txt(msp, "Plano tecnico parametrico", x + 0.10, y1 - 0.18, 0.12)
    _txt(msp, "Disciplina: Estructural", x + 0.10, y2 - 0.16, 0.11)
    _txt(msp, f"Escala: {scale_text}", x_mid + 0.10, y2 - 0.16, 0.11)
    _txt(msp, f"Fecha: {datetime.now().strftime('%Y-%m-%d')}", x_mid + 0.10, y1 - 0.18, 0.11)
    _txt(msp, "REV: A", x_mid + 0.10, y + 0.12, 0.11, style="RC_TITLE")


def _draw_d1d2_details(
    msp,
    x: float,
    y: float,
    geometry: dict,
    draw3d_rebars: list[dict],
    box_w: float = 2.8,
    box_h: float = 1.45,
) -> None:
    # D1 and D2: corner wall-slab joint with waterstop and corner bar.
    l_ext = _find_dim(geometry, "L_ext", 6.6)
    b_ext = _find_dim(geometry, "B_ext", 4.6)
    jt_lbl, has_ws, _ws_cm, ws_lbl = _wall_joint_meta(geometry)
    bars_sw: list[list[tuple[float, float]]] = []
    bars_se: list[list[tuple[float, float]]] = []
    for rb in draw3d_rebars:
        fam = str(rb.get("family", rb.get("item_id", "")))
        if fam != "W-CORNER":
            continue
        pts = rb.get("polyline") or [rb.get("start"), rb.get("end")]
        if not pts or len(pts) < 2:
            continue
        p0 = pts[1] if len(pts) > 2 else pts[0]
        x0 = float(p0[0])
        y0 = float(p0[1])
        # Use plan projection for real corner bars inside detail boxes.
        p2d = [(float(p[0]), float(p[1])) for p in pts if p]
        if x0 <= l_ext * 0.5 and y0 <= b_ext * 0.5:
            bars_sw.append(p2d)
        elif x0 >= l_ext * 0.5 and y0 <= b_ext * 0.5:
            bars_se.append(p2d)

    def _draw_local_corner_real_bars(local_bars: list[list[tuple[float, float]]], bx: float, by: float) -> None:
        if not local_bars:
            return
        # Fit up to two real bars into the sketch window.
        use = local_bars[:2]
        minx = min(pt[0] for poly in use for pt in poly)
        miny = min(pt[1] for poly in use for pt in poly)
        maxx = max(pt[0] for poly in use for pt in poly)
        maxy = max(pt[1] for poly in use for pt in poly)
        dx = max(1e-6, maxx - minx)
        dy = max(1e-6, maxy - miny)
        sx = (box_w - 1.1) / dx
        sy = (box_h - 0.85) / dy
        s = min(sx, sy)
        ox = bx + 0.45 - minx * s
        oy = by + 0.45 - miny * s
        for poly in use:
            pts = [(ox + px * s, oy + py * s) for px, py in poly]
            msp.add_lwpolyline(pts, dxfattribs={"layer": "ACERO_NUDO"})

    for i, label in enumerate(("D1", "D2")):
        bx = x + i * (box_w + 0.55)
        by = y
        _add_rect(msp, bx, by, box_w, box_h, "MARCO")
        _txt(msp, f"DETALLE {label}", bx + 0.08, by + box_h + 0.12, 0.12, style="RC_TITLE")
        # slab top and wall face lines
        msp.add_line((bx + 0.20, by + 0.35), (bx + box_w - 0.20, by + 0.35), dxfattribs={"layer": "CONCRETO"})
        msp.add_line((bx + 0.55, by + 0.25), (bx + 0.55, by + box_h - 0.20), dxfattribs={"layer": "CONCRETO"})
        # Real M3 bars projected from draw3d, fallback to symbolic if unavailable.
        local = bars_sw if i == 0 else bars_se
        _draw_local_corner_real_bars(local, bx, by)
        if not local:
            msp.add_line((bx + 0.45, by + 0.32), (bx + 0.88, by + 0.78), dxfattribs={"layer": "ACERO_NUDO"})
            msp.add_line((bx + 0.88, by + 0.78), (bx + 1.22, by + 0.78), dxfattribs={"layer": "ACERO_NUDO"})
        if has_ws:
            msp.add_circle((bx + 0.55, by + 0.35), 0.05, dxfattribs={"layer": "AGUA"})
        _txt(msp, ws_lbl, bx + 0.60, by + 0.42, 0.10)
        _txt(msp, f"M3 ({jt_lbl})", bx + 1.08, by + 0.74, 0.10)


def _choose_plot_scale(model_w_m: float, model_h_m: float, vp_w_mm: float, vp_h_mm: float) -> int:
    # Prefer executive scales; choose the first that fits both directions.
    for s in (50, 75, 100, 125):
        req_w_mm = (model_w_m * 1000.0) / s
        req_h_mm = (model_h_m * 1000.0) / s
        if req_w_mm <= vp_w_mm and req_h_mm <= vp_h_mm:
            return s
    return 150


def export_project_dxf(constructive_model: dict, output_path: Path) -> None:
    _prepare_ezdxf_cache()
    try:
        import ezdxf
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("ezdxf no disponible en el entorno.") from exc

    geometry = constructive_model.get("geometry", {})
    draw3d = constructive_model.get("draw3d", {})
    schedule = constructive_model.get("schedule", {})

    l_ext = _find_dim(geometry, "L_ext", 6.6)
    b_ext = _find_dim(geometry, "B_ext", 4.6)
    h_wall = _find_dim(geometry, "H", 4.0)
    h_water = max(0.0, min(_find_dim(geometry, "H_agua_max", h_wall), h_wall))
    e_wall = _find_dim(geometry, "e_muro", 0.3)
    t_slab = _find_dim(geometry, "e_losa", 0.3)
    t_roof = _find_dim(geometry, "e_tapa", 0.2)
    show_roof = _show_roof_in_drawings(geometry)
    show_beam = _show_beam_in_drawings(geometry)
    sched_items = list(schedule.get("items", []))
    if not show_roof:
        sched_items = [it for it in sched_items if str(it.get("element", "")).lower() != "tapa"]
    if not show_beam:
        sched_items = [it for it in sched_items if str(it.get("element", "")).lower() != "viga"]
    schedule_view = dict(schedule)
    schedule_view["items"] = sched_items
    h_tot = t_slab + h_wall + (t_roof if show_roof else 0.0)

    beam = _find_part(geometry, "beam")
    bx = by = bz = bl = bw = bh = 0.0
    if beam:
        bx, by, bz = [float(v) for v in beam.get("origin_m", [0.0, 0.0, 0.0])]
        bl, bw, bh = [float(v) for v in beam.get("dims_m", [0.0, 0.0, 0.0])]

    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 6  # meters
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LWDISPLAY"] = 1
    msp = doc.modelspace()
    _ensure_layer(doc, "CONCRETO", color=8, lineweight=35)
    _ensure_layer(doc, "AGUA", color=151, lineweight=20)
    _ensure_layer(doc, "VIGA", color=30, lineweight=30)
    _ensure_layer(doc, "ACERO_MURO", color=1, lineweight=13)
    _ensure_layer(doc, "ACERO_NUDO", color=30, lineweight=18)
    _ensure_layer(doc, "ACERO_LOSA", color=4, lineweight=13)
    _ensure_layer(doc, "ACERO_TAPA", color=6, lineweight=13)
    _ensure_layer(doc, "ACERO_VIGA", color=3, lineweight=13)
    _ensure_layer(doc, "COTAS", color=1, lineweight=20)
    _ensure_layer(doc, "TEXTO", color=7, lineweight=13)
    _ensure_layer(doc, "MARCO", color=7, lineweight=30)
    _ensure_text_style(doc, "RC_TITLE", font="OpenSans-Bold.ttf")
    _ensure_text_style(doc, "RC_NOTE", font="OpenSans-Regular.ttf")
    if "RC_DIM" not in doc.dimstyles:
        doc.dimstyles.new(
            "RC_DIM",
            dxfattribs={
                "dimtxsty": "RC_NOTE",
                "dimtxt": 0.12,
                "dimasz": 0.07,
                "dimexe": 0.08,
                "dimexo": 0.06,
                "dimclrd": 1,
                "dimclre": 1,
                "dimclrt": 1,
                "dimdec": 2,
            },
        )

    # PLAN VIEW (X,Y)
    plan_ox, plan_oy = 0.0, 0.0
    _add_rect(msp, plan_ox, plan_oy, l_ext, b_ext, "CONCRETO")
    _add_rect(
        msp,
        plan_ox + e_wall,
        plan_oy + e_wall,
        max(0.0, l_ext - 2.0 * e_wall),
        max(0.0, b_ext - 2.0 * e_wall),
        "AGUA",
    )
    if beam and show_beam:
        _add_rect(msp, plan_ox + bx, plan_oy + by, bl, bw, "VIGA")

    # ELEVATION VIEW (X,Z)
    elev_ox, elev_oy = 0.0, -(h_tot + 3.0)
    _add_rect(msp, elev_ox, elev_oy, l_ext, h_tot, "CONCRETO")
    _add_rect(
        msp,
        elev_ox + e_wall,
        elev_oy + t_slab,
        max(0.0, l_ext - 2.0 * e_wall),
        h_water,
        "AGUA",
    )
    if beam and show_beam:
        _add_rect(msp, elev_ox + bx, elev_oy + bz, bl, bh, "VIGA")
    # Concrete hatch (executive style) in cuts.
    _hatch_rect(msp, elev_ox, elev_oy, l_ext, t_slab, "CONCRETO", scale=0.16)
    if show_roof:
        _hatch_rect(msp, elev_ox, elev_oy + t_slab + h_wall, l_ext, t_roof, "CONCRETO", scale=0.16)
    _hatch_rect(msp, elev_ox, elev_oy + t_slab, e_wall, h_wall, "CONCRETO", scale=0.16)
    _hatch_rect(msp, elev_ox + l_ext - e_wall, elev_oy + t_slab, e_wall, h_wall, "CONCRETO", scale=0.16)

    # TRANSVERSE SECTION VIEW (Y,Z)
    sec_ox, sec_oy = l_ext + 3.0, -(h_tot + 3.0)
    _add_rect(msp, sec_ox, sec_oy, b_ext, h_tot, "CONCRETO")
    _add_rect(
        msp,
        sec_ox + e_wall,
        sec_oy + t_slab,
        max(0.0, b_ext - 2.0 * e_wall),
        h_water,
        "AGUA",
    )
    if beam and show_beam:
        _add_rect(msp, sec_ox + by, sec_oy + bz, bw, bh, "VIGA")
    _hatch_rect(msp, sec_ox, sec_oy, b_ext, t_slab, "CONCRETO", scale=0.16)
    if show_roof:
        _hatch_rect(msp, sec_ox, sec_oy + t_slab + h_wall, b_ext, t_roof, "CONCRETO", scale=0.16)
    _hatch_rect(msp, sec_ox, sec_oy + t_slab, e_wall, h_wall, "CONCRETO", scale=0.16)
    _hatch_rect(msp, sec_ox + b_ext - e_wall, sec_oy + t_slab, e_wall, h_wall, "CONCRETO", scale=0.16)

    # Rebar projections from draw3d, decimated by family for readable executive DXF.
    rebars = list(draw3d.get("rebars", []))
    by_family: dict[str, list[dict]] = {}
    for rb in rebars:
        fam = str(rb.get("family", rb.get("item_id", "")))
        if (not show_roof) and fam in {"R-X", "R-Y"}:
            continue
        if (not show_beam) and _is_beam_family(fam):
            continue
        by_family.setdefault(fam, []).append(rb)
    selected_rebars: list[dict] = []
    for fam, items in by_family.items():
        max_family = 10 if fam not in {"W-CORNER", "B-EST"} else (8 if fam == "W-CORNER" else 6)
        step = max(1, int(ceil(len(items) / max_family)))
        selected_rebars.extend(items[::step])

    for rb in selected_rebars:
        pts = rb.get("polyline") or [rb.get("start"), rb.get("end")]
        if not pts:
            continue
        fam = str(rb.get("family", rb.get("item_id", "")))
        layer = "ACERO_NUDO" if fam == "W-CORNER" else str(rb.get("layer", "ACERO_VIGA"))
        if layer not in doc.layers:
            doc.layers.add(layer)

        plan_pts = _project_pts(pts, "plan", plan_ox, plan_oy)
        elev_pts = _project_pts(pts, "elev", elev_ox, elev_oy)
        sec_pts = _project_pts(pts, "sec", sec_ox, sec_oy)

        if _should_draw_in_view(rb, "plan") and len(plan_pts) >= 2 and _polyline_len2d(plan_pts) >= 0.08:
            msp.add_lwpolyline(plan_pts, dxfattribs={"layer": layer})
        if _should_draw_in_view(rb, "elev") and len(elev_pts) >= 2 and _polyline_len2d(elev_pts) >= 0.08:
            msp.add_lwpolyline(elev_pts, dxfattribs={"layer": layer})
        if _should_draw_in_view(rb, "sec") and len(sec_pts) >= 2 and _polyline_len2d(sec_pts) >= 0.08:
            msp.add_lwpolyline(sec_pts, dxfattribs={"layer": layer})

    # View boxes and titles for technical sheet readability.
    _add_view_box(msp, plan_ox, plan_oy, l_ext, b_ext, "VISTA PLANTA")
    _add_view_box(msp, elev_ox, elev_oy, l_ext, h_tot, "VISTA ELEVACION")
    _add_view_box(msp, sec_ox, sec_oy, b_ext, h_tot, "VISTA CORTE TRANSVERSAL")

    # Isometric wireframe rebar view (top-right), similar to reference intent.
    iso_ox = sec_ox + b_ext + 2.4
    iso_oy = plan_oy
    iso_w = max(4.6, l_ext * 0.90)
    iso_h = max(4.6, b_ext * 0.90)
    _add_view_box(msp, iso_ox, iso_oy, iso_w, iso_h, "VISTA 3D")
    _draw_iso_wireframe(msp, _sample_for_iso(selected_rebars), iso_ox, iso_oy, iso_w, iso_h)

    # Native CAD dimensions improve readability in AutoCAD.
    _add_linear_dim(msp, (plan_ox, plan_oy), (plan_ox + l_ext, plan_oy), (plan_ox, plan_oy - 0.85), 0.0, dimstyle="RC_DIM")
    _add_linear_dim(msp, (plan_ox, plan_oy), (plan_ox, plan_oy + b_ext), (plan_ox - 0.85, plan_oy), 90.0, dimstyle="RC_DIM")
    _add_linear_dim(msp, (elev_ox, elev_oy), (elev_ox + l_ext, elev_oy), (elev_ox, elev_oy - 0.75), 0.0, dimstyle="RC_DIM")
    _add_linear_dim(msp, (elev_ox, elev_oy), (elev_ox, elev_oy + h_tot), (elev_ox - 0.75, elev_oy), 90.0, dimstyle="RC_DIM")
    _add_linear_dim(msp, (sec_ox, sec_oy), (sec_ox + b_ext, sec_oy), (sec_ox, sec_oy - 0.75), 0.0, dimstyle="RC_DIM")
    _add_linear_dim(msp, (sec_ox, sec_oy), (sec_ox, sec_oy + h_tot), (sec_ox - 0.75, sec_oy), 90.0, dimstyle="RC_DIM")

    # Titles and notes.
    _txt(msp, "PLANO PROYECTO TANQUE RC", 0.0, 1.1, 0.25, style="RC_TITLE")
    _txt(msp, "UNIDADES: METROS | MODELO 1:1", 0.0, 0.45, 0.14)
    _txt(msp, "WATERSTOP", sec_ox - 1.8, elev_oy + t_slab + 0.05, 0.14, style="RC_TITLE")
    jt_lbl, _has_ws, _ws_cm, ws_lbl = _wall_joint_meta(geometry)
    pj = _find_dim(geometry, "P_junta_muro_losa", 2.0 * (_find_dim(geometry, "L_int", l_ext - 2.0 * e_wall) + _find_dim(geometry, "B_int", b_ext - 2.0 * e_wall)))

    # Compact schedule labels.
    y_text = elev_oy - 0.55
    for it in schedule_view.get("items", [])[:18]:
        mark = str(it.get("mark", "-"))
        dia = int(it.get("diameter_mm", 0))
        qty = int(it.get("quantity", 0))
        layer = {
            "muro": "ACERO_MURO",
            "losa": "ACERO_LOSA",
            "tapa": "ACERO_TAPA",
            "viga": "ACERO_VIGA",
        }.get(str(it.get("element")), "TEXTO")
        msp.add_text(
            f"{mark} phi{dia} n={qty}",
            dxfattribs={"height": 0.14, "layer": layer},
        ).set_placement((0.0, y_text))
        y_text -= 0.22

    # Mark annotations in views (M1/M2/M3/L1/L2/T1/T2 style).
    specs = _schedule_specs(schedule_view)
    if "W-CORNER" in specs:
        s = specs["W-CORNER"]
        _txt(
            msp,
            f"M3 por perimetro junta: Pj={pj:.2f}m, s={s['spacing_cm']}cm, N={int(next((it.get('quantity', 0) for it in schedule_view.get('items', []) if str(it.get('item_id'))=='W-CORNER'), 0))} | {jt_lbl} | {ws_lbl}",
            plan_ox,
            plan_oy + b_ext + 0.62,
            0.12,
            style="RC_NOTE",
        )
    if "W-V" in specs:
        s = specs["W-V"]
        msp.add_text(f"[{s['mark']}] {s['bar_num']}@{s['spacing_cm']}cm", dxfattribs={"height": 0.13, "layer": "TEXTO"}).set_placement((elev_ox + 0.35, elev_oy + t_slab + 0.9))
    if "W-H" in specs:
        s = specs["W-H"]
        msp.add_text(f"[{s['mark']}] {s['bar_num']}@{s['spacing_cm']}cm", dxfattribs={"height": 0.13, "layer": "TEXTO"}).set_placement((sec_ox + 0.35, sec_oy + t_slab + 1.05))
    if "W-CORNER" in specs:
        s = specs["W-CORNER"]
        msp.add_text(f"[{s['mark']}] {s['bar_num']}@{s['spacing_cm']}cm", dxfattribs={"height": 0.13, "layer": "TEXTO"}).set_placement((plan_ox + 0.2, plan_oy + 0.2))
    if "S-X" in specs:
        s = specs["S-X"]
        msp.add_text(f"[{s['mark']}] {s['bar_num']}@{s['spacing_cm']}cm", dxfattribs={"height": 0.13, "layer": "TEXTO"}).set_placement((plan_ox + l_ext * 0.45, plan_oy + 0.18))
    if "S-Y" in specs:
        s = specs["S-Y"]
        msp.add_text(f"[{s['mark']}] {s['bar_num']}@{s['spacing_cm']}cm", dxfattribs={"height": 0.13, "layer": "TEXTO"}).set_placement((plan_ox + 0.25, plan_oy + b_ext * 0.45))
    if show_roof and "R-X" in specs:
        s = specs["R-X"]
        msp.add_text(f"[{s['mark']}] {s['bar_num']}@{s['spacing_cm']}cm", dxfattribs={"height": 0.13, "layer": "TEXTO"}).set_placement((elev_ox + l_ext * 0.58, elev_oy + h_tot - 0.25))
    if show_roof and "R-Y" in specs:
        s = specs["R-Y"]
        msp.add_text(f"[{s['mark']}] {s['bar_num']}@{s['spacing_cm']}cm", dxfattribs={"height": 0.13, "layer": "TEXTO"}).set_placement((sec_ox + b_ext * 0.45, sec_oy + h_tot - 0.25))

    # Graphical bar cut-list panel.
    cut_x = iso_ox + iso_w + 1.0
    cut_y = plan_oy + iso_h - 0.1
    _draw_cut_list(msp, schedule_view, cut_x, cut_y, w=4.9)
    _draw_schedule_table(msp, schedule_view, cut_x, cut_y - 4.8)

    # Frame in modelspace to avoid "floating" appearance.
    title_w = 5.6
    title_h = 1.8
    title_x = sec_ox + b_ext - title_w
    title_y = sec_oy - 2.5
    detail_x = title_x - 6.2
    detail_y = title_y
    detail_w = 2.8 * 2 + 0.55
    detail_h = 1.45 + 0.30

    x_min = min(plan_ox, elev_ox, sec_ox, title_x, detail_x) - 1.2
    y_min = min(elev_oy, sec_oy) - 5.6
    x_max = max(plan_ox + l_ext, sec_ox + b_ext, iso_ox + iso_w, cut_x + 7.2, title_x + title_w, detail_x + detail_w) + 1.2
    y_max = max(plan_oy + b_ext, 1.3, title_y + title_h, detail_y + detail_h) + 0.8

    vp_w_mm = 390.0
    vp_h_mm = 250.0
    plot_scale = _choose_plot_scale(x_max - x_min, y_max - y_min, vp_w_mm, vp_h_mm)
    scale_text = f"1:{plot_scale}"
    _draw_title_block(msp, title_x, title_y, title_w, title_h, scale_text=scale_text)
    _draw_d1d2_details(msp, detail_x, detail_y, geometry=geometry, draw3d_rebars=selected_rebars)
    _add_rect(msp, x_min, y_min, x_max - x_min, y_max - y_min, "MARCO")

    # A3 paperspace with viewport for immediate plotting in AutoCAD.
    layout_name = "A3"
    if layout_name in doc.layouts:
        psp = doc.layouts.get(layout_name)
    else:
        psp = doc.layouts.new(layout_name)
    psp.page_setup(size=(420, 297), margins=(10, 10, 10, 10), units="mm", name="A3", device="DWG To PDF.pc3")
    psp.reset_viewports()
    try:
        psp.add_viewport(
            center=(210.0, 148.5),
            size=(vp_w_mm, vp_h_mm),
            view_center_point=((x_min + x_max) * 0.5, (y_min + y_max) * 0.5),
            view_height=max(1.0, (vp_h_mm * plot_scale) / 1000.0),
            status=2,
            dxfattribs={"layer": "MARCO"},
        )
    except Exception:
        pass

    doc.saveas(output_path)
