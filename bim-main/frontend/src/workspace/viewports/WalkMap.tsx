import { useEffect, useRef } from 'react'
import { Navigation, X } from 'lucide-react'
import type { Viewer } from '@xeokit/xeokit-sdk'
import { cameraPose, EYE_HEIGHT, planPoint } from './walk'
import type { PlanImage } from './planImage'

export function WalkMap({ viewer, image, title, error, floorY, onClose }: { viewer: Viewer; image: PlanImage | null; title: string; error: string; floorY: number; onClose: () => void }) {
  const marker = useRef<SVGGElement>(null)
  const outside = useRef<HTMLSpanElement>(null)
  useEffect(() => {
    if (!image) return
    const update = () => {
      const pose = cameraPose(viewer.camera); const [x, y] = planPoint(image.bounds, pose.eye)
      const sameHeight = Math.abs(pose.eye[1] - EYE_HEIGHT - floorY) < .5
      const inMap = sameHeight && x >= 0 && x <= 100 && y >= 0 && y <= 100
      const svg = marker.current?.ownerSVGElement
      if (!svg?.clientWidth || !svg.clientHeight) return
      const scale = Math.max(image.width / svg.clientWidth, image.height / svg.clientHeight)
      marker.current?.setAttribute('transform', `translate(${x / 100 * image.width} ${y / 100 * image.height}) rotate(${pose.yaw * 180 / Math.PI}) scale(${scale})`)
      marker.current?.setAttribute('visibility', inMap ? 'visible' : 'hidden')
      if (outside.current) { outside.current.hidden = inMap; outside.current.textContent = sameHeight ? 'Positionen ligger utanför planbilden.' : 'Annan höjd · planen visar startvåningen.' }
    }
    update(); const subscription = viewer.scene.on('tick', update)
    return () => { viewer.scene.off(subscription) }
  }, [viewer, image, floorY])
  return <aside className="wb-walk-map" aria-label="Planöversikt">
    <header><Navigation size={14} /><strong>Din position</strong><button aria-label="Stäng planöversikt" onClick={onClose}><X size={16} /></button></header>
    <p>{title}</p>
    {image ? <div className="wb-walk-map-image"><img src={image.url} alt="Modellplan vid vald våning och golvhöjd" /><svg viewBox={`0 0 ${image.width} ${image.height}`} aria-label="Position och blickriktning"><g ref={marker}><circle r="13" fill="#fff" stroke="#a8332b" strokeWidth="2" /><path d="M0 -10 L7 7 L0 3 L-7 7Z" fill="#a8332b" /></g></svg></div> : <div className="wb-walk-map-error" role="status">{error || 'Förbereder plan…'}</div>}
    <span ref={outside} className="wb-walk-map-outside" hidden>Positionen ligger utanför planbilden.</span>
    <small>Modellplan · pilen visar blickriktningen</small>
  </aside>
}
