import { beforeAll, expect, test } from "bun:test";
import { build, resolvePath, Session, setPath } from "./game.ts";

const TITLE = 1, MENU = 2, PLAYING = 5, SCORES = 8;
const WON = 1, FULL_HEALTH = 6, LONGEST_MISSION_S = 300;
// The least the watch was measured to hold, and how much of it a mission may use.
const POOL = 985_080, MOST = 0.85;

let prg = "";

beforeAll(async () => {
  prg = await build({ device: "fenix7x", jungle: "fenix7x.jungle", out: "bin/fenix7x/MissedYouDebug.prg" });
}, 120_000);

const start = () => new Session(prg, { logFile: false, deviceId: "fenix7x" }).start();
const get = (s: InstanceType<typeof Session>, path: string) => Number(resolvePath(s.sim, `view.flow.${path}`));

test("the train is won on a fenix 7X, with room left in its graphics pool", () => {
  const s = start();
  s.run(`wait 4s; press down; until view.flow.screen == ${PLAYING} 20s`);
  for (let t = 0; t < LONGEST_MISSION_S && get(s, "world.state") !== WON; t++) {
    setPath(s.sim, "view.flow.world.hero.hp", String(FULL_HEALTH));
    s.run("wait 1s");
  }
  expect(get(s, "world.state")).toBe(WON);
  s.run(`until view.flow.screen == ${TITLE} 20s; wait 1s`);
  expect(s.sim.crash).toBeNull();
  expect(s.sim.perf().graphicsPool.peak / POOL).toBeLessThanOrEqual(MOST);
}, 60_000);

test("a tap lands on the menu row drawn there", () => {
  const s = start();
  s.run("wait 4s; tap 140 140; wait 700ms");
  expect(get(s, "screen")).toBe(MENU);
  s.run("tap 140 152; wait 500ms");
  expect(get(s, "screen")).toBe(SCORES);
  s.run(`press back; wait 500ms; tap 140 105; until view.flow.screen == ${PLAYING} 20s; press back; wait 300ms`);
  expect(String(resolvePath(s.sim, "view.flow.paused"))).toBe("true");
  s.run("tap 140 145; wait 300ms");
  expect(String(resolvePath(s.sim, "view.flow.paused"))).toBe("false");
  expect(s.sim.crash).toBeNull();
}, 60_000);
