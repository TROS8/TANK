from __future__ import annotations


def _show_beam_in_drawings(geometry: dict) -> bool:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    beam = req_t.get("beam", {}) if isinstance(req_t, dict) and req_t.get("beam") else (t.get("beam", {}) if isinstance(t, dict) else {})
    for k in ("show_beam_on_drawings", "show_beam", "mostrar_viga"):
        if k in beam:
            return bool(beam.get(k))
    return True


def _show_roof_in_drawings(geometry: dict) -> bool:
    req_t = geometry.get("request_trace", {})
    t = geometry.get("input_trace", {})
    roof = req_t.get("roof", {}) if isinstance(req_t, dict) and req_t.get("roof") else (t.get("roof", {}) if isinstance(t, dict) else {})
    for k in ("show_roof_on_drawings", "show_roof", "mostrar_tapa"):
        if k in roof:
            return bool(roof.get(k))
    return True


def build_project_draw3d(geometry: dict) -> dict:
    concrete = geometry.get("concrete", [])
    rebars = geometry.get("rebars", [])
    covers = geometry.get("covers", {})

    meshes: list[dict] = []
    for c in concrete:
        if c.get("kind") == "shell":
            # The shell is represented by explicit wall parts so 3D is a real hollow tank body.
            continue
        meshes.append(
            {
                "id": c["part_id"],
                "type": "box",
                "kind": c["kind"],
                "dims": list(c["dims_m"]),
                "origin": list(c["origin_m"]),
            }
        )

    shell = next((c for c in concrete if c.get("part_id") == "tank_shell"), None)
    slab = next((c for c in concrete if c.get("part_id") == "slab"), None)
    roof = next((c for c in concrete if c.get("part_id") == "roof"), None)
    beam = next((c for c in concrete if c.get("part_id") == "beam"), None)

    l_ext = float(shell["dims_m"][0]) if shell else 6.6
    b_ext = float(shell["dims_m"][1]) if shell else 4.6
    h_wall = float(shell["dims_m"][2]) if shell else 4.0
    t_slab = float(slab["dims_m"][2]) if slab else 0.3
    t_roof = float(roof["dims_m"][2]) if roof else 0.2

    wall_cover_inner = max(0.02, float(covers.get("wall_inner_m", 0.05)))
    wall_cover_outer = max(0.02, float(covers.get("wall_outer_m", 0.05)))
    slab_cover_bottom = max(0.02, float(covers.get("slab_bottom_m", 0.05)))
    roof_cover_top = max(0.02, float(covers.get("roof_top_m", 0.04)))
    beam_cover_top = max(0.02, float(covers.get("beam_top_m", 0.05)))
    beam_cover_bottom = max(0.02, float(covers.get("beam_bottom_m", 0.05)))

    clear = max(wall_cover_inner, wall_cover_outer, slab_cover_bottom, roof_cover_top)
    t_wall = max(0.05, (l_ext - (float(shell["inner_dims_m"][0]) if shell and shell.get("inner_dims_m") else (l_ext - 0.6))) / 2.0)
    z_wall_bot = t_slab
    z_wall_top = t_slab + h_wall
    z_slab_bot = 0.0
    z_roof_top = t_slab + h_wall + t_roof

    rebar_lines: list[dict] = []
    bar_seq: dict[str, int] = {}
    layer_by_element = {
        "muro": "ACERO_MURO",
        "losa": "ACERO_LOSA",
        "tapa": "ACERO_TAPA",
        "viga": "ACERO_VIGA",
    }
    mm_to_m = 1.0 / 1000.0

    def _hook_len_m(dia_mm: int) -> float:
        # MVP constructivo: gancho de 12db.
        return max(0.08, 12.0 * dia_mm * mm_to_m)

    def _lap_len_m(dia_mm: int) -> float:
        # MVP constructivo: traslape de 40db.
        return max(0.25, 40.0 * dia_mm * mm_to_m)

    def _ld_len_m(dia_mm: int) -> float:
        # MVP constructivo: desarrollo de 45db.
        return max(0.30, 45.0 * dia_mm * mm_to_m)

    def _detailing_for_family(fam: str, dia_mm: int) -> dict:
        zone = "general"
        role = "distribution"
        if fam.startswith("W-"):
            zone = "muro"
            role = "main" if fam == "W-V" else "distribution"
        elif fam.startswith("S-"):
            zone = "losa"
        elif fam.startswith("R-"):
            zone = "tapa"
        elif fam.startswith("B-"):
            zone = "viga"
            role = "stirrup" if fam == "B-EST" else "main"
        return {
            "zone": zone,
            "role": role,
            "hook_length_m": _hook_len_m(dia_mm),
            "lap_length_m": _lap_len_m(dia_mm),
            "development_length_m": _ld_len_m(dia_mm),
        }

    def push_bar(
        fam: str,
        element: str,
        dia: int,
        start: list[float],
        end: list[float],
        mark: str,
        spacing_m: float,
        polyline: list[list[float]] | None = None,
    ) -> None:
        idx = bar_seq.get(fam, 0) + 1
        bar_seq[fam] = idx
        line = polyline or [start, end]
        detailing = _detailing_for_family(fam, dia)
        rebar_lines.append(
            {
                "id": fam,
                "item_id": fam,
                "family": fam,
                "mark": mark,
                "bar_id": f"{fam}-{idx:04d}",
                "element": element,
                "spacing_m": spacing_m,
                "diameter_mm": dia,
                "layer": layer_by_element.get(element, "ACERO"),
                "start": start,
                "end": end,
                "polyline": line,
                "detailing": detailing,
            }
        )

    instances: list[dict] = []
    for r in rebars:
        fam = str(r["family_id"])
        mark = str(r.get("mark", fam))
        qty = max(1, int(r["quantity"]))
        spacing = float(r["spacing_m"])
        dia = int(r["diameter_mm"])
        element = r["element"]

        if fam == "W-V":
            x0 = max(wall_cover_outer, t_wall + wall_cover_inner)
            y0 = max(wall_cover_outer, t_wall + wall_cover_inner)
            y_south_outer = wall_cover_outer
            y_south_inner = max(wall_cover_outer, t_wall - wall_cover_inner)
            x_west_outer = wall_cover_outer
            x_west_inner = max(wall_cover_outer, t_wall - wall_cover_inner)
            count = 0
            kx = 0
            ky = 0
            while count < qty:
                x = min(max(x0, x0 + kx * spacing), l_ext - x0)
                y = min(max(y0, y0 + ky * spacing), b_ext - y0)
                placements = [
                    ([x, y_south_outer, z_slab_bot + slab_cover_bottom], [x, y_south_outer, z_wall_top - roof_cover_top]),  # south outer
                    ([x, y_south_inner, z_slab_bot + slab_cover_bottom], [x, y_south_inner, z_wall_top - roof_cover_top]),  # south inner
                    ([x, b_ext - y_south_outer, z_slab_bot + slab_cover_bottom], [x, b_ext - y_south_outer, z_wall_top - roof_cover_top]),  # north outer
                    ([x, b_ext - y_south_inner, z_slab_bot + slab_cover_bottom], [x, b_ext - y_south_inner, z_wall_top - roof_cover_top]),  # north inner
                    ([x_west_outer, y, z_slab_bot + slab_cover_bottom], [x_west_outer, y, z_wall_top - roof_cover_top]),  # west outer
                    ([x_west_inner, y, z_slab_bot + slab_cover_bottom], [x_west_inner, y, z_wall_top - roof_cover_top]),  # west inner
                    ([l_ext - x_west_outer, y, z_slab_bot + slab_cover_bottom], [l_ext - x_west_outer, y, z_wall_top - roof_cover_top]),  # east outer
                    ([l_ext - x_west_inner, y, z_slab_bot + slab_cover_bottom], [l_ext - x_west_inner, y, z_wall_top - roof_cover_top]),  # east inner
                ]
                for p0, p1 in placements:
                    if count >= qty:
                        break
                    push_bar(fam, element, dia, p0, p1, mark, spacing)
                    count += 1
                kx += 1
                ky += 1
        elif fam == "W-H":
            z0 = z_wall_bot + wall_cover_outer
            y_south_outer = wall_cover_outer
            y_south_inner = max(wall_cover_outer, t_wall - wall_cover_inner)
            x_west_outer = wall_cover_outer
            x_west_inner = max(wall_cover_outer, t_wall - wall_cover_inner)
            per_level = max(1, (qty + 7) // 8)
            count = 0
            for k in range(per_level):
                z = min(z0 + k * spacing, z_wall_top - roof_cover_top)
                placements = [
                    ([wall_cover_outer, y_south_outer, z], [l_ext - wall_cover_outer, y_south_outer, z]),
                    ([wall_cover_outer, y_south_inner, z], [l_ext - wall_cover_outer, y_south_inner, z]),
                    ([wall_cover_outer, b_ext - y_south_outer, z], [l_ext - wall_cover_outer, b_ext - y_south_outer, z]),
                    ([wall_cover_outer, b_ext - y_south_inner, z], [l_ext - wall_cover_outer, b_ext - y_south_inner, z]),
                    ([x_west_outer, wall_cover_outer, z], [x_west_outer, b_ext - wall_cover_outer, z]),
                    ([x_west_inner, wall_cover_outer, z], [x_west_inner, b_ext - wall_cover_outer, z]),
                    ([l_ext - x_west_outer, wall_cover_outer, z], [l_ext - x_west_outer, b_ext - wall_cover_outer, z]),
                    ([l_ext - x_west_inner, wall_cover_outer, z], [l_ext - x_west_inner, b_ext - wall_cover_outer, z]),
                ]
                for p0, p1 in placements:
                    if count >= qty:
                        break
                    push_bar(fam, element, dia, p0, p1, mark, spacing)
                    count += 1
        elif fam == "W-CORNER":
            # Real corner joint bars: slab-to-wall bent bars at each corner and level.
            # Geometry is a 3-point polyline:
            # p0 (inside slab) -> p1 (wall/slab joint corner) -> p2 (vertical leg in wall).
            z0 = t_slab + clear
            arm = max(0.30, min(0.80, 0.35 * min(l_ext, b_ext)))
            arm_v = max(0.25, min(arm, h_wall - 2.0 * clear))
            slab_z = z_slab_bot + slab_cover_bottom
            joint_z = t_slab + clear * 0.35
            dxy = 0.70 * arm
            for idx in range(qty):
                k = idx // 4
                c = idx % 4
                # Keep bars in the slab-wall joint zone (base), spreading along corner bisector.
                _zj_ref = min(z0 + k * spacing, t_slab + h_wall - clear - arm_v)
                zj = min(joint_z, _zj_ref)
                zv = zj + arm_v
                off = min(0.02 + k * spacing * 0.25, 0.35 * arm)
                if c == 0:  # SW
                    p1 = [clear + off, clear + off, zj]
                    p0 = [min(l_ext - clear, p1[0] + dxy), min(b_ext - clear, p1[1] + dxy), slab_z]
                elif c == 1:  # SE
                    p1 = [l_ext - clear - off, clear + off, zj]
                    p0 = [max(clear, p1[0] - dxy), min(b_ext - clear, p1[1] + dxy), slab_z]
                elif c == 2:  # NE
                    p1 = [l_ext - clear - off, b_ext - clear - off, zj]
                    p0 = [max(clear, p1[0] - dxy), max(clear, p1[1] - dxy), slab_z]
                else:  # NW
                    p1 = [clear + off, b_ext - clear - off, zj]
                    p0 = [min(l_ext - clear, p1[0] + dxy), max(clear, p1[1] - dxy), slab_z]
                p2 = [p1[0], p1[1], zv]
                push_bar(fam, element, dia, p0, p2, mark, spacing, polyline=[p0, p1, p2])
        elif fam in {"S-X", "R-X"}:
            z = slab_cover_bottom if fam == "S-X" else z_roof_top - roof_cover_top
            for k in range(qty):
                y = min(clear + k * spacing, b_ext - clear)
                push_bar(fam, element, dia, [clear, y, z], [l_ext - clear, y, z], mark, spacing)
        elif fam in {"S-Y", "R-Y"}:
            z = slab_cover_bottom if fam == "S-Y" else z_roof_top - roof_cover_top
            for k in range(qty):
                x = min(clear + k * spacing, l_ext - clear)
                push_bar(fam, element, dia, [x, clear, z], [x, b_ext - clear, z], mark, spacing)
        elif fam in {"B-LONG-TOP", "B-LONG-BOT"} and beam:
            bx, by, bz = [float(v) for v in beam["origin_m"]]
            bl, bw, bh = [float(v) for v in beam["dims_m"]]
            z = bz + (bh - beam_cover_top if fam == "B-LONG-TOP" else beam_cover_bottom)
            y = by + bw / 2.0
            hook = min(0.12, max(0.05, bh * 0.25))
            n = max(1, qty)
            for k in range(n):
                off = 0.0 if n == 1 else (k / (n - 1) - 0.5) * (bw - 2 * clear)
                if fam == "B-LONG-TOP":
                    p0 = [bx + clear, y + off, z - hook]
                    p1 = [bx + clear, y + off, z]
                    p2 = [bx + bl - clear, y + off, z]
                    p3 = [bx + bl - clear, y + off, z - hook]
                else:
                    p0 = [bx + clear, y + off, z + hook]
                    p1 = [bx + clear, y + off, z]
                    p2 = [bx + bl - clear, y + off, z]
                    p3 = [bx + bl - clear, y + off, z + hook]
                push_bar(fam, element, dia, p0, p3, mark, spacing, polyline=[p0, p1, p2, p3])
        elif fam == "B-EST" and beam:
            bx, by, bz = [float(v) for v in beam["origin_m"]]
            bl, bw, bh = [float(v) for v in beam["dims_m"]]
            n = max(1, qty)
            for k in range(n):
                x = min(bx + clear + k * spacing, bx + bl - clear)
                # Closed stirrup on full beam section perimeter (matches schedule bar length baseline).
                p0 = [x, by, bz]
                p1 = [x, by + bw, bz]
                p2 = [x, by + bw, bz + bh]
                p3 = [x, by, bz + bh]
                p4 = [x, by, bz]
                push_bar(
                    fam, element, dia, p0, p4, mark, spacing, polyline=[p0, p1, p2, p3, p4]
                )
        else:
            blen = float(r["bar_length_m"])
            push_bar(fam, element, dia, [0.0, 0.0, 0.0], [blen, 0.0, 0.0], mark, spacing)

        instances.append(
            {
                "family": fam,
                "mark": mark,
                "element": element,
                "zone": _detailing_for_family(fam, dia)["zone"],
                "role": _detailing_for_family(fam, dia)["role"],
                "diameter_mm": dia,
                "count": qty,
                "spacing_m": spacing,
            }
        )

    if not _show_beam_in_drawings(geometry):
        meshes = [m for m in meshes if str(m.get("id")) != "beam"]
        rebar_lines = [rb for rb in rebar_lines if not str(rb.get("family", rb.get("item_id", ""))).startswith("B-")]
        instances = [ins for ins in instances if not str(ins.get("family", "")).startswith("B-")]

    if not _show_roof_in_drawings(geometry):
        meshes = [m for m in meshes if str(m.get("id")) != "roof"]
        rebar_lines = [rb for rb in rebar_lines if not str(rb.get("family", rb.get("item_id", ""))).startswith("R-")]
        instances = [ins for ins in instances if not str(ins.get("family", "")).startswith("R-")]

    return {"meshes": meshes, "rebars": rebar_lines, "instances": instances}
