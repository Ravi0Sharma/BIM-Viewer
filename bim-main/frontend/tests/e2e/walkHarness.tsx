// Browser-only harness: no backend calls, production hooks or persisted user data.
import { createRoot } from 'react-dom/client'
import { SceneModel, type Viewer } from '@xeokit/xeokit-sdk'
import { ModelViewport } from '../../src/workspace/viewports/ModelViewport'
import type { ModelViewportProps } from '../../src/workspace/viewports/types'
import '../../src/styles.css'

export let viewer: Viewer
export const picked: unknown[] = []
export const selected: unknown[] = []
const finalize = SceneModel.prototype.finalize
SceneModel.prototype.finalize = function () { viewer = this.scene.viewer; return finalize.call(this) }
document.body.style.cssText = 'margin:0;height:100vh'
const host = document.createElement('div'); host.style.height = '100%'; document.body.append(host)
const root = createRoot(host)
export function setHeight(height: number) { host.style.height = `${height}px` }
let props: ModelViewportProps = { models: [], onLocationSelected: location => picked.push(location), onObjectSelected: object => { if (object) selected.push(object) } }
export function render(next: Partial<ModelViewportProps>) { props = { ...props, ...next }; root.render(<ModelViewport {...props} />) }
