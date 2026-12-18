import { useRef, useState } from "react"
import {
  AnimatePresence,
  LayoutGroup,
  motion,
  MotionConfig,
  useReducedMotion,
  useScroll,
  useSpring,
  useTransform,
} from "motion/react"

/* 1. Shared underline between tabs: one layoutId, one element mounted at a time. */
export function Tabs({ tabs, value, onChange }: { tabs: string[]; value: string; onChange: (v: string) => void }) {
  return (
    <LayoutGroup>
      <div role="tablist" style={{ display: "flex", gap: 16, position: "relative" }}>
        {tabs.map((tab) => (
          <button key={tab} role="tab" aria-selected={tab === value} onClick={() => onChange(tab)} style={{ position: "relative" }}>
            {tab}
            {tab === value && (
              <motion.span
                layoutId="tab-underline"
                style={{ position: "absolute", left: 0, right: 0, bottom: -2, height: 2 }}
                transition={{ type: "spring", visualDuration: 0.3, bounce: 0.2 }}
              />
            )}
          </button>
        ))}
      </div>
    </LayoutGroup>
  )
}

/* 2. Shared element: card expands into a dialog, AnimatePresence animates it back. */
export function SharedCard({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  return (
    <MotionConfig reducedMotion="user">
      <motion.button layoutId="card-1" onClick={() => onOpenChange(true)} transition={{ type: "spring", visualDuration: 0.4, bounce: 0.2 }}>
        Open card
      </motion.button>
      <AnimatePresence>
        {open && (
          <motion.dialog
            open
            layoutId="card-1"
            onCancel={() => onOpenChange(false)}
            transition={{ type: "spring", visualDuration: 0.4, bounce: 0.2, mass: "auto" }}
          >
            Content
          </motion.dialog>
        )}
      </AnimatePresence>
    </MotionConfig>
  )
}

/* 3. Scroll progress bar with spring smoothing; opacity fallback under reduced motion. */
export function ScrollProgress() {
  const reduce = useReducedMotion()
  const { scrollYProgress } = useScroll()
  const scaleX = useSpring(scrollYProgress, { stiffness: 100, damping: 30, restDelta: 0.001 })
  return <motion.div aria-hidden style={{ scaleX: reduce ? 1 : scaleX, originX: 0, height: 2, opacity: reduce ? 0.4 : 1 }} />
}

/* 4. Draggable sheet: y-axis only, constrained to the container, dismisses on velocity. */
export function DragSheet({ onDismiss }: { onDismiss: () => void }) {
  const containerRef = useRef<HTMLDivElement>(null)
  return (
    <div ref={containerRef} style={{ position: "relative", height: "100svh", overflow: "hidden" }}>
      <MotionConfig reducedMotion="user">
        <motion.div
          drag="y"
          dragConstraints={containerRef}
          dragElastic={0.1}
          dragMomentum={false}
          whileDrag={{ scale: 1.02 }}
          onDragEnd={(_, info) => {
            if (info.velocity.y > 500 || info.offset.y > 160) onDismiss()
          }}
          style={{ position: "absolute", inset: "20% 0 0", touchAction: "none" }}
        >
          <button type="button" onClick={onDismiss} aria-label="Close sheet">Close</button>
        </motion.div>
      </MotionConfig>
    </div>
  )
}

/* 5. Pressable button: transform-only hover/tap, keyboard focus mirrors :focus-visible. */
export function PressableButton({ children, onClick }: { children: React.ReactNode; onClick: () => void }) {
  return (
    <motion.button
      type="button"
      onClick={onClick}
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.97 }}
      whileFocus={{ scale: 1.02 }}
      transition={{ type: "spring", visualDuration: 0.2, bounce: 0.2 }}
    >
      {children}
    </motion.button>
  )
}

/* 6. Reveal on scroll, once, with transform + opacity only. */
export function Reveal({ children }: { children: React.ReactNode }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.3 }}
      transition={{ type: "tween", duration: 0.25, ease: [0.05, 0.7, 0.1, 1] }}
    >
      {children}
    </motion.div>
  )
}
