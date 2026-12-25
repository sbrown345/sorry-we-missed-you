import { readFileSync } from "node:fs";
import { join } from "node:path";
import { readPng, type Image } from "./png.ts";

export const GAME = join(import.meta.dir, "..", "..");
export const FULL = join(GAME, "resources");

/** Game pixels to fenix 7X pixels, as Screen.mc does it: v * MUL >> SHIFT. */
export const MUL = 154, SHIFT = 8;
export const px = (v: number) => (v * MUL) >> SHIFT;
export const SCALE = (1 << SHIFT) / MUL;

const baked = readFileSync(join(GAME, "source/Baked.mc"), "utf8");
export const SHADE: number[][] = JSON.parse(/function shade\(\).*?return (\[\[.*?\]\]) as/s.exec(baked)![1]!);
export const FRONT = 0, RIGHT = 1, BELOW = 3, LEFT = 5, ABOVE = 7;

/** A light by its direction, as bake.py numbers them, and its strength up to 256. Night is strength 0. */
export interface Light { from: number; power: number }
export const NIGHT: Light = { from: 0, power: 0 };

interface Book { night: number[]; fire: number[]; rows?: number[][] }
export const readBook = (name: string): Book => JSON.parse(readFileSync(join(FULL, "books", `${name}.json`), "utf8"));
export const readPicture = (name: string) => readPng(join(FULL, "drawables", `${name}.png`));

/** What each of a book's materials looks like under each light: [light * 3 + channel] per material. */
export function lit(book: Book, lights: Light[]): Float32Array[] {
  return book.night.map((night, k) => {
    const out = new Float32Array(lights.length * 3), fire = book.fire[k]!;
    if (k === 0) return out;
    lights.forEach(({ from, power }, l) => {
      const s = (SHADE[from]![fire >> 24]! * power) / 65536;
      for (let c = 0; c < 3; c++) out[l * 3 + c] = Math.min(255, ((night >> (16 - c * 8)) & 255) + ((fire >> (16 - c * 8)) & 255) * s);
    });
    return out;
  });
}

/** The material numbers an index picture stands for, which bake.py's INDEX_COLOURS spells. */
export function indices(picture: Image): Uint8Array {
  return Uint8Array.from({ length: picture.w * picture.h }, (_, i) => ((picture.rgba[i * 4]! >> 5) << 5) | ((picture.rgba[i * 4 + 1]! >> 5) << 2) | (picture.rgba[i * 4 + 2]! >> 6));
}

/** Colours under every light at fenix 7X size. solid is 0 where nothing is. x and y are from the anchor. */
export interface Plate { w: number; h: number; x: number; y: number; solid: Uint8Array; colours: Float32Array }

/** Area-averages a picture whose top left is at left, top from its anchor, in game pixels. */
export function shrink(w: number, h: number, left: number, top: number, channels: number, at: (x: number, y: number) => Float32Array | undefined, cover = 0.45, crisp = 0.6): Plate {
  const x0 = Math.floor(left / SCALE), y0 = Math.floor(top / SCALE);
  const W = Math.ceil((left + w) / SCALE) - x0, H = Math.ceil((top + h) / SCALE) - y0;
  const solid = new Uint8Array(W * H), colours = new Float32Array(W * H * channels);
  for (let y = 0; y < H; y++) {
    const from = (y + y0) * SCALE - top, to = from + SCALE;
    for (let x = 0; x < W; x++) {
      const a = (x + x0) * SCALE - left, b = a + SCALE, into = (y * W + x) * channels;
      let weight = 0;
      for (let v = Math.max(0, Math.floor(from)); v < Math.min(h, to); v++) {
        const tall = Math.min(v + 1, to) - Math.max(v, from);
        for (let u = Math.max(0, Math.floor(a)); u < Math.min(w, b); u++) {
          const pixel = at(u, v);
          if (!pixel) continue;
          const part = tall * (Math.min(u + 1, b) - Math.max(u, a));
          weight += part;
          for (let c = 0; c < channels; c++) colours[into + c]! += pixel[c]! * part;
        }
      }
      if (weight < cover * SCALE * SCALE) continue;
      solid[y * W + x] = 1;
      for (let c = 0; c < channels; c++) colours[into + c]! /= weight;
    }
  }
  const sharp = colours.slice();
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      if (!solid[y * W + x]) continue;
      const beside = [[-1, 0], [1, 0], [0, -1], [0, 1]].map(([dx, dy]) => [x + dx!, y + dy!] as const).filter(([u, v]) => u >= 0 && v >= 0 && u < W && v < H && solid[v * W + u]);
      if (!beside.length) continue;
      for (let c = 0; c < channels; c++) {
        const i = (y * W + x) * channels + c, mean = beside.reduce((sum, [u, v]) => sum + colours[(v * W + u) * channels + c]!, 0) / beside.length;
        sharp[i] = Math.max(0, Math.min(255, colours[i]! + crisp * (colours[i]! - mean)));
      }
    }
  }
  return { w: W, h: H, x: x0, y: y0, solid, colours: sharp };
}

/** Cuts the empty edges off. */
export function trim(p: Plate): Plate {
  const channels = p.colours.length / (p.w * p.h);
  let x0 = p.w, x1 = 0, y0 = p.h, y1 = 0;
  p.solid.forEach((v, i) => {
    if (!v) return;
    const x = i % p.w, y = Math.floor(i / p.w);
    x0 = Math.min(x0, x); x1 = Math.max(x1, x + 1); y0 = Math.min(y0, y); y1 = Math.max(y1, y + 1);
  });
  if (x1 === 0) return { w: 0, h: 0, x: 0, y: 0, solid: new Uint8Array(), colours: new Float32Array() };
  const w = x1 - x0, h = y1 - y0, solid = new Uint8Array(w * h), colours = new Float32Array(w * h * channels);
  for (let y = 0; y < h; y++) {
    const from = (y + y0) * p.w + x0;
    solid.set(p.solid.subarray(from, from + w), y * w);
    colours.set(p.colours.subarray(from * channels, (from + w) * channels), y * w * channels);
  }
  return { w, h, x: p.x + x0, y: p.y + y0, solid, colours };
}
