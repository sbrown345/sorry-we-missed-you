import { beforeAll, expect, test } from "bun:test";
import { build, callPath, resolvePath, Session, setPath } from "./game.ts";

const PLAYING = 5;
const TRACER = 0, PELLET = 1;
const PLAY_MS = 10_000, TAP_EVERY_MS = 260;
const MOST_DEGREES_OFF = 1.5;
const DEGREES_OFF_IN_A_CELL = 9;
const GUN_ABOVE_FEET = 50;
const KEY_SPOTS = { right: [373, 233, 0], "top right": [373, 70, 45], top: [233, 70, 90] } as const;
const POINTS = [[430, 200], [400, 130], [330, 40], [200, 30], [20, 180], [420, 300]];

let prg = "";

beforeAll(async () => {
  prg = await build();
}, 120_000);

function mission() {
  const s = new Session(prg, { logFile: false }).start();
  s.run("wait 4s");
  callPath(s.sim, "view.flow.startGame", "0");
  s.run(`until view.flow.screen == ${PLAYING} 20s; wait 2s`);
  const get = (path: string) => resolvePath(s.sim, `view.flow.world.${path}`) as any;
  const list = (path: string) => { const v = get(path); return (v.a ?? v) as unknown[]; };
  const rounds = () => {
    const kinds = list("shots.mKind"), vx = list("shots.mVx"), vy = list("shots.mVy");
    return Array.from({ length: Number(get("shots.count")) }, (_, i) => i)
      .filter((i) => Number(kinds[i]) === TRACER || Number(kinds[i]) === PELLET)
      .map((i) => (Math.atan2(-Number(vy[i]), Number(vx[i])) * 180) / Math.PI);
  };
  return { s, get, rounds, heal: () => setPath(s.sim, "view.flow.world.hero.hp", "6") };
}

type Mission = ReturnType<typeof mission>;

// Taps one spot over and over. meant says which way that should fire, from where Dash is just then.
function tapping(x: number, y: number, meant: (g: Mission) => number, most: number) {
  const g = mission();
  let fired = 0;
  for (let t = 0; t < PLAY_MS; t += TAP_EVERY_MS) {
    g.heal();
    callPath(g.s.sim, "view.flow.world.shots.clear", "");
    const finger = g.s.sim.touchDown(x, y);
    g.s.run("wait 60ms");
    if (Number(g.get("hero.weapon")) !== 0) break;
    const degrees = meant(g);
    for (const angle of g.rounds()) {
      fired++;
      expect(Math.abs(((angle - degrees + 540) % 360) - 180)).toBeLessThan(most);
    }
    finger.lift();
    g.s.run(`wait ${TAP_EVERY_MS - 60}ms`);
  }
  expect(g.s.sim.crash).toBeNull();
  expect(fired).toBeGreaterThan(8);
}

for (const [x, y] of POINTS as [number, number][]) {
  test(`the machine gun fires through ${x},${y} when that is tapped, whoever is about`, () => {
    tapping(x, y, (g) => {
      const gunX = (Number(g.get("hero.x")) >> 4) - Number(g.get("camX")), gunY = (Number(g.get("hero.y")) >> 4) - Number(g.get("camY")) - GUN_ABOVE_FEET;
      return (Math.atan2(gunY - y, x - gunX) * 180) / Math.PI;
    }, DEGREES_OFF_IN_A_CELL);
  }, 60_000);
}

for (const [name, [x, y, degrees]] of Object.entries(KEY_SPOTS)) {
  test(`a key for the ${name} fires at exactly ${degrees} degrees`, () => tapping(x, y, () => degrees, MOST_DEGREES_OFF), 60_000);
}

test("UP fires straight ahead", () => {
  const g = mission();
  const release = g.s.sim.keyDown("up") as () => void;
  let fired = 0;
  for (let t = 0; t < 6000; t += 200) {
    g.heal();
    g.s.run("wait 200ms");
    for (const angle of g.rounds()) {
      fired++;
      expect(Math.abs(angle)).toBeLessThan(MOST_DEGREES_OFF);
    }
  }
  release();
  expect(fired).toBeGreaterThan(20);
}, 60_000);
