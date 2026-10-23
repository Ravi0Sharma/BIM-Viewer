import { useEffect, useRef, useState } from 'react'
import { Navigation, X } from 'lucide-react'
import type { Viewer } from '@xeokit/xeokit-sdk'
import { cameraPose, EYE_HEIGHT, planPoint } from './walk'
import type { PlanImage } from './planImage'
import type { Point3 } from './types'

/** The contained image can have empty margins; those are not model positions. */
export function planNavigationPoint(image: PlanImage, floorY: number, size: [number, number], point: [number, number]): Point3 | null {
  if (![...size, ...point, floorY, image.width, image.height, ...image.bounds].every(Number.isFinite) || Math.min(...size, image.width, image.height) <= 0) return null
  const scale = Math.min(size[0] / image.width, size[1] / image.height)
  const width = image.width * scale; const height = image.height * scale
  const x = (point[0] - (size[0] - width) / 2) / width; const z = (point[1] - (size[1] - height) / 2) / height
  const [minX, minZ, maxX, maxZ] = image.bounds
  if (x < 0 || x > 1 || z < 0 || z > 1 || maxX <= minX || maxZ <= minZ) return null
  return [minX + x * (maxX - minX), floorY, minZ + z * (maxZ - minZ)]
}

export function WalkMap({ viewer, image, title, error, floorY, onClose, onNavigate, showPosition = true }: { viewer: Viewer; image: PlanImage | null; title: string; error: string; floorY: number; onClose: () => void; onNavigate?: (world: Point3) => void; showPosition?: boolean }) {
  const marker = useRef<SVGGElement>(null)
  const outside = useRef<HTMLSpanElement>(null)
  const [cursor, setCursor] = useState<[number, number]>([50, 50])
  const [focused, setFocused] = useState(false)
  useEffect(() => {
    if (!image || !showPosition) return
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
  }, [viewer, image, floorY, showPosition])
  return <aside className="wb-walk-map" aria-label="Planöversikt">
    <header><Navigation size={14} /><strong>{showPosition ? 'Din position' : 'Modellplan'}</strong><button aria-label="Stäng planöversikt" onClick={onClose}><X size={16} /></button></header>
    <p>{title}</p>
    {image ? <div className="wb-walk-map-image"><img src={image.url} alt="Modellplan vid vald våning och golvhöjd" draggable={false} />
      <svg viewBox={`0 0 ${image.width} ${image.height}`} aria-label="Position och blickriktning"><g ref={marker} visibility={showPosition ? undefined : "hidden"}><circle r="13" fill="#fff" stroke="#a8332b" strokeWidth="2" /><path d="M0 -10 L7 7 L0 3 L-7 7Z" fill="#a8332b" /></g>
        {onNavigate && focused && <circle cx={cursor[0] / 100 * image.width} cy={cursor[1] / 100 * image.height} r={Math.max(image.width, image.height) * .025} fill="#fff9" stroke="#152548" strokeWidth="2" vectorEffect="non-scaling-stroke" />}
      </svg>
      {onNavigate && <button type="button" aria-label="Välj plats i modellplanen. Flytta siktet med piltangenterna och välj med Enter eller mellanslag."
        style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', padding: 0, border: 0, background: 'transparent', cursor: 'crosshair', borderRadius: 4 }}
        onFocus={() => setFocused(true)} onBlur={() => setFocused(false)} onKeyDown={event => {
          const delta = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, -5], ArrowDown: [0, 5] }[event.key]
          if (!delta) return
          event.preventDefault(); event.stopPropagation()
          setCursor(([x, y]) => [Math.max(0, Math.min(100, x + delta[0])), Math.max(0, Math.min(100, y + delta[1]))])
        }} onClick={event => {
          const rect = event.currentTarget.getBoundingClientRect()
          const world = event.detail === 0
            ? planNavigationPoint(image, floorY, [image.width, image.height], [cursor[0] / 100 * image.width, cursor[1] / 100 * image.height])
            : planNavigationPoint(image, floorY, [rect.width, rect.height], [event.clientX - rect.left, event.clientY - rect.top])
          if (world) { setCursor(planPoint(image.bounds, world)); onNavigate(world) }
        }} />}
    </div> : <div className="wb-walk-map-error" role="status">{error || 'Förbereder plan…'}</div>}
    {image && error && <div className="wb-walk-map-error" role="status">{error}</div>}
    <span ref={outside} className="wb-walk-map-outside" hidden>Positionen ligger utanför planbilden.</span>
    <small>{showPosition ? 'Modellplan · pilen visar blickriktningen' : 'Välj plats för att gå i modellen'}</small>
    {image && onNavigate && <small aria-live="polite">{focused ? `Sikte ${cursor[0].toFixed(0)} % från vänster, ${cursor[1].toFixed(0)} % uppifrån. Pilar flyttar · Enter väljer.` : 'Tryck i planen för att välja plats.'}</small>}
  </aside>
}
