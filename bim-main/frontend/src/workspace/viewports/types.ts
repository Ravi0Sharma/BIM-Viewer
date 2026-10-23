import type { VisualCapture } from '../types'
export type Point2 = [number, number]
export type Point3 = [number, number, number]
export type CameraState = { eye: number[]; look: number[]; up: number[] }
/** Unrotated PyMuPDF page space: physical PDF points, top-left origin; 1-based pages. */
export type DrawingLocation = { kind: 'drawing'; versionId: string; page: number; point: Point2 }
export type ModelLocation = {
  kind: 'model'; modelVersionId: string; objectId?: string; point: Point3
  indexGenerationId?: string
  camera?: CameraState; visibleModelVersionIds?: string[]
  filters?: { levelId?: string; hiddenObjectIds?: string[]; sectionPlanes?: { pos: number[]; dir: number[] }[]; projection?: string }
}
export type ModelViewTarget = Omit<ModelLocation, 'point'> & { point?: Point3 }
export type DrawingAnnotation = {
  id: string; page: number; kind: 'rectangle' | 'freehand' | 'comment' | 'count'
  geometry: { points: Point2[] }; text?: string; color?: string; entityRevision?: number
}
export type AnnotationDraft = Omit<DrawingAnnotation, 'id'> & { id?: string }
export type Calibration = { id: string; page: number; points: Point2[]; realLength: number; unit: string; entityRevision?: number; metresPerPoint?: number }
export type CalibrationDraft = Omit<Calibration, 'id'>
export type MeasurementDraft = { page: number; kind: 'length' | 'area' | 'perimeter'; points: Point2[]; calibrationRevision?: number }
export type Measurement = MeasurementDraft & { id: string; value: number; unit: string; stale?: boolean }
export type DrawingIssue = { id: string; title: string; page: number; point: Point2 }
export type PdfPageMetadata = { page: number; width?: number; height?: number; rotation?: number; userUnit?: number; pdfToPage?: number[] }
export type ModelIssue = { id: string; title: string; description?: string; status?: 'open' | 'in_progress' | 'resolved'; location: { modelVersionId: string; point: Point3; objectId?: string; indexGenerationId?: string } }
export type PdfViewportProps = {
  indexGenerationId?: string; onVisualCaptureReady?: (capture: VisualCapture | null) => void
  versionId: string; fileUrl: string; title?: string; initialPage?: number; focusPoint?: Point2
  highlight?: string; requestId?: string
  pageMetadata?: PdfPageMetadata[]
  annotations?: DrawingAnnotation[]; calibrations?: Calibration[]; measurements?: Measurement[]
  issues?: DrawingIssue[]; selectedIssueId?: string | null
  onSaveAnnotation?: (draft: AnnotationDraft) => Promise<DrawingAnnotation>
  onDeleteAnnotation?: (id: string) => Promise<void>
  onSaveCalibration?: (draft: CalibrationDraft) => Promise<Calibration>
  onSaveMeasurement?: (draft: MeasurementDraft) => Promise<Measurement>
  onLocationSelected?: (location: DrawingLocation) => void; onIssueSelect?: (id: string) => void
  onPageChange?: (page: number) => void
  onDirtyChange?: (dirty: boolean, save?: () => Promise<boolean>) => void
}
export type AlignmentTransform = { translation: Point2; rotation: number; scale: number }
export type RevisionAlignment = {
  id?: string; baseVersionId: string; basePage: number; overlayVersionId: string; overlayPage: number
  transform: AlignmentTransform; basePoints?: Point2[]; overlayPoints?: Point2[]; opacity?: number; entityRevision?: number
}
export type CompareViewportProps = {
  baseVersionId: string; baseUrl: string; baseLabel: string
  overlayVersionId: string; overlayUrl: string; overlayLabel: string
  initialAlignment?: RevisionAlignment; onSaveAlignment?: (draft: RevisionAlignment) => Promise<RevisionAlignment>
  basePageMetadata?: PdfPageMetadata[]; overlayPageMetadata?: PdfPageMetadata[]
  onPagesChange?: (basePage: number, overlayPage: number) => void
  onDirtyChange?: (dirty: boolean, save?: () => Promise<boolean>) => void
}
export type ModelObject = {
  id: string; globalId?: string; name: string; type: string; levelId?: string | null
  properties?: Record<string, unknown>; positions?: number[] | Float64Array; normals?: number[]; indices?: number[] | Uint16Array | Uint32Array
  color?: number[]; opacity?: number; matrix?: number[]
}
export type ModelManifest = {
  schemaVersion?: number; format: 'mesh-json' | 'xkt'; objects: ModelObject[]
  indexGenerationId?: string
  levels?: { id: string; name: string; elevation?: number }[]; bounds?: number[]
  artifactUrl?: string; artifactPath?: string; units?: string; axes?: string
  origin?: number[]; modelToBuilding?: number[]; warnings?: string[]; demo?: boolean
}
export type ModelSource = { id: string; name: string; discipline?: string; manifestUrl?: string; artifactUrl?: string; manifest?: ModelManifest }
export type ModelViewportProps = {
  onVisualCaptureReady?: (capture: VisualCapture | null) => void
  active?: boolean
  totalModelCount?: number
  models: ModelSource[]; issues?: ModelIssue[]; selectedIssueId?: string | null; levelId?: string | null
  restoreLocation?: ModelViewTarget | null
  onClearLevelFilter?: () => void
  onLoadedVersionsChange?: (versionIds: string[]) => void
  onObjectSelected?: (object: { versionId: string; objectId: string; indexGenerationId?: string; name?: string } | null) => void
  onLocationSelected?: (location: ModelLocation, capture?: File) => void; onIssueSelect?: (id: string) => void
}
