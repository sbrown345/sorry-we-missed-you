import Toybox.Graphics;
import Toybox.Lang;

const MAX_ITEMS = 10;
const ITEM_CRATE = 0;
const ITEM_SPREADSHEET = 1;
const ITEM_LUNCH = 5;
const ITEM_COFFEE = 6;
const ITEM_STAR = 7;
const AT_REST = 9999;

const ITEM_NAMES = ["", "SPREADSHEET!", "LASER POINTER!", "HOT TAKE!", "PUSH NOTIFICATION!", "PACKED LUNCH", "COFFEE", "5 STARS!"];

// Things to pick up. They fall, bounce to a stop on the first floor, and blink before they go.
class Items {
    private const ROUNDS = [0, 24, 16, 90, 10];

    private var mWorld as World?;
    private var mCount as Number = 0;
    private var mKind as Array<Number> = new Array<Number>[MAX_ITEMS];
    private var mX as Array<Number> = new Array<Number>[MAX_ITEMS];
    private var mY as Array<Number> = new Array<Number>[MAX_ITEMS];
    private var mVy as Array<Number> = new Array<Number>[MAX_ITEMS];
    private var mMs as Array<Number> = new Array<Number>[MAX_ITEMS];

    function initialize(world as World) {
        mWorld = world;
    }

    function close() as Void {
        mWorld = null;
    }

    function drop(kind as Number, x as Number, y as Number) as Void {
        if (mCount >= MAX_ITEMS) { return; }
        mKind[mCount] = kind;
        mX[mCount] = x;
        mY[mCount] = y << 4;
        mVy[mCount] = -220;
        mMs[mCount] = 0;
        mCount++;
    }

    // Where the nearest one is, for the autopilot, or -1.
    function nearest(hx as Number) as Number {
        var best = -1;
        var gap = 170;
        for (var i = 0; i < mCount; i++) {
            var far = (mX[i] - hx).abs();
            if (far < gap && mMs[i] > 500) {
                gap = far;
                best = mX[i];
            }
        }
        return best;
    }

    function move(ms as Number) as Void {
        var world = mWorld as World;
        for (var i = mCount - 1; i >= 0; i--) {
            mMs[i] += ms;
            var y = mY[i] >> 4;
            if (mVy[i] != AT_REST) {
                var floor = world.level.surface(mX[i], y - 6);
                mVy[i] += 700 * ms / 1000;
                mY[i] += mVy[i] * ms >> 6;
                if (mVy[i] > 0 && mY[i] >> 4 >= floor - 16) {
                    mY[i] = (floor - 16) << 4;
                    mVy[i] = AT_REST;
                }
            }
            var taken = mMs[i] > 250 && world.hero.touches(mX[i], y, 16);
            if (taken) { take(world, mKind[i], mX[i], y); }
            if (taken || mMs[i] > 11000 || y > world.level.height + 40) {
                mCount--;
                mKind[i] = mKind[mCount];
                mX[i] = mX[mCount];
                mY[i] = mY[mCount];
                mVy[i] = mVy[mCount];
                mMs[i] = mMs[mCount];
            }
        }
    }

    private function take(world as World, kind as Number, x as Number, y as Number) as Void {
        var hero = world.hero;
        world.sound.play(kind == ITEM_STAR ? SOUND_STAR : SOUND_PICKUP);
        if (kind == ITEM_STAR) {
            world.stars++;
            world.score += 100;
        } else if (kind == ITEM_LUNCH) {
            hero.heal(4);
        } else if (kind == ITEM_COFFEE) {
            hero.heal(2);
        } else {
            hero.arm(kind, ROUNDS[kind]);
        }
        world.hud.popup(ITEM_NAMES[kind], x, y - 50, world.clock);
    }

    function draw(dc as Graphics.Dc, camX as Number, camY as Number) as Void {
        if (mCount == 0) { return; }
        var world = mWorld as World;
        var art = world.art.items;
        for (var i = 0; i < mCount; i++) {
            var x = mX[i] - camX;
            if (x < -30 || x > SCREEN_W + 30 || mMs[i] > 8500 && (mMs[i] >> 6 & 1) == 0) { continue; }
            var frame = mKind[i];
            var y = (mY[i] >> 4) - camY + (Wave.at(mMs[i]) * 3 >> 8);
            // A glint passes over it now and then.
            var lit = mMs[i] % 1500 < 70 ? LIT_WHITE : LIT_NONE;
            art.stamp(dc, x * PX_MUL >> PX_SHIFT, y * PX_MUL >> PX_SHIFT, frame, lit);
        }
        if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
    }
}
