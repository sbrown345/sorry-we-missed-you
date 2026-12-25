import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

const GRAVITY = 1000;
const HERO_AHEAD = 150;
const HERO_BELOW = 292;
const FLIGHT_SPEED = 118;

const NO_TARGET = -1;
const BOSS_TARGET = 99;

const PLAYING = 0;
const WON = 1;
const LOST = 2;

// What the player asks for in one frame. The autopilot asks in the same bits, and a replay is a list of them.
const HELD_LEFT = 1;
const HELD_RIGHT = 2;
const HELD_FIRE = 4;
const TAP_FIRE = 8;
const TAP_JUMP = 16;
const TAP_BOMB = 32;
const TAP_SWAP = 64;
const TAPS = 120;
const HELD_DOWN = 128;
const HELD_JUMP = 256;
// Which way the player points the gun, from Aim, or none for whatever is ahead.
const TOWARD = 0xFE00;
const HOLDS = 391 | TOWARD;

const COMBO_MS = 2400;
const MAX_POPUPS = 4;
const POPUP_MS = 1100;
const CAPTION_MS = 4200;
const WEATHER = 13;
const ZOOM_NEAR = 640;
const LENS_MARGIN = 16;
const ZOOM_HOLD_MS = 900;
const ZOOM_OUT_MS = 1100;
const GATE_MOST_MS = 22000;

module Wave {
    const TABLE = [0, 98, 181, 236, 256, 236, 181, 98, 0, -98, -181, -236, -256, -236, -181, -98];

    // A sine from -256 to 256 of a phase that turns once every 1024.
    function at(phase as Number) as Number {
        var i = phase >> 6 & 15;
        var a = TABLE[i];
        return a + ((TABLE[(i + 1) & 15] - a) * (phase & 63) >> 6);
    }
}

// One level being played. Positions are level coordinates, in 1/16 pixel where they are stored, and
// speeds are pixels a second, so a step is speed * ms >> 6. The rules see only the milliseconds, the
// player's bits and their own random numbers, never the drawing, so a tape plays back exactly.
class World {
    var art as Art;
    var sound as Sound;
    var level as Level;
    var stage as Stage;
    var fx as Fx;
    var hero as Hero;
    var foes as Foes;
    var shots as Shots;
    var items as Items;
    var boss as Boss?;
    var hud as Hud;
    var cue as Cue?;

    var camX as Number = 0;
    var camY as Number = 0;
    var clock as Number = 0;
    var turn as Number = 0;
    var state as Number = PLAYING;
    var stateMs as Number = 0;
    var flying as Boolean = false;

    var score as Number = 0;
    var combo as Number = 0;
    var comboMs as Number = 0;
    var bestCombo as Number = 0;
    var kills as Number = 0;
    var stars as Number = 0;
    var freed as Number = 0;
    var interns as Number = 0;

    private var mSeed as Number;
    private var mNext as Number = 0;
    private var mEventAt as Number = 0;
    private var mTaps as Number = 0;
    private var mRelight as Boolean = false;
    private var mDue as Array<Number> = [];
    private var mCopying as Boolean = false;
    private var mFreezeMs as Number = 0;
    private var mShakeMs as Number = 0;
    private var mShake as Number = 0;
    private var mFlashMs as Number = 0;
    private var mLens as Graphics.BufferedBitmap?;
    private var mLook as Graphics.AffineTransform = new Graphics.AffineTransform();

    function initialize(shared as Art, noise as Sound, from as Level, seed as Number) {
        art = shared;
        sound = noise;
        level = from;
        mSeed = seed;
        stage = new Stage(from);
        fx = new Fx(shared, stage);
        hud = new Hud(shared, from);
        flying = from.lead > 0;
        hero = new Hero(self);
        shots = new Shots(self);
        foes = new Foes(self);
        items = new Items(self);
        camY = clampY(from.startY - HERO_BELOW);
        for (var i = 0; i < from.events.size(); i++) {
            if (from.events[i][1] == INTERN) { interns++; }
        }
    }

    // The parts point back at the world, and a cycle is never freed.
    function close() as Void {
        hero.close();
        shots.close();
        foes.close();
        items.close();
        var b = boss;
        if (b != null) { b.close(); }
        boss = null;
    }

    function census() as String {
        return "hero=" + (hero.x >> 4) + "," + (hero.y >> 4) + " cam=" + camX + "," + camY + " foes=" + foes.count + " shots=" + shots.count + " " + fx.census()
            + " hp=" + hero.hp + " lives=" + hero.lives + " score=" + score + " event=" + mNext + foes.census() + " boss=" + (boss == null ? "-" : (boss as Boss).state + ":" + (boss as Boss).hp) + " state=" + state;
    }

    function random() as Number {
        mSeed = (mSeed * 1103515245 + 12345) & 0x7FFFFFFF;
        return (mSeed >> 16) & 255;
    }

    private function clampY(y as Number) as Number {
        var foot = level.height - SCREEN_W;
        return y < 0 ? 0 : y > foot ? foot : y;
    }

    // The scenery goes to the GPU first, lit and placed as the last step left it, and is drawn while
    // the rules run. The sprites follow at the same camera.
    function frame(dc as Graphics.Dc, ms as Number, bits as Number) as Void {
        var x = camX;
        var y = camY;
        var shake = mShake;
        // Explosions change brightness every BOOM_FRAME_MS, so relighting every other frame keeps up.
        stage.follow(x);
        mRelight = !mRelight;
        if (!mRelight) { stage.applyLights(); }
        var near = ZOOMS ? closeness() : 256;
        if (near > 256 && mLens == null) {
            callCast();
            mLens = Art.lens();
        }
        if (near > 256 && mLens != null) {
            update(ms, bits);
            zoomed(dc, camX, camY, near);
        } else {
            mLens = null;
            stage.draw(dc, x, y, shake, clock, 0, SCREEN_W, 0, SCREEN_W);
            stage.submit(dc);
            update(ms, bits);
            draw(dc, x, y - shake, 0, SCREEN_W, 0, SCREEN_W);
        }
        var hint = cue;
        if (hint != null) { hint.draw(dc, self, ms); }
        hud.draw(dc, self, ms);
    }

    // The lit copies of the crew and the zoom's buffer don't fit in the graphics pool together, so only those
    // who are on or due keep theirs.
    private function callCast() as Void {
        var b = boss;
        mDue = state != PLAYING ? [] : b == null ? level.due(mNext, progress() + CAST_AHEAD) : b.state == BOSS_GONE ? [] : level.bossCrew.slice(0, null);
        foes.addCrew(mDue);
        art.dim(mDue);
        mCopying = true;
    }

    // The same step without drawing, for skipping ahead in a replay.
    function step(ms as Number, bits as Number) as Void {
        update(ms, bits);
    }

    // How close the camera is, in 256ths. It opens on the hero and pulls back, jumps in when a boss goes
    // up, and closes in on the hero when it's over.
    private function closeness() as Number {
        if (state == PLAYING) {
            if (clock < ZOOM_HOLD_MS) { return ZOOM_NEAR; }
            if (clock < ZOOM_HOLD_MS + ZOOM_OUT_MS) { return 256 + ease(ZOOM_NEAR - 256, ZOOM_HOLD_MS + ZOOM_OUT_MS - clock, ZOOM_OUT_MS); }
        }
        var b = boss;
        if (b != null && b.state == BOSS_GONE && state == PLAYING) {
            var age = b.age();
            return age < 700 ? 256 + ease(150, 700 - age, 700) : 256;
        }
        if (state == PLAYING) { return 256; }
        return 256 + (stateMs >= 900 ? 220 : ease(220, stateMs, 900));
    }

    private function onScreen(at as Number) as Number {
        return at < 0 ? 0 : at > SCREEN_W ? SCREEN_W : at;
    }

    private function ease(whole as Number, at as Number, over as Number) as Number {
        var t = at * 256 / over;
        return whole * (t * t * (768 - 2 * t) >> 8) >> 16;
    }

    // Draws the same frame into a buffer and shows it larger, around whoever matters.
    private function zoomed(dc as Graphics.Dc, x as Number, y as Number, near as Number) as Void {
        var lens = mLens as Graphics.BufferedBitmap;
        var fx = (hero.x >> 4) - x;
        var fy = (hero.y >> 4) - y - 44;
        var b = boss;
        if (b != null && b.state == BOSS_GONE && state == PLAYING) {
            fx = b.aimX() - x;
            fy = b.aimY() - y;
        }
        var scale = near / 256.0;
        var least = SCREEN_W - SCREEN_W * near / 256;
        var left = SCREEN_W / 2 - fx * near / 256;
        var top = SCREEN_W / 2 + 60 - fy * near / 256;
        left = left < least ? least : left > 0 ? 0 : left;
        top = top < least ? least : top > 0 ? 0 : top;
        // What will show. A piece of level moves 5 pixels in a shake, and shows through the next one's faded edge for 8.
        var x0 = onScreen(-left * 256 / near - LENS_MARGIN);
        var x1 = onScreen((SCREEN_W - left) * 256 / near + LENS_MARGIN);
        var y0 = onScreen(-top * 256 / near - LENS_MARGIN);
        var y1 = onScreen((SCREEN_W - top) * 256 / near + LENS_MARGIN);
        var into = lens.getDc();
        into.setAntiAlias(false);
        stage.draw(into, x, y, mShake, clock, x0, x1, y0, y1);
        draw(into, x, y - mShake, x0, x1, y0, y1);
        mLook.setMatrix([scale, 0.0, left.toFloat(), 0.0, scale, top.toFloat()]);
        dc.drawBitmap2(0, 0, lens, {:transform => mLook, :filterMode => Graphics.FILTER_MODE_POINT});
    }

    private function update(ms as Number, bits as Number) as Void {
        if (mFreezeMs > 0) {
            // A tap during the freeze counts when it ends.
            if ((bits & TAPS) != 0) { mTaps = mTaps & TAPS | bits & (TAPS | TOWARD); }
            mFreezeMs -= ms;
            if (mRelight) { gatherLights(); }
            return;
        }
        bits |= (bits & TOWARD) == 0 ? mTaps : mTaps & TAPS;
        mTaps = 0;
        clock += ms;
        turn++;
        if (comboMs > 0) {
            comboMs -= ms;
            if (comboMs <= 0) { combo = 0; }
        }
        if (state != PLAYING) {
            stateMs += ms;
            bits = 0;
        }
        runScript();
        hero.move(ms, bits);
        moveCamera(ms);
        foes.move(ms);
        shots.move(ms);
        items.move(ms);
        var b = boss;
        if (b != null) { b.move(ms); }
        fx.tick(ms);
        if (mShakeMs > 0) {
            mShakeMs -= ms;
            mShake = ((clock >> 5 & 1) * 2 - 1) * (mShakeMs > 220 ? 5 : mShakeMs > 90 ? 3 : 1);
        } else {
            mShake = 0;
        }
        if (mRelight) { gatherLights(); }
        if (mLens == null) {
            if ((turn & 15) == 0) { callCast(); }
            if (mCopying) { mCopying = art.light(mDue, 1); }
        }
    }

    private function gatherLights() as Void {
        stage.beginLights(camX, camY);
        fx.light(stage);
        hero.light(stage);
        var b = boss;
        if (b != null) { b.light(stage); }
    }

    private function progress() as Number {
        return level.height > level.width ? level.height - SCREEN_W - camY : camX;
    }

    private function runScript() as Void {
        var events = level.events;
        while (mNext < events.size()) {
            var event = events[mNext];
            if (progress() < event[0]) { return; }
            var kind = event[1];
            if (kind == GATE) {
                // Never for ever, in case someone is stuck where no round gets to.
                if ((turn & 7) != 0 || foes.fighting() > 0 && clock - mEventAt < GATE_MOST_MS) { return; }
            } else if (kind == SAY) {
                hud.say(level.lines[event[3]]);
            } else if (kind == LAND) {
                flying = false;
                hero.leaveRide();
            } else if (kind == BOSS) {
                sound.play(SOUND_ALARM);
                boss = summon();
            } else {
                foes.enter(kind, event[2], event[3], event[4]);
            }
            mNext++;
            mEventAt = clock;
        }
    }

    private function summon() as Boss {
        switch (level.number) {
            case BOSS_TANK: return new Tank(self);
            case BOSS_CARRIER: return new Carrier(self);
            case BOSS_PYTHON: return new Python(self);
            case BOSS_SPIDER: return new Spider(self);
        }
        return new Mum(self);
    }

    // The furthest right the camera goes until the foes before a gate are dealt with.
    function cameraStop() as Number {
        var end = level.width - SCREEN_W;
        if (level.height > level.width || mNext >= level.events.size()) { return end; }
        var event = level.events[mNext];
        return event[1] == GATE && event[0] < end ? event[0] : end;
    }

    // Whether the camera is waiting at a gate.
    function held() as Boolean {
        return camX >= cameraStop() && boss == null;
    }

    private function moveCamera(ms as Number) as Void {
        var stop = cameraStop();
        if (flying) {
            camX += clock * FLIGHT_SPEED / 1000 - (clock - ms) * FLIGHT_SPEED / 1000;
            if (camX > stop) { camX = stop; }
            return;
        }
        var want = (hero.x >> 4) - (level.height > level.width ? SCREEN_W / 2 : HERO_AHEAD);
        if (want > stop) { want = stop; }
        if (want > camX) {
            var step = ((want - camX) * ms >> 7) + 1;
            camX += step > want - camX ? want - camX : step;
        } else if (want < camX && (level.height > level.width || boss != null && camX > arenaLeft())) {
            var least = level.height > level.width ? 0 : arenaLeft();
            if (want < least) { want = least; }
            var step = ((camX - want) * ms >> 7) + 1;
            camX -= step > camX - want ? camX - want : step;
        }
        if (level.height > SCREEN_W) {
            want = clampY((hero.y >> 4) - HERO_BELOW);
            var gap = want - camY;
            var step = gap * ms >> 7;
            if (step == 0 && gap != 0) { step = gap > 0 ? 1 : -1; }
            camY += step.abs() > gap.abs() ? gap : step;
        }
    }

    // Puts a place the camera has left behind back in view.
    function lookBack(x as Number, y as Number) as Void {
        if (x >= camX + 50) { return; }
        camX = x < HERO_AHEAD ? 0 : x - HERO_AHEAD;
        camY = clampY(y - HERO_BELOW);
    }

    // M.U.M.'s hall is wider than the screen, so there the camera also goes back.
    function arenaLeft() as Number {
        return level.width - (level.number == BOSS_MUM ? 940 : SCREEN_W);
    }

    function shake(ms as Number) as Void {
        if (mShakeMs < ms) { mShakeMs = ms; }
    }

    function flash(ms as Number, freeze as Number) as Void {
        mFlashMs = ms;
        mFreezeMs = freeze;
    }

    function explode(x as Number, y as Number, big as Boolean) as Void {
        fx.boom(x, y, big);
        shake(big ? 260 : 100);
        sound.play(SOUND_BOOM);
        if (big) { shove(x, y); }
    }

    // What a big explosion does to whoever is near it.
    function shove(x as Number, y as Number) as Void {
        mFreezeMs = 24;
        foes.blast(x, y, 88, 6);
        var b = boss;
        if (b != null && b.covers(x, y, 40)) { b.hit(8); }
    }

    function reward(points as Number, x as Number, y as Number) as Void {
        kills++;
        combo++;
        comboMs = COMBO_MS;
        var by = multiplier();
        if (by > bestCombo) { bestCombo = by; }
        points *= by;
        score += points;
        if (points >= 100) { hud.popup(points.toString(), x, y, clock); }
    }

    function multiplier() as Number {
        var by = 1 + combo / 4;
        return by > 8 ? 8 : by;
    }

    function bonus(points as Number, word as String, x as Number, y as Number) as Void {
        score += points;
        hud.popup(word, x, y, clock);
    }

    function end(how as Number) as Void {
        if (state != PLAYING) { return; }
        state = how;
        stateMs = 0;
    }

    private function draw(dc as Graphics.Dc, x as Number, y as Number, left as Number, right as Number, head as Number, foot as Number) as Void {
        if (level.lifts.size() > 0) { drawLifts(dc, x, y); }
        var b = boss;
        if (b != null) { b.draw(dc, x, y); }
        foes.draw(dc, x, y, left, right, head, foot);
        items.draw(dc, x, y);
        hero.draw(dc, x, y);
        shots.draw(dc, x, y);
        fx.draw(dc, x, y);
        if (level.number == BOSS_SPIDER) { rain(dc, x, y); }
        else if (level.number == BOSS_CARRIER) { snow(dc, x); }
        if (mFlashMs > 0) {
            dc.setFill(Graphics.createColor(mFlashMs * 3 / 4, 255, 236, 190));
            mFlashMs -= 30;
            dc.fillRectangle(0, 0, SCREEN_PX, SCREEN_PX);
        }
        hud.drawPopups(dc, self, x, y, clock);
    }

    private function rain(dc as Graphics.Dc, x as Number, y as Number) as Void {
        dc.setFill(0x70A8C8F0);
        // Far enough along that nothing below is ever negative.
        var across = 9320 - x;
        var fallen = 54000 - y + clock * 8 / 9;
        for (var i = 0; i < WEATHER; i++) { dc.fillRectangle((across + i * 137) % SCREEN_W, (fallen + i * 211) % 540 - 40, 2, 38); }
    }

    // The train outruns it.
    private function snow(dc as Graphics.Dc, x as Number) as Void {
        dc.setFill(0xC0F0F4FF);
        var across = x + clock / 2;
        var fallen = clock / 14;
        for (var i = 0; i < WEATHER; i++) { dc.fillRectangle((480 - (across + i * 137) % 490) * PX_MUL >> PX_SHIFT, ((fallen + i * 97) % SCREEN_W) * PX_MUL >> PX_SHIFT, FLAKE_W, FLAKE_H); }
    }

    // A window cleaner's cradle on two cables.
    private function drawLifts(dc as Graphics.Dc, x as Number, y as Number) as Void {
        for (var i = 0; i < level.lifts.size(); i++) {
            var lift = level.lifts[i];
            var row = level.liftRow(lift, clock) - y;
            if (row < 0 || row > SCREEN_W) { continue; }
            var left = lift[0] - LIFT_HALF - x;
            dc.setFill(0xFF1A2030);
            dc.fillRectangle(left + 6, 0, 2, row);
            dc.fillRectangle(left + LIFT_HALF * 2 - 8, 0, 2, row);
            dc.fillRectangle(left, row, LIFT_HALF * 2, 13);
            dc.setFill(0xFFF0A830);
            dc.fillRectangle(left, row, LIFT_HALF * 2, 4);
            dc.fillRectangle(left + 4, row - 24, 6, 24);
            dc.fillRectangle(left + LIFT_HALF * 2 - 10, row - 24, 6, 24);
            dc.setFill(0xFF7A5018);
            for (var k = 8; k < LIFT_HALF * 2 - 8; k += 16) { dc.fillRectangle(left + k, row + 6, 8, 4); }
        }
    }
}
