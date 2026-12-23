import { beforeAll, expect, test } from "bun:test";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { build, callPath, GAME, resolvePath, Session, setPath } from "./game.ts";

const NO_FLOOR = 9999;
const COLUMN_PX = 16, SCREEN_PX = 466, HERO_AHEAD_PX = 150;
const WALL_PX = 24;
const STEP_MS = 45;
const DOG = 3;
const TRAIN = 2;

let prg = "";

beforeAll(async () => {
  prg = await build();
}, 120_000);

function mission(number: number) {
  const s = new Session(prg, { logFile: false, storage: { taught: true, unlocked: 4 } }).start();
  s.run("wait 4s");
  callPath(s.sim, "view.flow.startGame", String(number - 1));
  s.run("until view.flow.screen == 5 20s; wait 2s");
  const world = "view.flow.world", hero = `${world}.hero`;
  const get = (path: string) => Number(resolvePath(s.sim, `${world}.${path}`));
  const set = (path: string, value: number | boolean) => setPath(s.sim, path, String(value));
  return {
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

// The only level with walls.
test("a dog gets up every wall on the train to reach Dash", () => {
  const { ground } = JSON.parse(readFileSync(join(GAME, "resources", "levels", "train.json"), "utf8")) as { ground: number[] };
  const game = mission(TRAIN), stuck: string[] = [];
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
  expect(walls).toBeGreaterThan(4);
}, 60_000);
