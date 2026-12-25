import { beforeAll, expect, test } from "bun:test";
import { build, resolvePath, Session, setPath } from "./game.ts";

const TITLE = 1, MENU = 2, PLAYING = 5, TALLY = 6, SCORES = 8;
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

test("few zones cover the round screen, and each says where the finger is", () => {
  const s = start();
  s.run("wait 1s");
  const zones = s.sim.views.at(-1)!.view.nat.layout as unknown[];
  expect(zones.length).toBeLessThanOrEqual(72);
  for (let y = 5; y < 280; y += 15) {
    for (let x = 6; x < 280; x += 15) { // never on a zone's left edge, which a touch misses
      if (Math.hypot(x - 140, y - 140) > 135) continue;
      const finger = s.sim.touchDown(x, y);
      s.run("wait 50ms");
      const off = [get(s, "thumb.x") * 280 / 466 - x, get(s, "thumb.y") * 280 / 466 - y].map(Math.abs);
      expect(off[0]).toBeLessThanOrEqual(26);
      expect(off[1]).toBeLessThanOrEqual(14);
      finger.lift();
      s.run("wait 50ms");
    }
  }
  expect(s.sim.crash).toBeNull();
}, 60_000);

test("BACK alone leads from a won mission's results out to the title, and keeps the score", () => {
  const s = start();
  s.run(`wait 4s; press enter; wait 700ms; press enter; until view.flow.screen == ${PLAYING} 20s; wait 1s`);
  setPath(s.sim, "view.flow.world.score", "5000");
  setPath(s.sim, "view.flow.world.state", String(WON));
  s.run(`until view.flow.screen == ${TALLY} 20s; wait 1s`);
  for (let presses = 0; presses < 7 && get(s, "screen") !== TITLE; presses++) s.run("press back; wait 1s");
  expect(get(s, "screen")).toBe(TITLE);
  expect(s.sim.storage.has("scores")).toBe(true);
  expect(s.sim.crash).toBeNull();
}, 60_000);
