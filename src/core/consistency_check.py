from __future__ import annotations


def build_model_consistency(geometry: dict, draw3d: dict, schedule: dict) -> dict:
    by_geom: dict[str, int] = {}
    for fam in geometry.get("rebars", []):
        by_geom[str(fam["family_id"])] = int(fam["quantity"])

    by_draw: dict[str, int] = {}
    by_length: dict[str, float] = {}

    def _polyline_len(points: list[list[float]]) -> float:
        if not points or len(points) < 2:
            return 0.0
        total = 0.0
        for i in range(1, len(points)):
            a = points[i - 1]
            b = points[i]
            dx = float(b[0]) - float(a[0])
            dy = float(b[1]) - float(a[1])
            dz = float(b[2]) - float(a[2])
            total += (dx * dx + dy * dy + dz * dz) ** 0.5
        return total

    for rb in draw3d.get("rebars", []):
        fam = str(rb.get("item_id", rb.get("id", "")))
        by_draw[fam] = by_draw.get(fam, 0) + 1
        poly = rb.get("polyline")
        if isinstance(poly, list) and len(poly) >= 2:
            by_length[fam] = by_length.get(fam, 0.0) + _polyline_len(poly)
        else:
            s = rb.get("start", [0.0, 0.0, 0.0])
            e = rb.get("end", [0.0, 0.0, 0.0])
            dx = float(e[0]) - float(s[0])
            dy = float(e[1]) - float(s[1])
            dz = float(e[2]) - float(s[2])
            by_length[fam] = by_length.get(fam, 0.0) + (dx * dx + dy * dy + dz * dz) ** 0.5

    by_sched: dict[str, int] = {}
    by_sched_len: dict[str, float] = {}
    for it in schedule.get("items", []):
        fam = str(it["item_id"])
        by_sched[fam] = int(it["quantity"])
        by_sched_len[fam] = float(it.get("length_m", 0.0)) * int(it.get("quantity", 0))

    families = sorted(set(by_geom) | set(by_draw) | set(by_sched))
    rows: list[dict] = []
    ok = True
    for fam in families:
        geom_q = by_geom.get(fam, 0)
        draw_q = by_draw.get(fam, 0)
        sch_q = by_sched.get(fam, 0)
        draw_len = by_length.get(fam, 0.0)
        sch_len = by_sched_len.get(fam, 0.0)
        q_ok = geom_q == sch_q and draw_q == sch_q
        len_ok = sch_len <= 0.0 or abs(draw_len - sch_len) / sch_len <= 0.25
        fam_ok = q_ok and len_ok
        ok = ok and fam_ok
        rows.append(
            {
                "item_id": fam,
                "qty_geometry": geom_q,
                "qty_schedule": sch_q,
                "qty_draw3d": draw_q,
                "length_schedule_m": sch_len,
                "length_draw3d_m": draw_len,
                "ok": fam_ok,
            }
        )

    return {"ok": ok, "by_item": rows}
