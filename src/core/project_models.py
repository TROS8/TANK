from __future__ import annotations

from dataclasses import dataclass

from roof.domain.models import RoofInput
from slab.domain.models import SlabInput
from beam.domain.models import BeamInput
from wall.domain.models import WallInput


@dataclass(frozen=True)
class ProjectInput:
    wall: WallInput
    slab: SlabInput
    roof: RoofInput
    beam: BeamInput
