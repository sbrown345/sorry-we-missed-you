import { beforeAll, expect, test } from "bun:test";
import { build, resolvePath, Session } from "./game.ts";

let prg = "";

beforeAll(async () => {
  prg = await build();
}, 120_000);

test("the soldiers spill packing peanuts through a whole demo", () => {
  const s = new Session(prg, { logFile: false }).start();
  s.run("wait 6s; press down; until view.flow.screen == 5 20s");
  let spilt = 0;
  for (let t = 0; t < 150; t++) {
    s.run("wait 200ms");
    expect(s.sim.crash).toBeNull();
    spilt = Math.max(spilt, Number(resolvePath(s.sim, "view.flow.world.fx.mStuffing")));
  }
  expect(resolvePath(s.sim, "view.flow.world.kills")).toBeGreaterThan(5);
  expect(spilt).toBeGreaterThan(5);
});
