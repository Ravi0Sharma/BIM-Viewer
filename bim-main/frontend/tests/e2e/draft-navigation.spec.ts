import { expect, test } from '@playwright/test'

// Editing workflows explicitly open the optional library.
test.beforeEach(async ({ page }) => { await page.addInitScript(() => localStorage.setItem('bim.libraryOpen', 'true')) })

function twoPagePdf() {
  const stream = (text: string) => { const content = `BT /F1 18 Tf 55 700 Td (${text}) Tj ET`; return `<< /Length ${content.length} >>\nstream\n${content}\nendstream` }
  const objects = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R 5 0 R] /Count 2 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Resources << /Font << /F1 7 0 R >> >> /Contents 4 0 R >>', stream('Guard drawing page one'),
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Resources << /Font << /F1 7 0 R >> >> /Contents 6 0 R >>', stream('Guard drawing page two'), '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
  let pdf = '%PDF-1.4\n'; const offsets = [0]
  objects.forEach((object, index) => { offsets.push(Buffer.byteLength(pdf)); pdf += `${index + 1} 0 obj\n${object}\nendobj\n` })
  const xref = Buffer.byteLength(pdf)
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n${offsets.slice(1).map(offset => `${String(offset).padStart(10, '0')} 00000 n \n`).join('')}trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`
  return Buffer.from(pdf)
}

test('sidbyte via bibliotek skyddar kommentar; samma sida bevarar utkast utan dialog', async ({ page, request }) => {
  const building = await (await request.post('/api/v1/buildings', { data: { name: `Sidutkast ${Date.now()}` } })).json()
  const uploaded = await (await request.post(`/api/v1/buildings/${building.id}/documents`, { multipart: { title: 'Guardritning', kind: 'drawing', revision: 'A', file: { name: 'guard.pdf', mimeType: 'application/pdf', buffer: twoPagePdf() } } })).json()
  await expect.poll(async () => (await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()).documents[0].currentVersionId).toBe(uploaded.versionId)
  await page.addInitScript(id => localStorage.setItem('bim.buildingId', id), building.id)
  await page.goto('/')
  const document = page.locator('.document-open').filter({ hasText: 'Guardritning' })
  await document.click()
  await expect(page.locator('.wb-pdf canvas')).toBeVisible()
  await page.getByLabel('Sida', { exact: true }).fill('2')
  await expect(page.getByLabel('Sida', { exact: true })).toHaveValue('2')
  await page.getByRole('button', { name: 'Kommentar', exact: true }).click()
  await page.locator('.wb-drawing-overlay').click({ position: { x: 80, y: 130 } })
  const comment = page.locator('.wb-tool-options input[aria-label="Kommentar"]')
  await comment.fill('Osparad kommentar på sida två')
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  await expect(comment).toBeHidden()
  await page.getByRole('button', { name: 'Till arbetsytan', exact: true }).click()
  await expect(comment).toHaveValue('Osparad kommentar på sida två')
  await expect(page.getByLabel('Sida', { exact: true })).toHaveValue('2')
  await document.click()
  const guard = page.getByRole('dialog')
  await expect(guard.getByRole('heading', { name: 'Osparade ändringar' })).toBeVisible()
  await expect(guard.getByRole('button', { name: 'Kassera', exact: true })).toBeVisible()
  await guard.getByRole('button', { name: 'Spara och fortsätt', exact: true }).click()
  await expect(guard.getByText(/Alla ändringar är inte sparade/)).toBeVisible()
  await guard.getByRole('button', { name: 'Avbryt', exact: true }).click()
  await expect(comment).toHaveValue('Osparad kommentar på sida två')
  await expect(page.getByLabel('Sida', { exact: true })).toHaveValue('2')
  await document.click()
  await page.getByRole('dialog').getByRole('button', { name: 'Kassera', exact: true }).click()
  await expect(page.getByLabel('Sida', { exact: true })).toHaveValue('1')
  await expect(comment).toHaveValue('')
  await comment.fill('Utkast på samma sida')
  await document.click()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(comment).toHaveValue('Utkast på samma sida')
})
