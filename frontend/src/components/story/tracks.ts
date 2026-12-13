/** Scroll choreography: every moving object has one pose per scene. Between two scenes the pose is
 *  interpolated with an ease, so scrolling scrubs the whole 3D scene like a timeline. */

export type Pose = { x?: number; y?: number; z?: number; rx?: number; ry?: number; rz?: number; s?: number; o?: number };
type Full = Required<Pose>;

export const SCENES = [
  "Idea",
  "Problem",
  "Patterns",
  "Solution",
  "How it works",
  "Verdict",
  "Action",
  "Privacy",
] as const;
export const N = SCENES.length;

const ID: Full = { x: 0, y: 0, z: 0, rx: 0, ry: 0, rz: 0, s: 1, o: 1 };

/** Keys are scene indexes; a pose holds until the next key, so only changes need writing. */
function track(keys: Record<number, Pose>): Full[] {
  const out: Full[] = [];
  let prev: Full = { ...ID, ...(keys[0] ?? {}) };
  for (let i = 0; i < N; i++) {
    if (keys[i]) prev = { ...prev, ...keys[i] };
    out.push(prev);
  }
  return out;
}

const hidden = { o: 0 };

export const TRACKS: Record<string, Full[]> = {
  // The whole desk: the "camera".
  world: track({
    0: { rx: 52, rz: -20, s: 1 },
    1: { rx: 58, rz: -8, s: 0.82 },
    2: { rx: 14, rz: 0, s: 0.92 },
    3: { rx: 8, rz: 0, s: 1.08 },
    4: { x: 110, rx: 22, ry: -36, rz: 0, s: 0.8 },
    5: { x: 0, rx: 6, ry: 0, rz: 0, s: 1.08 },
    6: { x: 30, rx: 26, rz: -4, s: 0.8 },
    7: { x: 50, rx: 60, rz: -26, s: 0.66 },
  }),
  letter: track({
    0: { z: 70, rz: 4, s: 1.25 },
    1: { z: 10, rz: -3, s: 0.9 },
    2: { z: -260, y: -40, s: 0.7, o: 0.25 },
    3: { z: 30, y: 0, s: 1, o: 1, rz: 0 },
    4: { z: 0 },
    5: { z: 20 },
    6: { z: 10, x: 0 },
    7: { z: 4, rz: 8 },
  }),
  shadow: track({
    0: { s: 1.05, o: 0.55 },
    1: { s: 0.95, o: 0.7 },
    2: { o: 0 },
    3: { s: 1, o: 0.5 },
    4: { o: 0.35 },
    5: { o: 0.55 },
    6: { o: 0.6 },
    7: { o: 0.7 },
  }),

  // Exploded view: the letter splits into the four readings ScamShield does.
  l1: track({ 0: { z: 1 }, 4: { z: 90 }, 5: { z: 1 } }),
  l2: track({ 0: { z: 2, o: 0 }, 3: { o: 1 }, 4: { z: 180 }, 5: { z: 2 } }),
  l3: track({ 0: { z: 3, o: 0 }, 3: { o: 0 }, 4: { z: 270, o: 1 }, 5: { z: 3, o: 0 } }),
  l4: track({ 0: { z: 4, o: 0 }, 3: { o: 0 }, 4: { z: 360, o: 1 }, 5: { z: 4, o: 1 } }),

  // Problem: scam messages pile onto the desk, then line up as the four patterns.
  c0: track({ 0: { x: -520, y: -420, z: 600, rz: -30, ...hidden }, 1: { x: -250, y: -150, z: 140, rz: -14, o: 1 }, 2: { x: -122, y: -128, z: 60, rz: -3 }, 3: { x: -900, z: -200, o: 0 } }),
  c1: track({ 0: { x: 520, y: -380, z: 700, rz: 26, ...hidden }, 1: { x: 240, y: -190, z: 90, rz: 10, o: 1 }, 2: { x: 128, y: -140, z: 80, rz: 2 }, 3: { x: -300, y: -700, z: -200, o: 0 } }),
  c2: track({ 0: { x: -560, y: 420, z: 650, rz: 24, ...hidden }, 1: { x: -230, y: 170, z: 180, rz: 9, o: 1 }, 2: { x: -126, y: 112, z: 70, rz: 2 }, 3: { x: 300, y: -700, z: -200, o: 0 } }),
  c3: track({ 0: { x: 540, y: 460, z: 620, rz: -22, ...hidden }, 1: { x: 250, y: 150, z: 120, rz: -12, o: 1 }, 2: { x: 132, y: 104, z: 60, rz: -3 }, 3: { x: 900, z: -200, o: 0 } }),
  c4: track({ 0: { x: 0, y: -560, z: 760, rz: 12, ...hidden }, 1: { x: 40, y: -260, z: 220, rz: 6, o: 1 }, 2: { y: -600, z: -100, o: 0 } }),
  c5: track({ 0: { x: 60, y: 560, z: 720, rz: -10, ...hidden }, 1: { x: -10, y: 250, z: 200, rz: -7, o: 1 }, 2: { y: 600, z: -100, o: 0 } }),

  // Action: the documents ScamShield writes fan out from behind the letter.
  d0: track({ 0: { z: -6, s: 0.8, ...hidden }, 5: { o: 0 }, 6: { x: -290, y: -30, z: 60, rz: -10, s: 1, o: 1 }, 7: { x: -230, y: -10, z: 10, rz: -16, s: 0.9 } }),
  d1: track({ 0: { z: -6, s: 0.8, ...hidden }, 5: { o: 0 }, 6: { x: -120, y: -260, z: 110, rz: -3, s: 1, o: 1 }, 7: { x: -70, y: -250, z: 12, rz: -6, s: 0.9 } }),
  d2: track({ 0: { z: -6, s: 0.8, ...hidden }, 5: { o: 0 }, 6: { x: 140, y: -250, z: 110, rz: 4, s: 1, o: 1 }, 7: { x: 110, y: -240, z: 14, rz: 7, s: 0.9 } }),
  d3: track({ 0: { z: -6, s: 0.8, ...hidden }, 5: { o: 0 }, 6: { x: 300, y: -20, z: 60, rz: 11, s: 1, o: 1 }, 7: { x: 250, y: 0, z: 16, rz: 16, s: 0.9 } }),

  // Privacy: a boundary drawn on the desk around everything.
  ring: track({ 0: { s: 0.4, ...hidden }, 6: { s: 0.5, o: 0 }, 7: { s: 1, o: 1 } }),
};

const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

export function poseAt(t: Full[], p: number): Full {
  const i = Math.max(0, Math.min(N - 1, Math.floor(p)));
  const a = t[i];
  const b = t[Math.min(N - 1, i + 1)];
  const k = easeInOut(Math.max(0, Math.min(1, p - i)));
  const m = (u: number, v: number) => u + (v - u) * k;
  return { x: m(a.x, b.x), y: m(a.y, b.y), z: m(a.z, b.z), rx: m(a.rx, b.rx), ry: m(a.ry, b.ry), rz: m(a.rz, b.rz), s: m(a.s, b.s), o: m(a.o, b.o) };
}

export function transformOf(p: Full, extraRx = 0, extraRy = 0, damp = 1): string {
  return (
    `translate3d(${p.x}px,${p.y}px,${p.z}px) ` +
    `rotateX(${p.rx * damp + extraRx}deg) rotateY(${p.ry * damp + extraRy}deg) rotateZ(${p.rz * damp}deg) scale(${p.s})`
  );
}

/** 0 before `from`, 1 after `from + span`, linear in between. */
export const ramp = (p: number, from: number, span: number) => Math.max(0, Math.min(1, (p - from) / span));
