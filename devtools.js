const SCREEN_W = 466, HALF_SCREEN = SCREEN_W / 2, CELL_W = 168, CELL_H = 152, NO_FLOOR = 9999, LIFT_HALF = 46;
const [SOLDIER, TROOPER, SHIELD, DOG, GUNQUAD, QUAD, COURIER, BARREL, CRATE, INTERN, TOILET, SELFIE, DECKCHAIR, VACUUM, SEAGULL, GOOSE, CABIN, COW, MONKEY, GATE, , BOSS] = Array(23).keys();
const [ADVANCE, ATTACK, AIRBORNE, STAGGER, FLUNG, DOWN] = Array(6).keys();
const [TRACER, PELLET, ORB, ROCKET, GRENADE, , FLAME, BANANA, PARCEL, TEAR, FOAM] = Array(11).keys();
const RIFLE = 0;
const [BOSS_TANK, BOSS_CARRIER, BOSS_PYTHON, BOSS_SPIDER, BOSS_MUM] = Array(5).keys();
const [, BOSS_ARRIVES, BOSS_FIGHTS, BOSS_BURNS, BOSS_GONE] = Array(5).keys();
const LIT_NONE = 0, LIT_LEFT = 2, LIT_RIGHT = 4, LIT_WHITE = 5;
const [BY_PLAYER, BY_PILOT] = [0, 1];

const NAMES = ["Soldier", "Trooper", "Shield", "Dog", "Gun drone", "Mini drone", "Courier", "Barrel", "Crate", "Intern", "Toilet", "Selfie", "Deckchair", "Cat", "Seagull", "Goose", "Cabin", "Cow", "Monkey"];
const WEAPONS = ["Rifle", "Spreadsheet", "Laser pointer", "Hot take", "Push notification"];

const PAPER = "#070d20", INK = "#dbe6fb", DIM = "#8394b8", WHITE = "#fff", GOLD = "#ffd24a", GREEN = "#5dffa0", RED = "#ff5b4f";
const THROW = "#ff9a20", DODGE = "#4aa8ff", DUCK = "#ff7ad9", HOP = "#59e0ff";
const WIDE = 780, TALL = 660;

function text(ctx, px, words, x, y, ink = INK, align = "left", size = 12, bold = false) {
  ctx.font = `${bold ? "bold " : ""}${size * px}px sans-serif`;
  ctx.textAlign = align;
  ctx.lineJoin = "round";
  ctx.lineWidth = 3 * px;
  ctx.strokeStyle = PAPER;
  ctx.strokeText(words, x, y);
  ctx.fillStyle = ink;
  ctx.fillText(words, x, y);
}

function line(ctx, points, ink, width, dash = []) {
  ctx.beginPath();
  for (const [x, y] of points) ctx.lineTo(x, y);
  ctx.setLineDash(dash);
  ctx.strokeStyle = ink;
  ctx.lineWidth = width;
  ctx.stroke();
  ctx.setLineDash([]);
}

function box(ctx, x, y, w, h, ink) {
  ctx.fillStyle = ink;
  ctx.fillRect(x, y, w, h);
}

function circle(ctx, x, y, r, ink, width) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, 2 * Math.PI);
  if (width) {
    ctx.strokeStyle = ink;
    ctx.lineWidth = width;
    ctx.stroke();
  } else {
    ctx.fillStyle = ink;
    ctx.fill();
  }
}

function key(ctx, px, x, y, items) {
  for (const [ink, words] of items) {
    box(ctx, x, y - 9 * px, 10 * px, 10 * px, ink);
    text(ctx, px, words, x + 14 * px, y);
    x += 28 * px + ctx.measureText(words).width;
  }
}

function meter(ctx, x, y, w, h, share, ink) {
  box(ctx, x - 1, y - 1, w + 2, h + 2, PAPER);
  box(ctx, x, y, w, h, "#3a4766");
  box(ctx, x, y, w * Math.max(0, Math.min(1, share)), h, ink);
}

const within = (ctx, shape, paint) => {
  ctx.save();
  ctx.beginPath();
  shape();
  ctx.clip();
  paint();
  ctx.restore();
};

const page = (name, paint, tall = () => TALL) => ({
  name,
  size: ({ views }) => (views[0].flow.world ? [WIDE, tall(views[0].flow.world)] : null),
  draw(ctx, app, px) {
    box(ctx, 0, 0, WIDE, TALL, PAPER);
    paint(ctx, px, open(app));
  },
});

function open({ views }) {
  const { flow } = views[0], { world, thumb } = flow, { level, foes, hero, shots, boss, stage, camX, camY, clock } = world;
  return { flow, world, thumb, level, hero, boss, stage, camX, camY, clock, foes: readFoes(foes), shots: readShots(shots), art: world.art, side: stage.side, hx: hero.x >> 4, hy: hero.y >> 4 };
}

function readFoes({ count, mId, mKind, mX, mY, mVy, mState, mMs, mHp, mWay, mFlash, HP, MIDDLE }) {
  return Array.from({ length: count }, (_, i) => ({ id: mId[i], kind: mKind[i], x: mX[i] >> 4, y: mY[i] >> 4, vy: mVy[i], state: mState[i], ms: mMs[i], hp: mHp[i], full: HP[mKind[i]], tall: MIDDLE[mKind[i]], way: mWay[i], flash: mFlash[i] }));
}

function readShots({ count, mKind, mX, mY, mVx, mVy, mMs }) {
  return Array.from({ length: count }, (_, i) => ({ kind: mKind[i], x: mX[i] >> 4, y: mY[i] >> 4, vx: mVx[i], vy: mVy[i], ms: mMs[i] }));
}

const fights = ({ kind, state }) => kind <= COURIER && state < FLUNG;
const kneels = ({ id }) => id % 3 === 0;
const onScreen = (y, camY) => y > camY + 60 && y < camY + SCREEN_W + 40;

// ---- The level and everyone in it, drawn with the game's own pictures

const WAVE = [0, 98, 181, 236, 256, 236, 181, 98, 0, -98, -181, -236, -256, -236, -181, -98];
const wave = (phase) => {
  const at = Math.trunc(phase), i = (at >> 6) & 15, a = WAVE[i];
  return a + (((WAVE[(i + 1) & 15] - a) * (at & 63)) >> 6);
};

const sprites = ({ buffers, x, y, ways, way }) => (ctx, frame, atX, atY, lit = LIT_NONE) => ctx.drawImage(buffers[frame * ways + (way[lit] ?? 0)], atX + x[frame], atY + y[frame]);

function lazily(make) {
  const made = new Map();
  return (key) => {
    if (!made.has(key)) made.set(key, make(key));
    return made.get(key);
  };
}

const wardrobe = ({ mCrew, props, gags }) => lazily((kind) => sprites(kind <= COURIER ? mCrew[kind] : kind <= CRATE ? props : gags));

function drawSky(ctx, { level, camX, camY, clock }) {
  const { sky, width, height, farParallax, farSpeed, farLoop, voidColour, far } = level, { buffers, x, y } = far;
  ctx.drawImage(sky, camX - Math.trunc((camX * (sky.width - SCREEN_W)) / width), camY);
  if (voidColour >= 0) box(ctx, camX, camY + sky.height, SCREEN_W, SCREEN_W - sky.height, `#${voidColour.toString(16).padStart(6, "0")}`);
  const top = camY + (((height - SCREEN_W - camY) * farParallax) >> 8), slid = (camX * farParallax) >> 8;
  for (let left = farLoop ? -((slid + Math.trunc((clock * farSpeed) / 1000)) % farLoop) : -slid; left < SCREEN_W; left += farLoop) {
    buffers.forEach((picture, i) => ctx.drawImage(picture, camX + left + x[i], top + y[i]));
    if (!farLoop) return;
  }
}

function drawLevel(ctx, { chunks: { buffers, x, y } }, [left, top, right, foot]) {
  buffers.forEach((picture, i) => {
    if (x[i] < right && x[i] + picture.width > left && y[i] < foot && y[i] + picture.height > top) ctx.drawImage(picture, x[i], y[i]);
  });
}

const step = (ms, each) => Math.trunc(ms / each);

function gagFrame({ kind, state, ms }) {
  if (kind === INTERN) return state === ADVANCE ? 3 : ms < 900 ? 4 : 5;
  if (kind === CABIN) return state === DOWN ? 10 : 9;
  return { [TOILET]: 0, [SELFIE]: 1, [DECKCHAIR]: 2, [VACUUM]: 6, [SEAGULL]: 7, [GOOSE]: 8, [COW]: 11, [MONKEY]: 12 }[kind];
}

function soldierFrame(f) {
  const { state, ms, way } = f;
  const frame = state === ADVANCE ? step(ms + 60000, 82) % 6 : state === ATTACK ? (kneels(f) ? 7 : 6) : state === AIRBORNE ? 2 : state === FLUNG ? (ms < 110 ? 8 : 9 + (step(ms, 150) & 1)) : 11;
  return way > 0 && frame < 8 ? frame + 12 : frame;
}

function dogFrame({ state, ms, way }) {
  const frame = state === AIRBORNE ? 4 : state >= FLUNG ? 5 : step(ms + 60000, 70) & 3;
  return way > 0 && frame < 5 ? frame + 6 : frame;
}

function foeFrame(f) {
  const { kind, state, ms } = f, walks = state === ADVANCE || state === AIRBORNE;
  if (kind === SOLDIER) return soldierFrame(f);
  if (kind === DOG) return dogFrame(f);
  if (kind === TROOPER) return walks ? (ms >> 8) & 1 : state === ATTACK ? (ms < 260 ? 3 : 2) : 4;
  if (kind === SHIELD) return walks ? step(ms, 220) & 1 : state === ATTACK ? 2 : state === DOWN ? 4 : 3;
  if (kind === GUNQUAD) return state === FLUNG ? 2 : (ms >> 5) & 1;
  if (kind === QUAD) return state === FLUNG ? 3 : state === ATTACK && ms > 0 ? 2 : (ms >> 5) & 1;
  if (kind === COURIER) return state === DOWN ? 2 : (ms >> 5) & 1;
  return kind === BARREL ? 0 : kind === CRATE ? 2 : gagFrame(f);
}

const litAt = ({ side, camX }, x) => side[(x - camX + 64) >> 5] ?? LIT_NONE;

function drawFoes(ctx, game) {
  const clothes = wardrobe(game.art);
  for (const f of game.foes) clothes(f.kind)(ctx, foeFrame(f), f.x, f.y, f.flash > 0 && f.kind !== COW && f.kind !== VACUUM ? LIT_WHITE : litAt(game, f.x));
}

const [AIM_LEVEL, AIM_RECOIL, , , POSE_JUMP, POSE_THROW, POSE_AIR_FIRE, POSE_FALL, POSE_KNOCKED, POSE_THUMB, , POSE_RIDE, POSE_DUCK, POSE_DUCK_FIRE, HERO_FRAMES] = Array.from({ length: 15 }, (_, i) => i + 6);

function heroPose({ grounded, muzzleMs, mDownMs, mHurtMs, mThrowMs, mLow, mAimMs, mAim, mRiding, mVy, mWay, mStride }, won) {
  if (mDownMs > 0) return POSE_KNOCKED;
  if (won && grounded) return POSE_THUMB;
  if (mHurtMs > 0) return POSE_KNOCKED;
  if (mThrowMs > 0) return POSE_THROW;
  if (mLow) return muzzleMs > 0 ? POSE_DUCK_FIRE : POSE_DUCK;
  if (mAimMs > 0 && mAim !== AIM_LEVEL) return mAim;
  if (mRiding) return POSE_RIDE;
  if (!grounded) return mAimMs > 0 ? POSE_AIR_FIRE : mVy > 330 ? POSE_FALL : POSE_JUMP;
  return mWay ? step(mStride, 74) % 6 : muzzleMs > 0 ? AIM_RECOIL : AIM_LEVEL;
}

function drawHero(ctx, game) {
  const { hero, art, world, hx, hy, clock } = game, { facing, mRiding, muzzleMs, muzzleX, muzzleY, mBeamMs, mBeamX, mBeamY } = hero;
  if (mRiding) sprites(art.ride)(ctx, (clock >> 5) & 1, hx, hy + 6, litAt(game, hx));
  sprites(art.hero)(ctx, heroPose(hero, world.state === 1) + (facing < 0 ? HERO_FRAMES : 0), hx, hy);
  ctx.globalCompositeOperation = "lighter";
  if (muzzleMs > 0) {
    ctx.drawImage(art.muzzle, muzzleX - 30 + facing * 4, muzzleY - 30);
    ctx.drawImage(art.glows[3], muzzleX - 56, muzzleY - 56);
  }
  ctx.globalCompositeOperation = "source-over";
  if (mBeamMs > 0) line(ctx, [[muzzleX, muzzleY], [mBeamX, mBeamY]], "#ff5060", 6);
}

const SOLID = { [TEAR]: ["#60c8ff", 4], [FOAM]: ["#e8f4ff", 7], [BANANA]: ["#ffe040", 6] };

function drawShots(ctx, { shots, art, level }) {
  if (!shots.length) return;
  const { tracer, pellet, orb, boom, props } = art, flame = sprites(boom), solid = sprites(props);
  for (const { kind, x, y, vx, ms } of shots) {
    ctx.globalCompositeOperation = kind <= ORB ? "lighter" : "source-over";
    if (kind === TRACER) ctx.drawImage(tracer, x - 23, y - 6);
    else if (kind === PELLET) ctx.drawImage(pellet, x - 6, y - 6);
    else if (kind === ORB) ctx.drawImage(orb, x - 11, y - 11);
    else if (kind === FLAME) flame(ctx, 10 + Math.max(0, step(400 - ms, 90)), x, y);
    else if (kind === PARCEL) sprites(level.boss)(ctx, 7, x, y);
    else if (SOLID[kind]) circle(ctx, x, y, SOLID[kind][1], SOLID[kind][0]);
    else solid(ctx, kind === GRENADE ? 4 : vx > 0 ? 6 : 5, x, y, LIT_RIGHT);
  }
  ctx.globalCompositeOperation = "source-over";
}

function drawItems(ctx, { world, art }) {
  const { mCount, mKind, mX, mY, mMs } = world.items, draw = mCount && sprites(art.items);
  for (let i = 0; i < mCount; i++) draw(ctx, mKind[i], mX[i], (mY[i] >> 4) + ((wave(mMs[i]) * 3) >> 8));
}

const booms = ({ mBooms, mBoomPlace, mBoomBorn, mNow }) => Array.from({ length: mBooms }, (_, i) => ({ x: (mBoomPlace[i] >> 12) & 0xffff, y: mBoomPlace[i] & 0xfff, big: mBoomPlace[i] >> 30 !== 0, age: mNow - mBoomBorn[i] }));

function drawFx(ctx, { world: { fx }, art, side, camX }) {
  const { mSmokes, mSmokePlace, mSmokeSpeed, mSmokeBorn, mNow } = fx, { smoke, boom, glows } = art, blasts = booms(fx);
  if (mSmokes) {
    const { buffers, x: dx, y: dy } = smoke;
    for (let i = 0; i < mSmokes; i++) {
      const age = mNow - mSmokeBorn[i], frame = step(age, 125), speed = mSmokeSpeed[i];
      if (frame > 5) continue;
      const x = (mSmokePlace[i] >> 12) + ((((speed >> 11) - 1024) * age) >> 10), y = (mSmokePlace[i] & 0xfff) + ((((speed & 2047) - 1024) * age) >> 10), from = litAt({ side, camX }, x);
      ctx.drawImage(buffers[frame * 4 + (age < 200 ? 1 : from === LIT_NONE ? 0 : from <= LIT_LEFT ? 2 : 3)], x + dx[frame], y + dy[frame]);
    }
  }
  const burst = blasts.length && sprites(boom);
  for (const { x, y, big, age } of blasts) if (step(age, 52) < 10) burst(ctx, step(age, 52) + (big ? 0 : 10), x, y);
  ctx.globalCompositeOperation = "lighter";
  for (const { x, y, big, age } of blasts.slice(-3)) {
    const glow = glows[step(age, 95) + (big ? 0 : 2)];
    if (step(age, 95) + (big ? 0 : 2) <= 3) ctx.drawImage(glow, x - glow.width / 2, y - glow.height / 2);
  }
  ctx.globalCompositeOperation = "source-over";
}

// Level.liftRow
function liftRow([, a, b], clock) {
  const travel = step(Math.abs(a - b) * 1000, 150), top = Math.min(a, b), foot = Math.max(a, b), at = clock % ((travel + 1100) * 2);
  if (at < 1100) return foot;
  if (at < 1100 + travel) return foot - step((at - 1100) * 150, 1000);
  return at < 2200 + travel ? top : top + step((at - 2200 - travel) * 150, 1000);
}

function drawLifts(ctx, { level: { lifts }, clock }) {
  for (const lift of lifts) {
    const row = liftRow(lift, clock);
    box(ctx, lift[0] - LIFT_HALF, row, LIFT_HALF * 2, 13, "#1a2030");
    box(ctx, lift[0] - LIFT_HALF, row, LIFT_HALF * 2, 4, "#f0a830");
  }
}

function drawActors(ctx, game) {
  drawLifts(ctx, game);
  if (game.boss) drawBoss(ctx, game);
  drawFoes(ctx, game);
  drawItems(ctx, game);
  drawHero(ctx, game);
  drawShots(ctx, game);
  drawFx(ctx, game);
}

// ---- Bosses

const wounded = ({ hp, full }) => hp * 2 <= full;

function paintTank(ctx, { boss: { state, mMs, mFloor, mRecoil }, x, part, hurt }) {
  const walking = state === BOSS_ARRIVES, bob = walking ? (step(mMs, 170) & 1) * 2 : (mMs >> 9) & 1;
  part(0, x, mFloor + bob);
  part(1, x, mFloor + bob);
  for (let i = 2; i < 6; i++) {
    const phase = (step(mMs, 85) + (i & 1) * 4) & 7;
    part(i, x - (walking ? (phase < 4 ? phase * 2 - 3 : 11 - phase * 2) : 0), mFloor - (walking && phase >= 4 ? 4 : 0));
  }
  part(hurt ? 7 : 6, x - 40 + (mRecoil > 0 ? step(mRecoil, 22) : 0), mFloor - 84 + bob);
}

function paintCarrier(ctx, { boss: { mMs, mMode }, x, y, part, hurt }) {
  const rotor = 4 + ((mMs >> 5) & 1), body = hurt ? 2 : 0;
  part(rotor, x - 100, y - 58);
  part(rotor, x + 92, y - 58);
  if (mMode === 2) part(6, x - 6, y + 84);
  part(body, x, y);
  part(body + 1, x, y);
  part(9 - rotor, x - 72, y - 66);
  part(9 - rotor, x + 63, y - 66);
}

const tailUp = ({ mTailX, mTailMs }) => {
  const t = mTailMs - 800;
  return mTailX <= 0 || t < 0 || t > 900 ? 0 : t < 150 ? step(t * 92, 150) : t > 700 ? step((900 - t) * 92, 200) : 92;
};

function paintPython(ctx, { boss, x, y, part, hurt }) {
  const { mMs, mMode, mModeMs, mHoleX, mHoleY, mFloor, mTailX } = boss, LINKS = 7;
  const bendX = step(mHoleX + x, 2) + ((wave(mMs / 2) * 26) >> 8), bendY = Math.min(mHoleY, y) - 50 + step(Math.abs(x - mHoleX), 6);
  for (let k = 0; k < LINKS; k++) {
    const u = LINKS - k, along = (a, b, c) => step(u * u * a + 2 * u * k * b + k * k * c, LINKS * LINKS);
    part(k % 3 === 1 && hurt ? 4 : 3, along(mHoleX, bendX, x), along(mHoleY, bendY, y));
  }
  part(mMode === 1 || mMode === 2 || mMode === 5 && mModeMs > 250 ? 1 : hurt ? 2 : 0, x, y);
  for (let up = 0; up < tailUp(boss); up += 30) part(5, mTailX, mFloor - up);
}

function paintSpider(ctx, { boss, x, y, part, hurt, level, hx }) {
  const { mFootX, mFootY, mMode, mSweepMs, mSweepX, mFloor } = boss, { extra } = level, limb = sprites(extra), LEG = 66;
  const bone = (which, x0, y0, x1, y1) => {
    ctx.save();
    ctx.translate((x0 + x1) / 2, (y0 + y1) / 2);
    ctx.rotate(Math.atan2(x0 - x1, y1 - y0));
    limb(ctx, which, 0, 0);
    ctx.restore();
  };
  [[-44, -20], [44, -20], [-36, 26], [36, 26]].forEach(([hipX, hipY], i) => {
    const x0 = x + hipX, y0 = y + hipY, reach = Math.hypot(mFootX[i] - x0, mFootY[i] - y0) + 1, far = Math.min(reach, LEG * 2);
    const dx = (mFootX[i] - x0) * far / reach, dy = (mFootY[i] - y0) * far / reach, bend = Math.sqrt(LEG * LEG - far * far / 4), out = hipX < 0 ? 1 : -1;
    const kneeX = x0 + dx / 2 + out * dy * bend / far, kneeY = y0 + dy / 2 - out * dx * bend / far;
    bone(1, kneeX, kneeY, x0 + dx, y0 + dy);
    bone(0, x0, y0, kneeX, kneeY);
  });
  part(hurt ? 1 : 0, x, y);
  if (mMode === 1) limb(ctx, 3, x + (hx < x ? -34 : 34), y + 52);
  if (mSweepMs >= 3600) limb(ctx, 2, mSweepX, mFloor - 28);
}

function paintMum(ctx, { boss, x, y, part, level, camX }) {
  const { state, mPhase, mFace, mHandX, mHandY, mHandMode, mGazeMs, mGazeX, mFloor } = boss, FIRES = 5;
  for (let i = 0; i < 4; i++) part((mPhase >= 2 ? 4 : 0) + i, x, y);
  sprites(level.extra)(ctx, mFace, x, y - 6);
  if (state === BOSS_BURNS) return;
  mHandMode.forEach((mode, h) => {
    const handX = mHandX[h] >> 4, handY = mHandY[h] >> 4;
    if (mode === FIRES) line(ctx, [[handX - 60, handY - 16], [camX - 20, handY - 16]], "#ff5060", 8);
    part(mode >= 1 && mode <= 3 ? 9 : mode >= 4 ? 10 : mPhase === 3 ? 11 : 8, handX, handY);
  });
  if (mGazeMs > 2600) for (const eye of [-30, 30]) line(ctx, [[x + eye, y - 14], [mGazeX, mFloor]], "#ff5060", mGazeMs > 3300 ? 8 : 2);
}

function drawBoss(ctx, { boss, level, hx, camX }) {
  if (boss.state === BOSS_GONE) return;
  const draw = sprites(level.boss), paint = [paintTank, paintCarrier, paintPython, paintSpider, paintMum][level.number];
  paint(ctx, { boss, level, hx, camX, x: boss.mX >> 4, y: boss.mY >> 4, hurt: wounded(boss), part: (frame, x, y) => draw(ctx, frame, x, y) });
}

// Boss.aimX and aimY
const bossAim = ({ boss, level }) => (level.number === BOSS_TANK ? [(boss.mX >> 4) - 60, boss.mFloor - 62] : [boss.mX >> 4, boss.mY >> 4]);

// ---- Mission: the whole level

const GAP = 10, HEAD = 40, MAP_TALL = TALL - HEAD - 28;

// Cuts the level into the number of strips that shows it largest. A tower's strips stand side by side, from the foot up.
function strips({ width, height }) {
  const up = height > width, long = up ? height : width, across = up ? width : height, [room, stack] = up ? [MAP_TALL, WIDE] : [WIDE, MAP_TALL];
  const cuts = [1, 2, 3, 4, 5].map((n) => ({ n, scale: Math.min(room / (long / n), (stack - (n - 1) * GAP) / n / across) }));
  const { n, scale } = cuts.reduce((a, b) => (b.scale > a.scale ? b : a)), length = long / n, wide = up ? n * (width * scale + GAP) - GAP : length * scale, indent = (WIDE - wide) / 2;
  return Array.from({ length: n }, (_, i) => (up
    ? { scale, left: 0, top: height - (i + 1) * length, w: width, h: length, x: indent + i * (width * scale + GAP), y: HEAD }
    : { scale, left: i * length, top: 0, w: length, h: height, x: indent, y: HEAD + i * (height * scale + GAP) }));
}

// Level.surface
function surface({ tiers, most }, x, y) {
  const at = Math.min(Math.max(0, x >> 4) * most, tiers.length - most);
  return tiers.slice(at, at + most).find((row) => row >= y) ?? NO_FLOOR;
}

// Where Foes.enter will put someone, once the camera has come far enough.
function arrival({ level, camX, terrain }, [progress, kind, mode, x, y]) {
  const up = level.height > level.width, camera = up ? camX : progress, flier = [GUNQUAD, QUAD, COURIER, SEAGULL].includes(kind);
  const below = level.height - SCREEN_W, camY = up ? below - progress : Math.max(0, Math.min(below, terrain.ground[(progress + 150) >> 4] - 292));
  if (mode === 2) return { kind, way: 1, x, y: flier ? y : surface(terrain, x, y - 10) };
  const way = mode === 0 ? -1 : 1, at = mode === 0 ? camera + SCREEN_W + 40 + x : camera - 40 - x;
  return { kind, way, x: at, y: flier ? camY + 348 - y : surface(terrain, at, camY + 120) };
}

const STILL = { state: ADVANCE, ms: 0, id: 1, hp: 0, flash: 0 };

function drawTerrain(ctx, { tiers, most }) {
  ctx.fillStyle = "#5dffa0a0";
  tiers.forEach((row, i) => { if (row < NO_FLOOR) ctx.fillRect(Math.floor(i / most) * 16, row, 16, 3); });
}

function drawRoute(ctx, px, { level: { route, lifts } }) {
  if (!route.length) return;
  line(ctx, route, "#ffd24a90", 2 * px, [6 * px, 5 * px]);
  for (const [x, y] of route) circle(ctx, x, y, 3 * px, GOLD);
  for (const [x, a, b] of lifts) line(ctx, [[x, a], [x, b]], "#f0a830", 2 * px, [3 * px, 3 * px]);
}

function drawHealth(ctx, px, { foes }) {
  for (const f of foes) if (f.state < FLUNG && f.kind !== INTERN && f.kind !== VACUUM && f.kind !== COW) meter(ctx, f.x - 9 * px, f.y - f.tall * 2 - (f.tall ? 6 : 30) - 4 * px, 18 * px, 3 * px, f.hp / f.full, f.kind <= COURIER ? RED : THROW);
}

const LABELS = { [INTERN]: ["intern", GREEN], [VACUUM]: ["cat", GREEN], [CABIN]: ["cabin", INK] };

function drawLabels(ctx, px, people) {
  for (const { kind, x, y } of people) if (LABELS[kind]) text(ctx, px, LABELS[kind][0], x, y + 13 * px, LABELS[kind][1], "center", 11);
}

function drawMap(ctx, px, game, view) {
  const { level, camX, camY, coming, events, clothes } = game, { left, top, w, h } = view, ring = [camX + HALF_SCREEN, camY + HALF_SCREEN];
  box(ctx, left, top, w, h, "#101a3a");
  if (camX < left + w && camX + SCREEN_W > left && camY < top + h && camY + SCREEN_W > top) within(ctx, () => ctx.arc(...ring, HALF_SCREEN, 0, 2 * Math.PI), () => drawSky(ctx, game));
  drawLevel(ctx, level, [left, top, left + w, top + h]);
  ctx.beginPath();
  ctx.rect(left, top, w, h);
  ctx.arc(...ring, HALF_SCREEN, 0, 2 * Math.PI, true);
  ctx.fillStyle = "#070d2090";
  ctx.fill("evenodd");
  drawTerrain(ctx, game.terrain);
  drawRoute(ctx, px, game);
  ctx.globalAlpha = 0.6;
  for (const f of coming) if (f.y < NO_FLOOR) clothes(f.kind)(ctx, foeFrame(f), f.x, f.y);
  ctx.globalAlpha = 1;
  drawLabels(ctx, px, coming);
  for (const [progress, kind] of events) if (kind === GATE) line(ctx, [[progress + SCREEN_W, 0], [progress + SCREEN_W, level.height]], RED, 2 * px, [5 * px, 4 * px]);
  drawActors(ctx, game);
  drawLabels(ctx, px, game.foes);
  drawHealth(ctx, px, game);
  circle(ctx, ...ring, HALF_SCREEN, WHITE, 2 * px);
}

const plural = (n, word, words = `${word}s`) => `${n} ${n === 1 ? word : words}`;
const sentence = (words) => words.toLowerCase().replaceAll(/\b[a-z]/g, (c) => c.toUpperCase());

// World.cameraStop
function gateHeld({ level, camX, boss, events }) {
  const next = events[0];
  return !boss && level.height <= level.width && next?.[1] === GATE && camX >= Math.min(next[0], level.width - SCREEN_W);
}

const inTheFight = ({ foes, camY }) => foes.filter((f) => fights(f) && onScreen(f.y, camY)).length;

function missionNews(game) {
  const { boss, level, world, hero } = game;
  if (hero.mDownMs > 0) return "Dash is down";
  if (world.state === 1) return "Parcel collected";
  if (boss) return `${sentence(level.bossName)}: ${boss.hp} of ${boss.full} health`;
  if (gateHeld(game)) return `The camera waits: ${inTheFight(game)} to beat first`;
  const left = game.coming.filter((f) => f.kind <= COURIER).length;
  return left ? `${plural(left, "enemy", "enemies")} still to come` : "Only the boss is still to come";
}

const mapFoot = (views) => Math.max(...views.map(({ y, h, scale }) => y + h * scale));

const missionTab = page("Mission", (ctx, px, game) => {
  const { level, world, hero } = game, { tiers, most, ground, title, height, width } = level, up = height > width;
  const along = up ? 1 - game.camY / (height - SCREEN_W) : game.camX / (width - SCREEN_W);
  Object.assign(game, { terrain: { tiers, most, ground }, events: level.events.slice(world.mNext), clothes: wardrobe(game.art) });
  game.coming = game.events.filter(([, kind]) => kind <= MONKEY).map((event) => ({ ...STILL, ...arrival(game, event) }));
  text(ctx, px, `${sentence(title.join(" "))}, ${Math.round(along * 100)}% of the way`, 4, 22, WHITE, "left", 16, true);
  text(ctx, px, missionNews(game), WIDE - 4, 22, INK, "right", 13);
  ctx.imageSmoothingEnabled = true;
  const views = strips(level), foot = mapFoot(views) + 20;
  for (const view of views) {
    ctx.save();
    ctx.translate(view.x, view.y);
    ctx.scale(view.scale, view.scale);
    ctx.translate(-view.left, -view.top);
    within(ctx, () => ctx.rect(view.left, view.top, view.w, view.h), () => drawMap(ctx, px / view.scale, game, view));
    ctx.restore();
  }
  key(ctx, px, 4, foot, [[WHITE, "ring: the watch"], ["#9aa3b5", "faint: comes on when the camera gets near"], ...(up ? [[GOLD, "Dash's way up"]] : [[RED, "gate: beat everyone to pass"]]), [GREEN, "floor"]]);
  text(ctx, px, `Dash ${hero.hp}/6, ${plural(hero.lives, "life", "lives")}`, WIDE - 4, foot, INK, "right");
}, ({ level }) => mapFoot(strips(level)) + 28);

// ---- Taps: what a tap on each part of the screen would do now

const CELL_PX = 39, CELLS = 12, SHOOTING_ROWS = 8, EDGE_ROW = 10, CORNER_CELLS = 4, HALF_WIDE = 24, FINGER_PX = 24;
const [SHOOTS, THROWS, DODGES] = [0, 1, 2];
const FOE_INKS = ["#ff4d5e", "#ffe03a", "#a86bff", "#3df08c", "#ff7ae0", "#ffffff", "#c8ff3a", "#1fd6c0"];

// Each one keeps the colour of its number unless somebody older on the screen has it.
function dye(foes) {
  const inks = new Map();
  for (const f of [...foes].sort((a, b) => a.id - b.id)) {
    const taken = new Set(inks.values()), from = f.id % FOE_INKS.length;
    inks.set(f, FOE_INKS.map((_, i) => FOE_INKS[(from + i) % FOE_INKS.length]).find((ink) => !taken.has(ink)) ?? FOE_INKS[from]);
  }
  return inks.set(BOSS, RED);
}

const HOSTILE = [SOLDIER, TROOPER, SHIELD, DOG, GUNQUAD, QUAD, COURIER, BARREL, CRATE, GOOSE, MONKEY, CABIN, SEAGULL, TOILET, SELFIE, DECKCHAIR];
const targets = ({ foes }) => foes.filter(({ kind, state }) => state < FLUNG && HOSTILE.includes(kind));

const gunOf = ({ hero, hx, hy }) => [hx, hy - (hero.mLow ? 29 : 50)];
const heading = (degrees) => [Math.round(Math.cos((degrees * Math.PI) / 180) * 256), -Math.round(Math.sin((degrees * Math.PI) / 180) * 256)];
const snapped = (degrees) => ((Math.trunc((degrees + 361) / 3) % 120) * 3);

const near = (at, dx, dy) => 8 + Math.trunc(at / (dx === 0 || dy === 0 || Math.abs(dx) === Math.abs(dy) ? 7 : 16));

function jobAt(game, x, y) {
  if (y < SHOOTING_ROWS * CELL_PX) return SHOOTS;
  const onFoe = targets(game).some((f) => Math.abs(f.x - x - game.camX) < HALF_WIDE + FINGER_PX && Math.abs(f.y - f.tall - y - game.camY) < f.tall + FINGER_PX);
  if (onFoe && y < EDGE_ROW * CELL_PX) return SHOOTS;
  return x < CORNER_CELLS * CELL_PX || x >= (CELLS - CORNER_CELLS) * CELL_PX ? THROWS : DODGES;
}

// Thumb.way
function wayTo({ hero, camX, camY, hx, hy }, x, y) {
  const dx = x - (hx - camX), dy = hy - camY - 50 - y;
  return Math.abs(dx) + Math.abs(dy) < CELL_PX ? (hero.facing < 0 ? 180 : 0) : snapped(Math.trunc((Math.atan2(dy, dx) * 180) / Math.PI));
}

// Foes.crossed and Boss.along: a rifle round goes dead straight and hits the first one on its line.
function crossed(game, degrees) {
  const [x, y] = gunOf(game), [dx, dy] = heading(degrees), flat = Math.abs(dx), steep = Math.abs(dy);
  const reaches = (gx, gy, half) => {
    const at = (gx * dx + gy * dy) >> 8;
    return at > 0 && Math.abs((gx * dy - gy * dx) >> 8) <= half + near(at, dx, dy) ? at : Infinity;
  };
  let hit = null, reach = 460;
  for (const f of targets(game)) {
    const at = reaches(f.x - x, f.y - f.tall - y, (flat * Math.max(f.tall, HALF_WIDE) + steep * HALF_WIDE) >> 8);
    if (at < reach) [hit, reach] = [f, at];
  }
  if (game.boss?.state === BOSS_FIGHTS) {
    const [bx, by] = bossAim(game), at = reaches(bx - x, by - y, (flat * game.boss.mSpreadY + steep * game.boss.mSpreadX) >> 8);
    if (at < reach) [hit, reach] = [BOSS, at];
  }
  return { hit, reach };
}

// Foes.toward and Hero.inSights: every other gun turns to the nearest one within about 30 degrees.
function toward(game, degrees) {
  const [x, y] = gunOf(game), [dx, dy] = heading(degrees);
  let hit = null, least = 460, reach = 440;
  for (const f of targets(game)) {
    const gx = f.x - x, gy = f.y - f.tall - y, along = (gx * dx + gy * dy) >> 8, aside = Math.abs((gx * dy - gy * dx) >> 8);
    if (along <= 0 || aside > 24 + ((along * 9) >> 4)) continue;
    const cost = along + aside + (f.kind >= BARREL ? 40 : 0);
    if (cost < least) [hit, least, reach] = [f, cost, along];
  }
  if (game.boss?.state === BOSS_FIGHTS) {
    const [bx, by] = bossAim(game), along = ((bx - x) * dx + (by - y) * dy) >> 8;
    if (along > 0 && along < reach && Math.abs(((bx - x) * dy - (by - y) * dx) >> 8) < 60 + ((along * 9) >> 4)) [hit, reach] = [BOSS, along];
  }
  return { hit, reach };
}

const shotAt = (game, degrees) => (game.hero.weapon === RIFLE ? crossed : toward)(game, degrees);

// Shots.threat
function threat({ shots, hx, hy }) {
  let least = 999, ducks = false;
  for (const { kind, x, y, vx, vy } of shots) {
    const gap = x - hx;
    if (![ORB, ROCKET, FOAM].includes(kind) || gap * vx > 0 || y > hy + 10 || y < hy - 84 || Math.abs(gap) >= least) continue;
    least = Math.abs(gap);
    ducks = kind === ORB && y < hy - 44 && vy <= 0;
  }
  return { least, ducks };
}

const HOPS = "hop";

// Each boss's dodge: "hop", the way to run, or nothing.
function bossDanger(game) {
  const { boss, level, hx, camX } = game;
  if (boss?.state !== BOSS_FIGHTS) return null;
  const away = (from) => (hx > from ? (hx < camX + SCREEN_W - 70 ? "right" : "left") : hx > camX + 60 ? "left" : "right");
  if (level.number === BOSS_CARRIER) return boss.mMode === 1 && Math.abs(hx - (boss.mX >> 4) + 20) < 90 ? away((boss.mX >> 4) - 20) : null;
  if (level.number === BOSS_PYTHON) {
    const { mTailX, mTailMs, mMode, mModeMs, mToX, mHoleX } = boss;
    if (mTailX > 0 && mTailMs < 1700 && Math.abs(hx - mTailX) < 50) return away(mTailX);
    if (mMode === 2 || mMode === 3) return Math.abs(hx - (mToX >> 4)) >= 80 ? null : mModeMs < 60 ? HOPS : away((mToX >> 4) + 10);
    return hx > mHoleX - 70 ? "left" : null;
  }
  if (level.number === BOSS_SPIDER) {
    const { mSweepMs, mSweepX, mSweepWay, mMode, mModeMs, mX } = boss, x = mX >> 4;
    if (mSweepMs >= 3600 && Math.abs(hx - mSweepX) < 92 && (hx - mSweepX) * mSweepWay > 0) return HOPS;
    return (mMode === 2 && mModeMs > 600 || mMode === 3) && Math.abs(hx - x) < 110 ? (hx > x && hx < 540 || hx < 110 ? "right" : "left") : null;
  }
  if (level.number === BOSS_MUM) {
    const { mGazeMs, mGazeX, mHandX, mHandMode, mHandMs, mHomeX } = boss;
    if (mGazeMs > 2600 && Math.abs(hx - mGazeX) < 90) return away(mGazeX);
    for (const h of [0, 1]) {
      if (mHandMode[h] === 4 && mHandMs[h] > 800 || mHandMode[h] === 5) return HOPS;
      if ((mHandMode[h] === 1 && mHandMs[h] > 650 || mHandMode[h] === 2) && Math.abs(hx - (mHandX[h] >> 4)) < 90) return away(mHandX[h] >> 4);
    }
    return hx > mHomeX - 220 ? "left" : null;
  }
  return null;
}

// Pilot.dodge
function dodgeNow(game) {
  const { flow, world, hero } = game, danger = bossDanger(game), { least, ducks } = threat(game);
  if (world.flying) return flow.mPilot.mDive ? "fly high again" : "fly low";
  if (danger && danger !== HOPS) return `run ${danger}, out of its way`;
  if (!danger && hero.grounded && least < 260 && ducks) return "duck: the shot is high";
  return hero.grounded ? least < 260 ? "hop: the shot is low" : "hop" : "jump again, if that lands him safely";
}

const targetName = (game, hit) => (hit === BOSS ? sentence(game.level.bossName) : NAMES[hit.kind]);

function drawCells(ctx, px, game) {
  const { camX, camY } = game, seen = new Map();
  for (let i = 0; i < CELLS * CELLS; i++) {
    const left = (i % CELLS) * CELL_PX, top = Math.floor(i / CELLS) * CELL_PX, x = left + 19, y = top + 19, job = jobAt(game, x, y);
    if (Math.hypot(x - HALF_SCREEN, y - HALF_SCREEN) > HALF_SCREEN + 14) continue;
    const hit = job === SHOOTS ? shotAt(game, wayTo(game, x, y)).hit : null, ink = job === THROWS ? THROW : job === DODGES ? DODGE : game.inks.get(hit);
    if (hit) seen.set(hit, (seen.get(hit) ?? 0) + 1);
    if (ink) box(ctx, camX + left + 1, camY + top + 1, CELL_PX - 2, CELL_PX - 2, `${ink}${job === SHOOTS ? "58" : "48"}`);
    else {
      ctx.strokeStyle = "#ffffff28";
      ctx.lineWidth = px;
      ctx.strokeRect(camX + left + 1, camY + top + 1, CELL_PX - 2, CELL_PX - 2);
    }
  }
  return seen;
}

function drawTargets(ctx, px, game, seen) {
  for (const f of seen.keys()) {
    if (f === BOSS) continue;
    const high = Math.max(f.tall, HALF_WIDE);
    ctx.strokeStyle = game.inks.get(f);
    ctx.lineWidth = 2.5 * px;
    ctx.strokeRect(f.x - HALF_WIDE, f.y - f.tall - high, HALF_WIDE * 2, high * 2);
  }
  if (!seen.has(BOSS)) return;
  const [x, y] = bossAim(game), { mSpreadX, mSpreadY } = game.boss;
  ctx.strokeStyle = RED;
  ctx.lineWidth = 2.5 * px;
  ctx.strokeRect(x - mSpreadX, y - mSpreadY, mSpreadX * 2, mSpreadY * 2);
}

const fingerDown = ({ flow }) => flow.mZone >= 0 || flow.mFlareMs > 0;

function lastAim(game) {
  const { hero, flow, thumb } = game, firing = hero.mToward > 0 && hero.mAimMs > 0;
  return firing ? { degrees: ((hero.mToward >> 9) - 1) * 3, tap: fingerDown(game) && flow.mFlare === SHOOTS ? [thumb.x, thumb.y] : null } : null;
}

// How far aside a straight round may pass and still count, along the line it flies.
function drawAim(ctx, px, game, { degrees, tap }) {
  const [x, y] = gunOf(game), [dx, dy] = heading(degrees).map((v) => v / 256), { hit, reach } = shotAt(game, degrees), end = [x + dx * reach, y + dy * reach], ink = game.inks.get(hit) ?? INK;
  if (game.hero.weapon === RIFLE) {
    const [wide0, wide1] = [8, near(reach, ...heading(degrees))];
    ctx.beginPath();
    for (const [at, aside] of [[0, wide0], [reach, wide1], [reach, -wide1], [0, -wide0]]) ctx.lineTo(x + dx * at - dy * aside, y + dy * at + dx * aside);
    ctx.fillStyle = "#ffffff38";
    ctx.fill();
  }
  line(ctx, [[x, y], end], ink, 2.5 * px);
  circle(ctx, ...end, 4 * px, ink);
  circle(ctx, x, y, 3 * px, WHITE);
  if (tap) circle(ctx, game.camX + tap[0], game.camY + tap[1], 17, "#ffe8a0", 3 * px);
}

const GUN_RULES = [
  ["Flies dead straight and hits", "the first one on its line."],
  ["Fans five pellets out round", "the nearest one that way."],
  ["Goes through everyone", "on its line."],
  ["Burns the nearest that way,", "up to 190 pixels off."],
  ["Rockets chase the nearest", "one that way."],
];

const tapsTab = page("Taps", (ctx, px, game) => {
  const { hero, camX, camY, flow } = game, { weapon, ammo } = hero, scale = 1.14, left = 8, top = 56, aim = lastAim(game), column = 562;
  game.inks = dye(targets(game).filter(({ x }) => x > camX - 60 && x < camX + SCREEN_W + 60));
  let seen;
  text(ctx, px, "What would a tap do right now?", 4, 22, WHITE, "left", 16, true);
  text(ctx, px, "Each square is one spot the watch can feel. Its colour says who a tap there shoots.", 4, 42, DIM);
  ctx.save();
  ctx.translate(left, top);
  ctx.scale(scale, scale);
  ctx.translate(-camX, -camY);
  within(ctx, () => ctx.arc(camX + HALF_SCREEN, camY + HALF_SCREEN, HALF_SCREEN, 0, 2 * Math.PI), () => {
    drawSky(ctx, game);
    drawLevel(ctx, game.level, [camX, camY, camX + SCREEN_W, camY + SCREEN_W]);
    drawActors(ctx, game);
    box(ctx, camX, camY, SCREEN_W, SCREEN_W, "#070d2070");
    seen = drawCells(ctx, px / scale, game);
    drawTargets(ctx, px / scale, game, seen);
    if (aim) drawAim(ctx, px / scale, game, aim);
  });
  circle(ctx, camX + HALF_SCREEN, camY + HALF_SCREEN, HALF_SCREEN, WHITE, (1.5 * px) / scale);
  ctx.restore();

  let y = 78;
  const row = (words, ink = INK, bold = false, size = 12) => { text(ctx, px, words, column, y, ink, "left", size, bold); y += 18; };
  const swatch = (ink, words) => { box(ctx, column, y - 10, 11, 11, ink); text(ctx, px, words, column + 18, y); y += 18; };
  row("Who a tap can hit", WHITE, true, 13);
  for (const [f] of [...seen].sort((a, b) => b[1] - a[1]).slice(0, 8)) {
    const { hp, full } = f === BOSS ? game.boss : f;
    swatch(game.inks.get(f), `${targetName(game, f)}, ${hp}/${full} health`);
  }
  swatch("#1b2540", "nobody");
  y += 14;
  row("The bottom of the screen", WHITE, true, 13);
  swatch(THROW, "throw a grenade that way");
  swatch(DODGE, "dodge. Right now he would");
  text(ctx, px, dodgeNow(game), column + 18, y, DODGE);
  y += 18;
  row("Tap right on a low enemy and", DIM);
  row("he shoots there instead.", DIM);
  y += 14;
  row(`Gun: ${WEAPONS[weapon]}${weapon === RIFLE ? "" : `, ${ammo[weapon]} left`}`, WHITE, true, 13);
  for (const words of GUN_RULES[weapon]) row(words);
  if (aim) {
    const { hit, reach } = shotAt(game, aim.degrees), up = aim.degrees > 180 ? aim.degrees - 360 : aim.degrees;
    y += 14;
    row("This shot", WHITE, true, 13);
    row(`${Math.abs(up)}° ${up < 0 ? "down" : "up"} from the right`);
    row(hit ? `Hits the ${targetName(game, hit).toLowerCase()}, ${reach} px away` : "Hits nobody", hit ? GOLD : DIM);
    if (weapon === RIFLE) row("The pale band is how near is enough", DIM);
  } else if (flow.mBy === BY_PILOT) {
    y += 14;
    row("The demo is playing. It picks", DIM);
    row("its own targets.", DIM);
  }
});

// ---- Enemies: who shoots next, and what Dash makes of it

const PERIOD = { [SOLDIER]: 1500, [TROOPER]: 1900, [SHIELD]: 1700, [GUNQUAD]: 1500, [MONKEY]: 1900 };
const post = ({ id }) => 150 + ((id * 37) % 130);
const ARENA = { left: 0, top: 50, tall: 420 };

// How long until this one fires, whether that takes a duck or a hop, or what else it is up to.
function plan(f, { hx, hy, camX, camY }) {
  const { kind, state, ms, x, y } = f, far = Math.abs(x - hx), due = PERIOD[kind] - ms, name = NAMES[kind];
  if (state >= FLUNG) return null;
  if (state === STAGGER) return { name, does: "off balance: shoot now" };
  if (kind === DOG) return { name, does: far < 190 ? "leaps from 120 px: hop it" : "runs at you" };
  if (kind === QUAD) return state === ADVANCE ? { name, does: "flies in, then dives" } : ms < 0 ? { name, due: -ms, answer: "dives" } : { name, does: "diving at you" };
  if (kind === COURIER) return { name, does: "harmless. Drops a gun if hit" };
  if (kind === GUNQUAD) return x > camX && x < camX + SCREEN_W && y > camY ? { name, due, answer: HOPS } : { name, does: "flies in, then shoots" };
  if (kind === MONKEY) return far < 330 && onScreen(y, camY) ? { name, due, answer: HOPS } : null;
  if (kind > SHIELD) return null;
  if (state !== ATTACK) return { name, does: far > post(f) ? `walks ${far - post(f)} px more, then shoots` : "gets into place" };
  if (far > 460 || !onScreen(y, camY)) return { name, does: "too far off to shoot" };
  const high = kind === SHIELD || kind === SOLDIER && !kneels(f);
  return { name, due, answer: high && Math.abs(hy - y) <= 10 ? "duck" : HOPS };
}

const answerInk = (answer) => (answer === "duck" ? DUCK : answer === HOPS ? HOP : RED);

function drawPost(ctx, px, f, { hx }) {
  if (f.kind > SHIELD || f.state !== ADVANCE) return;
  const at = hx + Math.sign(f.x - hx) * post(f);
  if (Math.abs(f.x - hx) <= post(f)) return;
  line(ctx, [[f.x, f.y + 8], [at, f.y + 8]], "#ffffffa0", 1.5 * px, [4 * px, 4 * px]);
  line(ctx, [[at, f.y], [at, f.y + 16]], WHITE, 3 * px);
}

function drawGauge(ctx, px, f, { due, answer, does }) {
  const top = f.y - f.tall * 2 - (f.tall ? 14 : 44), r = 8 * px;
  if (does) return;
  const ink = answerInk(answer), share = 1 - due / (PERIOD[f.kind] ?? 780);
  circle(ctx, f.x, top - r, r + 1.5 * px, PAPER);
  circle(ctx, f.x, top - r, r, "#3a4766");
  ctx.beginPath();
  ctx.moveTo(f.x, top - r);
  ctx.arc(f.x, top - r, r, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * Math.max(0, Math.min(1, share)));
  ctx.fillStyle = ink;
  ctx.fill();
  text(ctx, px, answer, f.x, top - r * 2 - 5 * px, ink, "center", 12, true);
}

// Where an enemy round passes Dash if he stays put, and what a dodge does about it. A round on its way down could
// be ducked too, but the game hops it.
function fate({ kind, x, y, vx, vy }, { hx, hy }) {
  if (kind !== ORB || vx * (hx - x) <= 0) return null;
  const above = hy - (y + (vy * (hx - x)) / vx);
  return { at: hy - above, answer: above < 0 || above > 78 ? "misses" : above > 44 && vy <= 0 ? "duck" : HOPS };
}

function drawRounds(ctx, px, game) {
  for (const shot of game.shots) {
    const ends = fate(shot, game);
    if (!ends) continue;
    const ink = ends.answer === "misses" ? DIM : answerInk(ends.answer);
    line(ctx, [[shot.x, shot.y], [game.hx, ends.at]], ink, 2 * px, [5 * px, 4 * px]);
    circle(ctx, shot.x, shot.y, 12, ink, 2 * px);
  }
}

// Foes.ahead: how far on the nearest one who fights is.
function ahead({ foes, hx, hy }) {
  let least = 999;
  for (const f of foes) {
    const gap = f.x - hx, up = hy - f.y;
    if (gap <= -10 || !fights(f) || Math.abs(up) >= 190) continue;
    least = Math.min(least, up > 45 && gap > up + 40 && gap < 200 ? 200 : gap);
  }
  return least;
}

// Pilot.guide, which runs for the player.
function dashThinks(game) {
  const { world, flow, hero, level, boss, camX, hx } = game, { mBy, mPilot } = flow, gap = ahead(game);
  if (world.state !== 0) return ["The mission is over"];
  if (hero.mDownMs > 0) return ["He's down"];
  if (mBy === BY_PILOT) return ["The demo runs, dodges and shoots by itself"];
  if (mBy !== BY_PLAYER) return ["This is a replay of your last run"];
  if (hero.mLow) return ["He ducks under a high shot"];
  if (world.flying) return [mPilot.mDive ? "He flies low until you dodge again" : "He flies high until you dodge", "Any other enemy flies level with one of the two"];
  if (boss?.state === BOSS_FIGHTS) return ["He keeps about 230 px from the boss", "Dodge when it gets ready to strike"];
  if (level.route.length) return ["He climbs from ledge to ledge", "He doesn't stop to fight here"];
  if (gateHeld({ ...game, events: level.events.slice(world.mNext) }) && hx > camX + 170) return ["He waits: the camera is held here", `Beat ${plural(inTheFight(game), "more enemy", "more enemies")} to go on`];
  if (mPilot.mStuckMs > 6000) return ["Nothing has moved for 6 s, so he goes on"];
  if (gap < 90) return [`He backs off: someone is ${gap} px ahead`, "He wants at least 90 px"];
  return gap < 200 ? [`He stops to fight: someone is ${gap} px ahead`, "He runs on once 200 px are clear"] : ["He runs on: nobody within 200 px", "He stops by himself when someone is"];
}

const BOSS_DOES = {
  [BOSS_CARRIER]: ["Hovers and fires three rounds at a time", "Flies along the train and drops parcels", "Hangs still and lets mini drones out"],
  [BOSS_PYTHON]: ["Weaves", "Draws back: it lunges next", "Lunges at where Dash was", "Bites the floor", "Pulls back", "Spits at Dash"],
  [BOSS_SPIDER]: ["Climbs about the windows", "Sprays foam", "Gets above Dash: it drops next", "Drops", "Rests. Shoot now"],
};
const HANDS = ["floats", "stalks Dash", "slams down", "rests on the floor", "points: beam next", "fires its beam"];

function bossDoes({ boss, level }) {
  const { state } = boss;
  if (state !== BOSS_FIGHTS) return state === BOSS_ARRIVES ? "Arrives. It can't be hurt yet" : "Beaten";
  if (level.number === BOSS_TANK) {
    const beat = wounded(boss) ? 900 : 1250;
    return `Fires a shell in ${((beat - (boss.mMs % beat)) / 1000).toFixed(1)} s, every ${beat / 1000} s`;
  }
  if (level.number !== BOSS_MUM) return BOSS_DOES[level.number][boss.mMode];
  const [left, right] = boss.mHandMode;
  return `Left hand ${HANDS[left]}, right hand ${HANDS[right]}`;
}

function drawArena(ctx, px, game) {
  const { level, camX, camY, hx, hy, foes, flow } = game, { left, top, tall } = ARENA, scale = tall / SCREEN_W, wide = WIDE / scale;
  const from = level.width > wide ? Math.max(0, Math.min(level.width - wide, camX + HALF_SCREEN - wide / 2)) : (level.width - wide) / 2;
  ctx.save();
  ctx.translate(left, top);
  ctx.scale(scale, scale);
  ctx.translate(-from, -camY);
  within(ctx, () => ctx.rect(from, camY, wide, SCREEN_W), () => {
    const px1 = px / scale, ring = [camX + HALF_SCREEN, camY + HALF_SCREEN];
    drawSky(ctx, game);
    drawLevel(ctx, level, [from, camY, from + wide, camY + SCREEN_W]);
    ctx.beginPath();
    ctx.rect(from, camY, wide, SCREEN_W);
    ctx.fillStyle = "#070d2068";
    ctx.fill();
    ctx.arc(...ring, HALF_SCREEN, 0, 2 * Math.PI, true);
    ctx.fill("evenodd");
    drawActors(ctx, game);
    if (flow.mBy === BY_PLAYER && !level.route.length && !game.world.flying && game.boss?.state !== BOSS_FIGHTS) {
      line(ctx, [[hx + 200, hy - 130], [hx + 200, hy]], "#ffd24ab0", 1.5 * px1, [4 * px1, 4 * px1]);
      text(ctx, px1, "any closer and he stops", hx + 200, hy + 18, GOLD, "center", 11);
    }
    drawRounds(ctx, px1, game);
    for (const f of foes) {
      const next = plan(f, game);
      if (!next) continue;
      drawPost(ctx, px1, f, game);
      drawGauge(ctx, px1, f, next);
    }
    circle(ctx, ...ring, HALF_SCREEN, WHITE, 1.5 * px1);
  });
  ctx.restore();
}

function enemyNews({ boss, level }, plans) {
  if (boss) return `${sentence(level.bossName)}, ${boss.hp} of ${boss.full} health`;
  const next = plans.find((p) => p.due >= 0);
  return next ? `${next.name} ${next.answer === "dives" ? "dives" : "shoots"} next, in ${(Math.max(0, next.due) / 1000).toFixed(1)} s${next.answer === "dives" ? "" : `. A dodge will ${next.answer} it`}` : "Nobody is about to shoot";
}

const enemiesTab = page("Enemies", (ctx, px, game) => {
  const { foes, boss } = game, low = ARENA.top + ARENA.tall + 24, right = 440;
  const plans = foes.map((f) => plan(f, game)).filter(Boolean).sort((a, b) => (a.due ?? 9999) - (b.due ?? 9999));
  text(ctx, px, enemyNews(game, plans), 4, 22, WHITE, "left", 16, true);
  text(ctx, px, "The dials fill up. When one is full, that enemy fires.", 4, 42, DIM);
  drawArena(ctx, px, game);
  text(ctx, px, "What each is about to do", 4, low, WHITE, "left", 13, true);
  if (boss) {
    meter(ctx, 5, low + 12, 380, 9, boss.hp / boss.full, RED);
    text(ctx, px, bossDoes(game), 4, low + 38, GOLD);
  } else if (!plans.length) text(ctx, px, "Nobody is here", 4, low + 20, DIM);
  const top = low + (boss ? 58 : 20), most = boss ? 4 : 6;
  plans.slice(0, most).forEach(({ name, due, answer, does }, i) => {
    const y = top + i * 19;
    text(ctx, px, name, 4, y);
    if (does) return text(ctx, px, does, 90, y, DIM);
    box(ctx, 90, y - 9, Math.max(0, due) / 9, 10, answerInk(answer));
    text(ctx, px, `${(Math.max(0, due) / 1000).toFixed(1)} s, ${answer}`, 96 + Math.max(0, due) / 9, y, answerInk(answer));
  });
  if (plans.length > most) text(ctx, px, `and ${plans.length - most} more`, 4, top + most * 19, DIM);
  text(ctx, px, "What Dash is doing", right, low, WHITE, "left", 13, true);
  dashThinks(game).forEach((words, i) => text(ctx, px, words, right, low + 20 + i * 18, i ? DIM : GOLD));
  text(ctx, px, "How to read a soldier", right, low + 72, WHITE, "left", 13, true);
  key(ctx, px, right, low + 92, [[DUCK, "standing: shoots high, a dodge ducks"]]);
  key(ctx, px, right, low + 110, [[HOP, "kneeling or up high: a dodge hops"]]);
  key(ctx, px, right, low + 128, [[WHITE, "white mark: where he'll stop and shoot"]]);
});

// ---- Light: a level is a picture of material numbers, and a blast only swaps the palette

const LEVELS = 5, FACINGS = 32, DIRECTIONS = ["in front", "the right", "below right", "below", "below left", "the left", "above left", "above", "above right"];

const spot = (d) => (d === 0 ? [0, 0] : [Math.cos(((d - 1) * Math.PI) / 4), Math.sin(((d - 1) * Math.PI) / 4)]);

// art/bake.py's normal_set
const NORMALS = [[0, 0, 1], ...[[7, 32, 0], [12, 58, 0.26], [12, 84, 0]].flatMap(([count, tilt, phase]) => Array.from({ length: count }, (_, i) => {
  const a = phase + (i / count) * 2 * Math.PI, t = (tilt * Math.PI) / 180;
  return [Math.cos(a) * Math.sin(t), Math.sin(a) * Math.sin(t), Math.cos(t)];
}))];

const pack = (r, g, b) => ((255 << 24) | (b << 16) | (g << 8) | r) >>> 0;
const swapped = (rgb) => (rgb === -1 ? 0 : pack((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255));
const FACING_INKS = NORMALS.map(([x, y, z]) => pack(128 + 127 * x, 128 - 127 * y, 128 + 127 * z));
const NO_FIRE = pack(38, 44, 66);
const NUMBER_INKS = Uint32Array.from({ length: 256 }, (_, k) => {
  const share = (at) => Math.round(70 + 180 * Math.abs((((k * 0.618 + at) % 1) * 2) - 1));
  return k ? pack(share(0), share(1 / 3), share(2 / 3)) : 0;
});

function picture(w, h, numbers, inks) {
  const canvas = document.createElement("canvas"), image = new ImageData(w, h), out = new Uint32Array(image.data.buffer);
  for (let i = 0; i < out.length; i++) out[i] = inks[numbers[i]];
  canvas.width = w;
  canvas.height = h;
  canvas.getContext("2d").putImageData(image, 0, 0);
  return canvas;
}

const channels = (rgb) => ((rgb >> 16) & 255) + ((rgb >> 8) & 255) + (rgb & 255);

// The app drops its codebook once the palettes are made. The nine full-strength palettes still give it away:
// how much each direction brightens a material fits only one of the 32 facings.
function facingsOf(palettes, shade) {
  const lengths = NORMALS.map((_, n) => Math.hypot(...shade.map((row) => row[n])));
  return palettes[0].map((night, k) => {
    const gains = shade.map((_, d) => channels(palettes[(d + 1) * LEVELS][k]) - channels(night));
    if (k === 0 || Math.hypot(...gains) < 12) return -1;
    const fits = lengths.map((length, n) => gains.reduce((sum, gain, d) => sum + gain * shade[d][n], 0) / length);
    return fits.indexOf(Math.max(...fits));
  });
}

// What stays the same for as long as a level is loaded is worked out once, and kept with one of its pictures.
const books = new WeakMap(), copies = new WeakMap(), relit = new Map(), MOST_RELIT = 6;

function bookOf({ level, art }, half) {
  const { buffers } = level.chunks, owner = buffers[half ? level.split : 0];
  if (!books.has(owner)) {
    const palettes = level.palettes[half], luma = palettes[0].map(channels), facings = facingsOf(palettes, art.shade), inks = palettes.map((palette) => Uint32Array.from(palette, swapped));
    const turn = facings.map((facing) => (facing < 1 ? -9 : Math.atan2(NORMALS[facing][1], NORMALS[facing][0]))), order = [...luma.keys()].slice(1).sort((a, b) => turn[a] - turn[b] || luma[a] - luma[b]);
    books.set(owner, { inks, facings, swatches: inks.map((ink) => picture(17, 15, order, ink)) });
  }
  return books.get(owner);
}

// Light.mc keeps each material's number in the low bits of its colour, whatever the palette.
function numbersOf(chunk) {
  const { width, height } = chunk, { data } = chunk.getContext("2d").getImageData(0, 0, width, height), numbers = new Uint8Array(width * height);
  for (let i = 0; i < numbers.length; i++) if (data[i * 4 + 3]) numbers[i] = ((data[i * 4] & 7) << 5) | ((data[i * 4 + 1] & 3) << 3) | (data[i * 4 + 2] & 7);
  return numbers;
}

const halfOf = ({ level }, chunk) => (chunk < level.split ? 0 : 1);

function copiesOf(game, buffer, chunk) {
  if (!copies.has(buffer)) {
    const { width, height } = buffer, pixels = numbersOf(buffer), inks = bookOf(game, halfOf(game, chunk)).facings.map((facing, k) => (k ? FACING_INKS[facing] ?? NO_FIRE : 0));
    copies.set(buffer, { pixels, numbers: picture(width, height, pixels, NUMBER_INKS), facings: picture(width, height, pixels, inks) });
  }
  return copies.get(buffer);
}

function relitCopies(game, buffer, chunk) {
  if (!relit.has(buffer)) {
    const { width, height } = buffer, { pixels } = copiesOf(game, buffer, chunk), { inks } = bookOf(game, halfOf(game, chunk));
    relit.set(buffer, DIRECTIONS.map((_, d) => picture(width, height, pixels, inks[(d + 1) * LEVELS])));
    if (relit.size > MOST_RELIT) relit.delete(relit.keys().next().value);
  }
  return relit.get(buffer);
}

function readCells({ level: { cells, columns }, stage: { mShown } }) {
  return cells.map((chunk, i) => {
    const state = mShown[i];
    return { chunk, state, x: ((i % columns) + 0.5) * CELL_W, y: (Math.floor(i / columns) + 0.5) * CELL_H, from: state && Math.floor((state - 1) / LEVELS), strength: state && ((state - 1) % LEVELS) + 1 };
  }).filter(({ chunk }) => chunk >= 0);
}

const outside = (at, size) => Math.max(0, Math.abs(at - HALF_SCREEN) - size / 2);
const least = (list, cost) => list.reduce((a, b) => (cost(b) < cost(a) ? b : a));

function drawArrow(ctx, px, { x, y, from, strength }) {
  const [dx, dy] = spot(from), long = 18 + strength * 9, ink = "#ffd24a";
  if (from === 0) return circle(ctx, x, y, 6 + strength * 3, ink, 4 * px);
  const [tipX, tipY] = [x + dx * long, y + dy * long];
  line(ctx, [[x - dx * long, y - dy * long], [tipX - dx * 12, tipY - dy * 12]], PAPER, 7 * px);
  line(ctx, [[x - dx * long, y - dy * long], [tipX - dx * 12, tipY - dy * 12]], ink, 4 * px);
  ctx.beginPath();
  for (const [along, aside] of [[4, 0], [-18, 13], [-18, -13]]) ctx.lineTo(tipX + dx * along - dy * aside, tipY + dy * along + dx * aside);
  ctx.fillStyle = ink;
  ctx.fill();
}

const LENS = 244;

function drawLens(ctx, px, { camX, camY }, x, y, paint) {
  const scale = LENS / SCREEN_W;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);
  ctx.translate(-camX, -camY);
  within(ctx, () => ctx.arc(camX + HALF_SCREEN, camY + HALF_SCREEN, HALF_SCREEN, 0, 2 * Math.PI), () => {
    box(ctx, camX, camY, SCREEN_W, SCREEN_W, "#0c1430");
    paint(px / scale);
  });
  circle(ctx, camX + HALF_SCREEN, camY + HALF_SCREEN, HALF_SCREEN, "#ffffffa0", px / scale);
  ctx.restore();
}

function facingBall(size, inkOfFacing) {
  const facings = Array.from({ length: size * size }, (_, i) => {
    const x = ((i % size) + 0.5) / size * 2 - 1, y = (Math.floor(i / size) + 0.5) / size * 2 - 1, z2 = 1 - x * x - y * y;
    if (z2 <= 0) return FACINGS;
    const fits = NORMALS.map(([nx, ny, nz]) => nx * x + ny * y + nz * Math.sqrt(z2));
    return fits.indexOf(Math.max(...fits));
  });
  return picture(size, size, facings, [...NORMALS.map((_, n) => inkOfFacing(n)), 0]);
}

const ballOf = lazily((d) => {
  const shade = d.split(",").map(Number);
  return facingBall(96, (n) => (shade.length > 1 ? pack(20 + shade[n] * 0.92, 18 + shade[n] * 0.72, 34 + shade[n] * 0.4) : FACING_INKS[n]));
});

function drawNinePalettes(ctx, px, game, { chunk, from, state }, x, y) {
  const buffer = game.level.chunks.buffers[chunk], pictures = relitCopies(game, buffer, chunk), scale = Math.min(84 / buffer.width, 72 / buffer.height), w = buffer.width * scale, h = buffer.height * scale;
  pictures.forEach((lit, d) => {
    const [dx, dy] = spot(d).map(Math.round), left = x + (dx + 1) * (w + 5), top = y + (dy + 1) * (h + 5);
    ctx.drawImage(lit, left, top, w, h);
    if (state && d === from) {
      ctx.strokeStyle = GOLD;
      ctx.lineWidth = 2.5 * px;
      ctx.strokeRect(left - 1, top - 1, w + 2, h + 2);
    }
  });
  return (h + 5) * 3;
}

function drawPalettes(ctx, px, swatches, used, x, y) {
  const pitch = 25;
  text(ctx, px, "night", x, y + 14, used.has(0) ? WHITE : DIM, "left", 11);
  ctx.drawImage(swatches[0], x + 34, y, 22, 20);
  for (let d = 0; d < DIRECTIONS.length; d++) {
    const left = x + d * pitch, [dx, dy] = spot(d), middle = [left + 11, y + 37];
    if (d) line(ctx, [[middle[0] - dx * 6, middle[1] - dy * 6], [middle[0] + dx * 6, middle[1] + dy * 6]], INK, 1.5 * px);
    circle(ctx, middle[0] + dx * 6, middle[1] + dy * 6, 2.5, INK);
    for (let strength = 1; strength <= LEVELS; strength++) {
      const state = d * LEVELS + strength, top = y + 48 + (strength - 1) * pitch;
      ctx.drawImage(swatches[state], left, top, 22, 22);
      if (!used.has(state)) continue;
      ctx.strokeStyle = GOLD;
      ctx.lineWidth = 2.5 * px;
      ctx.strokeRect(left - 1, top - 1, 24, 24);
    }
  }
}

const lightTab = page("Light", (ctx, px, game) => {
  const { level, art, hx, hy, camX, camY } = game, { buffers, x, y } = level.chunks, all = readCells(game);
  const cells = all.filter((c) => Math.hypot(outside(c.x - camX, CELL_W), outside(c.y - camY, CELL_H)) < HALF_SCREEN), lit = cells.filter(({ state }) => state > 0);
  const shown = lit.length ? least(lit, ({ strength }) => -strength) : least(all, (c) => Math.hypot(c.x - hx, c.y - hy + 40)), half = halfOf(game, shown.chunk), book = bookOf(game, half);
  const used = new Set(cells.filter(({ chunk }) => halfOf(game, chunk) === half).map(({ state }) => state));
  const layers = [["numbers", "1. The level holds no colours", "Each pixel is a material number, 1 to 255"], ["facings", "2. Each material faces one way", "One of 32, coloured as on the ball below"], [null, "3. A palette adds the light", lit.length ? `${plural(lit.length, "piece")} lit now. Arrows point at the light` : cells.length ? "All on the night palette. Fire a shot!" : "Only sky here, and it is never lit"]];
  ctx.imageSmoothingEnabled = true;
  text(ctx, px, "How a blast lights up the level without redrawing it", 4, 22, WHITE, "left", 16, true);
  layers.forEach(([copy, title, about], i) => {
    const left = 4 + i * 264;
    drawLens(ctx, px, game, left, 38, (px1) => {
      if (!copy) drawSky(ctx, game);
      for (const { chunk } of cells) ctx.drawImage(copy ? copiesOf(game, buffers[chunk], chunk)[copy] : buffers[chunk], x[chunk], y[chunk]);
      if (copy) return;
      drawActors(ctx, game);
      for (const cell of lit) drawArrow(ctx, px1, cell);
    });
    text(ctx, px, title, left + LENS / 2, 302, WHITE, "center", 13, true);
    text(ctx, px, about, left + LENS / 2, 320, DIM, "center", 11.5);
  });

  const low = 362, middle = 226, right = 536;
  text(ctx, px, "The 32 ways", 4, low, WHITE, "left", 13, true);
  ctx.drawImage(ballOf("ways"), 4, low + 14, 96, 96);
  ctx.drawImage(ballOf((shown.state ? art.shade[shown.from] : art.shade[7].map(() => 16)).join()), 108, low + 14, 96, 96);
  text(ctx, px, "facing", 52, low + 128, DIM, "center");
  text(ctx, px, shown.state ? `lit from ${DIRECTIONS[shown.from]}` : "at night", 156, low + 128, shown.state ? GOLD : DIM, "center");
  text(ctx, px, "A material shines when", 4, low + 162, INK);
  text(ctx, px, "it faces the light, by a", 4, low + 180, INK);
  text(ctx, px, "table of 9 lights and", 4, low + 198, INK);
  text(ctx, px, "32 facings.", 4, low + 216, INK);
  text(ctx, px, "One piece of level, nine palettes", middle, low, WHITE, "left", 13, true);
  const foot = low + 14 + drawNinePalettes(ctx, px, game, shown, middle, low + 14);
  text(ctx, px, "Same numbers in all nine. Only the", middle, foot + 14, DIM);
  text(ctx, px, "light moves: left, above, in front…", middle, foot + 30, DIM);
  text(ctx, px, "The palettes to pick from", right, low, WHITE, "left", 13, true);
  drawPalettes(ctx, px, book.swatches, used, right, low + 14);
  text(ctx, px, "Across: where the light is. Down: how", right, low + 210, DIM);
  text(ctx, px, "strong. Made while the level loads.", right, low + 226, DIM);
  if (lit.length) key(ctx, px, right, low + 250, [[GOLD, "in use now"]]);
});

export default [missionTab, tapsTab, enemiesTab, lightTab];
