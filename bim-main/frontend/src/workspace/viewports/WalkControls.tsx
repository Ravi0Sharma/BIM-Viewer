import { useEffect, useRef, useState, type RefObject } from 'react'
import { Footprints, Map, MapPin, X } from 'lucide-react'

export function WalkControls({ canvas, enabled, speed, onSpeed, mapOpen, onMap, onPlace, onExit, onMove, onStop }: {
  canvas: RefObject<HTMLCanvasElement | null>; enabled: boolean; speed: number; onSpeed: (speed: number) => void
  mapOpen: boolean; onMap: () => void; onPlace: () => void; onExit: () => void
  onMove: (sideways: number, forward: number) => void; onStop: () => void
}) {
  const stick = useRef<number | null>(null)
  const [offset, setOffset] = useState([0, 0])
  const [help, setHelp] = useState(true)
  const release = () => { stick.current = null; setOffset([0, 0]); onStop() }
  useEffect(() => {
    const target = canvas.current
    const stop = () => { stick.current = null; setOffset([0, 0]); onStop() }
    if (!enabled) stop()
    target?.addEventListener('blur', stop); window.addEventListener('blur', stop)
    document.addEventListener('visibilitychange', stop); document.addEventListener('fullscreenchange', stop)
    return () => { target?.removeEventListener('blur', stop); window.removeEventListener('blur', stop); document.removeEventListener('visibilitychange', stop); document.removeEventListener('fullscreenchange', stop) }
  }, [enabled, canvas, onStop])
  return <>
    {help && <div className="wb-walk-help"><Footprints size={17} /><div><strong>Gå i mänsklig skala</strong><span>WASD går · pilar eller dra för blick</span><small>Följer golv och trappor · kan passera väggar</small></div><button aria-label="Stäng gånghjälp" onClick={() => setHelp(false)}><X size={15} /></button></div>}
    <div className="wb-walk-touch" aria-label="Touchkontroller">
      <button className="wb-walk-stick" aria-label="Styrspak för gång" disabled={!enabled} style={{ '--stick-x': `${offset[0]}px`, '--stick-y': `${offset[1]}px` } as React.CSSProperties}
        onPointerDown={event => {
          if (stick.current !== null) return
          event.preventDefault()
          canvas.current?.focus(); event.currentTarget.setPointerCapture(event.pointerId); stick.current = event.pointerId
        }} onPointerMove={event => {
          if (stick.current !== event.pointerId) return
          const rect = event.currentTarget.getBoundingClientRect(); let x = (event.clientX - rect.left - rect.width / 2) / 32; let y = (event.clientY - rect.top - rect.height / 2) / 32
          const length = Math.max(1, Math.hypot(x, y)); x /= length; y /= length
          setOffset([x * 24, y * 24]); onMove(x, -y)
        }} onPointerUp={event => { if (stick.current === event.pointerId) release() }} onPointerCancel={event => { if (stick.current === event.pointerId) release() }} onLostPointerCapture={event => { if (stick.current === event.pointerId) release() }}><span /><span className="wb-walk-stick-label">Gå</span></button>
      <span className="wb-walk-look-hint">Dra för blick</span>
    </div>
    <div className="wb-walk-dock" role="toolbar" aria-label="Gångläge">
      <button aria-label="Planöversikt" aria-pressed={mapOpen} onClick={onMap}><Map size={17} /><span>Plan</span></button>
      <label><span>Fart</span><select aria-label="Gånghastighet" value={speed} onChange={event => onSpeed(Number(event.target.value))}><option value={.7}>Lugnt</option><option value={1.4}>Normalt</option></select></label>
      <button onClick={onPlace}><MapPin size={17} /><span>Ny startplats</span></button>
      <button className="wb-walk-exit" onClick={onExit}><X size={17} /><span>Avsluta</span></button>
    </div>
  </>
}
