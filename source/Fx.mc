import Toybox.Graphics;
import Toybox.Lang;

const MAX_BOOMS = 9;
const MAX_SMOKE = 12;
const MAX_SPARKS = 14;
const MAX_GIBS = 9;
const MAX_STUFFING = 14;
const STUFFING_TURN_MS = 90;
const BOOM_FRAMES = 10;
const BOOM_FRAME_MS = 52;
const SMOKE_FRAMES = 6;
const SMOKE_FRAME_MS = 125;
const SPARK_MS = 420;

// Explosions, smoke, sparks, scrap and packing peanuts. Nothing here is stepped: each piece keeps where, how fast and
// when it was launched, packed into three Numbers, and draw works out where it is now. A frame then
// reads each piece three times and writes nothing.
//   place: x << 12 | y, in level pixels. speed: (vx + 1024) << 11 | (vy + 1024), in pixels a second.
//   A big boom's place has bit 30 set.
class Fx {
    private var mArt as Art;
    private var mStage as Stage;
    private var mSeed as Number = 90210;
    private var mNow as Number = 0;
    // A running mean of the frame time, in 1/16 ms.
    private var mPace as Number = 400;
    private var mSmokeRoom as Number = MAX_SMOKE;
    private var mSparkRoom as Number = MAX_SPARKS;
    private var mGibRoom as Number = MAX_GIBS;
    private var mStuffingRoom as Number = MAX_STUFFING;

    private var mBooms as Number = 0;
    private var mBoomPlace as Array<Number> = new Array<Number>[MAX_BOOMS];
    private var mBoomBorn as Array<Number> = new Array<Number>[MAX_BOOMS];

    private var mSmokes as Number = 0;
    private var mSmokePlace as Array<Number> = new Array<Number>[MAX_SMOKE];
    private var mSmokeSpeed as Array<Number> = new Array<Number>[MAX_SMOKE];
    private var mSmokeBorn as Array<Number> = new Array<Number>[MAX_SMOKE];

    private var mSparks as Number = 0;
    private var mSparkPlace as Array<Number> = new Array<Number>[MAX_SPARKS];
    private var mSparkSpeed as Array<Number> = new Array<Number>[MAX_SPARKS];
    private var mSparkBorn as Array<Number> = new Array<Number>[MAX_SPARKS];

    private var mGibs as Number = 0;
    private var mGibPlace as Array<Number> = new Array<Number>[MAX_GIBS];
    private var mGibSpeed as Array<Number> = new Array<Number>[MAX_GIBS];
    private var mGibBorn as Array<Number> = new Array<Number>[MAX_GIBS];
    private var mStuffing as Number = 0;
    private var mStuffingPlace as Array<Number> = new Array<Number>[MAX_STUFFING];
    private var mStuffingSpeed as Array<Number> = new Array<Number>[MAX_STUFFING];
    private var mStuffingBorn as Array<Number> = new Array<Number>[MAX_STUFFING];
    private var mTurns as Array<Turn> = Art.turns(GIB_SIZE, GIB_SIZE);

    private const GLARE_BY_FRAME = [190, 256, 256, 235, 205, 160, 110, 60, 0, 0, 0];

    function initialize(art as Art, stage as Stage) {
        mArt = art;
        mStage = stage;
    }

    function census() as String {
        return "booms=" + mBooms + " smoke=" + mSmokes + " sparks=" + mSparks + " gibs=" + mGibs + " stuffing=" + mStuffing;
    }

    function clear() as Void {
        mBooms = 0;
        mSmokes = 0;
        mSparks = 0;
        mGibs = 0;
        mStuffing = 0;
    }

    // When frames get long the effects thin out, so that the figures don't have to.
    function tick(ms as Number) as Void {
        mNow += ms;
        mPace += ((ms << 4) - mPace) / 8;
        var share = mPace > 40 << 4 ? 2 : mPace > 33 << 4 ? 3 : 4;
        mSmokeRoom = MAX_SMOKE * share >> 2;
        mSparkRoom = MAX_SPARKS * share >> 2;
        mGibRoom = MAX_GIBS * share >> 2;
        mStuffingRoom = MAX_STUFFING * share >> 2;
    }

    function random() as Number {
        mSeed = (mSeed * 1103515245 + 12345) & 0x7FFFFFFF;
        return (mSeed >> 16) & 255;
    }

    function boom(x as Number, y as Number, big as Boolean) as Void {
        if (x < 0 || y < 0) { return; }
        if (mBooms < MAX_BOOMS) {
            mBoomPlace[mBooms] = x << 12 | y | (big ? 1 << 30 : 0);
            mBoomBorn[mBooms] = mNow;
            mBooms++;
        }
        spray(x, y, big ? 6 : 3);
        for (var k = big ? 2 : 1; k > 0; k--) { puff(x + (random() >> 2) - 32, y - (random() >> 3), (random() >> 2) - 32, -30 - (random() >> 2)); }
        if (big) { scrap(x, y, 2); }
    }

    function puff(x as Number, y as Number, vx as Number, vy as Number) as Void {
        if (mSmokes >= mSmokeRoom || x < 0 || y < 0) { return; }
        mSmokePlace[mSmokes] = x << 12 | y;
        mSmokeSpeed[mSmokes] = (vx + 1024) << 11 | (vy + 1024);
        mSmokeBorn[mSmokes] = mNow;
        mSmokes++;
    }

    function spray(x as Number, y as Number, count as Number) as Void {
        if (x < 0 || y < 0) { return; }
        for (; count > 0 && mSparks < mSparkRoom; count--) {
            mSparkPlace[mSparks] = x << 12 | y;
            mSparkSpeed[mSparks] = ((random() - 128) * 3 + 1024) << 11 | (944 - random() * 3 / 2);
            mSparkBorn[mSparks] = mNow;
            mSparks++;
        }
    }

    function scrap(x as Number, y as Number, count as Number) as Void {
        if (x < 0 || y < 0) { return; }
        for (; count > 0 && mGibs < mGibRoom; count--) {
            mGibPlace[mGibs] = x << 12 | y;
            mGibSpeed[mGibs] = ((random() - 128) * 2 + 1024) << 11 | (804 - random() * 3 / 2);
            mGibBorn[mGibs] = mNow;
            mGibs++;
        }
    }

    // What the soldiers are packed with.
    function unpack(x as Number, y as Number, count as Number) as Void {
        if (x < 0 || y < 0) { return; }
        for (; count > 0 && mStuffing < mStuffingRoom; count--) {
            mStuffingPlace[mStuffing] = x << 12 | y;
            mStuffingSpeed[mStuffing] = ((random() - 128) * 3 / 2 + 1024) << 11 | (884 - random() * 3 / 2);
            mStuffingBorn[mStuffing] = mNow;
            mStuffing++;
        }
    }

    // Only the newest explosions light the level: older ones are dimmer and usually overlap them.
    function light(stage as Stage) as Void {
        var first = mBooms - 3;
        for (var i = mBooms - 1; i >= 0 && i >= first; i--) {
            var step = (mNow - mBoomBorn[i]) / BOOM_FRAME_MS;
            if (step >= BOOM_FRAMES) { continue; }
            var power = GLARE_BY_FRAME[step];
            var place = mBoomPlace[i];
            if (place >> 30 == 0) { power = power * 5 >> 3; }
            if (power > 40) { stage.light(place >> 12 & 0xFFFF, place & 0xFFF, power); }
        }
    }

    function draw(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        if (mGibs > 0) { drawGibs(dc, camX, camY); }
        if (mStuffing > 0) { drawStuffing(dc, camX, camY); }
        if (mSmokes > 0) { drawSmoke(dc, camX, camY); }
        if (mBooms > 0) { drawBooms(dc, camX, camY); }
        else if (TIGHT && mSmokes > 0) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
        if (mSparks > 0) { drawSparks(dc, camX, camY); }
    }

    private function drawGibs(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        var now = mNow;
        var places = mGibPlace;
        var speeds = mGibSpeed;
        var born = mGibBorn;
        var pieces = mArt.gibs;
        var turns = mTurns;
        var left = camX * PX_MUL >> PX_SHIFT;
        var top = camY * PX_MUL >> PX_SHIFT;
        for (var i = mGibs - 1; i >= 0; i--) {
            var age = now - born[i];
            var place = places[i];
            var speed = speeds[i];
            var vx = (speed >> 11) - 1024;
            var y = (place & 0xFFF) + (((speed & 2047) - 1024 + age / 2) * age >> 10);
            if (y > camY + SCREEN_W + 20) {
                mGibs--;
                places[i] = places[mGibs];
                speeds[i] = speeds[mGibs];
                born[i] = born[mGibs];
                continue;
            }
            dc.drawBitmap2((((place >> 12) + (vx * age >> 10)) * PX_MUL >> PX_SHIFT) - left - GIB_SIZE / 2, (y * PX_MUL >> PX_SHIFT) - top - GIB_SIZE / 2, pieces[i & 7],
                turns[(vx < 0 ? -age : age) / 22 & (TURNS - 1)]);
        }
    }

    // Baked in four turns each, because a small plain copy is cheaper than drawBitmap2 turning one.
    private function drawStuffing(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        var now = mNow;
        var places = mStuffingPlace;
        var speeds = mStuffingSpeed;
        var born = mStuffingBorn;
        var pieces = mArt.stuffing;
        var left = camX * PX_MUL >> PX_SHIFT;
        var top = camY * PX_MUL >> PX_SHIFT;
        for (var i = mStuffing - 1; i >= 0; i--) {
            var age = now - born[i];
            var place = places[i];
            var speed = speeds[i];
            var y = (place & 0xFFF) + (((speed & 2047) - 1024 + age / 2) * age >> 10);
            if (y > camY + SCREEN_W + 20) {
                mStuffing--;
                places[i] = places[mStuffing];
                speeds[i] = speeds[mStuffing];
                born[i] = born[mStuffing];
                continue;
            }
            // Three in four are peanuts, in two shapes. The others are torn cardboard and tape.
            var pick = speed & 7;
            pick = pick > 5 ? pick - 4 : pick & 1;
            dc.drawBitmap((((place >> 12) + (((speed >> 11) - 1024) * age >> 10)) * PX_MUL >> PX_SHIFT) - left - STUFFING_SIZE / 2, (y * PX_MUL >> PX_SHIFT) - top - STUFFING_SIZE / 2,
                pieces[pick << 2 | ((age / STUFFING_TURN_MS + i) & 3)]);
        }
    }

    private function drawSmoke(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        var now = mNow;
        var places = mSmokePlace;
        var speeds = mSmokeSpeed;
        var born = mSmokeBorn;
        var side = mStage.side;
        var smoke = mArt.smoke;
        var xs = smoke.x;
        var ys = smoke.y;
        var buffers = smoke.buffers;
        for (var i = mSmokes - 1; i >= 0; i--) {
            var age = now - born[i];
            var place = places[i];
            var speed = speeds[i];
            var frame = age / SMOKE_FRAME_MS;
            var x = (place >> 12) + (((speed >> 11) - 1024) * age >> 10) - camX;
            if (frame >= SMOKE_FRAMES || x < -40 || x > SCREEN_W + 40) {
                mSmokes--;
                places[i] = places[mSmokes];
                speeds[i] = speeds[mSmokes];
                born[i] = born[mSmokes];
                continue;
            }
            var from = side[(x + SIDE_SPAN) >> 5];
            var way = age < 200 ? SMOKE_BELOW : from == LIT_NONE ? SMOKE_NIGHT : from <= LIT_LEFT ? SMOKE_LEFT : SMOKE_RIGHT;
            var y = (place & 0xFFF) + (((speed & 2047) - 1024) * age >> 10) - camY;
            if (TIGHT) { smoke.stamp(dc, x * PX_MUL >> PX_SHIFT, y * PX_MUL >> PX_SHIFT, frame, way); }
            else { dc.drawBitmap(x + xs[frame], y + ys[frame], buffers[frame * SMOKE_WAYS + way]); }
        }
    }

    private function drawBooms(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        var now = mNow;
        var places = mBoomPlace;
        var born = mBoomBorn;
        var boom = mArt.boom;
        // Oldest first, so the brightest is on top. The list stays in order: the oldest leaves from the front.
        while (mBooms > 0 && now - born[0] >= BOOM_FRAMES * BOOM_FRAME_MS) {
            mBooms--;
            for (var i = 0; i < mBooms; i++) {
                places[i] = places[i + 1];
                born[i] = born[i + 1];
            }
        }
        for (var i = 0; i < mBooms; i++) {
            var place = places[i];
            var x = (place >> 12 & 0xFFFF) - camX;
            if (x < -90 || x > SCREEN_W + 90) { continue; }
            var frame = (now - born[i]) / BOOM_FRAME_MS + (place >> 30 == 0 ? BOOM_FRAMES : 0);
            if (TIGHT) { boom.stamp(dc, x * PX_MUL >> PX_SHIFT, ((place & 0xFFF) - camY) * PX_MUL >> PX_SHIFT, frame, LIT_NONE); }
            else { dc.drawBitmap(x + boom.x[frame], (place & 0xFFF) - camY + boom.y[frame], boom.buffers[frame]); }
        }
        if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
        var glows = mArt.glows;
        dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
        for (var i = mBooms - 1; i >= 0 && i >= mBooms - 3; i--) {
            var place = places[i];
            var glow = (now - born[i]) / 95 + (place >> 30 == 0 ? 2 : 0);
            if (glow > 3) { continue; }
            var half = GLOW_HALF[glow];
            dc.drawBitmap((((place >> 12 & 0xFFFF) - camX) * PX_MUL >> PX_SHIFT) - half, (((place & 0xFFF) - camY) * PX_MUL >> PX_SHIFT) - half, glows[glow]);
        }
        dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
    }

    private function drawSparks(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        var now = mNow;
        var places = mSparkPlace;
        var speeds = mSparkSpeed;
        var born = mSparkBorn;
        var colour = -1;
        var left = camX * PX_MUL >> PX_SHIFT;
        var top = camY * PX_MUL >> PX_SHIFT;
        for (var i = mSparks - 1; i >= 0; i--) {
            var age = now - born[i];
            if (age > SPARK_MS) {
                mSparks--;
                places[i] = places[mSparks];
                speeds[i] = speeds[mSparks];
                born[i] = born[mSparks];
                continue;
            }
            var place = places[i];
            var speed = speeds[i];
            var want = age < 150 ? 0xFFFFF4C0 : age < 290 ? 0xFFFFA020 : 0xFFC03010;
            if (want != colour) {
                colour = want;
                dc.setFill(want);
            }
            dc.fillRectangle((((place >> 12) + (((speed >> 11) - 1024) * age >> 10)) * PX_MUL >> PX_SHIFT) - left, (((place & 0xFFF) + (((speed & 2047) - 1024 + age / 2) * age >> 10)) * PX_MUL >> PX_SHIFT) - top, SPARK_W, SPARK_H);
        }
    }
}
