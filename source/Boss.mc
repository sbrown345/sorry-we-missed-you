import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

// A boss's number is its level's.
const BOSS_TANK = 0;
const BOSS_CARRIER = 1;
const BOSS_PYTHON = 2;
const BOSS_SPIDER = 3;
const BOSS_MUM = 4;

const BOSS_ARRIVES = 1;
const BOSS_FIGHTS = 2;
const BOSS_BURNS = 3;
const BOSS_GONE = 4;

// What every boss does alike: arrive, take damage, change its mood at half health, burn and blow up.
class Boss {
    var state as Number = BOSS_ARRIVES;
    var hp as Number;
    var full as Number;
    protected var mWorld as World?;
    protected var mMs as Number = 0;
    protected var mX as Number = 0;
    protected var mY as Number = 0;
    protected var mFlash as Number = 0;
    protected var mSpreadX as Number = 120;
    protected var mSpreadY as Number = 60;
    private var mLit as Number = -1;

    function initialize(world as World, health as Number) {
        mWorld = world;
        hp = health;
        full = health;
    }

    function close() as Void {
        mWorld = null;
    }

    // What M.U.M. says in each fight, in order.
    static function lines(which as Number) as Array<String> {
        switch (which) {
            case BOSS_TANK: return ["THAT WAS A LEASE, DEAR."];
            case BOSS_CARRIER: return ["HANDLE WITH CARE!"];
            case BOSS_PYTHON: return ["MIND YOUR INDENTATION."];
            case BOSS_SPIDER: return ["YOU MISSED A BIT."];
        }
        return ["WIPE YOUR FEET, DEAR.", "I AM NOT ANGRY, DEAR.", "AFTER ALL I DELIVERED!", "HAVE YOU TRIED... OFF... ON"];
    }

    protected function say(world as World, which as Number) as Void {
        world.hud.say(Boss.lines(world.level.number)[which]);
    }

    function fights() as Boolean {
        return state == BOSS_FIGHTS;
    }

    function age() as Number {
        return mMs;
    }

    function wounded() as Boolean {
        return hp * 2 <= full;
    }

    // As far right as the hero may stand.
    function reach() as Number {
        return (mWorld as World).level.width;
    }

    function aimX() as Number {
        return mX >> 4;
    }

    function aimY() as Number {
        return mY >> 4;
    }

    function covers(x as Number, y as Number, slack as Number) as Boolean {
        return state == BOSS_FIGHTS && (x - aimX()).abs() < mSpreadX + slack && (y - aimY()).abs() < mSpreadY + slack;
    }

    // Whether a line from a point passes through the boss. dx and dy are its direction in 256ths.
    function crossed(x as Number, y as Number, dx as Number, dy as Number) as Boolean {
        var gx = aimX() - x;
        var gy = aimY() - y;
        return gx * dx + gy * dy > 0 && ((gx * dy - gy * dx) >> 8).abs() < mSpreadY;
    }

    // How far along a straight line the boss is, or -1 when it misses. dx and dy are its direction in 256ths.
    function along(x as Number, y as Number, dx as Number, dy as Number) as Number {
        var gx = aimX() - x;
        var gy = aimY() - y;
        var half = (dx.abs() * mSpreadY + dy.abs() * mSpreadX) >> 8;
        var at = (gx * dx + gy * dy) >> 8;
        return at > 0 && ((gx * dy - gy * dx) >> 8).abs() <= half + Foes.near(at, dx, dy) ? at : -1;
    }

    function hit(damage as Number) as Void {
        if (state != BOSS_FIGHTS) { return; }
        var world = mWorld as World;
        var before = hp;
        hp -= damage;
        mFlash = 60;
        if (before * 2 > full && hp * 2 <= full) { crack(world); }
        if (hp <= 0) {
            hp = 0;
            state = BOSS_BURNS;
            mMs = 0;
            world.reward(5000, aimX(), aimY() - 60);
        }
    }

    function move(ms as Number) as Void {
        var world = mWorld as World;
        var before = mMs;
        mMs += ms;
        if (mFlash > 0) { mFlash -= ms; }
        if (state == BOSS_ARRIVES) {
            if (arrive(world, ms, before)) {
                state = BOSS_FIGHTS;
                mMs = 0;
            }
        } else if (state == BOSS_FIGHTS) {
            fight(world, ms, before);
        } else if (state == BOSS_BURNS) {
            if (before / 150 != mMs / 150) {
                world.explode(aimX() - mSpreadX + world.random() * mSpreadX / 128, aimY() - mSpreadY + world.random() * mSpreadY / 128, (mMs / 150) % 3 == 0);
            }
            if (mMs > 2600) { blowUp(world); }
        } else if (mMs > 1600) {
            world.end(WON);
        }
    }

    private function blowUp(world as World) as Void {
        state = BOSS_GONE;
        mMs = 0;
        for (var k = 0; k < 6; k++) { world.fx.boom(aimX() - mSpreadX + k * mSpreadX / 3, aimY() - mSpreadY / 2 + (k * 47) % (mSpreadY + 20), true); }
        world.fx.scrap(aimX(), aimY(), MAX_GIBS);
        world.foes.clear();
        world.shots.clear();
        world.shake(900);
        world.flash(260, 90);
        world.sound.play(SOUND_MEGA);
    }

    function draw(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        if (state == BOSS_GONE) { return; }
        var world = mWorld as World;
        var bucket = (aimX() - camX + SIDE_SPAN) >> 5;
        var lit = mFlash > 0 ? SOLO_FRONT : bucket >= 0 && bucket < SIDE_BUCKETS ? world.stage.side[bucket] : 0;
        var art = world.level.boss;
        if (lit != mLit) {
            mLit = lit;
            var palette = world.level.bossPalettes[lit];
            for (var i = art.buffers.size() - 1; i >= 0; i--) { art.buffers[i].setPalette(palette); }
        }
        paint(dc, world, art, camX, camY);
        if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
    }

    protected function part(dc as Graphics.Dc, art as Sprites, frame as Number, x as Number, y as Number) as Void {
        if (TIGHT) { art.stamp(dc, x * PX_MUL >> PX_SHIFT, y * PX_MUL >> PX_SHIFT, frame, LIT_NONE); }
        else { dc.drawBitmap(x + art.x[frame], y + art.y[frame], art.buffers[frame]); }
    }

    function light(stage as Stage) as Void {}

    // What the autopilot should do about it right now, as the player's bits, or 0.
    function dodge(hx as Number, hy as Number) as Number {
        return 0;
    }

    protected function away(hx as Number, from as Number) as Number {
        var world = mWorld as World;
        if (hx > from) { return hx < world.camX + SCREEN_W - 70 ? HELD_RIGHT : HELD_LEFT; }
        return hx > world.camX + 60 ? HELD_LEFT : HELD_RIGHT;
    }

    protected function crack(world as World) as Void {}

    protected function arrive(world as World, ms as Number, before as Number) as Boolean {
        return true;
    }

    protected function fight(world as World, ms as Number, before as Number) as Void {}

    protected function paint(dc as Graphics.Dc, world as World, art as Sprites, camX as Number, camY as Number) as Void {}
}

const TANK_GUN_X = -40;
const TANK_GUN_Y = -84;

// TERMS AND CONDITIONS. Walks in, shells, and never stops sending people.
class Tank extends Boss {
    private var mFloor as Number;
    private var mPost as Number;
    private var mRecoil as Number = 0;

    function initialize(world as World) {
        Boss.initialize(world, 150);
        mPost = world.level.width - 140;
        mFloor = world.level.groundAt(mPost);
        mX = (world.level.width + 140) << 4;
        mSpreadX = 110;
        mSpreadY = 55;
    }

    function reach() as Number {
        return (mX >> 4) - 136;
    }

    function aimX() as Number {
        return (mX >> 4) - 60;
    }

    function aimY() as Number {
        return mFloor - 62;
    }

    protected function crack(world as World) as Void {
        world.explode((mX >> 4) + TANK_GUN_X, mFloor + TANK_GUN_Y - 20, true);
        world.fx.scrap((mX >> 4) + TANK_GUN_X, mFloor + TANK_GUN_Y - 20, 6);
        say(world, 0);
    }

    protected function arrive(world as World, ms as Number, before as Number) as Boolean {
        mX -= 100 * ms >> 6;
        if (before / 340 != mMs / 340) { world.shake(70); }
        return mX >> 4 <= mPost;
    }

    protected function fight(world as World, ms as Number, before as Number) as Void {
        var x = mX >> 4;
        if (mRecoil > 0) { mRecoil -= ms; }
        var beat = wounded() ? 900 : 1250;
        if (before / beat != mMs / beat) {
            mRecoil = 220;
            var gx = x + TANK_GUN_X - 96;
            var gy = mFloor + TANK_GUN_Y - 28;
            var gap = gx - (world.hero.x >> 4);
            world.shots.add(ROCKET, gx, gy, -210, 210 * (mFloor - gy) / (gap < 60 ? 60 : gap), 3000, NO_TARGET, 0);
            world.fx.boom(gx - 6, gy, false);
            world.shake(130);
        }
        if (before / 2600 != mMs / 2600 && world.foes.count < 8) {
            world.foes.enter(SOLDIER, FROM_THE_RIGHT, 0, 0);
            world.foes.enter(world.random() < 110 ? QUAD : SOLDIER, FROM_THE_RIGHT, 40, 170);
        }
        if (wounded() && before / 190 != mMs / 190) { world.fx.puff(x + TANK_GUN_X + 16, mFloor + TANK_GUN_Y - 40, 14, -60); }
    }

    protected function paint(dc as Graphics.Dc, world as World, art as Sprites, camX as Number, camY as Number) as Void {
        var x = (mX >> 4) - camX;
        var ground = mFloor - camY;
        var walking = state == BOSS_ARRIVES;
        var shadows = world.art.shadows;
        part(dc, shadows, SHADOW_BOSS, x, ground);
        var bob = walking ? (mMs / 170 & 1) * 2 : (mMs >> 9 & 1);
        part(dc, art, 0, x, ground + bob);
        part(dc, art, 1, x, ground + bob);
        for (var i = 2; i < 6; i++) {
            var step = 0;
            var lift = 0;
            if (walking) {
                var phase = (mMs / 85 + (i & 1) * 4) & 7;
                step = phase < 4 ? phase * 2 - 3 : 11 - phase * 2;
                lift = phase >= 4 ? 4 : 0;
            }
            part(dc, art, i, x - step, ground - lift);
        }
        part(dc, art, wounded() ? 7 : 6, x + TANK_GUN_X + (mRecoil > 0 ? mRecoil / 22 : 0), ground + TANK_GUN_Y + bob);
    }
}

const CARRIER_HOVERS = 0;
const CARRIER_BOMBS = 1;
const CARRIER_UNLOADS = 2;

// NEXT DAY AIR. Flies beside the train: strafes, drops parcels along the roof, lets the small ones out.
class Carrier extends Boss {
    private var mFloor as Number;
    private var mMode as Number = CARRIER_HOVERS;
    private var mModeMs as Number = 0;
    private var mTurnedBack as Boolean = false;

    function initialize(world as World) {
        Boss.initialize(world, 190);
        mFloor = world.level.groundAt(world.level.width - 200);
        mX = (world.level.width + 260) << 4;
        mY = 96 << 4;
        mSpreadX = 130;
        mSpreadY = 52;
    }

    protected function crack(world as World) as Void {
        world.explode(aimX() + 60, aimY(), true);
        world.fx.scrap(aimX() + 60, aimY(), 6);
        say(world, 0);
    }

    protected function arrive(world as World, ms as Number, before as Number) as Boolean {
        mX -= 130 * ms >> 6;
        return mX >> 4 <= world.level.width - 150;
    }

    protected function fight(world as World, ms as Number, before as Number) as Void {
        var was = mModeMs;
        mModeMs += ms;
        var x = mX >> 4;
        var y = mY >> 4;
        var home = world.level.width - 150;
        var quick = wounded();
        var high = 104 + (Wave.at(mMs / 3) * 20 >> 8);
        if (mMode == CARRIER_HOVERS) {
            if (x < home) { mX += 120 * ms >> 6; }
            var beat = quick ? 620 : 860;
            if (was / beat != mModeMs / beat) {
                // The middle round goes at the hero, the others either side.
                var hero = world.hero;
                var dx = (hero.x >> 4) - x + 130;
                var dy = (hero.y >> 4) - 40 - y - 24;
                var far = Math.sqrt(dx * dx + dy * dy).toNumber() + 1;
                for (var k = -1; k <= 1; k++) {
                    world.shots.add(ORB, x - 130, y + 24, (dx * 180 - dy * k * 50) / far, (dy * 180 + dx * k * 50) / far, 3200, NO_TARGET, 0);
                }
                world.sound.play(SOUND_CHIRP);
            }
            if (mModeMs > 3000) { change(world.random() < 128 || world.foes.count > 3 ? CARRIER_BOMBS : CARRIER_UNLOADS); }
        } else if (mMode == CARRIER_BOMBS) {
            high = 78;
            var speed = quick ? 230 : 180;
            if (!mTurnedBack) {
                mX -= speed * ms >> 6;
                mTurnedBack = x < world.camX + 70;
            } else {
                mX += speed * ms >> 6;
                if (x >= home) { change(CARRIER_HOVERS); }
            }
            if (was / 470 != mModeMs / 470) { world.shots.add(PARCEL, x - 20, y + 62, mTurnedBack ? 40 : -40, 0, 4000, NO_TARGET, 0); }
        } else {
            high = 120;
            if (was / 700 != mModeMs / 700 && mModeMs < 2300) { world.foes.spawn(QUAD, x - 10, y + 70, -1); }
            if (mModeMs > 2900) { change(CARRIER_HOVERS); }
        }
        mY += (high - y) * ms * 16 / 420;
        if (quick && before / 190 != mMs / 190) { world.fx.puff(x + 60, y - 10, 34, -40); }
    }

    private function change(mode as Number) as Void {
        mMode = mode;
        mModeMs = 0;
        mTurnedBack = false;
    }

    function dodge(hx as Number, hy as Number) as Number {
        var from = (mX >> 4) - 20;
        return mMode == CARRIER_BOMBS && (hx - from).abs() < 90 ? away(hx, from) : 0;
    }

    protected function paint(dc as Graphics.Dc, world as World, art as Sprites, camX as Number, camY as Number) as Void {
        var x = (mX >> 4) - camX;
        var y = (mY >> 4) - camY;
        part(dc, world.art.shadows, SHADOW_BOSS, x, mFloor - camY);
        var rotor = 4 + (mMs >> 5 & 1);
        part(dc, art, rotor, x - 100, y - 58);
        part(dc, art, rotor, x + 92, y - 58);
        if (mMode == CARRIER_UNLOADS) { part(dc, art, 6, x - 6, y + 84); }
        var body = wounded() ? 2 : 0;
        part(dc, art, body, x, y);
        part(dc, art, body + 1, x, y);
        rotor = 9 - rotor;
        part(dc, art, rotor, x - 72, y - 66);
        part(dc, art, rotor, x + 63, y - 66);
    }
}

const PYTHON_WEAVES = 0;
const PYTHON_AIMS = 1;
const PYTHON_LUNGES = 2;
const PYTHON_BITES = 3;
const PYTHON_RECOILS = 4;
const PYTHON_SPITS = 5;
const PYTHON_LINKS = 7;

// PYTHON. Comes out of the hole in the wall on a neck that has no end, and indents things.
class Python extends Boss {
    private var mFloor as Number;
    private var mHoleX as Number;
    private var mHoleY as Number;
    private var mMode as Number = PYTHON_WEAVES;
    private var mModeMs as Number = 0;
    private var mFromX as Number = 0;
    private var mFromY as Number = 0;
    private var mToX as Number = 0;
    private var mToY as Number = 0;
    private var mTailX as Number = 0;
    private var mTailMs as Number = 0;

    function initialize(world as World) {
        Boss.initialize(world, 170);
        var level = world.level;
        mFloor = level.groundAt(level.width - 330);
        mHoleX = level.width - 330;
        mHoleY = mFloor - 190;
        mX = mHoleX << 4;
        mY = mHoleY << 4;
        mSpreadX = 58;
        mSpreadY = 50;
    }

    private function restX() as Number {
        return mHoleX - 40 + (Wave.at(mMs / 3) * 70 >> 8);
    }

    private function restY() as Number {
        return mHoleY + 34 + (Wave.at(mMs / 2 + 200) * 46 >> 8);
    }

    protected function crack(world as World) as Void {
        world.explode(aimX(), aimY(), true);
        world.fx.scrap(aimX(), aimY(), 6);
        say(world, 0);
    }

    protected function arrive(world as World, ms as Number, before as Number) as Boolean {
        if (before / 200 != mMs / 200 && mMs < 1400) {
            world.shake(120);
            world.fx.puff(mHoleX - 40 + world.random() / 3, mHoleY + 40, 0, 40);
        }
        if (mMs > 1200) { follow(ms, 300); }
        return mMs > 2400;
    }

    private function follow(ms as Number, lag as Number) as Void {
        mX += (restX() - (mX >> 4)) * ms * 16 / lag;
        mY += (restY() - (mY >> 4)) * ms * 16 / lag;
    }

    private function change(mode as Number) as Void {
        mMode = mode;
        mModeMs = 0;
        mFromX = mX;
        mFromY = mY;
    }

    protected function fight(world as World, ms as Number, before as Number) as Void {
        var was = mModeMs;
        mModeMs += ms;
        var hero = world.hero;
        var quick = wounded();
        if (mMode == PYTHON_WEAVES) {
            follow(ms, 260);
            if (mModeMs > (quick ? 900 : 1500)) { change(world.random() < 120 ? PYTHON_SPITS : PYTHON_AIMS); }
        } else if (mMode == PYTHON_AIMS) {
            // Draws back and opens its mouth, so there is time to move.
            mX += 60 * ms >> 6;
            mY -= 40 * ms >> 6;
            if (mModeMs > (quick ? 420 : 620)) {
                mToX = hero.x;
                mToY = hero.y - (36 << 4);
                change(PYTHON_LUNGES);
                world.sound.play(SOUND_BARK);
            }
        } else if (mMode == PYTHON_LUNGES) {
            var t = mModeMs > 300 ? 300 : mModeMs;
            mX = mFromX + (mToX - mFromX) * t / 300;
            mY = mFromY + (mToY - mFromY) * t / 300;
            if (hero.touches(mX >> 4, mY >> 4, 26)) { hero.hurt(); }
            if (t == 300) {
                change(PYTHON_BITES);
                world.shake(180);
                world.fx.spray(mX >> 4, mY >> 4, 5);
            }
        } else if (mMode == PYTHON_BITES) {
            if (mModeMs > 520) { change(PYTHON_RECOILS); }
        } else if (mMode == PYTHON_RECOILS) {
            follow(ms, 240);
            if (mModeMs > 700) { change(PYTHON_WEAVES); }
        } else {
            follow(ms, 400);
            var beat = quick ? 260 : 340;
            if (mModeMs > 400 && was / beat != mModeMs / beat) { world.shots.aim((mX >> 4) - 54, (mY >> 4) + 14, 200, 40); }
            if (mModeMs > 1700) { change(PYTHON_WEAVES); }
        }
        if (!quick) { return; }
        if (before / 160 != mMs / 160) { world.fx.puff(mX >> 4, (mY >> 4) - 30, 10, -50); }
        strikeWithTail(world, ms);
    }

    function dodge(hx as Number, hy as Number) as Number {
        if (mTailX > 0 && mTailMs < 1700 && (hx - mTailX).abs() < 50) { return away(hx, mTailX); }
        if (mMode == PYTHON_LUNGES || mMode == PYTHON_BITES) {
            return (hx - (mToX >> 4)).abs() < 80 ? away(hx, (mToX >> 4) + 10) | (mModeMs < 60 ? TAP_JUMP : 0) : 0;
        }
        return hx > mHoleX - 70 ? HELD_LEFT : 0;
    }

    // The other end comes up through the floor where the hero was standing.
    private function strikeWithTail(world as World, ms as Number) as Void {
        var before = mTailMs;
        mTailMs += ms;
        if (mTailMs > 4200) {
            mTailMs = 0;
            mTailX = world.hero.x >> 4;
        } else if (mTailX > 0 && mTailMs < 800) {
            if (before / 130 != mTailMs / 130) { world.fx.puff(mTailX - 20 + world.random() / 6, mFloor - 6, 0, -30); }
        } else if (mTailX > 0 && mTailMs < 1700 && world.hero.touches(mTailX, mFloor - tailUp() / 2, 10)) {
            world.hero.hurt();
        }
    }

    private function tailUp() as Number {
        var t = mTailMs - 800;
        return t < 0 || t > 900 ? 0 : t < 150 ? t * 92 / 150 : t > 700 ? (900 - t) * 92 / 200 : 92;
    }

    protected function paint(dc as Graphics.Dc, world as World, art as Sprites, camX as Number, camY as Number) as Void {
        var hx = mX >> 4;
        var hy = mY >> 4;
        // The neck is a curve from the hole to the head, bowed upwards as the head comes near the floor.
        var bendX = (mHoleX + hx) / 2 + (Wave.at(mMs / 2) * 26 >> 8);
        var bendY = (mHoleY < hy ? mHoleY : hy) - 50 + (hx - mHoleX).abs() / 6;
        var link = wounded() ? 4 : 3;
        for (var k = 0; k < PYTHON_LINKS; k++) {
            var u = PYTHON_LINKS - k;
            var x = (u * u * mHoleX + 2 * u * k * bendX + k * k * hx) / (PYTHON_LINKS * PYTHON_LINKS);
            var y = (u * u * mHoleY + 2 * u * k * bendY + k * k * hy) / (PYTHON_LINKS * PYTHON_LINKS);
            part(dc, art, k % 3 == 1 ? link : 3, x - camX, y - camY);
        }
        var open = mMode == PYTHON_AIMS || mMode == PYTHON_LUNGES || mMode == PYTHON_SPITS && mModeMs > 250;
        part(dc, art, open ? 1 : wounded() ? 2 : 0, hx - camX, hy - camY);
        var up = mTailX > 0 ? tailUp() : 0;
        if (up > 0) {
            for (var y = 0; y < up; y += 30) { part(dc, art, 5, mTailX - camX, mFloor - y - camY); }
        }
    }
}

const SPIDER_CLIMBS = 0;
const SPIDER_FOAMS = 1;
const SPIDER_CROUCHES = 2;
const SPIDER_DROPS = 3;
const SPIDER_RESTS = 4;
const SPIDER_LEGS = 4;
const LEG_LENGTH = 66;

// STREAK FREE. Cleans windows. The hero is a streak.
class Spider extends Boss {
    private var mFloor as Number;
    private var mMode as Number = SPIDER_CLIMBS;
    private var mModeMs as Number = 0;
    private var mToX as Number;
    private var mSweepX as Number = -200;
    private var mSweepWay as Number = 1;
    private var mSweepMs as Number = 0;
    private var mFootX as Array<Number> = [0, 0, 0, 0];
    private var mFootY as Array<Number> = [0, 0, 0, 0];

    private const HIP_X = [-44, 44, -36, 36];
    private const HIP_Y = [-20, -20, 26, 26];
    private const STAND_X = [-112, 112, -96, 96];
    private const STAND_Y = [-58, -58, 72, 72];

    function initialize(world as World) {
        Boss.initialize(world, 220);
        mFloor = world.level.surface(world.level.width / 2, 300);
        mToX = world.level.width / 2;
        mX = mToX << 4;
        mY = -120 << 4;
        mSpreadX = 60;
        mSpreadY = 58;
        for (var i = 0; i < SPIDER_LEGS; i++) {
            mFootX[i] = mToX + STAND_X[i];
            mFootY[i] = -100;
        }
    }

    protected function crack(world as World) as Void {
        world.explode(aimX(), aimY(), true);
        world.fx.scrap(aimX(), aimY(), 6);
        say(world, 0);
    }

    private function stepLegs(ms as Number) as Void {
        var x = mX >> 4;
        var y = mY >> 4;
        for (var i = 0; i < SPIDER_LEGS; i++) {
            // Each cup stays stuck to its pane until the body has moved on to the next one.
            var wantX = (x + STAND_X[i] + 24) / 48 * 48;
            var wantY = (y + STAND_Y[i] + 24) / 48 * 48;
            if (wantY > mFloor) { wantY = mFloor; }
            mFootX[i] += clamp(wantX - mFootX[i], ms * 6 / 10);
            mFootY[i] += clamp(wantY - mFootY[i], ms * 6 / 10);
        }
    }

    private function clamp(gap as Number, most as Number) as Number {
        return gap > most ? most : gap < -most ? -most : gap;
    }

    protected function arrive(world as World, ms as Number, before as Number) as Boolean {
        mY += 110 * ms >> 6;
        stepLegs(ms);
        if (before / 380 != mMs / 380) { world.sound.play(SOUND_SQUEAK); }
        return mY >> 4 >= 170;
    }

    private function change(mode as Number) as Void {
        mMode = mode;
        mModeMs = 0;
    }

    protected function fight(world as World, ms as Number, before as Number) as Void {
        var was = mModeMs;
        mModeMs += ms;
        var hero = world.hero;
        var x = mX >> 4;
        var quick = wounded();
        if (mMode == SPIDER_CLIMBS) {
            mX += clamp(mToX - x, 12) * (quick ? 14 : 10) * ms >> 6;
            mY += (168 + (Wave.at(mMs / 3) * 20 >> 8) - (mY >> 4)) * ms * 16 / 500;
            if (mModeMs > (quick ? 1000 : 1700)) {
                var luck = world.random();
                if (luck < 120) { change(SPIDER_FOAMS); }
                else { change(SPIDER_CROUCHES); }
            }
        } else if (mMode == SPIDER_FOAMS) {
            var beat = quick ? 150 : 230;
            if (mModeMs > 260 && was / beat != mModeMs / beat) {
                var gap = (hero.x >> 4) - x;
                world.shots.add(FOAM, x + (gap < 0 ? -30 : 30), (mY >> 4) + 50, gap + (world.random() - 128) / 2, -90 - world.random() / 3, 3000, NO_TARGET, 0);
            }
            if (mModeMs > 1500) { wander(world); }
        } else if (mMode == SPIDER_CROUCHES) {
            // Gets above the hero, and hangs there long enough to be noticed.
            if (mModeMs < 700) {
                mX += clamp((hero.x >> 4) - x, 20) * 12 * ms >> 6;
                mY += (96 - (mY >> 4)) * ms * 16 / 240;
            } else if (mModeMs > 950) {
                change(SPIDER_DROPS);
            }
        } else if (mMode == SPIDER_DROPS) {
            mY += 620 * ms >> 6;
            if (hero.touches(x, mY >> 4, 34)) { hero.hurt(); }
            if (mY >> 4 >= mFloor - 62) {
                mY = (mFloor - 62) << 4;
                world.shake(260);
                world.fx.spray(x - 50, mFloor - 6, 4);
                world.fx.spray(x + 50, mFloor - 6, 4);
                world.sound.play(SOUND_BOOM);
                change(SPIDER_RESTS);
            }
        } else if (mModeMs > (quick ? 700 : 1100)) {
            wander(world);
        }
        stepLegs(ms);
        sweep(world, ms);
        if (quick && before / 190 != mMs / 190) { world.fx.puff(x + 10, (mY >> 4) - 40, 10, -60); }
        if (before / 5200 != mMs / 5200 && world.foes.count < 4) {
            world.foes.enter(QUAD, FROM_THE_RIGHT, 0, 230);
            world.foes.enter(QUAD, FROM_THE_LEFT, 0, 250);
        }
    }

    function dodge(hx as Number, hy as Number) as Number {
        if (mSweepMs >= 3600 && (hx - mSweepX).abs() < 92 && (hx - mSweepX) * mSweepWay > 0) { return TAP_JUMP; }
        var x = mX >> 4;
        if ((mMode == SPIDER_CROUCHES && mModeMs > 600 || mMode == SPIDER_DROPS) && (hx - x).abs() < 110) { return hx > x && hx < 540 || hx < 110 ? HELD_RIGHT : HELD_LEFT; }
        return 0;
    }

    private function wander(world as World) as Void {
        mToX = 130 + world.random() * 380 / 255;
        change(SPIDER_CLIMBS);
    }

    // A squeegee the width of a door goes along the roof. Jump it.
    private function sweep(world as World, ms as Number) as Void {
        var before = mSweepMs;
        mSweepMs += ms;
        if (before < 3600 && mSweepMs >= 3600) {
            mSweepWay = -mSweepWay;
            mSweepX = mSweepWay > 0 ? world.camX - 60 : world.camX + SCREEN_W + 60;
            world.sound.play(SOUND_SQUEAK);
        }
        if (mSweepMs < 3600) { return; }
        mSweepX += mSweepWay * (wounded() ? 260 : 210) * ms / 1000;
        var gap = (world.hero.x >> 4) - mSweepX;
        if (gap.abs() < 40 && (world.hero.y >> 4) > mFloor - 26) { world.hero.hurt(); }
        if (mSweepX < -80 || mSweepX > world.level.width + 80) { mSweepMs = 0; }
    }

    protected function paint(dc as Graphics.Dc, world as World, art as Sprites, camX as Number, camY as Number) as Void {
        var x = (mX >> 4) - camX;
        var y = (mY >> 4) - camY;
        var limbs = world.level.extra;
        for (var i = 0; i < SPIDER_LEGS; i++) { drawLeg(dc, limbs, i, x, y, camX, camY); }
        if (mMode == SPIDER_DROPS || mMode == SPIDER_CROUCHES) { part(dc, world.art.shadows, SHADOW_BOSS, x, mFloor - camY); }
        part(dc, art, wounded() ? 1 : 0, x, y);
        if (mMode == SPIDER_FOAMS) { part(dc, limbs, 3, x + ((world.hero.x >> 4) - camX < x ? -34 : 34), y + 52); }
        if (mSweepMs >= 3600) {
            dc.setFill(0xFF303848);
            dc.fillRectangle(mSweepX - camX - 2, 0, 5, mFloor - camY - 50);
            part(dc, limbs, 2, mSweepX - camX, mFloor - camY - 28);
        }
    }

    // Two bones from the hip to the cup, with the knee bent outwards and up.
    private function drawLeg(dc as Graphics.Dc, limbs as Sprites, i as Number, x as Number, y as Number, camX as Number, camY as Number) as Void {
        var hx = x + HIP_X[i];
        var hy = y + HIP_Y[i];
        var dx = mFootX[i] - camX - hx;
        var dy = mFootY[i] - camY - hy;
        var far = Math.sqrt(dx * dx + dy * dy).toNumber() + 1;
        if (far > LEG_LENGTH * 2) {
            dx = dx * LEG_LENGTH * 2 / far;
            dy = dy * LEG_LENGTH * 2 / far;
            far = LEG_LENGTH * 2;
        }
        var bend = Math.sqrt(LEG_LENGTH * LEG_LENGTH - far * far / 4).toNumber();
        var out = HIP_X[i] < 0 ? 1 : -1;
        var kx = hx + dx / 2 + out * dy * bend / far;
        var ky = hy + dy / 2 - out * dx * bend / far;
        drawBone(dc, limbs, 1, kx, ky, hx + dx, hy + dy);
        drawBone(dc, limbs, 0, hx, hy, kx, ky);
    }

    private function drawBone(dc as Graphics.Dc, limbs as Sprites, which as Number, x0 as Number, y0 as Number, x1 as Number, y1 as Number) as Void {
        var turn = Math.round(Math.atan2(x0 - x1, y1 - y0) * TURNS / (2 * Math.PI)).toNumber() & (TURNS - 1);
        dc.drawBitmap2((x0 + x1) / 2 + limbs.x[which], (y0 + y1) / 2 + limbs.y[which], limbs.buffers[which], (mWorld as World).level.boneTurns[which][turn]);
    }
}

const HAND_FLOATS = 0;
const HAND_STALKS = 1;
const HAND_SLAMS = 2;
const HAND_STAYS = 3;
const HAND_POINTS = 4;
const HAND_FIRES = 5;

const FACE_SMILE = 0;
const FACE_DISAPPOINTED = 1;
const FACE_FURIOUS = 2;
const FACE_DIZZY = 3;
const FACE_CRYING = 4;
const FACE_WINK = 5;

// M.U.M. A face the size of a room and two rubber gloves. Kind, then disappointed, then furious,
// then in tears, then dizzy.
class Mum extends Boss {
    private var mFloor as Number;
    private var mHomeX as Number;
    private var mHomeY as Number;
    private var mFace as Number = FACE_SMILE;
    private var mPhase as Number = 0;
    private var mHandX as Array<Number> = [0, 0];
    private var mHandY as Array<Number> = [0, 0];
    private var mHandMode as Array<Number> = [HAND_FLOATS, HAND_FLOATS];
    private var mHandMs as Array<Number> = [0, -1400];
    private var mGazeMs as Number = 0;
    private var mGazeX as Number = 0;

    function initialize(world as World) {
        Boss.initialize(world, 270);
        var level = world.level;
        mFloor = level.groundAt(level.width - 330);
        mHomeX = level.width - 330;
        mHomeY = mFloor - 230;
        mX = mHomeX << 4;
        mY = mHomeY << 4;
        mSpreadX = 120;
        mSpreadY = 100;
        for (var h = 0; h < 2; h++) {
            mHandX[h] = (mHomeX + (h == 0 ? -190 : 190)) << 4;
            mHandY[h] = (mFloor + 160) << 4;
        }
    }

    protected function arrive(world as World, ms as Number, before as Number) as Boolean {
        if (before == 0) { say(world, 0); }
        if (before / 300 != mMs / 300) { world.shake(60); }
        for (var h = 0; h < 2; h++) { floatHand(h, ms, 500); }
        if (mMs > 2600) { mFace = FACE_WINK; }
        return mMs > 3400;
    }

    function hit(damage as Number) as Void {
        var before = hp;
        Boss.hit(damage);
        var world = mWorld as World;
        if (before * 10 > full * 7 && hp * 10 <= full * 7) { mood(world, 1, FACE_FURIOUS); }
        else if (before * 10 > full * 4 && hp * 10 <= full * 4) { mood(world, 2, FACE_CRYING); }
        else if (before * 100 > full * 17 && hp * 100 <= full * 17) { mood(world, 3, FACE_DIZZY); }
    }

    private function mood(world as World, phase as Number, face as Number) as Void {
        mPhase = phase;
        mFace = face;
        mGazeMs = 0;
        say(world, phase);
        world.explode(aimX() - 90 + phase * 60, aimY() - 40, true);
        world.fx.scrap(aimX(), aimY(), 6);
        world.shake(500);
        world.items.drop(phase == 2 ? ITEM_LUNCH : ITEM_SPREADSHEET + world.random() % 4, world.camX + 120 + world.random() / 2, mFloor - 150);
    }

    private function floatHand(h as Number, ms as Number, lag as Number) as Void {
        var sway = Wave.at(mMs / 4 + h * 380);
        var wantX = (mX >> 4) + (h == 0 ? -200 : 196) + (sway * 16 >> 8);
        var wantY = mFloor - 150 + (Wave.at(mMs / 3 + h * 500) * 26 >> 8);
        mHandX[h] += (wantX - (mHandX[h] >> 4)) * ms * 16 / lag;
        mHandY[h] += (wantY - (mHandY[h] >> 4)) * ms * 16 / lag;
    }

    protected function fight(world as World, ms as Number, before as Number) as Void {
        if (mPhase == 0 && mFlash > 0 && mMs > 5000) { mFace = FACE_DISAPPOINTED; }
        var loose = mPhase == 3 ? 60 : 8;
        mX = (mHomeX << 4) + (Wave.at(mMs / (mPhase == 3 ? 2 : 5)) * loose >> 4);
        mY = (mHomeY << 4) + (Wave.at(mMs / 3 + 256) * (mPhase == 3 ? 22 : 5) >> 4);
        for (var h = 0; h < 2; h++) { moveHand(world, h, ms); }
        if (mPhase == 1 || mPhase == 3) { gaze(world, ms); }
        if (mPhase == 2 && before / 170 != mMs / 170) {
            world.shots.add(TEAR, world.camX + 30 + world.random() * 406 / 255, world.camY + 40, 0, 30, 5000, NO_TARGET, 0);
        }
        var beat = mPhase == 3 ? 3000 : 5200;
        if (before / beat != mMs / beat && world.foes.count < 5) {
            world.foes.enter(QUAD, FROM_THE_LEFT, 0, 220);
            world.foes.enter(mPhase >= 2 ? GUNQUAD : QUAD, FROM_THE_RIGHT, 30, 240);
        }
        if (mPhase > 0 && before / 230 != mMs / 230) { world.fx.puff(aimX() - 100 + world.random() * 200 / 255, aimY() - 90, 0, -50); }
    }

    private function moveHand(world as World, h as Number, ms as Number) as Void {
        var hero = world.hero;
        var mode = mHandMode[h];
        mHandMs[h] += ms;
        var time = mHandMs[h];
        var hx = hero.x >> 4;
        if (mode == HAND_FLOATS) {
            floatHand(h, ms, 420);
            if (time > (mPhase == 0 ? 2500 : 1700)) {
                turnHand(h, world.random() < 150 || hx > (mHandX[h] >> 4) - 60 ? HAND_STALKS : HAND_POINTS);
            }
        } else if (mode == HAND_STALKS) {
            mHandX[h] += (hx - (mHandX[h] >> 4)) * ms * 16 / 200;
            mHandY[h] += (mFloor - 240 - (mHandY[h] >> 4)) * ms * 16 / 160;
            if (time > 900) { turnHand(h, HAND_SLAMS); }
        } else if (mode == HAND_SLAMS) {
            if (time < 160) { return; }
            mHandY[h] += 900 * ms >> 6;
            if (hero.touches(mHandX[h] >> 4, mHandY[h] >> 4, 30)) { hero.hurt(); }
            if (mHandY[h] >> 4 >= mFloor - 44) {
                mHandY[h] = (mFloor - 44) << 4;
                world.shake(300);
                world.sound.play(SOUND_BOOM);
                world.fx.spray((mHandX[h] >> 4) - 40, mFloor - 6, 3);
                world.fx.spray((mHandX[h] >> 4) + 40, mFloor - 6, 3);
                turnHand(h, HAND_STAYS);
            }
        } else if (mode == HAND_STAYS) {
            if (time > 600) { turnHand(h, HAND_FLOATS); }
        } else if (mode == HAND_POINTS) {
            // Low enough to jump over.
            mHandY[h] += (mFloor - 28 - (mHandY[h] >> 4)) * ms * 16 / 180;
            if (time > 950) {
                turnHand(h, HAND_FIRES);
                world.sound.play(SOUND_LASER);
            }
        } else {
            if (hx < (mHandX[h] >> 4) - 40 && (hero.y >> 4) > mFloor - 32) { hero.hurt(); }
            if (time > 420) { turnHand(h, HAND_FLOATS); }
        }
    }

    function dodge(hx as Number, hy as Number) as Number {
        if (mGazeMs > 2600 && (hx - mGazeX).abs() < 90) { return away(hx, mGazeX); }
        for (var h = 0; h < 2; h++) {
            var x = mHandX[h] >> 4;
            if (mHandMode[h] == HAND_POINTS && mHandMs[h] > 800 || mHandMode[h] == HAND_FIRES) { return TAP_JUMP; }
            if ((mHandMode[h] == HAND_STALKS && mHandMs[h] > 650 || mHandMode[h] == HAND_SLAMS) && (hx - x).abs() < 90) { return away(hx, x); }
        }
        return hx > mHomeX - 220 ? HELD_LEFT : 0;
    }

    private function turnHand(h as Number, mode as Number) as Void {
        mHandMode[h] = mode;
        mHandMs[h] = 0;
    }

    // Her stare: a thin line that says where, then the beam.
    private function gaze(world as World, ms as Number) as Void {
        var before = mGazeMs;
        mGazeMs += ms;
        if (before < 2600 && mGazeMs >= 2600) { mGazeX = world.hero.x >> 4; }
        if (before < 3300 && mGazeMs >= 3300) { world.sound.play(SOUND_LASER); }
        if (mGazeMs > 3300) {
            var hx = world.hero.x >> 4;
            mGazeX += (hx > mGazeX ? 70 : -70) * ms / 1000;
            if ((hx - mGazeX).abs() < 22 && (world.hero.y >> 4) > mFloor - 100) { world.hero.hurt(); }
            if (before / 90 != mGazeMs / 90) { world.fx.spray(mGazeX, mFloor - 4, 1); }
        }
        if (mGazeMs > 4300) { mGazeMs = 0; }
    }

    function light(stage as Stage) as Void {
        if (state == BOSS_FIGHTS && mGazeMs > 3300) { stage.light(mGazeX, mFloor - 30, 190); }
        for (var h = 0; h < 2; h++) {
            if (mHandMode[h] == HAND_FIRES) { stage.light((mHandX[h] >> 4) - 150, mFloor - 40, 200); }
        }
    }

    protected function paint(dc as Graphics.Dc, world as World, art as Sprites, camX as Number, camY as Number) as Void {
        var x = (mX >> 4) - camX;
        var y = (mY >> 4) - camY;
        var body = mPhase >= 2 ? 4 : 0;
        for (var i = 0; i < 4; i++) { part(dc, art, body + i, x, y); }
        var faces = world.level.extra;
        var face = mFlash > 0 && mPhase > 0 && mPhase < 3 && (mMs >> 5 & 1) == 0 ? FACE_DISAPPOINTED : mFace;
        // It blinks out for a moment when the picture goes.
        if (state != BOSS_BURNS || (mMs >> 6 & 1) == 0) { part(dc, faces, face, x, y - 6); }
        if (state == BOSS_BURNS) { return; }
        for (var h = 0; h < 2; h++) {
            var mode = mHandMode[h];
            var hx = (mHandX[h] >> 4) - camX;
            var hy = (mHandY[h] >> 4) - camY;
            var frame = mode == HAND_SLAMS || mode == HAND_STAYS || mode == HAND_STALKS ? 9 : mode == HAND_POINTS || mode == HAND_FIRES ? 10 : mPhase == 3 ? 11 : 8;
            if (mode == HAND_STALKS || mode == HAND_SLAMS) { part(dc, world.art.shadows, SHADOW_UNDER, hx, mFloor - camY); }
            if (mode == HAND_POINTS && (mMs >> 6 & 1) == 0) {
                dc.setFill(0xFFFF4050);
                dc.fillRectangle(0, hy - 16, hx - 60, 2);
            }
            if (mode == HAND_FIRES) { beam(dc, hx - 60, hy - 16, -20, hy - 16); }
            part(dc, art, frame, hx, hy);
        }
        if (mGazeMs > 2600) {
            var gx = mGazeX - camX;
            var gy = mFloor - camY;
            if (mGazeMs > 3300) {
                beam(dc, x - 30, y - 14, gx, gy);
                beam(dc, x + 30, y - 14, gx, gy);
            } else if ((mMs >> 6 & 1) == 0) {
                dc.setStroke(0xFFFF4050);
                dc.setPenWidth(2);
                dc.drawLine(x, y - 14, gx, gy);
                dc.setPenWidth(1);
            }
        }
    }

    private function beam(dc as Graphics.Dc, x0 as Number, y0 as Number, x1 as Number, y1 as Number) as Void {
        dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
        Hero.drawBeam(dc, x0, y0, x1, y1, 6 + (mMs >> 5 & 1) * 2);
        dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
    }
}
