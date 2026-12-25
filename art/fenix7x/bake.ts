/**
 * Makes the fenix 7X's art in resources-fenix7x/ from the finished fenix 9 Pro art in resources/.
 *
 *   bun art/fenix7x/bake.ts [set ...]      every set without one: sprites letters glow alpha level title
 *
 * The 7X has 64 colours and 1 MB for pictures. So each picture here holds 4-bit numbers of 15 materials, and comes with
 * a finished list of colours for each light instead of the 9 Pro's codebook. Previews go to out/fenix7x/preview.
 */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { blank, readPng, writePng, zoomed, type Image } from "./png.ts";
import { bayer, materials, MATERIALS, palette, snap } from "./quantise.ts";
import { ABOVE, FRONT, FULL, GAME, indices, LEFT, lit, NIGHT, px, readBook, readPicture, RIGHT, SCALE, shrink, trim, BELOW, type Light, type Plate } from "./source.ts";

const OUT = join(GAME, "resources-fenix7x"), PREVIEW = join(GAME, "out/fenix7x/preview");
for (const dir of ["drawables", "books", "levels"]) mkdirSync(join(OUT, dir), { recursive: true });
mkdirSync(PREVIEW, { recursive: true });

/** Rows of a buffer are padded to 64 bytes, which is 128 pixels at 4 bits. */
const PAGE = 128;
const SCREEN = 280;
/** What a stored number looks like in the PNG. The jungle's palette lists the same 16. */
const CODE = Array.from({ length: 16 }, (_, i) => [(i >> 2) * 85, (i & 3) * 85, 0]);

const saveJson = (path: string, value: unknown) => writeFileSync(join(OUT, path), JSON.stringify(value));

function saveCodes(name: string, w: number, h: number, codes: Uint8Array): void {
  const out = blank(w, h);
  codes.forEach((code, i) => out.rgba.set([...CODE[code]!, 255], i * 4));
  writePng(join(OUT, "drawables", `${name}.png`), out);
}

/** Dark colours are lifted, because the screen has nothing between black and a third of full brightness. */
function tone(p: Plate, lift: number, vivid: number): Plate {
  for (let i = 0; i < p.colours.length; i += 3) {
    const [r, g, b] = p.colours.subarray(i, i + 3) as unknown as [number, number, number];
    const grey = r * 0.3 + g * 0.59 + b * 0.11;
    [r, g, b].forEach((v, c) => (p.colours[i + c] = 255 * Math.min(1, Math.max(0, grey + (v - grey) * vivid) / 255) ** lift));
  }
  return p;
}

interface Drawn { w: number; h: number; x: number; y: number; codes: Uint8Array }

/** Puts pictures on pages 128 wide and up to 128 tall. Returns [page, x, y, width, height, from the anchor x, y] for each. */
function pack(name: string, items: Drawn[], palettes: number[][], tall = PAGE): { rows: number[][]; kb: number } {
  const pages: { shelves: { y: number; h: number; x: number }[]; used: number }[] = [];
  const spots: number[][] = [];
  for (const i of items.map((_, i) => i).sort((a, b) => items[b]!.h - items[a]!.h)) {
    const { w, h, x, y } = items[i]!;
    if (!w) { spots[i] = [0, 0, 0, 0, 0, 0, 0]; continue; }
    if (w > PAGE || h > tall) throw new Error(`${name} ${i} is ${w}x${h}`);
    let put: number[] | undefined;
    for (let p = 0; !put; p++) {
      const page = (pages[p] ??= { shelves: [], used: 0 });
      const shelf = page.shelves.find((s) => s.h >= h && s.x + w <= PAGE);
      if (shelf) {
        put = [p, shelf.x, shelf.y];
        shelf.x += w;
      } else if (page.used + h <= tall) {
        put = [p, 0, page.used];
        page.shelves.push({ y: page.used, h, x: w });
        page.used += h;
      }
    }
    spots[i] = [...put, w, h, x, y];
  }
  const heights = pages.map((p) => p.used), codes = new Uint8Array(PAGE * heights.reduce((a, b) => a + b, 0));
  const tops = heights.map((_, i) => heights.slice(0, i).reduce((a, b) => a + b, 0));
  items.forEach((item, i) => {
    const [page, x, y] = spots[i]!;
    for (let v = 0; v < item.h; v++) codes.set(item.codes.subarray(v * item.w, (v + 1) * item.w), (tops[page!]! + y! + v) * PAGE + x!);
  });
  saveCodes(name, PAGE, codes.length / PAGE, codes);
  saveJson(`books/${name}.json`, { pages: heights, rows: spots, palettes });
  const kb = (codes.length / 2 + pages.length * 200) / 1024;
  previewSheet(name, PAGE, codes, palettes);
  return { rows: spots, kb };
}

function painted(w: number, codes: Uint8Array, colours: number[], back = [40, 44, 60]): Image {
  const out = blank(w, codes.length / w);
  codes.forEach((code, i) => {
    const v = colours[code]!;
    out.rgba.set(code ? [snap((v >> 16) & 255), snap((v >> 8) & 255), snap(v & 255), 255] : [...back, 255], i * 4);
  });
  return out;
}

function beside(images: Image[]): Image {
  const out = blank(images.reduce((a, i) => a + i.w + 2, 0), Math.max(...images.map((i) => i.h)));
  let x = 0;
  for (const image of images) {
    for (let y = 0; y < image.h; y++) out.rgba.set(image.rgba.subarray(y * image.w * 4, (y + 1) * image.w * 4), (y * out.w + x) * 4);
    x += image.w + 2;
  }
  return out;
}

function previewSheet(name: string, w: number, codes: Uint8Array, palettes: number[][]): void {
  writePng(join(PREVIEW, `${name}.png`), zoomed(beside(palettes.slice(0, 4).map((p) => painted(w, codes, p))), 2));
}

/** The frames of one of the 9 Pro's sheets, small, with its colours under each light. */
function frames(name: string, lights: Light[], lift: number, vivid: number, keep: (frame: number) => boolean): Plate[] {
  const book = readBook(name.toLowerCase()), sheet = readPicture(name), at = indices(sheet), looks = lit(book, lights);
  return book.rows!.map(([sx, sy, w, h, ox, oy], i) => {
    if (!keep(i)) return trim({ w: 0, h: 0, x: 0, y: 0, solid: new Uint8Array(), colours: new Float32Array() });
    return tone(trim(shrink(w!, h!, ox!, oy!, lights.length * 3, (x, y) => {
      const k = at[(sy! + y) * sheet.w + sx! + x]!;
      return k ? looks[k] : undefined;
    })), lift, vivid);
  });
}

interface Figure { lights: Light[]; weights: number[]; white?: boolean; dither?: number; lift?: number; vivid?: number; keep?: (frame: number) => boolean; tall?: number }

const CREW: Light[] = [NIGHT, { from: FRONT, power: 110 }, { from: LEFT, power: 256 }, { from: RIGHT, power: 256 }];
const SOLO: Light[] = [NIGHT, ...[LEFT, RIGHT, FRONT].flatMap((from) => [{ from, power: 128 }, { from, power: 256 }])];
const SMOKE: Light[] = [NIGHT, { from: BELOW, power: 256 }, { from: LEFT, power: 200 }, { from: RIGHT, power: 200 }];
const crew = (white: boolean): Figure => ({ lights: CREW, weights: [3, 1, 1, 1], white });

const FIGURES: Record<string, Figure> = {
  Hero: { lights: SOLO, weights: [3, 0, 1, 0, 1, 0, 1] },
  Soldier: crew(false), Trooper: crew(true), Shield: crew(true), Dog: crew(false), Gunquad: crew(true), Quad: crew(false), Courier: crew(false),
  // No seagull and no monkey on the train.
  Gags: { ...crew(false), keep: (i) => i !== 7 && i !== 12 },
  Props: crew(false),
  Items: { lights: [NIGHT], weights: [1], white: true },
  Smoke: { lights: SMOKE, weights: [2, 1, 1, 1], dither: 0.7 },
  Boom: { lights: [NIGHT], weights: [1], dither: 0.5, lift: 1, vivid: 1.1 },
  Hexa: { lights: SOLO, weights: [3, 0, 1, 0, 1, 0, 1] },
};

function sprites(): void {
  let total = 0;
  for (const [name, f] of Object.entries(FIGURES)) {
    const plates = frames(name, f.lights, f.lift ?? 0.85, f.vivid ?? 1.15, f.keep ?? (() => true)), wide = f.lights.length * 3;
    const size = plates.reduce((a, p) => a + p.solid.reduce((x, y) => x + y, 0), 0);
    const colours = new Float32Array(size * wide), nudge = new Float32Array(size);
    let n = 0;
    for (const p of plates) {
      p.solid.forEach((v, i) => {
        if (!v) return;
        colours.set(p.colours.subarray(i * wide, (i + 1) * wide), n * wide);
        nudge[n++] = bayer(i % p.w, Math.floor(i / p.w)) * 85 * (f.dither ?? 0.35);
      });
    }
    const fit = materials(colours, f.lights.length, nudge, f.weights);
    n = 0;
    const drawn = plates.map((p) => ({ w: p.w, h: p.h, x: p.x, y: p.y, codes: p.solid.map((v) => (v ? fit.labels[n++]! + 1 : 0)) }));
    const palettes = fit.means.map(palette);
    if (f.white) palettes.push(palette(Array.from({ length: MATERIALS }, () => [255, 255, 255])));
    const { kb } = pack(name, drawn, palettes, f.tall);
    total += kb * (f.lights === SOLO ? 1 : palettes.length);
    console.log(`${name}: ${kb.toFixed(1)} KB, ${palettes.length} lights`);
  }
  console.log(`sprites with every light: ${total.toFixed(0)} KB`);
}

// ---- Lettering ----

const text = (file: string) => new Map(readFileSync(join(GAME, "art", file), "utf8").trim().split("\n\n").map((block) => {
  const [name, ...lines] = block.split("\n");
  return [name!, lines.map((line) => [...line].map((c) => c === "#"))];
}));

type Mask = boolean[][];

function twice(m: Mask): Mask {
  const at = (y: number, x: number) => m[y]?.[x] ?? false;
  return m.flatMap((row, y) => {
    const top: boolean[] = [], foot: boolean[] = [];
    row.forEach((mid, x) => {
      const up = at(y - 1, x), down = at(y + 1, x), left = at(y, x - 1), right = at(y, x + 1);
      top.push(left === up && left !== down && up !== right ? up : mid, up === right && up !== left && right !== down ? right : mid);
      foot.push(down === left && down !== right && left !== up ? left : mid, right === down && right !== up && down !== left ? down : mid);
    });
    return [top, foot];
  });
}

const INK = 1, LED = 2, BLUE = 3, PAPER = 4, LABEL = 5, DARK = 6, BOX = 7, BOX_LIT = 8, BOX_SHADE = 9, LOST = 10, LOST_LIT = 11;
const LETTER_COLOURS = [[0, 0, 0], [85, 255, 255], [0, 85, 255], [255, 255, 255], [0, 85, 170], [0, 0, 85], [170, 85, 0], [255, 170, 85], [85, 0, 0], [0, 85, 85], [85, 85, 85], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]];

function canvas(w: number, h: number) {
  const codes = new Uint8Array(w * h);
  return { w, h, x: 0, y: 0, codes, set: (x: number, y: number, code: number) => { if (x >= 0 && y >= 0 && x < w && y < h) codes[y * w + x] = code; } };
}

/** A black outline with a shadow, and for the blue letters a darker foot. */
function scanner(m: Mask, colour: number): Drawn {
  const h = m.length, w = Math.max(...m.map((r) => r.length)), out = canvas(w + 3, h + 3);
  const each = (put: (x: number, y: number) => void) => m.forEach((row, y) => row.forEach((on, x) => on && put(x + 1, y + 1)));
  for (const d of [1, 0]) each((x, y) => { for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) out.set(x + u + d, y + v + d, INK); });
  if (colour === LED) each((x, y) => out.set(x, y + 1, BLUE));
  each((x, y) => out.set(x, y, colour));
  return out;
}

/** A letter on a dispatch label, with a bar code along its foot. */
function label(m: Mask, code: number): Drawn {
  const h = m.length, w = Math.max(...m.map((r) => r.length)), out = canvas(w + 5, h + 8);
  for (let y = 0; y < out.h; y++) {
    const lean = y < 10 ? 2 : y < 20 ? 1 : 0;
    for (let x = 0; x < w + 3; x++) {
      const line = y === 1 || y === h + 5;
      out.set(x + lean, y, y === 0 || y === h + 7 ? INK : line ? BLUE : y === h + 6 ? (x % 3 <= ((code >> (Math.floor(x / 3) % 7)) & 1) ? LED : INK) : LABEL);
    }
  }
  const lean = (y: number) => (y < 10 ? 2 : y < 20 ? 1 : 0);
  m.forEach((row, y) => row.forEach((on, x) => on && out.set(x + 2 + lean(y + 4), y + 4, INK)));
  m.forEach((row, y) => row.forEach((on, x) => on && out.set(x + 1 + lean(y + 3), y + 3, PAPER)));
  return out;
}

const PARCEL = [".ooooooo", "oLLbbLdo", "oMMbbMdo", "oMMMMMdo", "oMMwwMdo", "oMMwwMo.", "oooooo.."];

function letters(): void {
  const art = text("lettering.txt"), icons = text("icons.txt");
  const baked = readFileSync(join(GAME, "source/Baked.mc"), "utf8");
  const list = (name: string) => [...new RegExp(`const ${name} = "(.*)"`).exec(baked)![1]!];
  const small = list("CHARACTERS"), big = list("BIG_CHARACTERS");
  const parcel = (key: Record<string, number>) => {
    const out = canvas(8, 7);
    PARCEL.forEach((row, y) => [...row].forEach((c, x) => out.set(x, y, key[c] ?? 0)));
    return out;
  };
  const drawn = [
    ...big.map((c) => label(twice(art.get(c)!), c.charCodeAt(0))),
    ...[LED, PAPER].flatMap((colour) => small.map((c) => scanner(art.get(c)!, colour))),
    parcel({ o: DARK, L: LOST_LIT, M: LOST, d: DARK, b: LOST_LIT, w: LOST }), parcel({ o: INK, L: BOX_LIT, M: BOX, d: BOX_SHADE, b: BLUE, w: PAPER }),
    ...[LED, PAPER].flatMap((colour) => [...icons.values()].map((icon) => scanner(icon, colour)))];
  console.log(`Letters: ${pack("Letters", drawn, [palette(LETTER_COLOURS)], PAGE).kb.toFixed(1)} KB`);
}

// ---- Light, drawn by adding ----

function glow(): void {
  const store = (name: string, w: number, h: number, colour: (x: number, y: number) => number[], strength = 1) => {
    const out = blank(w, h);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) out.rgba.set([...colour(x, y).map((v) => (v < 2 ? 0 : snap(v * 255 / 255 + bayer(x, y) * 85 * strength))), 255], (y * w + x) * 4);
    }
    writePng(join(OUT, "drawables", `${name}.png`), out);
    writePng(join(PREVIEW, `${name}.png`), zoomed(out, 3));
  };
  // The widths are whole rows of 64 bytes where they can be.
  for (const [i, [size, power, core]] of ([[128, 0.8, 1.5], [112, 0.62, 1.5], [96, 0.5, 1.5], [64, 0.45, 1.4], [42, 0.6, 1.4]] as const).entries()) {
    store(`Glow${i}`, size, size, (x, y) => {
      const r = Math.hypot(x - size / 2 + 0.5, y - size / 2 + 0.5) / (size / 2), fall = Math.max(0, 1 - r) ** core * power * 255;
      return [fall, fall * (i === 4 ? 0.76 : 0.52), fall * (i === 4 ? 0.35 : 0.12)];
    });
  }
  for (const name of ["Tracer", "TracerUp", "Orb", "Muzzle"]) {
    const from = readPicture(name);
    const p = shrink(from.w, from.h, 0, 0, 3, (x, y) => Float32Array.from(from.rgba.subarray((y * from.w + x) * 4, (y * from.w + x) * 4 + 3)), 0.2, 0.3);
    store(name, p.w, p.h, (x, y) => [0, 1, 2].map((c) => p.colours[(y * p.w + x) * 3 + c]!), 0.3);
  }
}

// ---- Pictures with see-through edges ----

function alpha(): void {
  const strip = (name: string, cells: { w: number; h: number; left: number; top: number; at: (x: number, y: number) => number[] }[], size?: number) => {
    const plates = cells.map(({ w, h, left, top, at }) => shrink(w, h, left, top, 4, (x, y) => Float32Array.from(at(x, y)), 0.01, name === "Shadow" ? 0 : 0.5));
    const wide = plates.map((p) => size ?? p.w), tall = size ?? Math.max(...plates.map((p) => p.h));
    const out = blank(wide.reduce((a, b) => a + b, 0), tall), rows: number[][] = [];
    let x0 = 0;
    plates.forEach((p, i) => {
      const dx = size ? (size - p.w) >> 1 : 0, dy = size ? (size - p.h) >> 1 : 0;
      for (let y = 0; y < p.h; y++) {
        for (let x = 0; x < p.w; x++) {
          const [r, g, b, a] = p.colours.subarray((y * p.w + x) * 4, (y * p.w + x) * 4 + 4) as unknown as number[];
          const hard = name !== "Shadow", see = hard ? (a! > 115 ? 255 : 0) : snap(a! + bayer(x, y) * 85);
          if (see && p.solid[y * p.w + x]) {
            const solid = Math.max(a!, 1) / 255, nudge = bayer(x, y) * 30;
            out.rgba.set([...[r!, g!, b!].map((v) => (hard ? snap(255 * Math.min(1, v / solid / 255) ** 0.85 + nudge) : 0)), see], ((y + dy) * out.w + x0 + x + dx) * 4);
          }
        }
      }
      rows.push([x0, 0, wide[i]!, p.h, p.x, p.y]);
      x0 += wide[i]!;
    });
    writePng(join(OUT, "drawables", `${name}.png`), out);
    const back = blank(out.w, out.h);
    back.rgba.forEach((_, i) => (back.rgba[i] = i % 4 === 3 ? 255 : (out.rgba[i]! * out.rgba[i - (i % 4) + 3]!) / 255 + 90 * (1 - out.rgba[i - (i % 4) + 3]! / 255)));
    writePng(join(PREVIEW, `${name}.png`), zoomed(back, 4));
    return rows;
  };
  const cut = (picture: Image, x0: number) => (x: number, y: number) => {
    const at = (y * picture.w + x0 + x) * 4, a = picture.rgba[at + 3]! / 255;
    return [picture.rgba[at]! * a, picture.rgba[at + 1]! * a, picture.rgba[at + 2]! * a, a * 255];
  };
  for (const [name, each, size] of [["Gibs", 26, 16], ["Stuffing", 16, 10]] as const) {
    const from = readPicture(name);
    strip(name, Array.from({ length: from.w / each }, (_, i) => ({ w: each, h: each, left: 0, top: 0, at: cut(from, i * each) })), size);
  }
  const shadow = readPicture("Shadow");
  saveJson("books/Shadow.json", { rows: strip("Shadow", readBook("shadow").rows!.map(([x, , w, h, ox, oy]) => ({ w: w!, h: h!, left: ox!, top: oy!, at: cut(shadow, x!) }))) });
}

// ---- The level ----

export const CELL_W = 188, CELL_H = 152;
const FADE_X = 14, FADE_Y = 10, SHEET_CELLS = 4;
/** 0 is night, then each strength of each direction, as Stage.mc numbers them. */
const LEVEL_POWERS = [85, 170, 255];
const LEVEL_LIGHTS: Light[] = [NIGHT, ...Array.from({ length: 9 }, (_, from) => LEVEL_POWERS.map((power) => ({ from, power }))).flat()];

function level(): void {
  const train = JSON.parse(readFileSync(join(FULL, "levels/train.json"), "utf8"));
  const [width, height, , , split] = train.size as number[];
  // The whole level again from its pieces, as material numbers with the half's in the ninth bit.
  const whole = new Uint16Array(width! * height!);
  const looks = [0, 1].map((half) => lit(readBook(`train${half}`), LEVEL_LIGHTS));
  const sheets = [0, 1].map((half) => { const p = readPicture(`Train${half}`); return { w: p.w, at: indices(p) }; });
  (train.chunks as number[][]).forEach(([sx, sy, w, h, x0, y0], i) => {
    const half = i < split! ? 0 : 1, sheet = sheets[half]!;
    for (let y = 0; y < h!; y++) {
      for (let x = 0; x < w!; x++) {
        const k = sheet.at[(sy! + y) * sheet.w + sx! + x]!;
        if (k) whole[(y0! + y) * width! + x0! + x] = (half << 8) | k;
      }
    }
  });

  const columns = Math.round(width! / CELL_W - 0.16), rows = Math.round(height! / CELL_H - 0.16), W = px(width!), H = SCREEN;
  const edge = (i: number, n: number, step: number, end: number) => (i === n ? end : px(i * step));
  const cells = new Array<number>(columns * rows).fill(-1), opaque = new Array<number>(columns * rows).fill(0);
  const chunks: number[][] = [], pieces: Drawn[] = [], palettes: number[][][] = [];
  const show = [NIGHT, { from: LEFT, power: 255 }].map(() => blank(W, H));
  const channels = LEVEL_LIGHTS.length * 3;
  const weights = LEVEL_LIGHTS.map(({ from, power }) => (power === 0 ? 4 : power === 255 && [FRONT, RIGHT, BELOW, LEFT, ABOVE].includes(from) ? 0.6 : 0));
  for (let row = 0; row < rows; row++) {
    for (let col = 0; col < columns; col++) {
      const x0 = edge(col, columns, CELL_W, W), x1 = edge(col + 1, columns, CELL_W, W), y0 = edge(row, rows, CELL_H, H), y1 = edge(row + 1, rows, CELL_H, H);
      const left = Math.max(0, x0 - FADE_X / 2), right = col + 1 < columns ? x1 + FADE_X / 2 : W, top = Math.max(0, y0 - FADE_Y / 2), foot = row + 1 < rows ? y1 + FADE_Y / 2 : H;
      const at = (x: number, y: number) => {
        const k = whole[y * width! + x];
        return k ? looks[k >> 8]![k & 255] : undefined;
      };
      const gx = Math.floor((left - 2) * SCALE), gy = Math.floor((top - 2) * SCALE), gw = Math.ceil((right + 2) * SCALE) - gx, gh = Math.ceil((foot + 2) * SCALE) - gy;
      const wide = tone(shrink(gw, gh, gx, gy, channels, (x, y) => (x + gx < 0 || y + gy < 0 || x + gx >= width! || y + gy >= height! ? undefined : at(x + gx, y + gy)), 0.5, 0.7), 0.88, 1.25);
      const w = right - left, h = foot - top, solid = new Uint8Array(w * h), colours = new Float32Array(w * h * channels);
      let full = true;
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const X = x + left, Y = y + top, from = (Y - wide.y) * wide.w + X - wide.x;
          if (!wide.solid[from]) {
            if (X >= x0 && X < x1 && Y >= y0 && Y < y1) full = false;
            continue;
          }
          const limit = bayer(X, Y) + 0.5;
          if (left > 0 && (x + 0.5) / FADE_X < limit || top > 0 && (y + 0.5) / FADE_Y < limit) continue;
          solid[y * w + x] = 1;
          colours.set(wide.colours.subarray(from * channels, (from + 1) * channels), (y * w + x) * channels);
        }
      }
      const cut = trim({ w, h, x: left, y: top, solid, colours });
      if (!cut.w) continue;
      const n = cut.solid.reduce((a, b) => a + b, 0), all = new Float32Array(n * channels), nudge = new Float32Array(n);
      let k = 0;
      cut.solid.forEach((v, i) => {
        if (!v) return;
        all.set(cut.colours.subarray(i * channels, (i + 1) * channels), k * channels);
        nudge[k++] = bayer(cut.x + (i % cut.w), cut.y + Math.floor(i / cut.w)) * 85 * 0.42;
      });
      const fit = materials(all, LEVEL_LIGHTS.length, nudge, weights);
      k = 0;
      const codes = cut.solid.map((v) => (v ? fit.labels[k++]! + 1 : 0));
      const colour = fit.means.map(palette);
      [colour[0]!, colour[1 + LEFT * 3 + 2]!].forEach((p, s) => {
        const seen = painted(cut.w, codes, p);
        codes.forEach((code, i) => code && show[s]!.rgba.set(seen.rgba.subarray(i * 4, i * 4 + 4), ((cut.y + Math.floor(i / cut.w)) * W + cut.x + (i % cut.w)) * 4));
      });
      cells[row * columns + col] = pieces.length;
      opaque[row * columns + col] = full ? 1 : 0;
      pieces.push({ ...cut, codes });
      palettes.push(colour);
    }
  }
  let kb = 0;
  const count = Math.ceil(pieces.length / SHEET_CELLS);
  for (let s = 0; s < count; s++) {
    const some = pieces.slice(s * SHEET_CELLS, (s + 1) * SHEET_CELLS), tall = Math.max(...some.map((p) => p.h)), codes = new Uint8Array(PAGE * SHEET_CELLS * tall);
    some.forEach((p, i) => {
      if (p.w > PAGE) throw new Error(`a piece of the level is ${p.w} wide`);
      for (let y = 0; y < p.h; y++) codes.set(p.codes.subarray(y * p.w, (y + 1) * p.w), y * PAGE * SHEET_CELLS + i * PAGE);
      chunks.push([s, i * PAGE, 0, p.w, p.h, p.x, p.y]);
      kb += (Math.ceil(p.w / PAGE) * 64 * p.h + 168) / 1024;
    });
    saveCodes(`Train${s}`, PAGE * SHEET_CELLS, tall, codes);
    saveJson(`books/Train${s}.json`, palettes.slice(s * SHEET_CELLS, (s + 1) * SHEET_CELLS));
  }
  writePng(join(PREVIEW, "level-night.png"), show[0]!);
  writePng(join(PREVIEW, "level-lit.png"), show[1]!);
  console.log(`level: ${pieces.length} pieces on ${count} sheets, ${kb.toFixed(0)} KB`);

  const far = farLayer(train), sky = skyPicture(train);
  saveJson("levels/train.json", { ...train, size: [width, height, columns, rows, pieces.length], cells, opaque, chunks, far, sky });
}

/** Night only, a page wide each. */
function farLayer(train: { far: number[][] }): number[][] {
  const book = readBook("trainFar"), sheet = readPicture("TrainFar"), at = indices(sheet), looks = lit(book, [NIGHT]);
  const w = Math.max(...train.far.map((r) => r[4]! + r[2]!)), h = Math.max(...train.far.map((r) => r[5]! + r[3]!)), whole = new Uint8Array(w * h);
  for (const [sx, sy, rw, rh, x0, y0] of train.far as [number, number, number, number, number, number][]) {
    for (let y = 0; y < rh; y++) for (let x = 0; x < rw; x++) whole[(y0 + y) * w + x0 + x] = at[(sy + y) * sheet.w + sx + x]!;
  }
  const all = tone(shrink(w, h, 0, 0, 3, (x, y) => (whole[y * w + x] ? looks[whole[y * w + x]!] : undefined), 0.5, 0.6), 0.85, 1.2);
  const items: Drawn[] = [], palettes: number[][] = [];
  for (let x0 = 0; x0 < all.w; x0 += PAGE) {
    const wide = Math.min(PAGE, all.w - x0), solid = new Uint8Array(wide * all.h), colours = new Float32Array(wide * all.h * 3);
    for (let y = 0; y < all.h; y++) {
      solid.set(all.solid.subarray(y * all.w + x0, y * all.w + x0 + wide), y * wide);
      colours.set(all.colours.subarray((y * all.w + x0) * 3, (y * all.w + x0 + wide) * 3), y * wide * 3);
    }
    const cut = trim({ w: wide, h: all.h, x: x0, y: 0, solid, colours });
    const on = [...cut.solid.keys()].filter((i) => cut.solid[i]);
    const fit = materials(Float32Array.from(on.flatMap((i) => [...cut.colours.subarray(i * 3, i * 3 + 3)])), 1, Float32Array.from(on.map((i) => bayer(cut.x + (i % cut.w), cut.y + Math.floor(i / cut.w)) * 85 * 0.5)), [1]);
    const codes = new Uint8Array(cut.w * cut.h);
    on.forEach((i, k) => (codes[i] = fit.labels[k]! + 1));
    items.push({ ...cut, codes });
    palettes.push(palette(fit.means[0]!));
  }
  const tall = items.reduce((a, i) => a + i.h, 0), codes = new Uint8Array(PAGE * tall), rows: number[][] = [];
  let top = 0;
  for (const i of items) {
    for (let y = 0; y < i.h; y++) codes.set(i.codes.subarray(y * i.w, (y + 1) * i.w), (top + y) * PAGE);
    rows.push([0, 0, top, i.w, i.h, i.x, i.y]);
    top += i.h;
  }
  saveCodes("TrainFar", PAGE, tall, codes);
  saveJson("books/TrainFar.json", palettes);
  writePng(join(PREVIEW, "far.png"), beside(items.map((i, k) => painted(i.w, i.codes, palettes[k]!))));
  console.log(`far: ${((tall * 64) / 1024).toFixed(0)} KB`);
  return rows;
}

/** Spreads what each pixel gets wrong over its neighbours. */
function diffuse(p: Plate, colours: number[][] | undefined, amount = 0.85): Uint8Array {
  const field = p.colours.slice(), out = new Uint8Array(p.w * p.h * 3);
  for (let y = 0; y < p.h; y++) {
    const way = y & 1 ? -1 : 1;
    for (let i = 0; i < p.w; i++) {
      const x = way > 0 ? i : p.w - 1 - i, at = (y * p.w + x) * 3, want = [0, 1, 2].map((c) => field[at + c]!);
      const got = colours ? colours.reduce((a, b) => (distance(a, want) <= distance(b, want) ? a : b)) : want.map(snap);
      got.forEach((v, c) => {
        out[at + c] = v;
        const e = (want[c]! - v) * amount;
        for (const [dx, dy, part] of [[way, 0, 7], [-way, 1, 3], [0, 1, 5], [way, 1, 1]] as const) {
          if (x + dx >= 0 && x + dx < p.w && y + dy < p.h) field[((y + dy) * p.w + x + dx) * 3 + c]! += (e * part) / 16;
        }
      });
    }
  }
  return out;
}

const distance = (a: number[], b: number[]) => 0.3 * (a[0]! - b[0]!) ** 2 + 0.59 * (a[1]! - b[1]!) ** 2 + 0.2 * (a[2]! - b[2]!) ** 2;

function skyPicture(train: { sky: number[] }): number[] {
  const from = readPicture("TrainSky"), at = indices(from);
  const all = tone(shrink(from.w, from.h, 0, 0, 3, (x, y) => {
    const v = train.sky[at[y * from.w + x]!]!;
    return Float32Array.from([(v >> 16) & 248, (v >> 8) & 252, v & 248]);
  }, 0.4, 0.4), 0.9, 1.2);
  // As wide as three pages at 4 bits.
  const n = all.w * all.h;
  const fit = materials(all.colours, 1, Float32Array.from({ length: n }, (_, i) => bayer(i % all.w, Math.floor(i / all.w)) * 85 * 0.8), [1]);
  const colours = fit.means[0]!, seen = diffuse(all, colours), codes = new Uint8Array(n);
  for (let i = 0; i < n; i++) codes[i] = 1 + colours.findIndex((c) => c.every((v, k) => v === seen[i * 3 + k]));
  saveCodes("TrainSky", all.w, all.h, codes);
  writePng(join(PREVIEW, "sky.png"), zoomed(painted(all.w, codes, palette(colours)), 2));
  console.log(`sky: ${all.w}x${all.h}`);
  return palette(colours);
}

function title(): void {
  const from = readPng(join(FULL, "drawables/Title.png"));
  const p = tone(shrink(from.w, from.h, 0, 0, 3, (x, y) => Float32Array.from(from.rgba.subarray((y * from.w + x) * 4, (y * from.w + x) * 4 + 3)), 0.01, 0.6), 0.9, 1.15);
  const seen = diffuse(p, undefined), out = blank(SCREEN, SCREEN);
  for (let y = 0; y < SCREEN; y++) for (let x = 0; x < SCREEN; x++) out.rgba.set([...seen.subarray((y * p.w + x) * 3, (y * p.w + x) * 3 + 3), 255], (y * SCREEN + x) * 4);
  writePng(join(OUT, "drawables/Title.png"), out);
  writePng(join(PREVIEW, "title.png"), zoomed(out, 2));
  const icon = readPng(join(FULL, "drawables/LauncherIcon.png")), small = shrink(icon.w, icon.h, 0, 0, 4, (x, y) => Float32Array.from(icon.rgba.subarray((y * icon.w + x) * 4, (y * icon.w + x) * 4 + 4)), 0.01, 0.4);
  const face = blank(40, 40);
  for (let y = 0; y < Math.min(40, small.h); y++) for (let x = 0; x < Math.min(40, small.w); x++) {
    const v = small.colours.subarray((y * small.w + x) * 4, (y * small.w + x) * 4 + 4);
    face.rgba.set([snap(v[0]!), snap(v[1]!), snap(v[2]!), v[3]! > 127 ? 255 : 0], ((y + 1) * 40 + x + 1) * 4 > 6396 ? 0 : ((y + 1) * 40 + x + 1) * 4);
  }
  writePng(join(OUT, "drawables/LauncherIcon.png"), face);
}

const SETS: Record<string, () => void> = { sprites, letters, glow, alpha, level, title };
for (const name of process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(SETS)) SETS[name]!();

/** The lists the compiler reads. */
const files = (dir: string, end: string) => [...new Bun.Glob(`*.${end}`).scanSync(join(OUT, dir))].map((f) => f.slice(0, -end.length - 1)).sort();
const ALPHA = ["Gibs", "Stuffing", "Shadow"], PLAIN = ["Glow0", "Glow1", "Glow2", "Glow3", "Glow4", "Tracer", "TracerUp", "Orb", "Muzzle"];
const colours = CODE.map((c) => `<color>${c.map((v) => v!.toString(16).padStart(2, "0")).join("")}</color>`).join("");
const bitmap = (id: string) => {
  const head = `        <bitmap id="${id}" filename="${id}.png"`;
  if (id === "LauncherIcon") return `${head} automaticPalette="false"/>`;
  if (id === "Title") return `${head} automaticPalette="true" dithering="none"/>`;
  if (ALPHA.includes(id)) return `${head} automaticPalette="false" dithering="none"/>`;
  if (PLAIN.includes(id)) return `${head} automaticPalette="false" dithering="none"/>`;
  return `${head} dithering="none"><palette disableTransparency="true">${colours}</palette></bitmap>`;
};
writeFileSync(join(OUT, "drawables/drawables.xml"), ["<resources>", "    <drawables>", ...files("drawables", "png").map(bitmap), "    </drawables>", "</resources>", ""].join("\n"));
writeFileSync(join(OUT, "books/books.xml"), ["<resources>", ...files("books", "json").map((f) => `    <jsonData id="${f}Book" filename="${f}.json"/>`), "</resources>", ""].join("\n"));
writeFileSync(join(OUT, "levels/levels.xml"), '<resources>\n    <jsonData id="TrainLevel" filename="train.json"/>\n</resources>\n');
