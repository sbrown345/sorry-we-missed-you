import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

const HERO_HP = 6;
const HERO_LIVES = 3;
const RUN_SPEED = 128;
const JUMP_SPEED = -410;
const SECOND_JUMP_SPEED = -360;
// Letting go of a jump slows it to this, so a tap is a hop and a hold is a leap.
const HOP_SPEED = -160;
const GUN_HEIGHT = 50;
const DUCK_GUN_HEIGHT = 29;
const TALL = 78;
const DUCK_TALL = 44;
const COYOTE_MS = 110;
const JUMP_BUFFER_MS = 140;
const STEP_UP = 20;
// Gravity adds one pixel a second for each of these, so it is the speed gained in a step too.
const LOOK_MS = 60;
const PLANT_MS = 600;
const SHOT_SPEED = 960;
const BURST = 5;

const AIM_LEVEL = 6;
const AIM_RECOIL = 7;
const AIM_DIAGONAL = 8;
const AIM_UP = 9;
const POSE_JUMP = 10;
const POSE_THROW = 11;
const POSE_AIR_FIRE = 12;
const POSE_FALL = 13;
const POSE_KNOCKED = 14;
const POSE_THUMB = 15;
const POSE_WATCH = 16;
const POSE_RIDE = 17;
const POSE_DUCK = 18;
const POSE_DUCK_FIRE = 19;
const HERO_FRAMES = 20;

const RIFLE = 0;
const SPREADSHEET = 1;
const LASER_POINTER = 2;
const HOT_TAKE = 3;
const PUSH_NOTIFICATION = 4;
const WEAPONS = 5;

const FALL_WORDS = "MIND THE GAP";
const KNOCKED_OUT = "KNOCKED OUT!";

const RIDE_TOP = 150;
const RIDE_FOOT = 344;

class Hero {
    var x as Number;
    var y as Number;
    var hp as Number = HERO_HP;
    var lives as Number = HERO_LIVES;
    var hits as Number = 0;
    var facing as Number = 1;
    var grounded as Boolean = true;
    var weapon as Number = RIFLE;
    var ammo as Array<Number> = [0, 0, 0, 0, 0];
    var muzzleX as Number = 0;
    var muzzleY as Number = 0;
    var muzzleMs as Number = 0;

    private var mWorld as World?;
    private var mVy as Number = 0;
    private var mWay as Number = 0;
    private var mLow as Boolean = false;
    private var mHeld as Number = 0;
    // Set while letting go can still shorten the jump.
    private var mLeaping as Boolean = false;
    private var mJumps as Number = 0;
    private var mAirMs as Number = 0;
    private var mWantMs as Number = 0;
    private var mRiding as Boolean = false;
    private var mStride as Number = 0;
    private var mIdleMs as Number = 0;
    private var mSafeMs as Number = 1500;
    private var mHurtMs as Number = 0;
    private var mDownMs as Number = 0;
    private var mSafeX as Number;
    private var mSafeY as Number;
    // Back from a hole he stands still for a moment, or a held button would run him straight into it again.
    private var mPlantMs as Number = 0;
    private var mBurst as Number = 0;
    private var mToward as Number = 0;
    private var mGapMs as Number = 0;
    private var mAim as Number = AIM_LEVEL;
    private var mAimMs as Number = 0;
    private var mThrowMs as Number = 0;
    private var mLobMs as Number = 0;
    private var mBeamMs as Number = 0;
    private var mBeamX as Number = 0;
    private var mBeamY as Number = 0;
    private var mLit as Array<Number> = new Array<Number>[HERO_FRAMES * 2];

    function initialize(world as World) {
        mWorld = world;
        x = world.level.startX << 4;
        y = world.level.startY << 4;
        mSafeX = x;
        mSafeY = y;
        mRiding = world.flying;
        // -1 makes the first draw of each pose set its palette: another level may have left it lit.
        for (var i = 0; i < mLit.size(); i++) { mLit[i] = -1; }
    }

    function close() as Void {
        mWorld = null;
    }

    // The ride ends over the first floor of the level, and that's where a missed landing leads back to.
    function leaveRide() as Void {
        var level = (mWorld as World).level;
        var px = (mWorld as World).camX + 50;
        while (px < level.width && !level.firm(px, level.surface(px, 0))) { px += 16; }
        mSafeX = px << 4;
        mSafeY = level.surface(px, 0) << 4;
        mRiding = false;
        grounded = false;
        mVy = -330;
        mJumps = 1;
        mAirMs = COYOTE_MS;
    }

    function down() as Boolean {
        return mDownMs > 0;
    }

    function safe() as Boolean {
        return mSafeMs > 0;
    }

    function airborne() as Boolean {
        return !grounded;
    }

    function falling() as Boolean {
        return !grounded && mVy > 40;
    }

    function canLeap() as Boolean {
        return mJumps < 2;
    }

    function rising() as Boolean {
        return !grounded && mVy < 0;
    }

    // Whether he comes down on a floor if he keeps going this way from here, after another jump or without one.
    // It takes the same steps as walk, but longer ones.
    function lands(way as Number, again as Boolean) as Boolean {
        var world = mWorld as World;
        var level = world.level;
        var px = x >> 4;
        var py = y >> 4;
        var vy = again ? SECOND_JUMP_SPEED : mVy;
        var least = world.camX + 34;
        var stride = way * RUN_SPEED * LOOK_MS / 1000;
        while (py < level.height) {
            var next = px + stride;
            if (way != 0 && next > least && level.groundAt(next + way * 10) >= py - STEP_UP) { px = next; }
            vy += LOOK_MS;
            if (vy > 620) { vy = 620; }
            var to = py + vy * LOOK_MS / 1000;
            if (vy > 0) {
                var row = level.surface(px, py);
                if (to >= row && level.surface(px - 8, row - STEP_UP) <= row + STEP_UP && level.surface(px + 8, row - STEP_UP) <= row + STEP_UP) { return true; }
            }
            py = to;
        }
        return false;
    }

    // The floor under the hero, or the lift.
    private function footing(px as Number, py as Number) as Number {
        var world = mWorld as World;
        var row = world.level.surface(px, py);
        var lifts = world.level.lifts;
        for (var i = 0; i < lifts.size(); i++) {
            if ((lifts[i][0] - px).abs() > LIFT_HALF) { continue; }
            var lift = world.level.liftRow(lifts[i], world.clock);
            if (lift >= py && lift < row) { row = lift; }
        }
        return row;
    }

    function move(ms as Number, bits as Number) as Void {
        var world = mWorld as World;
        if (mSafeMs > 0) { mSafeMs -= ms; }
        if (mHurtMs > 0) { mHurtMs -= ms; }
        if (mThrowMs > 0) { mThrowMs -= ms; }
        if (mLobMs > 0) { mLobMs -= ms; }
        if (mAimMs > 0) { mAimMs -= ms; }
        if (muzzleMs > 0) { muzzleMs -= ms; }
        if (mBeamMs > 0) { mBeamMs -= ms; }
        if (mGapMs > 0) { mGapMs -= ms; }
        if (mDownMs > 0) {
            mDownMs -= ms;
            bits = 0;
            if (mDownMs <= 0) { rise(world); }
        }
        if (mPlantMs > 0) {
            mPlantMs -= ms;
            bits &= ~(HELD_LEFT | HELD_RIGHT);
        }
        mWay = (bits & HELD_LEFT) != 0 ? -1 : (bits & HELD_RIGHT) != 0 ? 1 : 0;
        mLow = (bits & HELD_DOWN) != 0 && grounded && !mRiding;
        if (mLow) { mWay = 0; }
        mHeld = bits;
        if ((bits & TAP_JUMP) != 0) { mWantMs = JUMP_BUFFER_MS; }
        if (mRiding) { fly(world, ms); } else { walk(world, ms); }
        if ((bits & TAP_SWAP) != 0) { swap(world); }
        var toward = bits & TOWARD;
        if (toward != 0 || (bits & (TAP_FIRE | HELD_FIRE)) != 0) { mToward = toward; }
        if (toward != 0) {
            var side = Math.cos(Aim.radians(toward));
            if (side > 0.1) { facing = 1; } else if (side < -0.1) { facing = -1; }
        }
        if ((bits & TAP_BOMB) != 0) { lob(world); }
        if ((bits & TAP_FIRE) != 0) { mBurst = weapon == RIFLE ? BURST : 1; }
        if ((bits & HELD_FIRE) != 0 && mBurst == 0) { mBurst = 1; }
        if (bits == 0 && grounded) { mIdleMs += ms; } else { mIdleMs = 0; }
        if (mBurst > 0 && mGapMs <= 0) {
            mBurst--;
            fire(world);
        }
    }

    private function steer(world as World, ms as Number) as Void {
        var next = x + (mWay * RUN_SPEED * ms >> 6);
        var least = (world.camX + 34) << 4;
        var most = (world.camX + SCREEN_W - 40) << 4;
        var b = world.boss;
        if (b != null && most > b.reach() << 4) { most = b.reach() << 4; }
        next = next < least ? least : next > most ? most : next;
        // Solid ground higher than a step is a wall.
        if (!mRiding && next != x && world.level.groundAt((next >> 4) + mWay * 10) < (y >> 4) - STEP_UP) { next = x < least ? least : x; }
        x = next;
        if (mWay != 0) {
            mStride += ms;
            if (mAimMs <= 0) { facing = mWay; }
        }
    }

    // On the hijacked drone: every jump is a push upwards, and it sinks in between.
    private function fly(world as World, ms as Number) as Void {
        x += world.flying ? (FLIGHT_SPEED * ms >> 6) : 0;
        steer(world, ms);
        if (mWantMs > 0) {
            mWantMs = 0;
            mVy = -215;
            world.sound.play(SOUND_JUMP);
        }
        // A finger kept at the top climbs, and one at the bottom dives.
        if ((mHeld & HELD_JUMP) != 0 && mVy > -150) { mVy = -150; }
        mVy += ((mHeld & HELD_DOWN) != 0 ? 1200 : 300) * ms / 1000;
        if (mVy > 150) { mVy = 150; }
        y += mVy * ms >> 6;
        if (y > RIDE_FOOT << 4) {
            y = RIDE_FOOT << 4;
            mVy = 0;
        } else if (y < RIDE_TOP << 4) {
            y = RIDE_TOP << 4;
            mVy = 0;
        }
    }

    private function walk(world as World, ms as Number) as Void {
        steer(world, ms);
        var px = x >> 4;
        if (grounded) {
            var row = footing(px, (y >> 4) - STEP_UP);
            if (row - (y >> 4) <= STEP_UP) {
                y = row << 4;
                mAirMs = 0;
                mJumps = 0;
                if (world.level.firm(px, row)) {
                    mSafeX = x;
                    mSafeY = y;
                }
            } else {
                grounded = false;
                mVy = 0;
            }
        }
        if (mWantMs > 0) {
            mWantMs -= ms;
            if (grounded || mJumps == 0 && mAirMs < COYOTE_MS) { leap(world, JUMP_SPEED); }
            else if (mJumps == 1 || mJumps == 0) { leap(world, SECOND_JUMP_SPEED); mJumps = 2; }
        }
        if (grounded) { return; }
        mAirMs += ms;
        if (mLeaping && (mHeld & HELD_JUMP) == 0) {
            mLeaping = false;
            if (mVy < HOP_SPEED) { mVy = HOP_SPEED; }
        }
        var from = y >> 4;
        mVy += GRAVITY * ms / 1000;
        if (mVy > 620) { mVy = 620; }
        y += mVy * ms >> 6;
        if (mVy > 0) {
            var row = footing(px, from);
            if (y >> 4 >= row) {
                y = row << 4;
                grounded = true;
                mJumps = 0;
            }
        }
        if (y >> 4 > world.level.height + 90) { drown(world); }
    }

    private function leap(world as World, speed as Number) as Void {
        mVy = speed;
        mLeaping = true;
        mLow = false;
        grounded = false;
        mWantMs = 0;
        mJumps++;
        world.sound.play(SOUND_JUMP);
    }

    // Down a hole: it costs a hit, and the hero is back where he last had floor on both sides. The view goes
    // back with him: a spot picked further on might have nothing under it, and the hole would take every life.
    private function drown(world as World) as Void {
        x = mSafeX;
        y = mSafeY;
        mVy = 0;
        grounded = true;
        mJumps = 0;
        mAirMs = 0;
        mPlantMs = PLANT_MS;
        mSafeMs = 0;
        world.lookBack(x >> 4, y >> 4);
        hurt();
        world.hud.popup(FALL_WORDS, x >> 4, (y >> 4) - 110, world.clock);
    }

    function hurt() as Void {
        var world = mWorld as World;
        if (mSafeMs > 0 || mDownMs > 0 || world.state != PLAYING) { return; }
        mSafeMs = 1300;
        mHurtMs = 260;
        hits++;
        hp--;
        world.combo = 0;
        world.shake(120);
        world.sound.play(SOUND_HURT);
        if (hp <= 0) {
            hp = 0;
            mDownMs = 1600;
            lives--;
            var px = x >> 4;
            var py = y >> 4;
            for (var i = -2; i <= 2; i++) { world.fx.puff(px + i * 18, py - 20, i * 40, -30); }
            world.hud.popup(KNOCKED_OUT, px, py - 100, world.clock);
            world.shake(260);
            world.shove(px + 10, py - 30);
        }
    }

    private function rise(world as World) as Void {
        if (lives <= 0) {
            mDownMs = 100000;
            world.end(LOST);
            return;
        }
        hp = HERO_HP;
        mSafeMs = 2600;
    }

    function heal(by as Number) as Void {
        hp += by;
        if (hp > HERO_HP) { hp = HERO_HP; }
    }

    function touches(px as Number, py as Number, reach as Number) as Boolean {
        var gap = (x >> 4) - px;
        var rise = (y >> 4) - py;
        return gap < 16 + reach && gap > -16 - reach && rise > -reach && rise < (mLow ? DUCK_TALL : TALL) + reach;
    }

    function arm(which as Number, rounds as Number) as Void {
        ammo[which] += rounds;
        weapon = which;
        mBurst = 0;
    }

    private function swap(world as World) as Void {
        for (var i = 1; i < WEAPONS; i++) {
            var next = (weapon + i) % WEAPONS;
            if (next == RIFLE || ammo[next] > 0) {
                weapon = next;
                break;
            }
        }
        mBurst = 0;
        world.sound.play(SOUND_SWAP);
    }

    private function lob(world as World) as Void {
        if (mLobMs > 0) { return; }
        mLobMs = 520;
        mThrowMs = 230;
        world.shots.add(GRENADE, (x >> 4) + facing * 14, (y >> 4) - 66, facing * 215, -330, 1500, NO_TARGET, 0);
    }

    // The rifle fires dead straight the way the player points. The other weapons, and the autopilot, take aim at
    // the nearest thing that way, or ahead. A round carries its target and the time it needs to get
    // there, so rounds in flight are never tested against every foe.
    private function fire(world as World) as Void {
        var hx = x >> 4;
        var hy = (y >> 4) - (mLow ? DUCK_GUN_HEIGHT : GUN_HEIGHT);
        var foes = world.foes;
        var wx = facing * 256;
        var wy = 0;
        if (mToward != 0) {
            var way = Aim.radians(mToward);
            wx = Math.round(Math.cos(way) * 256).toNumber();
            wy = -Math.round(Math.sin(way) * 256).toNumber();
        }
        var b = world.boss;
        var straight = weapon == RIFLE && mToward != 0;
        var target;
        var tx;
        var ty;
        if (straight) {
            target = foes.crossed(hx, hy, wx, wy);
            var reach = foes.reach;
            var bossAt = b != null && b.fights() ? b.along(hx, hy, wx, wy) : -1;
            if (bossAt > 0 && bossAt < reach) {
                target = BOSS_TARGET;
                reach = bossAt;
            }
            tx = hx + (wx * reach >> 8);
            ty = hy + (wy * reach >> 8);
        } else {
            target = mToward == 0 ? foes.nearest(hx, hy, facing) : foes.toward(hx, hy, wx, wy);
            tx = target == NO_TARGET ? hx + wx * 400 / 256 : foes.aimX;
            ty = target == NO_TARGET ? hy + wy * 400 / 256 : foes.aimY;
            var gap = target == NO_TARGET ? 440 : mToward == 0 ? (tx - hx).abs() : ((tx - hx) * wx + (ty - hy) * wy) >> 8;
            if (b != null && b.fights() && inSights(b, hx, hy, wx, wy, gap)) {
                target = BOSS_TARGET;
                tx = b.aimX() + (world.random() >> 3) - 16;
                ty = b.aimY() + (world.random() >> 3) - 16;
            }
        }
        var dx = (tx - hx) * facing;
        var up = hy - ty;
        mAim = mLow || up * 2 < dx ? AIM_LEVEL : up < dx * 2 ? AIM_DIAGONAL : AIM_UP;
        var frame = pose(mLow ? POSE_DUCK_FIRE : mAim);
        var art = world.art.hero;
        var mx = hx + ((facing > 0 ? art.x[frame] + art.width[frame] : art.x[frame]) << PX_SHIFT) / PX_MUL;
        var my = mAim == AIM_LEVEL ? hy : (y >> 4) + (art.y[frame] << PX_SHIFT) / PX_MUL + 6;
        if (mAim == AIM_UP) { mx = hx + facing * 10; }
        dx = tx - mx;
        var dy = ty - my;
        var far = Math.sqrt(dx * dx + dy * dy).toNumber() + 1;
        muzzleX = mx;
        muzzleY = my;
        muzzleMs = 46;
        mAimMs = 260;
        var shots = world.shots;
        var flight = target == NO_TARGET ? 480 : far * 1000 / SHOT_SPEED;
        if (straight) {
            var left = (dx * wx + dy * wy) >> 8;
            flight = target == NO_TARGET ? 480 : left > 0 ? left * 1000 / SHOT_SPEED : 1;
            dx = wx;
            dy = wy;
            far = 256;
        }
        if (weapon == RIFLE) {
            shots.add(mAim == AIM_LEVEL && dy * dy * 40 < dx * dx ? TRACER : PELLET, mx, my, dx * SHOT_SPEED / far, dy * SHOT_SPEED / far + (world.random() >> 3) - 16, flight, target, 1);
            mGapMs = 74;
            world.sound.play(SOUND_SHOT);
            return;
        }
        if (weapon == SPREADSHEET) {
            for (var i = -2; i <= 2; i++) {
                var vx = (dx * SHOT_SPEED - dy * i * 150) / far;
                var vy = (dy * SHOT_SPEED + dx * i * 150) / far;
                var id = i == 0 ? target : foes.along(mx, my, vx, vy);
                shots.add(PELLET, mx, my, vx, vy, id == NO_TARGET ? 420 : i == 0 ? flight : foes.aimMs, id, 2);
            }
            // At arm's length the whole fan lands on the one target.
            if (far < 120 && target != NO_TARGET) { foes.strike(target, 4, true); }
            if (target == BOSS_TARGET && b != null) { b.hit(3); }
            mGapMs = 330;
            world.sound.play(SOUND_SPREAD);
        } else if (weapon == LASER_POINTER) {
            mBeamX = mx + dx * 460 / far;
            mBeamY = my + dy * 460 / far;
            mBeamMs = 130;
            foes.pierce(mx, my, dx * 256 / far, dy * 256 / far, 7);
            if (b != null && b.fights() && b.crossed(mx, my, dx * 256 / far, dy * 256 / far)) { b.hit(9); }
            mGapMs = 400;
            world.sound.play(SOUND_LASER);
        } else if (weapon == HOT_TAKE) {
            if (target == NO_TARGET || far > 190) {
                target = NO_TARGET;
                flight = 380;
            } else {
                flight = far * 1000 / 480;
            }
            shots.add(FLAME, mx, my, dx * 480 / far, dy * 480 / far + (world.random() >> 2) - 32, flight, target, 2);
            mGapMs = 62;
            world.sound.play(SOUND_FLAME);
        } else {
            shots.add(HOMING, mx, my, dx * 330 / far, dy * 330 / far - (target == NO_TARGET ? 0 : 60), 1500, target, 0);
            mGapMs = 460;
            world.sound.play(SOUND_ROCKET);
        }
        ammo[weapon]--;
        if (ammo[weapon] <= 0) {
            weapon = RIFLE;
            mBurst = 0;
        }
    }

    // Whether the boss is where the gun points, and nearer than anything else there.
    private function inSights(b as Boss, hx as Number, hy as Number, wx as Number, wy as Number, gap as Number) as Boolean {
        var bx = b.aimX() - hx;
        var by = b.aimY() - hy;
        if (mToward == 0) { return bx * facing > 0 && bx.abs() < gap; }
        var along = (bx * wx + by * wy) >> 8;
        return along > 0 && along < gap && ((bx * wy - by * wx) >> 8).abs() < 60 + along * 9 / 16;
    }

    private function pose(frame as Number) as Number {
        return facing < 0 ? frame + HERO_FRAMES : frame;
    }

    private function frameNow(world as World) as Number {
        if (mDownMs > 0) { return POSE_KNOCKED; }
        if (world.state == WON && grounded) { return POSE_THUMB; }
        if (mHurtMs > 0) { return POSE_KNOCKED; }
        if (mThrowMs > 0) { return POSE_THROW; }
        if (mLow) { return muzzleMs > 0 ? POSE_DUCK_FIRE : POSE_DUCK; }
        if (mAimMs > 0 && mAim != AIM_LEVEL) { return mAim; }
        if (mRiding) { return POSE_RIDE; }
        if (!grounded) { return mAimMs > 0 ? POSE_AIR_FIRE : mVy > 330 ? POSE_FALL : POSE_JUMP; }
        if (mWay != 0) { return mStride / 74 % 6; }
        if (muzzleMs > 0) { return AIM_RECOIL; }
        // Still waiting in for a delivery.
        return mIdleMs > 4000 && mIdleMs % 6000 > 3200 ? POSE_WATCH : AIM_LEVEL;
    }

    function light(stage as Stage) as Void {
        if (muzzleMs > 0) { stage.light(muzzleX, muzzleY, weapon == RIFLE ? 118 : 160); }
        if (mBeamMs > 0) { stage.light((muzzleX + mBeamX) / 2, (muzzleY + mBeamY) / 2, 150); }
    }

    function draw(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        var world = mWorld as World;
        var ahead = (x >> 4) - camX;
        // The frame that takes the view back to him is still drawn from where it was.
        if (ahead < -SIDE_SPAN) { return; }
        var art = world.art;
        var lit = world.stage.side[(ahead + SIDE_SPAN) >> 5];
        if (mRiding) {
            var ride = art.ride as Sprites;
            var frame = world.clock >> 5 & 1;
            ride.stamp(dc, ahead * PX_MUL >> PX_SHIFT, ((y >> 4) - camY + 6) * PX_MUL >> PX_SHIFT, frame, lit);
        }
        if (mSafeMs > 0 && mDownMs <= 0 && world.clock > ZOOM_HOLD_MS && (mSafeMs >> 6 & 1) == 1) { return; }
        var frame = pose(frameNow(world));
        if (muzzleMs > 0 && lit != LIT_LEFT && lit != LIT_RIGHT) { lit = facing > 0 ? LIT_RIGHT_DIM : LIT_LEFT_DIM; }
        var left = (x * PX_MUL >> FINE_SHIFT) - (camX * PX_MUL >> PX_SHIFT);
        var top = camY * PX_MUL >> PX_SHIFT;
        if (!mRiding) {
            var shadows = art.shadows;
            var row = footing(x >> 4, (y >> 4) - 4);
            var cast = grounded ? art.shadowByLight[lit] : SHADOW_JUMP;
            if (row != NO_FLOOR) { dc.drawBitmap(left + shadows.x[cast], (row * PX_MUL >> PX_SHIFT) - top + shadows.y[cast], shadows.buffers[cast]); }
        }
        var hero = art.hero;
        var sheet = hero.sheet(frame);
        if (mLit[sheet] != lit) {
            mLit[sheet] = lit;
            hero.buffers[sheet].setPalette(art.heroPalettes[lit]);
        }
        hero.stamp(dc, left, (y * PX_MUL >> FINE_SHIFT) - top, frame, LIT_NONE);
        if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
        if (muzzleMs <= 0 && mBeamMs <= 0) { return; }
        dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
        if (muzzleMs > 0) {
            var flashX = (muzzleX * PX_MUL >> PX_SHIFT) - (camX * PX_MUL >> PX_SHIFT);
            var flashY = (muzzleY * PX_MUL >> PX_SHIFT) - top;
            dc.drawBitmap(flashX - MUZZLE_HALF + facing * MUZZLE_AHEAD, flashY - MUZZLE_HALF, art.muzzle as Graphics.BufferedBitmap);
            dc.drawBitmap(flashX - GLOW_HALF[3], flashY - GLOW_HALF[3], art.glows[3]);
        }
        if (mBeamMs > 0) { drawBeam(dc, px(muzzleX - camX), px(muzzleY - camY), px(mBeamX - camX), px(mBeamY - camY), mBeamMs * BEAM_WIDE / 130); }
        dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
    }

    static function drawBeam(dc as Graphics.Dc, x0 as Number, y0 as Number, x1 as Number, y1 as Number, wide as Number) as Void {
        dc.setStroke(0xFF701020);
        dc.setPenWidth(wide * 2 + 4);
        dc.drawLine(x0, y0, x1, y1);
        dc.setStroke(0xFFFF5060);
        dc.setPenWidth(wide / 2 + 2);
        dc.drawLine(x0, y0, x1, y1);
        dc.setPenWidth(1);
    }
}
