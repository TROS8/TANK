from __future__ import annotations

from math import sqrt


def _dot(a: list[float], b: list[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _sub(a: list[float], b: list[float]) -> list[float]:
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _norm(v: list[float]) -> float:
    return sqrt(_dot(v, v))


def _unit(v: list[float]) -> list[float]:
    n = _norm(v)
    if n < 1e-12:
        return [0.0, 0.0, 0.0]
    return [v[0] / n, v[1] / n, v[2] / n]


def _segment_distance(p1: list[float], q1: list[float], p2: list[float], q2: list[float]) -> float:
    u = _sub(q1, p1)
    v = _sub(q2, p2)
    w = _sub(p1, p2)
    a = _dot(u, u)
    b = _dot(u, v)
    c = _dot(v, v)
    d = _dot(u, w)
    e = _dot(v, w)
    den = a * c - b * b
    s_n = 0.0
    t_n = 0.0
    s_d = den
    t_d = den
    if den < 1e-12:
        s_n = 0.0
        s_d = 1.0
        t_n = e
        t_d = c
    else:
        s_n = b * e - c * d
        t_n = a * e - b * d
        if s_n < 0.0:
            s_n = 0.0
            t_n = e
            t_d = c
        elif s_n > s_d:
            s_n = s_d
            t_n = e + b
            t_d = c
    if t_n < 0.0:
        t_n = 0.0
        if -d < 0.0:
            s_n = 0.0
        elif -d > a:
            s_n = s_d
        else:
            s_n = -d
            s_d = a
    elif t_n > t_d:
        t_n = t_d
        if (-d + b) < 0.0:
            s_n = 0.0
        elif (-d + b) > a:
            s_n = s_d
        else:
            s_n = -d + b
            s_d = a
    sc = 0.0 if abs(s_n) < 1e-12 else s_n / s_d
    tc = 0.0 if abs(t_n) < 1e-12 else t_n / t_d
    dp = [w[0] + sc * u[0] - tc * v[0], w[1] + sc * u[1] - tc * v[1], w[2] + sc * u[2] - tc * v[2]]
    return sqrt(_dot(dp, dp))


def _segments_from_bar(bar: dict) -> list[tuple[list[float], list[float]]]:
    pl = bar.get("polyline") or [bar.get("start"), bar.get("end")]
    pts: list[list[float]] = []
    for p in pl:
        if not p or len(p) < 3:
            continue
        pts.append([float(p[0]), float(p[1]), float(p[2])])
    out: list[tuple[list[float], list[float]]] = []
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        if _norm(_sub(b, a)) > 1e-9:
            out.append((a, b))
    if not out and bar.get("start") and bar.get("end"):
        s = [float(v) for v in bar["start"]]
        e = [float(v) for v in bar["end"]]
        if _norm(_sub(e, s)) > 1e-9:
            out.append((s, e))
    return out


def _min_distance_between_bars(a: dict, b: dict) -> tuple[float, float]:
    seg_a = _segments_from_bar(a)
    seg_b = _segments_from_bar(b)
    if not seg_a or not seg_b:
        return 1e9, 0.0
    dmin = 1e9
    min_abs_dot = 1.0
    for p1, q1 in seg_a:
        ua = _unit(_sub(q1, p1))
        for p2, q2 in seg_b:
            ub = _unit(_sub(q2, p2))
            d = _segment_distance(p1, q1, p2, q2)
            if d < dmin:
                dmin = d
                min_abs_dot = abs(_dot(ua, ub))
    return dmin, min_abs_dot


def _ignore_pair(a: dict, b: dict, abs_dot: float, dist: float, lim: float) -> bool:
    # Ignorar amarres/nudos y cruces ortogonales que son encuentros constructivos esperados
    fam_a = str(a.get("family", ""))
    fam_b = str(b.get("family", ""))
    if fam_a in {"W-CORNER", "B-EST"} or fam_b in {"W-CORNER", "B-EST"}:
        return True
    # Si no son casi paralelas, considerar que es cruce de mallas y no choque fisico en este LOD.
    if abs_dot < 0.75 and dist <= lim:
        return True
    return False


def build_clash_check(draw3d: dict, max_pairs: int = 12000) -> dict:
    bars = draw3d.get("rebars", [])
    n = len(bars)
    if n < 2:
        return {"ok": True, "checked_pairs": 0, "clashes": []}
    clashes: list[dict] = []
    checked = 0
    for i in range(n):
        bi = bars[i]
        for j in range(i + 1, n):
            if checked >= max_pairs:
                break
            bj = bars[j]
            checked += 1
            if bi.get("item_id") == bj.get("item_id"):
                continue
            lim = ((float(bi.get("diameter_mm", 0.0)) + float(bj.get("diameter_mm", 0.0))) / 2000.0) + 0.006
            d, abs_dot = _min_distance_between_bars(bi, bj)
            if d >= lim:
                continue
            if _ignore_pair(bi, bj, abs_dot, d, lim):
                continue
            clashes.append(
                {
                    "bar_a": bi.get("bar_id"),
                    "bar_b": bj.get("bar_id"),
                    "distance_m": d,
                    "limit_m": lim,
                }
            )
            if len(clashes) >= 40:
                break
        if checked >= max_pairs or len(clashes) >= 40:
            break
    return {"ok": len(clashes) == 0, "checked_pairs": checked, "clashes": clashes}
