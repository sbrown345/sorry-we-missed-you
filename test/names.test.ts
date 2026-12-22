import { beforeAll, expect, test } from "bun:test";
import { build, callPath, resolvePath, Session, setPath } from "./game.ts";

const ENTRY = 7, SCORES = 8;
const TOTAL = 41234;

let prg = "";

beforeAll(async () => {
  prg = await build();
}, 120_000);

const get = (s: InstanceType<typeof Session>, path: string) => Number(resolvePath(s.sim, `view.flow.${path}`));
const asking = (s: InstanceType<typeof Session>) => s.sim.views.at(-1)?.view.nat?.textPicker === true;
const offered = (s: InstanceType<typeof Session>) => s.sim.views.at(-1)?.view.nat?.initial;

function atEntry(storage = {}) {
  const s = new Session(prg, { logFile: false, storage }).start();
  s.run("wait 4s");
  setPath(s.sim, "view.flow.mTotal", String(TOTAL));
  callPath(s.sim, "view.flow.showEntry", "");
  s.run("wait 300ms");
  expect(asking(s)).toBe(true);
  return s;
}

function savedNames(s: InstanceType<typeof Session>) {
  const state = s.sim.storage.get("scores") as { a?: unknown[] } | undefined;
  return ((state?.a ?? state ?? []) as { a?: unknown[] }[]).map((row) => String((row.a ?? row as unknown as unknown[])[0]));
}

function signedAs(typed: string) {
  const s = atEntry();
  s.run(`type ${typed}; wait 300ms`);
  expect(s.sim.crash).toBeNull();
  return { s, names: savedNames(s) };
}

test("the watch's keyboard opens, and what is typed goes in the table", () => {
  const { s, names } = signedAs("dash");
  expect(get(s, "screen")).toBe(SCORES);
  expect(names[2]).toBe("DASH");
  expect(names.length).toBe(8);
  callPath(s.sim, "view.flow.showEntry", "");
  s.run("wait 300ms");
  expect(offered(s)).toBe("DASH");
}, 30_000);

test("a name keeps only what the lettering can draw, and fits its row", () => {
  expect(signedAs("  al  b! ").names[2]).toBe("AL B!");
  expect(signedAs("wwwwwwwwwwww").names[2]).toBe("WWWWWWW");
  expect(signedAs("abcdef ghi").names[2]).toBe("ABCDEF");
  expect(signedAs("zoë_#1").names[2]).toBe("ZO1");
}, 60_000);

test("a name with nothing to draw, or BACK, leaves the initials to set with the buttons", () => {
  for (const leave of ["type 日本", "press back"]) {
    const s = atEntry();
    s.run(`${leave}; wait 300ms`);
    expect(asking(s)).toBe(false);
    expect(get(s, "screen")).toBe(ENTRY);
    s.run("press down; wait 100ms; press enter; wait 100ms; press enter; wait 100ms; press enter; wait 300ms");
    expect(get(s, "screen")).toBe(SCORES);
    expect(savedNames(s)[2]).toHaveLength(3);
  }
}, 60_000);

test("a tap on the initials opens the keyboard again, once", () => {
  const s = atEntry();
  s.run("press back; wait 300ms; tap 233 230; wait 300ms");
  expect(asking(s)).toBe(true);
  expect(s.sim.views.length).toBe(2);
}, 30_000);
