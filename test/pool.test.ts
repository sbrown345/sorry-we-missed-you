import { beforeAll, expect, test } from "bun:test";
import { build, callPath, resolvePath, Session, setPath } from "./game.ts";

// A fenix 9 Pro restarted with 85% of its graphics pool in buffers.
const MOST = 0.82;
const TITLE = 1, STORY = 3, PLAYING = 5, TALLY = 6;
const WON = 1, LOST = 2;
const FULL_HEALTH = 6;
const LONGEST_MISSION_S = 300;
const FIGHT = `until view.flow.screen == ${PLAYING} 20s; wait 8s`;

let prg = "";

beforeAll(async () => {
  prg = await build();
}, 120_000);

const get = (s: InstanceType<typeof Session>, path: string) => Number(resolvePath(s.sim, `view.flow.${path}`));

function expectRoom(s: InstanceType<typeof Session>) {
  const { peak, limit } = s.sim.perf().graphicsPool;
  expect(s.sim.crash).toBeNull();
  expect(peak / limit).toBeGreaterThan(0.5);
  expect(peak / limit).toBeLessThanOrEqual(MOST);
}

for (const [i, name] of ["pier", "train", "temple", "tower", "cloud"].entries()) {
  test(`${name}: a won demo leaves room in the graphics pool`, () => {
    const s = new Session(prg, { logFile: false }).start();
    s.run(`wait 4s; ${"press up; wait 200ms; ".repeat(i)}press down; until view.flow.screen == ${PLAYING} 20s`);
    for (let t = 0; t < LONGEST_MISSION_S && get(s, "world.state") !== WON; t++) {
      setPath(s.sim, "view.flow.world.hero.hp", String(FULL_HEALTH));
      s.run("wait 1s");
    }
    expect(get(s, "world.state")).toBe(WON);
    s.run(`until view.flow.screen == ${TITLE} 20s; wait 1s; press enter; wait 1s`);
    expectRoom(s);
  }, 60_000);
}

// The temple holds the most, so what follows a mission is played from there.
function playTemple() {
  const s = new Session(prg, { logFile: false, storage: { taught: true, unlocked: 4 } }).start();
  s.run("wait 4s; press enter; wait 500ms; press down; press enter; wait 300ms; press down; press down; press enter");
  s.run(FIGHT);
  expect(get(s, "world.level.number")).toBe(2);
  return s;
}

test("starting again and losing leave room too", () => {
  const s = playTemple();
  s.run(`press back; wait 300ms; press down; press enter; wait 1s; ${FIGHT}`);
  callPath(s.sim, "view.flow.world.end", String(LOST));
  s.run(`until view.flow.screen == ${STORY} 20s; wait 1s; press back; wait 1s`);
  expectRoom(s);
}, 60_000);

test("so does going on to the next mission", () => {
  const s = playTemple();
  callPath(s.sim, "view.flow.world.end", String(WON));
  s.run(`until view.flow.screen == ${TALLY} 20s; wait 5s; press enter; wait 1s; ${FIGHT}`);
  expect(get(s, "world.level.number")).toBe(3);
  expectRoom(s);
}, 60_000);
