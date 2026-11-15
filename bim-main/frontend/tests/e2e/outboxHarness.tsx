import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { IssueEditor } from '../../src/workspace/components/IssuePanel'
import { useIssueOutboxSync } from '../../src/workspace/utils/useIssueOutboxSync'
const noop = () => {}
function Harness() {
  const [key, setKey] = useState<string | null>(null)
  useIssueOutboxSync('test-building', noop)
  return <><button onClick={() => setKey(crypto.randomUUID())}>Registrera</button>
    {key && <IssueEditor key={key} buildingId="test-building" initial={{ title: '', description: '', status: 'open', sources: [], createRequestId: key, location: { kind: 'drawing', versionId: 'revision-A', page: 2, point: [12, 34] } }} initialFiles={[new File(['frozen-photo'], 'photo.jpg', { type: 'image/jpeg', lastModified: 123 })]} documents={[]} pickedLocation={null} pickEpoch={0} onSource={noop} onClose={() => setKey(null)} onDirtyChange={noop} onQueued={() => setKey(null)} onPersisted={async () => {}} onDone={noop} />}
  </>
}
export function render() { createRoot(document.getElementById('root')!).render(<Harness />) }
