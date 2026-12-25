import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

const MAX_SHOTS = 44;
const TRACER = 0;
const PELLET = 1;
const ORB = 2;
const ROCKET = 3;
const GRENADE = 4;
const HOMING = 5;
const FLAME = 6;
const BANANA = 7;
const PARCEL = 8;
const TEAR = 9;
const FOAM = 10;

const DIVE_SPEED = 60;

const PROP_GRENADE = 4;
const PROP_ROCKET = 5;
const PROP_ROCKET_RIGHT = 6;

class Shots {
    var count as Number = 0;
    var ducks as Boolean = false;
    private var mWorld as World?;
    private var mX as Array<Number> = new Array<Number>[MAX_SHOTS];
    private var mY as Array<Number> = new Array<Number>[MAX_SHOTS];
    private var mVx as Array<Number> = new Array<Number>[MAX_SHOTS];
    private var mVy as Array<Number> = new Array<Number>[MAX_SHOTS];
    private var mKind as Array<Number> = new Array<Number>[MAX_SHOTS];
    private var mMs as Array<Number> = new Array<Number>[MAX_SHOTS];
    private var mTarget as Array<Number> = new Array<Number>[MAX_SHOTS];
    private var mDamage as Array<Number> = new Array<Number>[MAX_SHOTS];

    function initialize(world as World) {
        mWorld = world;
    }

    function close() as Void {
        mWorld = null;
    }

    function clear() as Void {
        count = 0;
    }

    function add(kind as Number, x as Number, y as Number, vx as Number, vy as Number, ms as Number, target as Number, damage as Number) as Void {
        if (count >= MAX_SHOTS) { return; }
        var i = count;
        count++;
        mKind[i] = kind;
        mX[i] = x << 4;
        mY[i] = y << 4;
        mVx[i] = vx;
        mVy[i] = vy;
        mMs[i] = ms;
        mTarget[i] = target;
        mDamage[i] = damage;
    }

    function aim(x as Number, y as Number, speed as Number, height as Number) as Void {
        var hero = (mWorld as World).hero;
        var dx = (hero.x >> 4) - x;
        var dy = (hero.y >> 4) - height - y;
        var far = Math.sqrt(dx * dx + dy * dy).toNumber() + 1;
        add(ORB, x, y, dx * speed / far, dy * speed / far, 3200, NO_TARGET, 0);
    }

    // The nearest enemy round coming at the hero, for the autopilot: how far away it is, or 999. ducks says
    // whether that one passes over his head when he crouches.
    function threat(hx as Number, hy as Number) as Number {
        var least = 999;
        for (var i = 0; i < count; i++) {
            var kind = mKind[i];
            if (kind != ORB && kind != ROCKET && kind != FOAM) { continue; }
            var gap = (mX[i] >> 4) - hx;
            var y = mY[i] >> 4;
            if (gap * mVx[i] > 0 || y > hy + 10 || y < hy - 84) { continue; }
            if (gap < 0) { gap = -gap; }
            if (gap < least) {
                least = gap;
                ducks = kind == ORB && y < hy - DUCK_TALL && mVy[i] <= 0;
            }
        }
        return least;
    }

    function move(ms as Number) as Void {
        var world = mWorld as World;
        var sX = mX;
        var sY = mY;
        var sVx = mVx;
        var sVy = mVy;
        var sKind = mKind;
        var sMs = mMs;
        for (var i = count - 1; i >= 0; i--) {
            var kind = sKind[i];
            var x = sX[i] + (sVx[i] * ms >> 6);
            var y = sY[i] + (sVy[i] * ms >> 6);
            var left = sMs[i] - ms;
            sX[i] = x;
            sY[i] = y;
            sMs[i] = left;
            var done = left <= 0;
            if (kind <= PELLET) {
                if (done && mTarget[i] != NO_TARGET) { land(world, i, x >> 4, y >> 4, false); }
            } else {
                done = moveBig(world, i, kind, x >> 4, y >> 4, ms, left) || done;
            }
            if (done) {
                count--;
                var last = count;
                sKind[i] = sKind[last];
                sX[i] = sX[last];
                sY[i] = sY[last];
                sVx[i] = sVx[last];
                sVy[i] = sVy[last];
                sMs[i] = sMs[last];
                mTarget[i] = mTarget[last];
                mDamage[i] = mDamage[last];
            }
        }
    }

    private function land(world as World, i as Number, x as Number, y as Number, hot as Boolean) as Void {
        world.fx.spray(x, y, 1);
        var b = world.boss;
        if (mTarget[i] == BOSS_TARGET) {
            if (b != null) { b.hit(mDamage[i]); }
        } else {
            world.foes.strike(mTarget[i], mDamage[i], hot);
        }
    }

    private function moveBig(world as World, i as Number, kind as Number, x as Number, y as Number, ms as Number, left as Number) as Boolean {
        var hero = world.hero;
        if (kind == ORB) {
            if (!hero.touches(x, y, 0)) { return false; }
            hero.hurt();
            return true;
        }
        if (kind == FLAME) {
            if (left > 0) { return false; }
            world.foes.blast(x, y + 20, 40, 1);
            if (mTarget[i] != NO_TARGET) { land(world, i, x, y, true); }
            return true;
        }
        var floor = world.level.surface(x, y - 12);
        if (kind == GRENADE) {
            mVy[i] += GRAVITY * ms / 1000;
            var b = world.boss;
            if (left <= 0 || mVy[i] > 0 && (y > floor - 8 || world.foes.touching(x, y)) || b != null && b.covers(x, y, 0)) {
                world.explode(x, y, true);
                return true;
            }
            return y > world.level.height + 40;
        }
        if (kind == HOMING) { return home(world, i, x, y, ms, left); }
        if (kind == BANANA || kind == PARCEL || kind == FOAM || kind == TEAR) {
            mVy[i] += (kind == TEAR ? 420 : 800) * ms / 1000;
            if (y > world.level.height + 60) { return true; }
        }
        if (kind == ROCKET && (left >> 6) != (left + ms) >> 6) { world.fx.puff(x + (mVx[i] < 0 ? 22 : -22), y, 20, -12); }
        var hit = hero.touches(x, y, 0);
        var ground = y > floor - 6;
        if (kind == ROCKET || kind == PARCEL) {
            if (!hit && !ground) { return false; }
            world.explode(x, y, true);
            if (hero.touches(x, y, 34)) { hero.hurt(); }
            return true;
        }
        if (hit) {
            hero.hurt();
            return true;
        }
        if (ground) {
            world.fx.spray(x, y, 1);
            return true;
        }
        return false;
    }

    // Only one on its way down hits the ground. The tops of ledges and crates are often level with the gun, and
    // would set it off in Dash's face.
    private function home(world as World, i as Number, x as Number, y as Number, ms as Number, left as Number) as Boolean {
        if ((left >> 6) != (left + ms) >> 6) { world.fx.puff(x, y, 0, -16); }
        var foes = world.foes;
        var b = world.boss;
        var tx = x + mVx[i];
        var ty = y + mVy[i];
        if (mTarget[i] == BOSS_TARGET && b != null) {
            tx = b.aimX();
            ty = b.aimY();
        } else if (foes.find(mTarget[i])) {
            tx = foes.aimX;
            ty = foes.aimY;
        }
        var dx = tx - x;
        var dy = ty - y;
        var far = Math.sqrt(dx * dx + dy * dy).toNumber() + 1;
        mVx[i] += (dx * 460 / far - mVx[i]) * ms / 140;
        mVy[i] += (dy * 460 / far - mVy[i]) * ms / 140;
        if (left > 0 && far > 26 && !(mVy[i] > DIVE_SPEED && y > world.level.groundAt(x) - 4) && !(b != null && b.covers(x, y, 0))) { return false; }
        world.explode(x, y, true);
        return true;
    }

    function draw(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        if (count == 0) { return; }
        var art = (mWorld as World).art;
        var tracer = art.tracer as Graphics.BufferedBitmap;
        var pellet = art.pellet as Graphics.BufferedBitmap;
        var orb = art.orb as Graphics.BufferedBitmap;
        var boom = art.boom;
        var left = camX * PX_MUL >> PX_SHIFT;
        var top = camY * PX_MUL >> PX_SHIFT;
        dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
        for (var i = 0; i < count; i++) {
            var kind = mKind[i];
            var x = (mX[i] * PX_MUL >> FINE_SHIFT) - left;
            var y = (mY[i] * PX_MUL >> FINE_SHIFT) - top;
            if (kind == TRACER) {
                dc.drawBitmap(x - TRACER_HALF, y - PELLET_HALF, tracer);
            } else if (kind == PELLET) {
                dc.drawBitmap(x - PELLET_HALF, y - PELLET_HALF, pellet);
                dc.drawBitmap(x - PELLET_HALF - mVx[i] / PELLET_TAIL, y - PELLET_HALF - mVy[i] / PELLET_TAIL, pellet);
            } else if (kind == ORB) {
                dc.drawBitmap(x - ORB_HALF, y - ORB_HALF, orb);
            } else if (kind == FLAME) {
                var age = 400 - mMs[i];
                var frame = BOOM_FRAMES + (age < 0 ? 0 : age / 90);
                dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
                boom.stamp(dc, x, y, frame, LIT_NONE);
                if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
                dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
            } else {
                dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
                drawSolid(dc, art, i, kind, x, y);
                if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
                dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
                if (kind == ROCKET || kind == HOMING) { dc.drawBitmap(x - GLOW_HALF[4] + (mVx[i] < 0 ? ROCKET_TAIL : -ROCKET_TAIL), y - GLOW_HALF[4], art.glows[4]); }
            }
        }
        dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
    }

    private function drawSolid(dc as Graphics.Dc, art as Art, i as Number, kind as Number, x as Number, y as Number) as Void {
        if (kind == TEAR || kind == FOAM) {
            var size = kind == TEAR ? TEAR_R : FOAM_R;
            dc.setFill(kind == TEAR ? 0xFF60C8FF : 0xFFE8F4FF);
            dc.fillCircle(x, y, size);
            dc.setFill(kind == TEAR ? 0xFFE0F8FF : 0xFFFFFFFF);
            dc.fillCircle(x - 1, y - 2, size / 2);
            return;
        }
        if (kind == BANANA) {
            dc.setFill(0xFFFFE040);
            var turn = mMs[i] >> 6 & 3;
            dc.fillRectangle(x - 7, y - (turn < 2 ? 2 : -1), 14, 4);
            dc.fillRectangle(x + (turn == 0 || turn == 3 ? 4 : -7), y - 5, 4, 10);
            return;
        }
        if (kind == PARCEL) {
            (mWorld as World).level.boss.stamp(dc, x, y, 7, LIT_NONE);
            return;
        }
        var props = art.props;
        var frame = kind == GRENADE ? PROP_GRENADE : mVx[i] > 0 ? PROP_ROCKET_RIGHT : PROP_ROCKET;
        props.stamp(dc, x, y, frame, LIT_RIGHT);
    }
}
