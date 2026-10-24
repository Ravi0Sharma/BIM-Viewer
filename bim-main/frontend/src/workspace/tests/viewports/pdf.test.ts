import { expect, it } from 'vitest'
import { pageMatrix, pdfjs, toPagePoint, toScreenPoint, viewportFor } from '../../viewports/pdf'

function croppedRotatedPdf() {
  const objects = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 500 600] /CropBox [50 50 450 550] /UserUnit 2 /Rotate 90 /Resources << >> /Contents 4 0 R >>',
    '<< /Length 0 >>\nstream\n\nendstream']
  let source = '%PDF-1.7\n'; const offsets = [0]
  for (const [index, object] of objects.entries()) { offsets.push(source.length); source += `${index + 1} 0 obj\n${object}\nendobj\n` }
  const xref = source.length
  source += `xref\n0 5\n0000000000 65535 f \n${offsets.slice(1).map(value => `${String(value).padStart(10, '0')} 00000 n \n`).join('')}trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`
  return new TextEncoder().encode(source)
}

it('uses actual PDF.js crop, intrinsic rotation and UserUnit once, retaining server physical points after zoom/rotation', async () => {
  // Node fake-worker uses the same installed worker; no remote request.
  pdfjs.GlobalWorkerOptions.workerSrc = new URL('../../../../node_modules/pdfjs-dist/build/pdf.worker.mjs', import.meta.url).toString()
  const document = await pdfjs.getDocument({ data: croppedRotatedPdf() }).promise
  try {
    const page = await document.getPage(1)
    expect(page.userUnit).toBe(2); expect(page.rotate).toBe(90)
    const matrix = pageMatrix(page, { page: 1, pdfToPage: [2, 0, 0, -2, -100, 1100] })
    for (const zoom of [.35, .9, 2.2]) for (const rotation of [0, 90, 180, 270]) {
      const viewport = viewportFor(page, zoom, rotation)
      const screen = toScreenPoint(viewport, matrix, [123, 456])
      const roundtrip = toPagePoint(viewport, matrix, screen[0], screen[1])
      expect(roundtrip[0]).toBeCloseTo(123, 9); expect(roundtrip[1]).toBeCloseTo(456, 9)
      expect(viewport.width).toBeCloseTo((rotation % 180 === 0 ? 1000 : 800) * zoom, 9)
      expect(viewport.height).toBeCloseTo((rotation % 180 === 0 ? 800 : 1000) * zoom, 9)
    }
    const corner = toScreenPoint(viewportFor(page, .9), matrix, [0, 0])
    expect(corner[0]).toBeCloseTo(900, 9); expect(corner[1]).toBeCloseTo(0, 9)
  } finally { await document.destroy() }
})
