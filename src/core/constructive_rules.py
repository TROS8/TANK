from __future__ import annotations


def _norm_value(norm: object | None, key: str, default: float) -> float:
    if norm is None:
        return default
    if isinstance(norm, dict):
        return float(norm.get(key, default))
    return float(getattr(norm, key, default))


def _exposure_factor(exposure: str | None) -> float:
    if exposure == "sulfatos":
        return 1.08
    if exposure == "quimica":
        return 1.15
    return 1.0


def hook_length_m(diameter_mm: int, exposure: str | None = None, norm: object | None = None) -> float:
    # 90-degree hook starter rule, configurable by norm and exposure.
    mult = _norm_value(norm, "hook_multiplier_d", 12.0)
    minimum = _norm_value(norm, "min_hook_m", 0.06)
    return max(minimum, mult * _exposure_factor(exposure) * float(diameter_mm) / 1000.0)


def lap_length_m(diameter_mm: int, exposure: str | None = None, norm: object | None = None) -> float:
    # Tension lap approximation, configurable by norm and exposure.
    mult = _norm_value(norm, "lap_multiplier_d", 40.0)
    minimum = _norm_value(norm, "min_lap_m", 0.30)
    return max(minimum, mult * _exposure_factor(exposure) * float(diameter_mm) / 1000.0)


def development_length_m(
    diameter_mm: int, exposure: str | None = None, norm: object | None = None
) -> float:
    # Simplified development-length proxy, configurable by norm and exposure.
    mult = _norm_value(norm, "development_multiplier_d", 35.0)
    minimum = _norm_value(norm, "min_development_m", 0.25)
    return max(minimum, mult * _exposure_factor(exposure) * float(diameter_mm) / 1000.0)
