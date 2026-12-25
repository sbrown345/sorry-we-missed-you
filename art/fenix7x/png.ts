import { deflateSync, inflateSync, crc32 } from "node:zlib";
import { readFileSync, writeFileSync } from "node:fs";

/** 8-bit RGBA, row by row. */
export interface Image { w: number; h: number; rgba: Uint8Array }

export function blank(w: number, h: number): Image {
  return { w, h, rgba: new Uint8Array(w * h * 4) };
}

/** Reads the 8-bit RGB, RGBA and palette PNGs that Pillow writes. */
export function readPng(path: string): Image {
  const file = readFileSync(path);
  let w = 0, h = 0, kind = 0, palette = new Uint8Array(), clear = new Uint8Array();
  const data: Uint8Array[] = [];
  for (let at = 8; at < file.length;) {
    const size = file.readUInt32BE(at), type = file.toString("latin1", at + 4, at + 8), body = file.subarray(at + 8, at + 8 + size);
    if (type === "IHDR") {
      w = body.readUInt32BE(0);
      h = body.readUInt32BE(4);
      kind = body[9]!;
      if (body[8] !== 8 || body[12] !== 0 || ![2, 3, 6].includes(kind)) throw new Error(`${path}: only plain 8-bit RGB, RGBA or palette PNGs`);
    } else if (type === "PLTE") palette = new Uint8Array(body);
    else if (type === "tRNS") clear = new Uint8Array(body);
    else if (type === "IDAT") data.push(body);
    at += size + 12;
  }
  const raw = inflateSync(Buffer.concat(data)), each = kind === 6 ? 4 : kind === 2 ? 3 : 1, stride = w * each;
  const lines = new Uint8Array(stride * h), out = blank(w, h);
  for (let y = 0; y < h; y++) {
    const filter = raw[y * (stride + 1)]!;
    for (let i = 0; i < stride; i++) {
      const at = y * stride + i;
      const a = i >= each ? lines[at - each]! : 0, b = y ? lines[at - stride]! : 0, c = y && i >= each ? lines[at - stride - each]! : 0;
      const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
      const guess = [0, a, b, (a + b) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? b : c][filter]!;
      lines[at] = raw[y * (stride + 1) + 1 + i]! + guess;
    }
  }
  for (let i = 0; i < w * h; i++) {
    const at = i * each, entry = lines[at]!;
    if (kind === 3) out.rgba.set([...palette.subarray(entry * 3, entry * 3 + 3), clear[entry] ?? 255], i * 4);
    else out.rgba.set([lines[at]!, lines[at + 1]!, lines[at + 2]!, kind === 6 ? lines[at + 3]! : 255], i * 4);
  }
  return out;
}

function chunk(type: string, body: Uint8Array): Buffer {
  const out = Buffer.alloc(body.length + 12);
  out.writeUInt32BE(body.length, 0);
  out.write(type, 4, "latin1");
  out.set(body, 8);
  out.writeUInt32BE(crc32(out.subarray(4, body.length + 8)), body.length + 8);
  return out;
}

export function writePng(path: string, { w, h, rgba }: Image): void {
  const see = rgba.some((v, i) => i % 4 === 3 && v !== 255), each = see ? 4 : 3;
  const raw = new Uint8Array((w * each + 1) * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      for (let c = 0; c < each; c++) raw[y * (w * each + 1) + 1 + x * each + c] = rgba[(y * w + x) * 4 + c]!;
    }
  }
  const head = Buffer.alloc(13);
  head.writeUInt32BE(w, 0);
  head.writeUInt32BE(h, 4);
  head.set([8, see ? 6 : 2, 0, 0, 0], 8);
  writeFileSync(path, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", head), chunk("IDAT", deflateSync(raw, { level: 9 })), chunk("IEND", new Uint8Array())]));
}

export function zoomed(from: Image, by: number): Image {
  const out = blank(from.w * by, from.h * by);
  for (let y = 0; y < out.h; y++) {
    for (let x = 0; x < out.w; x++) {
      const at = (Math.floor(y / by) * from.w + Math.floor(x / by)) * 4;
      out.rgba.set(from.rgba.subarray(at, at + 4), (y * out.w + x) * 4);
    }
  }
  return out;
}
