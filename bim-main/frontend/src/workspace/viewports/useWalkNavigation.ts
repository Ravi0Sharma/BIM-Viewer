import { useCallback, useEffect, useRef, useState, type RefObject } from 'react'
import type { Viewer } from '@xeokit/xeokit-sdk'
import { applyPose, cameraPose, walkStep, type WalkPose } from './walk'

const keys = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'])
export function useWalkNavigation(viewer: Viewer | null, canvas: RefObject<HTMLCanvasElement | null>, enabled: boolean, speed: number, followGround: (from: WalkPose, target: WalkPose) => WalkPose) {
  const held = useRef(new Set<string>())
  const [blocked, setBlocked] = useState(false)
  const stick = useRef<[number, number]>([0, 0])
  const drag = useRef<{ id: number; x: number; y: number } | null>(null)
  const stop = useCallback(() => { held.current.clear(); stick.current = [0, 0]; drag.current = null; setBlocked(false) }, [])
  const move = (sideways: number, forward: number) => { stick.current = enabled && document.activeElement === canvas.current ? [sideways, forward] : [0, 0] }
  useEffect(() => {
    stop()
    const target = canvas.current
    if (!viewer || !target || !enabled) return
    const keyDown = (event: KeyboardEvent) => { if (keys.has(event.code)) { event.preventDefault(); held.current.add(event.code) } }
    const keyUp = (event: KeyboardEvent) => { held.current.delete(event.code) }
    const down = (event: PointerEvent) => {
      if (event.button !== 0 || drag.current) return
      target.focus(); target.setPointerCapture(event.pointerId)
      drag.current = { id: event.pointerId, x: event.clientX, y: event.clientY }
    }
    const pointerMove = (event: PointerEvent) => {
      const start = drag.current; if (!start || start.id !== event.pointerId) return
      const pose = cameraPose(viewer.camera)
      pose.yaw += (event.clientX - start.x) * .004
      pose.pitch = Math.max(-Math.PI * .44, Math.min(Math.PI * .44, pose.pitch - (event.clientY - start.y) * .004))
      applyPose(viewer.camera, pose); start.x = event.clientX; start.y = event.clientY
    }
    const up = (event: PointerEvent) => { if (drag.current?.id === event.pointerId) drag.current = null }
    const captureLost = (event: PointerEvent) => { if (drag.current?.id === event.pointerId) stop() }
    let frame = 0; let previous = performance.now()
    const tick = (time: number) => {
      const seconds = Math.min(.05, (time - previous) / 1000); previous = time
      const pressed = (key: string) => Number(held.current.has(key))
      const side = pressed('KeyD') - pressed('KeyA') + stick.current[0]
      const forward = pressed('KeyW') - pressed('KeyS') + stick.current[1]
      const yaw = pressed('ArrowRight') - pressed('ArrowLeft'); const pitch = pressed('ArrowUp') - pressed('ArrowDown')
      if (side || forward || yaw || pitch) {
        const pose = cameraPose(viewer.camera); pose.yaw += yaw * seconds * 1.4
        pose.pitch = Math.max(-Math.PI * .44, Math.min(Math.PI * .44, pose.pitch + pitch * seconds * 1.4))
        const target = walkStep(pose, side, forward, seconds, speed)
        const grounded = side || forward ? followGround(pose, target) : target
        if (side || forward) setBlocked(Math.hypot(grounded.eye[0] - target.eye[0], grounded.eye[2] - target.eye[2]) > 1e-6)
        applyPose(viewer.camera, grounded)
      }
      frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    target.addEventListener('keydown', keyDown); window.addEventListener('keyup', keyUp)
    target.addEventListener('pointerdown', down); target.addEventListener('pointermove', pointerMove); target.addEventListener('pointerup', up)
    target.addEventListener('pointercancel', stop); target.addEventListener('lostpointercapture', captureLost); target.addEventListener('blur', stop)
    window.addEventListener('blur', stop); document.addEventListener('visibilitychange', stop); document.addEventListener('fullscreenchange', stop)
    return () => {
      stop(); cancelAnimationFrame(frame)
      target.removeEventListener('keydown', keyDown); window.removeEventListener('keyup', keyUp)
      target.removeEventListener('pointerdown', down); target.removeEventListener('pointermove', pointerMove); target.removeEventListener('pointerup', up)
      target.removeEventListener('pointercancel', stop); target.removeEventListener('lostpointercapture', captureLost); target.removeEventListener('blur', stop)
      window.removeEventListener('blur', stop); document.removeEventListener('visibilitychange', stop); document.removeEventListener('fullscreenchange', stop)
    }
  }, [viewer, canvas, enabled, speed, followGround])
  return { stop, move, blocked }
}
