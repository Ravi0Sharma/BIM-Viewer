"""Workspace analysis schemas."""
from __future__ import annotations

from typing import Literal
import math

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class Finding(Strict):
    sourceIndex: int
    quote: str
    title: str
    description: str


class Findings(Strict):
    findings: list[Finding]


class Segment(Strict):
    start: tuple[float, float]
    end: tuple[float, float]
    widthMetres: float = Field(ge=0.03, le=2)


class DrawingReadout(Strict):
    # Normalized points refer to the unrotated raster, not screen pixels.
    segments: list[Segment]
    observations: list[str]


class DrawingDefinition(Strict):
    versionId: str
    page: int = Field(ge=1)
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    metresPerPoint: float = Field(gt=0, le=100)
    heightMetres: float = Field(gt=0, le=30)
    segments: list[Segment] = Field(min_length=1, max_length=250)
    method: Literal['openai-vision', 'pdf-vector-trace']
    observations: list[str]

    def checked(self):
        for segment in self.segments:
            for point in (segment.start, segment.end):
                if not (0 <= point[0] <= self.width and 0 <= point[1] <= self.height):
                    raise ValueError('En modellpunkt ligger utanför källsidan.')
            if math.dist(segment.start, segment.end) < 0.01:
                raise ValueError('Modellsegment kräver två olika ändpunkter.')
        return self
