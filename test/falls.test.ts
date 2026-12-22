import { beforeAll, expect, test } from "bun:test";
import { readFileSync, realpathSync } from "node:fs";
import { dirname, join } from "node:path";

const linked = Bun.which("mj");
const MJ = process.env.MJ ?? (linked && join(dirname(realpathSync(linked)), ".."));
if (!MJ) throw new Error("Set MJ to a monkeyjump checkout, or run `bun link` in one.");
const { buildAsync } = await import(join(MJ, "src/build/build.ts"));
const { Session } = await import(join(MJ, "src/session.ts"));
const { callPath, resolvePath, setPath } = await import(join(MJ, "src/sim/debug.ts"));

const GAME = join(import.meta.dir, "..");
const NO_FLOOR = 9999;
const COLUMN_PX = 16;
const SCREEN_PX = 466;
const HERO_AHEAD_PX = 150;
const STEP_MS = 22;
const STANDING = 0, RUNNING_LEFT = 1, RUNNING_RIGHT = 2;

interface LevelMap {
  size: number[];
  ground: number[];
}

let prg = "";

beforeAll(async () => {
  const built = await buildAsync(GAME, {});
  if (!built.ok) throw new Error(built.raw);
  prg = built.prg;
}, 120_000);

// The game's own rules, a step at a time, with nobody else about.
function mission(number: number) {
  const s = new Session(prg, { logFile: false }).start();
  s.run(`wait 4s; ${"press up; wait 200ms; ".repeat(number - 1)}press down; until view.flow.screen == 5 20s`);
  const { sim } = s;
  const world = "view.flow.world", hero = `${world}.hero`;
  const get = (path: string) => Number(resolvePath(sim, path));
  const set = (path: string, value: number | boolean) => setPath(sim, path, String(value));
  const step = (bits: number) => {
    set(`${hero}.hp`, 6);
    callPath(sim, `${world}.foes.clear`, "");
    callPath(sim, `${world}.step`, `${STEP_MS} ${bits}`);
    expect(sim.crash).toBeNull();
  };
  const bottom = get(`${world}.level.height`);
  const below = () => get(`${hero}.y`) >> 4 > bottom;
  return {
    stand(x: number, row: number) {
      set(`${world}.camX`, Math.max(0, x - HERO_AHEAD_PX));
      set(`${hero}.x`, x << 4);
      set(`${hero}.y`, row << 4);
      set(`${hero}.grounded`, true);
      step(STANDING);
    },
    fall(x: number) {
      set(`${world}.camX`, Math.max(get(`${world}.camX`), Math.min(get(`${world}.level.width`) - SCREEN_PX, x - HERO_AHEAD_PX)));
      set(`${hero}.x`, x << 4);
      set(`${hero}.y`, (bottom + 80) << 4);
      set(`${hero}.grounded`, false);
      for (let i = 0; i < 90 && below(); i++) step(STANDING);
      return !below();
    },
    staysUp(bits: number) {
      for (let ms = 0; ms < 500; ms += STEP_MS) step(bits);
      return resolvePath(sim, `${hero}.grounded`) === true;
    },
    inView() {
      const x = (get(`${hero}.x`) >> 4) - get(`${world}.camX`);
      return x > 0 && x < SCREEN_PX;
    },
    land(cameraX: number) {
      set(`${world}.camX`, cameraX);
      for (let i = 0; i < 90; i++) step(STANDING);
    },
  };
}

function map(name: string): LevelMap {
  return JSON.parse(readFileSync(join(GAME, "resources", "levels", `${name}.json`), "utf8")) as LevelMap;
}

// Where the ground stops, with every column of the gap that follows.
function gaps({ ground }: LevelMap, fromX: number) {
  const out: { edge: number; columns: number[] }[] = [];
  for (let c = Math.ceil(fromX / COLUMN_PX) + 1; c < ground.length; c++) {
    if (ground[c] !== NO_FLOOR) continue;
    if (ground[c - 1] !== NO_FLOOR) out.push({ edge: c - 1, columns: [] });
    out.at(-1)?.columns.push(c);
  }
  return out;
}

const centre = (column: number) => column * COLUMN_PX + COLUMN_PX / 2;

for (const { number, name, dronePastX } of [{ number: 2, name: "train", dronePastX: 0 }, { number: 3, name: "temple", dronePastX: 0 }, { number: 5, name: "cloud", dronePastX: 2392 }]) {
  test(`${name}: Dash is put back on firm ground after a fall, wherever he fell`, () => {
    const level = map(name), game = mission(number);
    if (dronePastX) game.land(dronePastX);
    const lost: string[] = [];
    for (const { edge, columns } of gaps(level, dronePastX)) {
      for (const column of columns) {
        const x = centre(column);
        game.stand(centre(edge - 3), level.ground[edge - 3]!);
        for (const bits of [STANDING, STANDING, RUNNING_RIGHT, RUNNING_LEFT]) {
          if (!game.fall(x) || !game.staysUp(bits) || !game.inView()) lost.push(`fell at ${x}, moving ${bits}`);
        }
      }
    }
    expect(lost).toEqual([]);
  });
}
