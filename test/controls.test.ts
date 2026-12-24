import { beforeAll, expect, test } from "bun:test";
import { build, callPath, resolvePath, Session, setPath } from "./game.ts";

const TOP = [233, 70], TOP_RIGHT = [380, 90], RIGHT = [410, 240], BOTTOM = [233, 410], ON_AN_EDGE = [233, 240];
const RISE_PER_PX = 16;
const PLAYING = 5, MENU = 2, LEARNING = 9;
const TRACER = 0, PELLET = 1, GRENADE = 4;

let prg = "";

beforeAll(async () => {
  prg = await build();
}, 120_000);

// Someone's first game: past the title, the menu and the story, to the lesson.
function firstGame() {
  const s = new Session(prg, { logFile: false }).start();
  s.run("wait 4s; press enter; wait 500ms; press enter; wait 500ms; press back; wait 300ms");
  return s;
}

// The first mission, played by hand, with the lesson skipped, the opening zoom over and nobody else about.
function play() {
  const s = firstGame();
  s.run("press back; until view.flow.screen == 5 20s; wait 2300ms");
  const { sim } = s;
  const get = (path: string) => resolvePath(sim, `view.flow.${path}`);
  const wait = (ms: number) => {
    callPath(sim, "view.flow.world.foes.clear", "");
    s.run(`wait ${ms}ms`);
    expect(sim.crash).toBeNull();
  };
  const floor = Number(get("world.hero.y"));
  return {
    wait,
    get,
    set: (path: string, value: number | boolean) => setPath(sim, `view.flow.${path}`, String(value)),
    call: (path: string, args: string) => callPath(sim, `view.flow.${path}`, args),
    finger: ([x, y]: number[]) => sim.touchDown(x!, y!),
    key: (name: string) => sim.keyDown(name) as () => void,
    // What Dash has in the air. An enemy may have got a round off before the road was cleared.
    rounds() {
      const kinds = get("world.shots.mKind") as { a?: unknown[] } | unknown[];
      return (Array.isArray(kinds) ? kinds : kinds.a!).slice(0, Number(get("world.shots.count"))).map(Number).filter((kind) => [TRACER, PELLET, GRENADE].includes(kind));
    },
    x: () => Number(get("world.hero.x")) / RISE_PER_PX,
    highest(ms: number) {
      let best = 0;
      for (let t = 0; t < ms; t += 25) {
        wait(25);
        best = Math.max(best, (floor - Number(get("world.hero.y"))) / RISE_PER_PX);
      }
      return best;
    },
  };
}

test("a side runs, and lifting the finger stops", () => {
  const g = play();
  const from = g.x();
  const finger = g.finger(RIGHT);
  g.wait(500);
  expect(g.x() - from).toBeGreaterThan(40);
  finger.lift();
  g.wait(50);
  const stopped = g.x();
  g.wait(300);
  expect(g.x()).toBe(stopped);
});

test("the top jumps, and holding it jumps higher than a tap", () => {
  const tap = play();
  const quick = tap.finger(TOP);
  tap.wait(60);
  quick.lift();
  const hop = tap.highest(900);

  const hold = play();
  const long = hold.finger(TOP);
  const leap = hold.highest(900);
  long.lift();
  expect(hop).toBeGreaterThan(28);
  expect(leap).toBeGreaterThan(hop + 20);
});

test("a top corner jumps along, and sliding there from the side does the same", () => {
  const corner = play();
  const from = corner.x();
  corner.finger(TOP_RIGHT);
  expect(corner.highest(600)).toBeGreaterThan(60);
  expect(corner.x() - from).toBeGreaterThan(50);

  const slide = play();
  const finger = slide.finger(RIGHT);
  slide.wait(300);
  for (let step = 1; step <= 6; step++) {
    finger.move(410 - step * 5, 240 - step * 25);
    slide.wait(20);
  }
  expect(slide.highest(600)).toBeGreaterThan(60);
  finger.lift();
  slide.wait(700);
  expect(slide.get("thumb.zone")).toBe(-1);
});

test("a finger that lands on the edge between two zones still runs, and stops", () => {
  const g = play();
  const from = g.x();
  const finger = g.finger(ON_AN_EDGE);
  g.wait(1200);
  expect(Math.abs(g.x() - from)).toBeGreaterThan(10);
  finger.lift();
  g.wait(100);
  expect(g.get("thumb.zone")).toBe(-1);
});

test("the bottom ducks under a high round and not a low one", () => {
  const hitsFrom = (muzzle: number, target: number, duck: boolean) => {
    const g = play();
    if (duck) g.finger(BOTTOM);
    g.wait(100);
    const x = g.x() + 200, y = Number(g.get("world.hero.y")) / RISE_PER_PX - muzzle;
    g.call("world.shots.aim", `${Math.round(x)} ${Math.round(y)} 170 ${target}`);
    g.wait(1800);
    return Number(g.get("world.hero.hits"));
  };
  expect(hitsFrom(52, 62, false)).toBe(1);
  expect(hitsFrom(52, 62, true)).toBe(0);
  expect(hitsFrom(34, 26, true)).toBe(1);
});

test("UP fires for as long as it is held, past the watch's menu, and stops when it comes up", () => {
  const g = play();
  const release = g.key("up");
  g.wait(1500);
  expect(g.get("paused")).toBe(false);
  expect(Number(g.get("world.hero.muzzleMs")) > 0 || g.rounds().length > 0).toBe(true);
  release();
  g.wait(1000);
  expect(g.rounds()).toEqual([]);
});

test("DOWN throws a grenade, START swaps the weapon, and BACK pauses and carries on", () => {
  const g = play();
  g.set("world.hero.ammo[1]", 5);
  g.key("down")();
  g.wait(100);
  expect(g.rounds()).toEqual([GRENADE]);
  g.key("enter")();
  g.wait(100);
  expect(g.get("world.hero.weapon")).toBe(1);
  g.key("back")();
  g.wait(100);
  expect(g.get("paused")).toBe(true);
  g.key("back")();
  g.wait(100);
  expect(g.get("paused")).toBe(false);
  expect(g.get("screen")).toBe(PLAYING);
  g.key("back")();
  g.wait(100);
  g.key("up")();
  g.wait(100);
  g.key("enter")();
  g.wait(300);
  expect(g.get("screen")).toBe(MENU);
});

test("the lesson waits for each move, a round that isn't ducked doesn't count, and the mission follows", () => {
  const s = firstGame(), { sim } = s;
  const get = (path: string) => resolvePath(sim, `view.flow.${path}`);
  const step = () => Number(get("mCoach.mLesson.step"));
  const hold = ([x, y]: number[], ms: number) => {
    const finger = sim.touchDown(x!, y!);
    s.run(`wait ${ms}ms`);
    finger.lift();
    s.run("wait 1200ms");
  };
  const press = (name: string, ms = 80) => s.run(`press ${name} ${ms}; wait 1200ms`);
  expect(get("screen")).toBe(LEARNING);
  s.run("wait 3s");
  hold(TOP, 100);
  expect(step()).toBe(0);
  hold(RIGHT, 900);
  expect(step()).toBe(1);
  hold(TOP, 100);
  expect(step()).toBe(2);
  hold(TOP, 100);
  expect(step()).toBe(2);
  hold(TOP_RIGHT, 300);
  expect(step()).toBe(3);
  s.run("wait 4s");
  expect(step()).toBe(3);
  hold(BOTTOM, 4000);
  expect(step()).toBe(4);
  press("up", 1000);
  expect(step()).toBe(5);
  press("down");
  expect(step()).toBe(6);
  press("enter");
  s.run("until view.flow.screen == 5 20s");
  expect(get("screen")).toBe(PLAYING);
  expect(sim.crash).toBeNull();
});

test("each START in HOW TO PLAY shows another gun beside Dash, and the fifth brings back the rifle he holds", () => {
  const s = firstGame(), beside = () => {
    const { px, w } = s.sim.screenshot(), rows = [];
    for (let y = 40; y < 110; y++) rows.push(Bun.hash(new Uint32Array(px.slice(y * w + 260, y * w + 390)).buffer));
    return rows.join();
  };
  s.run("wait 1s");
  const seen = [beside()];
  for (let i = 0; i < 5; i++) {
    s.run("press enter; wait 500ms");
    seen.push(beside());
  }
  expect(new Set(seen).size).toBe(5);
  expect(seen[5]).toBe(seen[0]!);
});

test("the lesson comes once, and BACK skips it", () => {
  const s = firstGame();
  s.run("press back; until view.flow.screen == 5 20s; relaunch; wait 4s; press enter; wait 500ms; press enter; wait 500ms; press back; until view.flow.screen == 5 20s");
  expect(resolvePath(s.sim, "view.flow.screen")).toBe(PLAYING);
});

test("CONTROLS in the pause menu shows the controls, and any button goes back to the menu", () => {
  const g = play();
  const press = (name: string) => {
    const lift = g.key(name);
    g.wait(60);
    lift();
    g.wait(200);
  };
  for (const name of ["back", "down", "down", "enter"]) press(name);
  expect(g.get("mReminding")).toBe(true);
  press("back");
  expect(g.get("mReminding")).toBe(false);
  expect(g.get("paused")).toBe(true);
  press("back");
  expect(g.get("paused")).toBe(false);
});
