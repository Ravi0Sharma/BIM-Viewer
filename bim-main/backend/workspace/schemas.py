"""HTTP validation. Page coordinates use unrotated PyMuPDF points, top-left origin."""
import math
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


def finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError('Coordinates and numeric values must be finite')
    if isinstance(value, dict):
        for item in value.values():
            finite(item)
    if isinstance(value, (list, tuple)):
        for item in value:
            finite(item)
    return value


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

    @model_validator(mode='after')
    def validate_finite(self):
        finite(self.model_dump())
        return self


class BuildingInput(Input):
    name: str = Field(min_length=1, max_length=300)
    levels: list[dict] = Field(default_factory=list)


class Source(Input):
    documentId: str
    versionId: str
    page: int = Field(ge=1)
    excerpt: str | None = None
    chunkId: str | None = None
    indexGenerationId: str | None = None


class ModelSource(Input):
    kind: Literal['model']
    documentId: str
    versionId: str
    indexGenerationId: str | None = None
    objectId: str | None = None
    point: tuple[float, float, float] | None = None
    excerpt: str | None = None


class RevisionSource(Input):
    kind: Literal['entityRevision']
    buildingId: str
    entityId: str
    entityRevision: int = Field(ge=1)
    entityKind: Literal['issue', 'annotation']
    excerpt: str | None = None


EvidenceSource = Source | ModelSource | RevisionSource


class ObjectRef(Input):
    versionId: str
    objectId: str = Field(min_length=1, max_length=300)
    indexGenerationId: str | None = None


class SearchInput(Input):
    question: str = Field(min_length=1, max_length=30000)
    versionIds: list[str] | None = None
    objectRef: ObjectRef | None = None
    includeNotes: bool = True
    noteScope: Literal['linked', 'project'] = 'linked'
    limit: int = Field(default=6, ge=1, le=50)


class Camera(Input):
    eye: tuple[float, float, float]
    look: tuple[float, float, float]
    up: tuple[float, float, float]


class Location(Input):
    kind: Literal['drawing', 'model']
    versionId: str | None = None
    page: int | None = Field(default=None, ge=1)
    modelVersionId: str | None = None
    indexGenerationId: str | None = None
    objectId: str | None = None
    point: list[float]
    camera: Camera | None = None
    visibleModelVersionIds: list[str] = Field(default_factory=list)
    filters: dict = Field(default_factory=dict)

    @model_validator(mode='after')
    def shape(self):
        if self.kind == 'drawing' and (not self.versionId or not self.page or len(self.point) != 2):
            raise ValueError('Drawing location requires versionId, page and [x,y]')
        if self.kind == 'model' and (not self.modelVersionId or len(self.point) != 3):
            raise ValueError('Model location requires modelVersionId and [x,y,z]')
        return self


class IssueInput(Input):
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(default='', max_length=30000)
    status: Literal['open', 'in_progress', 'resolved'] = 'open'
    location: Location | None = None
    sources: list[EvidenceSource] = Field(default_factory=list)
    createRequestId: str = Field(min_length=1, max_length=100)


class IssuePatch(Input):
    @model_validator(mode='after')
    def nonnull_patch(self):
        for field in ('title', 'description', 'status', 'sources'):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f'{field} cannot be null')
        return self

    entityRevision: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=30000)
    status: Literal['open', 'in_progress', 'resolved'] | None = None
    location: Location | None = None
    sources: list[EvidenceSource] | None = None


class RevisionInput(Input):
    entityRevision: int = Field(ge=1)


class AnnotationInput(Input):
    clientId: str | None = Field(default=None, min_length=1, max_length=100)
    type: Literal['pen', 'line', 'rectangle', 'polygon', 'comment', 'highlight', 'freehand', 'text', 'count']
    geometry: dict
    text: str = Field(default='', max_length=30000)
    color: str = '#ef6950'
    entityRevision: int | None = Field(default=None, ge=1)


class CalibrationInput(Input):
    points: tuple[tuple[float, float], tuple[float, float]]
    realLength: float = Field(gt=0)
    unit: Literal['mm', 'cm', 'm'] = 'm'
    entityRevision: int | None = Field(default=None, ge=1)


class MeasurementInput(Input):
    type: Literal['length', 'area', 'perimeter', 'count']
    points: list[tuple[float, float]] = Field(min_length=1, max_length=10000)
    label: str = Field(default='', max_length=300)
    calibrationRevision: int | None = None


class AlignmentTransform(Input):
    translation: tuple[float, float]
    rotation: float
    scale: float = Field(gt=0)


class AlignmentInput(Input):
    baseVersionId: str
    basePage: int = Field(ge=1)
    overlayVersionId: str
    overlayPage: int = Field(ge=1)
    # Two corresponding pairs, used to derive overlay -> base similarity transform.
    basePoints: tuple[tuple[float, float], tuple[float, float]] | None = None
    overlayPoints: tuple[tuple[float, float], tuple[float, float]] | None = None
    transform: AlignmentTransform | None = None

    @model_validator(mode='after')
    def transform_or_pairs(self):
        if self.transform is not None and (self.basePoints is not None or self.overlayPoints is not None):
            raise ValueError('Choose transform or reference point pairs, not both')
        if self.transform is None and (self.basePoints is None or self.overlayPoints is None):
            raise ValueError('Alignment requires a transform or both reference point pairs')
        return self
    opacity: float = Field(default=0.5, ge=0, le=1)
    entityRevision: int | None = Field(default=None, ge=1)


class ConversationInput(Input):
    title: str = Field(default='Ny konversation', min_length=1, max_length=300)


class MessageInput(Input):
    message: str = Field(min_length=1, max_length=30000)
    requestId: str = Field(min_length=1, max_length=100)
    versionIds: list[str] | None = None
    issueId: str | None = None
    objectRef: ObjectRef | None = None
    includeNotes: bool = True
    noteScope: Literal['linked', 'project'] = 'linked'


class AttachmentReference(Input):
    kind: Literal['document', 'documentVersionReference'] = 'documentVersionReference'
    versionId: str
    page: int | None = Field(default=None, ge=1)
    requestId: str | None = Field(default=None, min_length=1, max_length=100)


class AnalysisParameters(Input):
    page: int = Field(default=1, ge=1)
    heightMetres: float = Field(default=2.8, gt=0, le=30)


class AnalysisInput(Input):
    versionIds: list[str] = Field(min_length=1)
    type: Literal['report', 'drawing-to-model'] = 'report'
    parameters: AnalysisParameters = Field(default_factory=AnalysisParameters)


class ProposalPatch(Input):
    @model_validator(mode='after')
    def nonnull_patch(self):
        for field in ('title', 'description'):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f'{field} cannot be null')
        return self

    entityRevision: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = None
    location: Location | None = None
    modelDefinition: dict | None = None


class DocumentPatch(Input):
    entityRevision: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    discipline: str | None = None
    levelId: str | None = None
