import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { IssueEditor } from '../../src/workspace/components/IssuePanel'
import { IssueOutbox } from '../../src/workspace/components/IssueOutbox'
import type { OutboxItem } from '../../src/workspace/utils/issueOutbox'
const noop = () => {}
function Harness() {
  const [key, setKey] = useState<string | null>(null)
  const [recovered, setRecovered] = useState<OutboxItem | undefined>()
  return <><button onClick={() => { setRecovered(undefined); setKey(crypto.randomUUID()) }}>Registrera</button>
    <IssueOutbox buildingId="test-building" onSent={noop} onOpen={noop} onRecover={item => { setRecovered(item); setKey(crypto.randomUUID()) }} />
    {key && <IssueEditor key={key} outboxItem={recovered} buildingId="test-building" initial={recovered ? { ...recovered.draft, createRequestId: key } : { title: '', description: '', status: 'open', sources: [], createRequestId: key, location: { kind: 'drawing', versionId: 'revision-A', page: 2, point: [12, 34] } }} initialFiles={recovered ? recovered.files.map(item => item.file) : [new File(['frozen-photo'], 'photo.jpg', { type: 'image/jpeg', lastModified: 123 })]} documents={[]} pickedLocation={null} pickEpoch={0} onSource={noop} onClose={() => setKey(null)} onDirtyChange={noop} onQueued={() => setKey(null)} onPersisted={async () => {}} onDone={noop} />}
  </>
}
export function render() { createRoot(document.getElementById('root')!).render(<Harness />) }
