import { beforeAll, expect, test } from "bun:test";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { build, callPath, GAME, resolvePath, Session, setPath } from "./game.ts";

const NO_FLOOR = 9999;
const COLUMN_PX = 16, SCREEN_PX = 466, HERO_AHEAD_PX = 150;
const WALL_PX = 24;
const STEP_MS = 45;
const DOG = 3;
const TRAIN = 2, GAP_X = 3090, GAP_FLOOR = 385, ROOF_X = 2978, ROOF = 283;

let prg = "";

beforeAll(async () => {
  prg = await build();
}, 120_000);

function mission(number: number) {
  const s = new Session(prg, { logFile: false }).start();
  s.run("wait 4s");
  callPath(s.sim, "view.flow.startGame", String(number - 1));
  s.run("until view.flow.screen == 5 20s; wait 2s");
  const world = "view.flow.world", hero = `${world}.hero`;
  const get = (path: string) => Number(resolvePath(s.sim, `${world}.${path}`));
  const set = (path: string, value: number | boolean) => setPath(s.sim, path, String(value));
  return {
    s, get,
    list: (path: string) => { const v = resolvePath(s.sim, `${world}.${path}`) as any; return ((v.a ?? v) as unknown[]).map(Number); },
    // Dash on one spot, and one dog on another with nobody else about.
    pair(heroX: number, heroRow: number, dogX: number, dogRow: number) {
      set(`${world}.camX`, Math.max(0, Math.min(get("level.width") - SCREEN_PX, Math.min(heroX, dogX) - HERO_AHEAD_PX)));
      set(`${hero}.x`, heroX << 4);
      set(`${hero}.y`, heroRow << 4);
      set(`${hero}.grounded`, true);
      set(`${hero}.hp`, 6);
      callPath(s.sim, `${world}.foes.clear`, "");
      callPath(s.sim, `${world}.shots.clear`, "");
      callPath(s.sim, `${world}.foes.spawn`, `${DOG} ${dogX} ${dogRow} ${heroX > dogX ? 1 : -1}`);
    },
    step() {
      set(`${hero}.hp`, 6);
      callPath(s.sim, `${world}.step`, `${STEP_MS} 0`);
      expect(s.sim.crash).toBeNull();
    },
  };
}

for (const [i, name] of ["pier", "train", "temple"].entries()) {
  test(`${name}: a dog gets up every wall to reach Dash`, () => {
    const { ground } = JSON.parse(readFileSync(join(GAME, "resources", "levels", `${name}.json`), "utf8")) as { ground: number[] };
    const game = mission(i + 1), stuck: string[] = [];
    let walls = 0;
    for (let c = 0; c + 1 < ground.length; c++) {
      const [left, right] = [ground[c]!, ground[c + 1]!];
      if (left === NO_FLOOR || right === NO_FLOOR || Math.abs(left - right) <= WALL_PX) continue;
      const way = right < left ? 1 : -1, foot = way > 0 ? c : c + 1, top = foot + way * 7;
      if (ground[top] === undefined || ground[top] === NO_FLOOR) continue;
      walls++;
      const wallX = Math.max(c + 1, 0) * COLUMN_PX;
      game.pair(top * COLUMN_PX, ground[top]!, foot * COLUMN_PX + 8, ground[foot]!);
      let up = false;
      for (let ms = 0; ms < 4000 && !up; ms += STEP_MS) {
        game.step();
        up = game.list("foes.mKind")[0] === DOG && ((game.list("foes.mX")[0]! >> 4) - wallX) * way > 8;
      }
      if (!up) stuck.push(`${ground[foot]} to ${ground[foot + way]} at ${wallX}`);
    }
    expect(stuck).toEqual([]);
    if (name === "train") expect(walls).toBeGreaterThan(4);
  }, 60_000);
}

function tapDogInTheGap(nudgeX: number) {
  const game = mission(TRAIN);
  game.pair(ROOF_X, ROOF, GAP_X, GAP_FLOOR);
  const x = GAP_X - game.get("camX") + nudgeX, y = GAP_FLOOR - 24;
  const finger = game.s.sim.touchDown(x, y);
  game.s.run("wait 120ms");
  finger.lift();
  return { jumped: game.get("hero.mJumps") > 0, down: game.list("shots.mVy").slice(0, game.get("shots.count")).filter((vy) => vy > 100).length };
}

test("a tap on an enemy low on the screen shoots him, and a tap beside him still dodges", () => {
  const hit = tapDogInTheGap(0), beside = tapDogInTheGap(-90);
  expect(hit.jumped).toBe(false);
  expect(hit.down).toBeGreaterThan(0);
  expect(beside.down).toBe(0);
}, 60_000);
