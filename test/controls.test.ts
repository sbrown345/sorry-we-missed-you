import { beforeAll, expect, test } from "bun:test";
import { build, callPath, resolvePath, Session, setPath } from "./game.ts";

const TOP = [240, 40], LEFT = [30, 290], RIGHT = [430, 290], BOTTOM = [233, 430], BOTTOM_LEFT = [80, 380], BOTTOM_RIGHT = [380, 380], ON_AN_EDGE = [390, 195];
const RISE_PER_PX = 16;
const PLAYING = 5, MENU = 2;
const TRACER = 0, PELLET = 1, GRENADE = 4;

let prg = "";

beforeAll(async () => {
  prg = await build();
}, 120_000);

// Someone's first game: past the title, the menu and the story, to the first mission.
function firstGame() {
  const s = new Session(prg, { logFile: false }).start();
  s.run("wait 4s; press enter; wait 500ms; press enter; wait 500ms; press back; until view.flow.screen == 5 20s");
  return s;
}

// The first mission, played by hand, with the opening zoom over and nobody else about.
function play() {
  const s = firstGame();
  s.run("wait 2300ms");
  const { sim } = s;
  const get = (path: string) => resolvePath(sim, `view.flow.${path}`);
  const wait = (ms: number) => {
    callPath(sim, "view.flow.world.foes.clear", "");
    s.run(`wait ${ms}ms`);
    expect(sim.crash).toBeNull();
  };
  // Whether an enemy has got a round off by now depends on the seed, which is the time of the start.
  callPath(sim, "view.flow.world.foes.clear", "");
  setPath(sim, "view.flow.world.shots.count", "0");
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
    // How fast each of those goes across and down.
    speeds() {
      const list = (path: string) => { const v = get(path) as any; return (v.a ?? v).slice(0, Number(get("world.shots.count"))).map(Number) as number[]; };
      const vy = list("world.shots.mVy");
      return list("world.shots.mVx").map((across, i) => [across, vy[i]!] as const);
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

test("Dash runs by himself, and a tap on a side shoots that way without stopping him", () => {
  for (const [side, way] of [[LEFT, -1], [RIGHT, 1]] as const) {
    const g = play(), from = g.x();
    const finger = g.finger(side);
    g.wait(80);
    const speeds = g.speeds();
    finger.lift();
    expect(speeds.length).toBeGreaterThan(0);
    for (const [across, down] of speeds) {
      expect(across * way).toBeGreaterThan(400);
      expect(Math.abs(down)).toBeLessThan(200);
    }
    g.wait(500);
    expect(g.x() - from).toBeGreaterThan(40);
  }
});

test("a tap at the top shoots up and he keeps his feet on the floor, and holding it keeps firing until it lifts", () => {
  const g = play();
  const finger = g.finger(TOP);
  g.wait(80);
  for (const [across, down] of g.speeds()) expect(-down).toBeGreaterThan(Math.abs(across));
  expect(g.highest(1500)).toBe(0);
  expect(g.rounds().length).toBeGreaterThan(0);
  finger.lift();
  g.wait(1000);
  expect(g.rounds()).toEqual([]);
});

test("a bottom corner throws a grenade that way", () => {
  for (const [corner, way] of [[BOTTOM_LEFT, -1], [BOTTOM_RIGHT, 1]] as const) {
    const g = play();
    const finger = g.finger(corner);
    g.wait(80);
    finger.lift();
    expect(g.rounds()).toEqual([GRENADE]);
    expect(g.speeds()[0]![0] * way).toBeGreaterThan(0);
  }
});

test("sliding asks for taps instead, and still lets go", () => {
  const g = play();
  const finger = g.finger(RIGHT);
  g.wait(100);
  expect(Number(g.get("mScoldMs"))).toBe(0);
  for (let step = 1; step <= 6; step++) {
    finger.move(430 - step * 5, 290 - step * 25);
    g.wait(20);
  }
  expect(Number(g.get("mScoldMs"))).toBeGreaterThan(0);
  finger.lift();
  g.wait(100);
  expect(g.get("thumb.zone")).toBe(-1);
});

test("a finger that lands on the edge between two zones still shoots, and stops", () => {
  const g = play();
  const finger = g.finger(ON_AN_EDGE);
  g.wait(1200);
  expect(g.rounds().length).toBeGreaterThan(0);
  finger.lift();
  g.wait(1000);
  expect(g.get("thumb.zone")).toBe(-1);
  expect(g.rounds()).toEqual([]);
});

test("a tap on the bottom ducks a high round and hops a low one", () => {
  const meets = (muzzle: number, target: number, dodge: boolean) => {
    const g = play();
    const x = g.x() + 220, y = Number(g.get("world.hero.y")) / RISE_PER_PX - muzzle;
    g.call("world.shots.aim", `${Math.round(x)} ${Math.round(y)} 170 ${target}`);
    const gap = () => Number((g.get("world.shots.mX") as any).a?.[0] ?? (g.get("world.shots.mX") as any)[0]) / RISE_PER_PX - g.x();
    for (let t = 0; t < 1500 && gap() > 80; t += 25) g.wait(25);
    let low = false;
    if (dodge) {
      const finger = g.finger(BOTTOM);
      g.wait(60);
      low = Boolean(g.get("world.hero.mLow"));
      finger.lift();
    }
    const rise = g.highest(1200);
    return { hits: Number(g.get("world.hero.hits")), low, hopped: rise > 28 };
  };
  expect(meets(52, 62, false).hits).toBe(1);
  expect(meets(34, 26, false).hits).toBe(1);
  expect(meets(52, 62, true)).toEqual({ hits: 0, low: true, hopped: false });
  expect(meets(34, 26, true)).toEqual({ hits: 0, low: false, hopped: true });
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

test("the first mission shows how to shoot, dodge and throw until the player has", () => {
  const g = play();
  const tap = (spot: number[]) => {
    const finger = g.finger(spot);
    g.wait(80);
    finger.lift();
    g.wait(300);
  };
  const left = () => ["mShots", "mDodges", "mThrowMs"].map((what) => Number(g.get(`world.cue.${what}`)));
  const [shots, dodges, throwing] = left() as [number, number, number];
  expect(throwing).toBeGreaterThan(0);
  for (let i = 0; i < shots; i++) tap(i % 2 ? LEFT : RIGHT);
  expect(left()).toEqual([0, dodges, throwing]);
  for (let i = 0; i < dodges; i++) tap(BOTTOM);
  expect(left().slice(0, 2)).toEqual([0, 0]);
  expect(left()[2]).toBeGreaterThan(0);
  tap(BOTTOM_RIGHT);
  expect(left()).toEqual([0, 0, 0]);
});

test("HOW TO PLAY in the menu shows the controls, and any button goes back to the menu", () => {
  const s = new Session(prg, { logFile: false }).start();
  const get = (path: string) => resolvePath(s.sim, `view.flow.${path}`);
  s.run("wait 4s; press enter; wait 300ms; press down; press down; press down; press down; press enter; wait 300ms");
  expect(get("mReminding")).toBe(true);
  s.run("press enter; wait 200ms");
  expect(get("mReminding")).toBe(false);
  expect(get("screen")).toBe(MENU);
  expect(s.sim.crash).toBeNull();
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

test("taps alone go from the title through the menu and the story into the first mission", () => {
  const s = new Session(prg, { logFile: false }).start();
  const screen = () => Number(resolvePath(s.sim, "view.flow.screen"));
  s.run("wait 6s; tap 233 405; wait 700ms");
  expect(screen()).toBe(MENU);
  s.run("tap 233 175; wait 700ms");
  expect(screen()).not.toBe(MENU);
  for (let i = 0; i < 8; i++) s.run("tap 233 300; wait 700ms");
  s.run("until view.flow.screen == 5 20s");
  expect(screen()).toBe(PLAYING);
  expect(s.sim.crash).toBeNull();
});

test("a tap picks the row it lands on, in the menu and when paused", () => {
  const s = new Session(prg, { logFile: false }).start();
  const get = (path: string) => resolvePath(s.sim, `view.flow.${path}`);
  s.run("wait 4s; press enter; wait 600ms");
  const music = get("sound.musicOn");
  s.run("tap 233 370; wait 200ms");
  expect(get("sound.musicOn")).toBe(!music);
  s.run("tap 233 331; wait 200ms");
  expect(get("mReminding")).toBe(true);
  s.run("tap 233 233; wait 200ms");
  expect(get("mReminding")).toBe(false);

  const g = play();
  const lift = g.key("back");
  g.wait(60);
  lift();
  const finger = g.finger([233, 214]);
  g.wait(60);
  expect(g.get("paused")).toBe(true);
  finger.lift();
  g.wait(60);
  expect(g.get("paused")).toBe(false);
});

test("a finger that was shooting when the game was paused doesn't pick a row as it lifts", () => {
  const g = play(), finger = g.finger([233, 214]);
  g.wait(60);
  const lift = g.key("back");
  g.wait(60);
  lift();
  finger.lift();
  g.wait(60);
  expect(g.get("paused")).toBe(true);
});

test("a rocket with nothing to chase flies the way he was told to point it", () => {
  const HOMING = 5;
  for (const [spot, across, up] of [[[134, 40], 0, 1], [[330, 40], 1, 1], [[430, 250], 1, 0]] as const) {
    const g = play();
    g.call("world.hero.arm", "4, 10");
    const finger = g.finger([...spot]);
    g.wait(60);
    finger.lift();
    g.wait(240);
    const kinds = g.get("world.shots.mKind") as any, at = (kinds.a ?? kinds).map(Number).indexOf(HOMING);
    expect(at).toBeGreaterThanOrEqual(0);
    const [vx, vy] = g.speeds()[at]!;
    expect(vx > 100).toBe(across > 0);
    expect(-vy > 100).toBe(up > 0);
  }
});

test("a rocket fired under a ledge or beside a crate doesn't go off in his face", () => {
  const HOMING = 5, UNDER_A_LEDGE = [960, 1000, 1040, 1680, 1720];
  for (const x of UNDER_A_LEDGE) {
    const g = play();
    g.set("world.camX", x - 150);
    g.set("world.hero.x", x * RISE_PER_PX);
    g.call("world.hero.arm", "4, 10");
    const finger = g.finger([430, 233]);
    g.wait(60);
    finger.lift();
    g.wait(300);
    const kinds = g.get("world.shots.mKind") as any;
    expect((kinds.a ?? kinds).slice(0, Number(g.get("world.shots.count"))).map(Number)).toContain(HOMING);
  }
});

test("being knocked out isn't drawn as an explosion", () => {
  const g = play();
  g.set("world.hero.hp", 1);
  g.set("world.hero.mSafeMs", 0);
  const booms = Number(g.get("world.fx.mBooms"));
  g.call("world.hero.hurt", "");
  g.wait(60);
  expect(Number(g.get("world.hero.lives"))).toBe(2);
  expect(Number(g.get("world.fx.mBooms"))).toBeLessThanOrEqual(booms);
});
