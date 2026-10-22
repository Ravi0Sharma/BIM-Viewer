import { pdfjs } from 'react-pdf'
import type { PDFDocumentProxy, PDFPageProxy } from 'pdfjs-dist'
import type { Point2, PdfPageMetadata } from './types'

// Vite emits the worker into this deployment. No CDN request or mixed versions.
pdfjs.GlobalWorkerOptions.workerSrc = new URL('pdfjs-dist/build/pdf.worker.min.mjs', import.meta.url).toString()

export { pdfjs }
export type { PDFDocumentProxy, PDFPageProxy }
export type PdfViewport = ReturnType<PDFPageProxy['getViewport']>

/** PDF.js v4's viewport does not apply UserUnit; fold it into scale once. */
export function viewportFor(page: PDFPageProxy, scale: number, rotation = 0) {
  return page.getViewport({ scale: scale * (page.userUnit || 1), rotation: (page.rotate + rotation + 360) % 360 })
}
export function pdfPoint(viewport: PdfViewport, x: number, y: number): Point2 {
  return viewport.convertToPdfPoint(x, y) as Point2
}
export function screenPoint(viewport: PdfViewport, point: Point2): Point2 {
  return viewport.convertToViewportPoint(point[0], point[1]) as Point2
}
export function pageMatrix(page: PDFPageProxy, metadata?: PdfPageMetadata): number[] {
  if (metadata?.pdfToPage?.length === 6) return metadata.pdfToPage
  const [left, , , top] = page.view; const unit = page.userUnit || 1
  return [unit, 0, 0, -unit, -left * unit, top * unit]
}
export function applyMatrix(point: Point2, matrix: number[]): Point2 {
  return [matrix[0] * point[0] + matrix[2] * point[1] + matrix[4], matrix[1] * point[0] + matrix[3] * point[1] + matrix[5]]
}
export function invertMatrix(matrix: number[]) {
  const [a, b, c, d, e, f] = matrix; const determinant = a * d - b * c
  if (!Number.isFinite(determinant) || Math.abs(determinant) < 1e-12) throw new Error('Ogiltig sidtransform')
  return [d / determinant, -b / determinant, -c / determinant, a / determinant, (c * f - d * e) / determinant, (b * e - a * f) / determinant]
}
export function toPagePoint(viewport: PdfViewport, matrix: number[], x: number, y: number): Point2 {
  return applyMatrix(pdfPoint(viewport, x, y), matrix)
}
export function toScreenPoint(viewport: PdfViewport, matrix: number[], point: Point2): Point2 {
  return screenPoint(viewport, applyMatrix(point, invertMatrix(matrix)))
}
export function distance(a: Point2, b: Point2) { return Math.hypot(a[0] - b[0], a[1] - b[1]) }
export function measure(points: Point2[], kind: 'length' | 'area' | 'perimeter', factor: number) {
  if (kind === 'area') return Math.abs(points.reduce((sum, p, i) => { const next = points[(i + 1) % points.length]; return sum + p[0] * next[1] - next[0] * p[1] }, 0)) / 2 * factor * factor
  let result = points.slice(1).reduce((sum, p, i) => sum + distance(points[i], p), 0)
  if (kind === 'perimeter' && points.length > 2) result += distance(points[0], points[points.length - 1])
  return result * factor
}
export function transformPoint(point: Point2, transform: { translation: Point2; rotation: number; scale: number }): Point2 {
  const c = Math.cos(transform.rotation) * transform.scale; const s = Math.sin(transform.rotation) * transform.scale
  return [c * point[0] - s * point[1] + transform.translation[0], s * point[0] + c * point[1] + transform.translation[1]]
}
