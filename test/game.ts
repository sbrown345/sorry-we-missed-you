import { dirname, join, resolve } from "node:path";
import { realpathSync } from "node:fs";

const linked = Bun.which("mj");
const checkout = process.env.MJ ?? (linked && join(dirname(realpathSync(linked)), ".."));
if (!checkout) throw new Error("Set MJ to a monkeyjump checkout, or run `bun link` in one.");
const MJ = resolve(checkout);
const { buildAsync } = await import(join(MJ, "src/build/build.ts"));
export const { Session } = await import(join(MJ, "src/session.ts"));
export const { callPath, resolvePath, setPath } = await import(join(MJ, "src/sim/debug.ts"));

export const GAME = join(import.meta.dir, "..");

export async function build(options = {}): Promise<string> {
  const built = await buildAsync(GAME, options);
  if (!built.ok) throw new Error(built.raw);
  return built.prg;
}
