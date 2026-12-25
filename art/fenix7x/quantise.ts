/** The fenix 7X shows 0, 85, 170 or 255 of each of red, green and blue. */
const STEP = 85;
export const snap = (v: number) => (v < 42.5 ? 0 : v < 127.5 ? STEP : v < 212.5 ? STEP * 2 : 255);

/** Entry 0 of every palette is clear, which leaves 15 of a 4-bit picture's 16. */
export const MATERIALS = 15;

const BAYER = (() => {
  let m = [[0]];
  for (let i = 0; i < 2; i++) {
    const n = m.length;
    m = Array.from({ length: n * 2 }, (_, y) => Array.from({ length: n * 2 }, (_, x) => 4 * m[y % n]![x % n]! + [[0, 2], [3, 1]][y < n ? 0 : 1]![x < n ? 0 : 1]!));
  }
  return m.map((row) => row.map((v) => (v + 0.5) / 16 - 0.5));
})();

export const bayer = (x: number, y: number) => BAYER[y & 3]![x & 3]!;

function random(seed: number) {
  return () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
}

// How much an error in red, green and blue shows.
const EYE = [0.55, 0.8, 0.42];

export interface Fit {
  /** 0 to 14 for each pixel. */
  labels: Uint8Array;
  /** The mean colour under each light, dithering included: [light][material] = r, g, b. */
  means: number[][][];
}

/**
 * Sorts pixels into 15 materials that look right under every light at once.
 *
 * colours holds each pixel's colour under each light, r, g, b in turn. nudge is its place in the dither pattern times
 * the pattern's strength: a material is chosen for the nudged colour, so its dots stay dots under every light.
 * weights says how much each light counts in the choice, 0 to leave it out.
 */
export function materials(colours: Float32Array, lights: number, nudge: Float32Array, weights: number[], seed = 7): Fit {
  const n = nudge.length, wide = lights * 3;
  const used = weights.flatMap((w, l) => (w > 0 ? [0, 1, 2].map((c) => ({ at: l * 3 + c, scale: EYE[c]! * Math.sqrt(w) })) : []));
  const D = used.length;
  const want = (i: number, d: number) => colours[i * wide + used[d]!.at]! + nudge[i]!;
  const rand = random(seed);
  const size = Math.min(n, 9000);
  const picks = Uint32Array.from({ length: size }, (_, i) => (size === n ? i : Math.floor(rand() * n)));
  const sample = new Float32Array(size * D);
  for (let i = 0; i < size; i++) for (let d = 0; d < D; d++) sample[i * D + d] = want(picks[i]!, d);

  const scales = used.map((u) => u.scale ** 2);
  const gap = (from: Float32Array, i: number, book: Float32Array, k: number) => {
    let sum = 0;
    for (let d = 0; d < D; d++) {
      const e = from[i * D + d]! - book[k * D + d]!;
      sum += e * e * scales[d]!;
    }
    return sum;
  };

  let best: Float32Array | undefined, least = Infinity;
  for (let go = 0; go < 3; go++) {
    const book = new Float32Array(MATERIALS * D), near = new Float32Array(size).fill(Infinity), mine = new Uint8Array(size);
    const plant = (k: number) => {
      let total = 0;
      for (const v of near) total += v === Infinity ? 1 : v;
      let at = rand() * total, i = 0;
      for (; i < size - 1 && (at -= near[i] === Infinity ? 1 : near[i]!) > 0; i++);
      for (let d = 0; d < D; d++) book[k * D + d] = snap(sample[i * D + d]!);
      for (let j = 0; j < size; j++) near[j] = Math.min(near[j]!, gap(sample, j, book, k));
    };
    for (let k = 0; k < MATERIALS; k++) plant(k);
    for (let turn = 0; turn < 14; turn++) {
      let error = 0;
      const sums = new Float64Array(MATERIALS * D), count = new Uint32Array(MATERIALS);
      for (let i = 0; i < size; i++) {
        let k = 0, low = Infinity;
        for (let j = 0; j < MATERIALS; j++) {
          const g = gap(sample, i, book, j);
          if (g < low) { low = g; k = j; }
        }
        mine[i] = k;
        near[i] = low;
        error += low;
        count[k]!++;
        for (let d = 0; d < D; d++) sums[k * D + d]! += sample[i * D + d]!;
      }
      if (error < least) {
        least = error;
        best = book.slice();
      }
      const seen = new Set<string>();
      for (let k = 0; k < MATERIALS; k++) {
        for (let d = 0; d < D; d++) if (count[k]) book[k * D + d] = snap(sums[k * D + d]! / count[k]!);
        const name = book.subarray(k * D, k * D + D).join();
        // Two alike, or one nobody chose, would waste a material.
        if (!count[k] || seen.has(name)) plant(k);
        else seen.add(name);
      }
    }
  }

  const all = new Float32Array(D), labels = new Uint8Array(n);
  const sums = Array.from({ length: lights }, () => Array.from({ length: MATERIALS }, () => [0, 0, 0])), count = new Uint32Array(MATERIALS);
  for (let i = 0; i < n; i++) {
    for (let d = 0; d < D; d++) all[d] = want(i, d);
    let k = 0, low = Infinity;
    for (let j = 0; j < MATERIALS; j++) {
      const g = gap(all, 0, best!, j);
      if (g < low) { low = g; k = j; }
    }
    labels[i] = k;
    count[k]!++;
    for (let l = 0; l < lights; l++) for (let c = 0; c < 3; c++) sums[l]![k]![c]! += colours[i * wide + l * 3 + c]! + nudge[i]!;
  }
  const means = sums.map((light, l) => light.map((sum, k) => {
    const d = used.findIndex((u) => u.at === l * 3);
    // The colours the choice was made with, or the mean for a light that had no say in it.
    return d >= 0 ? [0, 1, 2].map((c) => best![k * D + d + c]!) : sum.map((v) => snap(v / Math.max(1, count[k]!)));
  }));
  return { labels, means };
}

// The low bits the watch's 8-bit colour drops hold each entry's place, so no two entries are ever the same colour,
// which would merge them.
export function palette(means: number[][]): number[] {
  return [-1, ...means.map(([r, g, b], k) => ((r! & 0xf0) << 16) | ((g! & 0xf0) << 8) | (b! & 0xf0) | (k + 1))];
}
