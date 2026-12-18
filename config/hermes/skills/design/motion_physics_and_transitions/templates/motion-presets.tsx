import { MotionConfig } from "motion/react"
import type { Transition } from "motion/react"
import type { ReactNode } from "react"

/** Duration ladder in seconds. Keep interaction feedback at or under 0.5s. */
export const duration = {
  micro: 0.1,
  short: 0.15,
  base: 0.2,
  medium: 0.3,
  long: 0.4,
} as const

type Curve = [number, number, number, number]

export const ease: Record<string, Curve> = {
  standard: [0.2, 0, 0, 1],
  enter: [0.05, 0.7, 0.1, 1],
  exit: [0.3, 0, 0.8, 0.15],
}

/** Two or three springs is the whole vocabulary; add a name only with a real use. */
export const springs = {
  snappy: {
    type: "spring",
    visualDuration: 0.2,
    bounce: 0.2,
  } satisfies Transition,
  gentle: {
    type: "spring",
    visualDuration: 0.35,
    bounce: 0,
  } satisfies Transition,
  bouncy: {
    type: "spring",
    visualDuration: 0.5,
    bounce: 0.4,
  } satisfies Transition,
  layout: {
    type: "spring",
    visualDuration: 0.4,
    bounce: 0.2,
    mass: "auto",
  } satisfies Transition,
} as const

export const tween: Record<"standard" | "enter" | "exit", Transition> = {
  standard: { type: "tween", duration: duration.base, ease: ease.standard },
  enter: { type: "tween", duration: duration.base, ease: ease.enter },
  exit: { type: "tween", duration: duration.short, ease: ease.exit },
}

/** App-wide defaults. reducedMotion="user" drops transforms and layout motion only. */
export function MotionProvider({ children }: { children: ReactNode }) {
  return (
    <MotionConfig reducedMotion="user" transition={springs.snappy}>
      {children}
    </MotionConfig>
  )
}

/*
Usage notes:
- Transforms default to springs; opacity/colour default to a short tween.
- Per-value override: transition={{ default: springs.snappy, opacity: tween.standard }}.
- Exit animations need AnimatePresence around the conditional child, with a stable key.
- Exit list stagger: delayChildren: stagger(0.03, { from: "last" }).
*/
