import { dirname, join } from "node:path";
import { realpathSync } from "node:fs";

const linked = Bun.which("mj");
const MJ = process.env.MJ ?? (linked && join(dirname(realpathSync(linked)), ".."));
if (!MJ) throw new Error("Set MJ to a monkeyjump checkout, or run `bun link` in one.");
const { buildAsync } = await import(join(MJ, "src/build/build.ts"));
export const { Session } = await import(join(MJ, "src/session.ts"));
export const { callPath, resolvePath, setPath } = await import(join(MJ, "src/sim/debug.ts"));

export const GAME = join(import.meta.dir, "..");

export async function build(): Promise<string> {
  const built = await buildAsync(GAME, {});
  if (!built.ok) throw new Error(built.raw);
  return built.prg;
}
