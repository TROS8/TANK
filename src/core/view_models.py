from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Draw2DResponse:
    views: dict[str, str]
    legend: list[dict]
    dimensions: list[dict]
