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
    textSource: Literal['native', 'ocr', 'none'] | None = None


class ModelSource(Input):
    kind: Literal['model']
    documentId: str
    versionId: str
    indexGenerationId: str | None = None
    objectId: str | None = None
    point: tuple[float, float, float] | None = None
    excerpt: str | None = None
    renderable: bool | None = None


class RevisionSource(Input):
    kind: Literal['entityRevision']
    buildingId: str
    entityId: str
    entityRevision: int = Field(ge=1)
    entityKind: Literal['issue', 'annotation']
    excerpt: str | None = None


class VisualSource(Input):
    kind: Literal['visual']
    visualContextId: str
    excerpt: str | None = None


EvidenceSource = Source | ModelSource | RevisionSource | VisualSource


class ObjectRef(Input):
    versionId: str
    objectId: str = Field(min_length=1, max_length=300)
    indexGenerationId: str | None = None


class PropertyFilter(Input):
    path: str = Field(min_length=1, max_length=500)
    operator: Literal['eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'exists', 'missing'] = 'eq'
    value: str | float | bool | None = None
    unit: str | None = Field(default=None, max_length=100)

    @model_validator(mode='after')
    def check_value(self):
        if self.unit is not None and (self.operator in ('exists', 'missing') or isinstance(self.value, bool) or not isinstance(self.value, (int, float))):
            raise ValueError('Unit comparison requires a numeric value')
        if self.operator not in ('exists', 'missing') and self.value is None:
            raise ValueError('Property comparison requires a value')
        if self.operator in ('gt', 'gte', 'lt', 'lte') and (isinstance(self.value, bool) or not isinstance(self.value, (int, float))):
            raise ValueError('Ordered comparison requires a numeric value')
        return self


class RelationFilter(Input):
    kind: Literal['containedIn', 'aggregatedIn', 'type', 'group', 'material']
    targetId: str | None = Field(default=None, min_length=1, max_length=300)
    targetName: str | None = Field(default=None, min_length=1, max_length=500)
    targetType: str | None = Field(default=None, min_length=1, max_length=100)


class Aggregation(Input):
    operation: Literal['count', 'sum']
    propertyPath: str | None = Field(default=None, min_length=1, max_length=500)

    @model_validator(mode='after')
    def check_property(self):
        if self.operation == 'sum' and self.propertyPath is None:
            raise ValueError('Sum requires an exact propertyPath')
        if self.operation == 'count' and self.propertyPath is not None:
            raise ValueError('Count does not take a propertyPath')
        return self


class GraphStart(ObjectRef):
    indexGenerationId: str = Field(min_length=1, max_length=300)


class GraphStep(Input):
    kind: Literal['containedIn', 'aggregatedIn', 'nestedIn', 'referencedIn', 'type',
                  'group', 'material', 'voids', 'fills', 'portOf', 'connectedTo', 'boundsSpace']
    direction: Literal['out', 'in'] = 'out'


class GraphQuery(Input):
    startRef: GraphStart
    steps: list[GraphStep] = Field(min_length=1, max_length=12)


class StructuredQuery(Input):
    objectTypes: list[str] = Field(default_factory=list, max_length=50)
    levelId: str | None = Field(default=None, min_length=1, max_length=300)
    properties: list[PropertyFilter] = Field(default_factory=list, max_length=30)
    relations: list[RelationFilter] = Field(default_factory=list, max_length=30)
    aggregate: Aggregation | None = None
    graph: GraphQuery | None = None

    @model_validator(mode='after')
    def check_graph(self):
        if self.graph and (self.properties or self.relations or self.levelId is not None
                           or self.aggregate and self.aggregate.operation != 'count'):
            raise ValueError('Graph queries support endpoint types and count only')
        return self


class GraphExplore(Input):
    startRef: GraphStart
    mode: Literal['paths', 'notes', 'networkNotes', 'connections', 'impact']
    targetId: str | None = Field(default=None, min_length=1, max_length=300)
    maxDepth: int | None = Field(default=None, ge=1, le=24)

    @model_validator(mode='after')
    def require_target(self):
        if (self.mode == 'paths') != (self.targetId is not None):
            raise ValueError('Only paths requires a targetId')
        return self


class ExploreQuery(Input):
    graph: GraphExplore


class SearchInput(Input):
    focusRef: ObjectRef | None = None
    question: str = Field(min_length=1, max_length=30000)
    versionIds: list[str] | None = None
    objectRef: ObjectRef | None = None
    includeNotes: bool = True
    noteScope: Literal['auto', 'linked', 'project'] = 'linked'
    limit: int = Field(default=6, ge=1, le=50)
    structuredQuery: StructuredQuery | ExploreQuery | None = None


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
    modelGenerations: dict[str, str] = Field(default_factory=dict)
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
    focusRef: ObjectRef | None = None
    includeNotes: bool = True
    noteScope: Literal['auto', 'linked', 'project'] = 'linked'
    structuredQuery: StructuredQuery | ExploreQuery | None = None
    visualContextId: str | None = Field(default=None, min_length=1, max_length=100)

    @model_validator(mode='after')
    def check_focus(self):
        if self.focusRef and (self.objectRef or self.visualContextId):
            raise ValueError('Choose object focus or legacy object/image scope, not both')
        return self


class VisualModel(Input):
    versionId: str = Field(min_length=1, max_length=100)
    indexGenerationId: str = Field(min_length=1, max_length=100)


class VisualCamera(Camera):
    projection: Literal['perspective', 'orthographic']
    fov: float | None = Field(default=None, gt=0, lt=180)
    scale: float | None = Field(default=None, gt=0)


class VisualDrawing(Input):
    versionId: str = Field(min_length=1, max_length=100)
    indexGenerationId: str | None = Field(default=None, min_length=1, max_length=100)
    page: int = Field(ge=1)
    rotation: Literal[0, 90, 180, 270] = 0
    crop: tuple[float, float, float, float]


class VisualContextInput(Input):
    kind: Literal['model', 'drawing']
    captureId: str = Field(min_length=1, max_length=100)
    capturedAt: str = Field(min_length=1, max_length=100)
    imageDataUrl: str = Field(min_length=1, max_length=8_388_630)
    models: list[VisualModel] = Field(default_factory=list, max_length=20)
    camera: VisualCamera | None = None
    filters: dict = Field(default_factory=dict)
    selectedObject: ObjectRef | None = None
    drawing: VisualDrawing | None = None

    @model_validator(mode='after')
    def capture_shape(self):
        if self.kind == 'model' and (not self.models or self.camera is None or self.drawing is not None):
            raise ValueError('Model capture requires rendered models and camera')
        if self.kind == 'drawing' and (self.drawing is None or self.models or self.camera is not None or self.selectedObject is not None):
            raise ValueError('Drawing capture requires only drawing metadata')
        if len({item.versionId for item in self.models}) != len(self.models):
            raise ValueError('Duplicate rendered model version')
        return self


class AttachmentReference(Input):
    kind: Literal['document', 'documentVersionReference'] = 'documentVersionReference'
    versionId: str
    page: int | None = Field(default=None, ge=1)
    requestId: str | None = Field(default=None, min_length=1, max_length=100)


class AnalysisParameters(Input):
    page: int = Field(default=1, ge=1)
    heightMetres: float = Field(default=2.8, gt=0, le=30)
    toleranceMetres: float = Field(default=0.002, ge=0, le=0.1)
    maxFindings: int = Field(default=100, ge=1, le=100)


class AnalysisInput(Input):
    versionIds: list[str] = Field(min_length=1, max_length=20)
    type: Literal['report', 'drawing-to-model', 'model-analysis'] = 'report'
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


class PlanPageInput(Input):
    entityRevision: int = Field(ge=0, strict=True)
    levelIds: list[str] = Field(min_length=1, max_length=200)
    confirmed: bool = Field(strict=True)

    @model_validator(mode='after')
    def check_confirmation(self):
        if self.confirmed is not True:
            raise ValueError('Explicit confirmation is required')
        if len(set(self.levelIds)) != len(self.levelIds):
            raise ValueError('Duplicate level IDs are not allowed')
        if any(not level_id or len(level_id) > 300 for level_id in self.levelIds):
            raise ValueError('Invalid level ID')
        return self
