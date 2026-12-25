import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

const MAX_FOES = 26;

const ADVANCE = 0;
const ATTACK = 1;
const AIRBORNE = 2;
const STAGGER = 3;
const FLUNG = 4;
const DOWN = 5;

const GAG_TOILET = 0;
const GAG_SELFIE = 1;
const GAG_DECKCHAIR = 2;
const GAG_TIED = 3;
const GAG_CHEER = 4;
const GAG_COFFEE = 5;
const GAG_CAT = 6;
const GAG_GULL = 7;
const GAG_GOOSE = 8;
const GAG_CABIN = 9;
const GAG_CABIN_OPEN = 10;
const GAG_COW = 11;
const GAG_MONKEY = 12;

const SOLDIER_FRAMES = 12;
const DOG_FRAMES = 6;

// Everyone and everything in a level that isn't the hero or the boss, one slot each across the arrays.
class Foes {
    var count as Number = 0;
    // Where the last call to nearest found its target, and how long a round takes to what along found.
    var aimX as Number = 0;
    var aimY as Number = 0;
    var aimMs as Number = 0;
    var reach as Number = 0;
    private const HALF_WIDE = 24;
    private const LEDGE_PX = 45;
    private const HOP_CLEAR_PX = 36;
    private const FINGER_PX = 24;

    private const HP = [2, 9, 8, 4, 6, 1, 3, 3, 3, 1, 3, 2, 2, 1, 1, 6, 7, 1, 4];
    private const POINTS = [10, 50, 40, 30, 40, 20, 30, 10, 10, 0, 100, 60, 60, 0, 50, 150, 100, 0, 80];
    // How far above its anchor the middle of each kind is.
    private const MIDDLE = [44, 44, 40, 24, 0, 0, 0, 24, 24, 30, 36, 40, 26, 30, 0, 26, 56, 36, 26];

    private var mWorld as World?;
    private var mX as Array<Number> = new Array<Number>[MAX_FOES];
    private var mY as Array<Number> = new Array<Number>[MAX_FOES];
    private var mVx as Array<Number> = new Array<Number>[MAX_FOES];
    private var mVy as Array<Number> = new Array<Number>[MAX_FOES];
    private var mKind as Array<Number> = new Array<Number>[MAX_FOES];
    private var mState as Array<Number> = new Array<Number>[MAX_FOES];
    private var mMs as Array<Number> = new Array<Number>[MAX_FOES];
    private var mHp as Array<Number> = new Array<Number>[MAX_FOES];
    private var mId as Array<Number> = new Array<Number>[MAX_FOES];
    private var mWay as Array<Number> = new Array<Number>[MAX_FOES];
    private var mFlash as Array<Number> = new Array<Number>[MAX_FOES];
    // The floor under a flier, looked up for one of them every fourth frame: its shadow can lag.
    private var mFloor as Array<Number> = new Array<Number>[MAX_FOES];
    private var mIds as Number = 0;

    function initialize(world as World) {
        mWorld = world;
    }

    function close() as Void {
        mWorld = null;
    }

    private function boxed(kind as Number) as Boolean {
        return kind <= SHIELD || kind >= TOILET && kind <= DECKCHAIR;
    }

    // A soldier who kneels shoots low, to be jumped. One who stands shoots high, to be ducked.
    private function kneels(id as Number) as Boolean {
        return id % 3 == 0;
    }

    // What pops up over one of these, for the Hud to have ready.
    static function phrases(kind as Number) as Array<String> {
        switch (kind) {
            case INTERN: return ["+500"];
            case TOILET: return ["OCCUPIED!"];
            case SELFIE: return ["0 LIKES"];
            case DECKCHAIR: return ["LEAVE DENIED"];
            case VACUUM: return ["MEOW.", "GOOD CAT"];
            case GOOSE: return ["HONK!"];
            case CABIN: return ["DO YOU MIND?", "OCCUPIED!"];
            case COW: return ["MOO."];
        }
        return [];
    }

    function census() as String {
        var out = "";
        for (var i = 0; i < count; i++) { if (mKind[i] <= COURIER) { out += " " + mKind[i] + ":" + mState[i] + "@" + (mX[i] >> 4) + "," + (mY[i] >> 4); } }
        return out;
    }

    function clear() as Void {
        count = 0;
    }

    // Those a gate waits for. One left behind on another storey doesn't count.
    function fighting() as Number {
        var n = 0;
        var top = (mWorld as World).camY;
        for (var i = 0; i < count; i++) {
            if (mKind[i] <= COURIER && mState[i] < FLUNG && onScreen(mY[i] >> 4, top)) { n++; }
        }
        return n;
    }

    private function onScreen(y as Number, top as Number) as Boolean {
        return y > top + 60 && y < top + SCREEN_W + 40;
    }

    // Adds everyone of the crew who is on to the list.
    function addCrew(list as Array<Number>) as Void {
        for (var i = 0; i < count; i++) {
            var kind = mKind[i];
            if (kind <= COURIER && list.indexOf(kind) < 0) { list.add(kind); }
        }
    }

    // A script event: from beyond an edge of the screen, or at a place in the level.
    function enter(kind as Number, mode as Number, x as Number, y as Number) as Void {
        var world = mWorld as World;
        var flier = kind == GUNQUAD || kind == QUAD || kind == COURIER || kind == SEAGULL;
        if (mode == AT_PLACE) {
            var row = flier ? y : world.level.surface(x, y - 10);
            spawn(kind, x, row == NO_FLOOR ? y : row, x < world.hero.x >> 4 ? 1 : -1);
            return;
        }
        var way = mode == FROM_THE_RIGHT ? -1 : 1;
        var at = mode == FROM_THE_RIGHT ? world.camX + SCREEN_W + 40 + x : world.camX - 40 - x;
        if (flier) {
            spawn(kind, at, world.camY + 348 - y, way);
            return;
        }
        for (var tries = 0; tries < 8; tries++) {
            var row = world.level.surface(at, world.camY + 120);
            if (row != NO_FLOOR) {
                spawn(kind, at, row, way);
                return;
            }
            at -= way * 24;
        }
    }

    function spawn(kind as Number, x as Number, y as Number, way as Number) as Void {
        if (count >= MAX_FOES) { return; }
        var world = mWorld as World;
        var i = count;
        count++;
        mIds = mIds == 98 ? 0 : mIds + 1;
        mKind[i] = kind;
        mX[i] = x << 4;
        mY[i] = y << 4;
        mVx[i] = kind == SOLDIER ? 78 : kind == TROOPER ? 44 : kind == SHIELD ? 52 : kind == DOG ? 185 : 95;
        mVy[i] = 0;
        mState[i] = ADVANCE;
        mMs[i] = world.random() * 2;
        mHp[i] = HP[kind];
        mId[i] = mIds;
        mWay[i] = way;
        mFlash[i] = 0;
        mFloor[i] = NO_FLOOR;
    }

    // Kinds the hero's aim goes for. The harmless ones have to be hit by accident.
    private function hostile(kind as Number) as Boolean {
        return kind <= CRATE || kind == GOOSE || kind == MONKEY || kind == CABIN || kind == SEAGULL || kind == TOILET || kind == SELFIE || kind == DECKCHAIR;
    }

    function nearest(hx as Number, hy as Number, facing as Number) as Number {
        var best = NO_TARGET;
        var bestGap = 420;
        var xs = mX;
        var states = mState;
        var n = count;
        for (var i = 0; i < n; i++) {
            var x = xs[i] >> 4;
            var gap = (x - hx) * facing;
            if (gap < 0 || gap > bestGap || states[i] >= FLUNG) { continue; }
            var kind = mKind[i];
            if (!hostile(kind)) { continue; }
            var y = (mY[i] >> 4) - MIDDLE[kind];
            // The gun doesn't point down, so only a gentle slope is within its aim.
            if (y - hy > gap && y - hy > 40 || hy - y > 330) { continue; }
            gap += (y - hy).abs() / 2;
            if (kind >= BARREL) { gap += 40; }
            if (gap < bestGap) {
                bestGap = gap;
                best = mId[i];
                aimX = x;
                aimY = y;
            }
        }
        return best;
    }

    // How far ahead the nearest one who fights is, within the player's reach. Someone on a ledge counts as
    // further off until he is near enough to shoot diagonally, because the keys point only level, halfway and up.
    function ahead(hx as Number, hy as Number) as Number {
        var least = 999;
        for (var i = 0; i < count; i++) {
            var gap = (mX[i] >> 4) - hx;
            var up = hy - (mY[i] >> 4);
            if (gap <= -10 || mKind[i] >= BARREL || mState[i] >= FLUNG || up <= -190 || up >= 190) { continue; }
            if (up > LEDGE_PX && gap > up + 40 && gap < 200) { gap = 200; }
            if (gap < least) { least = gap; }
        }
        return least;
    }

    // The best foe within about 30 degrees of the way the player points, which is dx and dy in 256ths.
    function toward(hx as Number, hy as Number, dx as Number, dy as Number) as Number {
        var best = NO_TARGET;
        var least = 460;
        for (var i = 0; i < count; i++) {
            var kind = mKind[i];
            if (mState[i] >= FLUNG || !hostile(kind)) { continue; }
            var x = mX[i] >> 4;
            var y = (mY[i] >> 4) - MIDDLE[kind];
            var along = ((x - hx) * dx + (y - hy) * dy) >> 8;
            var aside = (((x - hx) * dy - (y - hy) * dx) >> 8).abs();
            if (along <= 0 || aside > 24 + along * 9 / 16) { continue; }
            var cost = along + aside + (kind >= BARREL ? 40 : 0);
            if (cost < least) {
                least = cost;
                best = mId[i];
                aimX = x;
                aimY = y;
            }
        }
        return best;
    }

    // How far a straight round may miss by and still count, because a fingertip covers a whole enemy. The keys
    // point only level, halfway and up, so those three get more.
    static function near(at as Number, dx as Number, dy as Number) as Number {
        return 8 + (dx == 0 || dy == 0 || dx.abs() == dy.abs() ? at / 7 : at / 16);
    }

    // Whether a finger at this place in the level is on someone the gun can hit.
    function under(x as Number, y as Number) as Boolean {
        for (var i = 0; i < count; i++) {
            var tall = MIDDLE[mKind[i]];
            if (mState[i] < FLUNG && hostile(mKind[i]) && ((mX[i] >> 4) - x).abs() < HALF_WIDE + FINGER_PX && ((mY[i] >> 4) - tall - y).abs() < tall + FINGER_PX) { return true; }
        }
        return false;
    }

    // The first foe a straight line goes through, for rounds nobody steers. dx and dy are its direction in 256ths,
    // and reach is how far along it he is.
    function crossed(x as Number, y as Number, dx as Number, dy as Number) as Number {
        var best = NO_TARGET;
        reach = 460;
        var flat = dx.abs();
        var steep = dy.abs();
        for (var i = 0; i < count; i++) {
            if (mState[i] >= FLUNG || !hostile(mKind[i])) { continue; }
            var tall = MIDDLE[mKind[i]];
            var gx = (mX[i] >> 4) - x;
            var gy = (mY[i] >> 4) - tall - y;
            var at = (gx * dx + gy * dy) >> 8;
            if (at <= 0 || at >= reach) { continue; }
            var half = (flat * (tall < HALF_WIDE ? HALF_WIDE : tall) + steep * HALF_WIDE) >> 8;
            if (((gx * dy - gy * dx) >> 8).abs() <= half + Foes.near(at, dx, dy)) {
                reach = at;
                best = mId[i];
            }
        }
        return best;
    }

    // The first foe close to a line from a point, for rounds fired off the aim.
    function along(x as Number, y as Number, vx as Number, vy as Number) as Number {
        var best = NO_TARGET;
        var bestAt = 420;
        for (var i = 0; i < count; i++) {
            if (mState[i] >= FLUNG) { continue; }
            var dx = (mX[i] >> 4) - x;
            var dy = (mY[i] >> 4) - MIDDLE[mKind[i]] - y;
            var at = (dx * vx + dy * vy) / SHOT_SPEED;
            if (at <= 0 || at >= bestAt) { continue; }
            if (((dx * vy - dy * vx) / SHOT_SPEED).abs() < 30) {
                bestAt = at;
                best = mId[i];
            }
        }
        aimMs = bestAt * 1000 / SHOT_SPEED;
        return best;
    }

    // Everything on a line. dx and dy are its direction in 256ths.
    function pierce(x as Number, y as Number, dx as Number, dy as Number, damage as Number) as Void {
        for (var i = 0; i < count; i++) {
            if (mState[i] >= FLUNG) { continue; }
            var gx = (mX[i] >> 4) - x;
            var gy = (mY[i] >> 4) - MIDDLE[mKind[i]] - y;
            var at = (gx * dx + gy * dy) >> 8;
            if (at > -20 && at < 470 && ((gx * dy - gy * dx) >> 8).abs() < 34) { harm(i, damage, true); }
        }
    }

    function strike(id as Number, damage as Number, blast as Boolean) as Void {
        for (var i = 0; i < count; i++) {
            if (mId[i] == id) {
                if (mState[i] < FLUNG) { harm(i, damage, blast); }
                return;
            }
        }
    }

    function blast(x as Number, y as Number, reach as Number, damage as Number) as Void {
        for (var i = 0; i < count; i++) {
            if (mState[i] >= FLUNG) { continue; }
            var gap = (mX[i] >> 4) - x;
            var rise = (mY[i] >> 4) - y;
            if (gap < reach && gap > -reach && rise < reach + 22 && rise > -reach) { harm(i, damage, true); }
        }
    }

    function touching(x as Number, y as Number) as Boolean {
        for (var i = 0; i < count; i++) {
            var gap = (mX[i] >> 4) - x;
            var foot = mY[i] >> 4;
            if (gap < 24 && gap > -24 && mState[i] < FLUNG && y > foot - 80 && y < foot + 24) { return true; }
        }
        return false;
    }

    // Sets where a homing rocket should go. False when its target has gone.
    function find(id as Number) as Boolean {
        for (var i = 0; i < count; i++) {
            if (mId[i] == id && mState[i] < FLUNG) {
                aimX = mX[i] >> 4;
                aimY = (mY[i] >> 4) - MIDDLE[mKind[i]];
                return true;
            }
        }
        return false;
    }

    // Once for each cat. In a long fight beside one it would never stop.
    private function meow(world as World, i as Number) as Void {
        if (mHp[i] <= 0) { return; }
        mHp[i] = 0;
        world.sound.play(SOUND_CAT);
    }

    private function harm(i as Number, damage as Number, blast as Boolean) as Void {
        var world = mWorld as World;
        var kind = mKind[i];
        var x = mX[i] >> 4;
        var y = mY[i] >> 4;
        if (kind == INTERN) { return; }
        if (kind == VACUUM || kind == COW) {
            if (mFlash[i] <= 0) {
                mFlash[i] = 6000;
                world.hud.popup(kind == COW ? "MOO." : "MEOW.", x, y - 80, world.clock);
                if (kind == VACUUM) { meow(world, i); }
            }
            return;
        }
        // The shield is a door with a letterbox, and it takes the front.
        if (kind == SHIELD && !blast && mState[i] != STAGGER && (world.hero.x >> 4 < x) == (mWay[i] < 0)) {
            world.fx.spray(x + mWay[i] * 24, y - 44, 1);
            mVy[i] += damage;
            if (mVy[i] >= 7) {
                mState[i] = STAGGER;
                mMs[i] = 0;
                mVy[i] = 0;
            }
            return;
        }
        var hp = mHp[i] - damage;
        mHp[i] = hp;
        mFlash[i] = 50;
        if (kind == GOOSE && mState[i] == ADVANCE) {
            mState[i] = ATTACK;
            world.hud.popup("HONK!", x, y - 70, world.clock);
            world.sound.play(SOUND_GOOSE);
        }
        if (boxed(kind)) { world.fx.unpack(x, y - 46, hp > 0 ? 1 : kind == TROOPER ? 9 : 6); }
        if (hp > 0) { return; }
        world.reward(POINTS[kind], x, y - 60);
        var away = mX[i] >= world.hero.x ? 1 : -1;
        mMs[i] = 0;
        if (kind == BARREL || kind == CRATE) {
            // A short fuse, so a row of barrels goes off one after another.
            mState[i] = DOWN;
            mMs[i] = blast ? -130 : 0;
        } else if (kind == TROOPER || kind == CABIN || kind == COURIER || kind == SEAGULL) {
            mState[i] = DOWN;
            if (kind == SEAGULL) { world.items.drop(ITEM_LUNCH, x, y); }
            if (kind == COURIER) { world.items.drop(ITEM_SPREADSHEET + mId[i] % 4, x, y + 20); }
        } else {
            mState[i] = FLUNG;
            mVx[i] = away * (blast ? 150 + world.random() / 2 : 70);
            mVy[i] = kind == GUNQUAD || kind == QUAD ? -60 : blast ? -330 - world.random() / 2 : -190;
            if (kind == TOILET) { world.hud.popup("OCCUPIED!", x, y - 90, world.clock); }
            else if (kind == SELFIE) { world.hud.popup("0 LIKES", x, y - 90, world.clock); }
            else if (kind == DECKCHAIR) { world.hud.popup("LEAVE DENIED", x, y - 80, world.clock); }
            if (kind >= TOILET || world.random() < 26) { world.items.drop(ITEM_STAR, x, y - 40); }
        }
    }

    function move(ms as Number) as Void {
        var world = mWorld as World;
        var hero = world.hero;
        var hx = hero.x >> 4;
        var least = world.camX - 170;
        var most = world.camX + SCREEN_W + 700;
        var foot = world.camY + SCREEN_W + 260;
        var xs = mX;
        var ys = mY;
        var kinds = mKind;
        var states = mState;
        var clocks = mMs;
        var flashes = mFlash;
        for (var i = count - 1; i >= 0; i--) {
            var kind = kinds[i];
            var state = states[i];
            var x = xs[i] >> 4;
            var clock = clocks[i] + ms;
            clocks[i] = clock;
            if (flashes[i] > 0) { flashes[i] -= ms; }
            var gone = x < least || x > most || ys[i] >> 4 > foot;
            if (gone) {
                remove(i);
                continue;
            }
            if (state == FLUNG) { gone = tumble(world, i, ms, x, clock); }
            else if (state == DOWN) { gone = finish(world, i, x, clock); }
            else if (kind <= DOG) { march(world, i, ms, x, clock, x - hx); }
            else if (kind == GUNQUAD) { hover(world, i, ms, x, clock, hx); }
            else if (kind == QUAD) { gone = dive(world, i, ms, x, clock, hx); }
            else if (kind == COURIER || kind == SEAGULL) {
                mX[i] += mWay[i] * (kind == COURIER ? 70 : 110) * ms >> 6;
                mY[i] += (Wave.at((world.clock + mId[i] * 300) / 2) * 34 >> 8) * ms >> 6;
                gone = x < world.camX - 60 || x > world.camX + SCREEN_W + 360;
            }
            else if (kind >= INTERN) { gone = idle(world, i, ms, x, clock, x - hx); }
            if (gone) { remove(i); }
        }
    }

    private function remove(i as Number) as Void {
        count--;
        var last = count;
        mX[i] = mX[last];
        mY[i] = mY[last];
        mVx[i] = mVx[last];
        mVy[i] = mVy[last];
        mKind[i] = mKind[last];
        mState[i] = mState[last];
        mMs[i] = mMs[last];
        mHp[i] = mHp[last];
        mId[i] = mId[last];
        mWay[i] = mWay[last];
        mFlash[i] = mFlash[last];
        mFloor[i] = mFloor[last];
    }

    private function tumble(world as World, i as Number, ms as Number, x as Number, clock as Number) as Boolean {
        var kind = mKind[i];
        var before = mY[i] >> 4;
        mVy[i] += GRAVITY * ms / 1000;
        mX[i] += mVx[i] * ms >> 6;
        mY[i] += mVy[i] * ms >> 6;
        if (mVy[i] <= 0) { return false; }
        var floor = world.level.surface(x, before - 2);
        if (kind == GUNQUAD || kind == QUAD) {
            if ((clock >> 7) != (clock - ms) >> 7) { world.fx.puff(x, mY[i] >> 4, 10, -40); }
            if (mY[i] >> 4 < floor - 20) { return false; }
            world.explode(x, floor - 24, true);
            return true;
        }
        if (mY[i] >> 4 >= floor) {
            mY[i] = floor << 4;
            mState[i] = DOWN;
            mMs[i] = 0;
        }
        return false;
    }

    private function finish(world as World, i as Number, x as Number, clock as Number) as Boolean {
        var kind = mKind[i];
        var y = mY[i] >> 4;
        if (kind == TROOPER) {
            if (clock <= 620) { return false; }
            world.explode(x, y - 36, true);
            return true;
        }
        if (kind == CABIN) {
            if (mFlash[i] > 0 || mHp[i] > -99) {
                mHp[i] = -100;
                world.fx.boom(x, y - 50, false);
                world.fx.scrap(x, y - 60, 4);
                world.sound.play(SOUND_BOOM);
                spawn(TOILET, x + 6, y, mWay[i]);
                world.hud.popup("DO YOU MIND?", x, y - 120, world.clock);
            }
            return false;
        }
        if (kind == COURIER || kind == SEAGULL) {
            // Relieved of its load, it leaves faster than it came.
            mY[i] -= 14 * clock / 100;
            mX[i] += mWay[i] * 60;
            return y < world.camY - 60;
        }
        if (kind == BARREL) {
            if (clock <= 0) { return false; }
            world.explode(x, y - 34, true);
            return true;
        }
        if (kind == CRATE) {
            if (clock <= 0) { return false; }
            world.fx.boom(x, y - 24, false);
            world.fx.scrap(x, y - 24, 5);
            var id = mId[i] % 6;
            world.items.drop(id < 4 ? ITEM_SPREADSHEET + id : id == 4 ? ITEM_LUNCH : ITEM_COFFEE, x, y - 30);
            return true;
        }
        return clock > 900;
    }

    // Soldiers, troopers, shields and dogs: walk at the hero, hop over what is in the way, stop at a
    // distance and shoot. Dogs don't stop.
    private function march(world as World, i as Number, ms as Number, x as Number, clock as Number, gap as Number) as Void {
        var kind = mKind[i];
        var state = mState[i];
        var row = mY[i] >> 4;
        var level = world.level;
        if (state == AIRBORNE) {
            mVy[i] += GRAVITY * ms / 1000;
            var next = mX[i] + (mWay[i] * (kind == DOG ? 240 : 150) * ms >> 6);
            if (level.groundAt(next >> 4) >= row - 4) { mX[i] = next; }
            mY[i] += mVy[i] * ms >> 6;
            if (kind == DOG && world.hero.touches(x, row - 20, 14)) { world.hero.hurt(); }
            if (mVy[i] > 0) {
                var floor = level.surface(x, row - 2);
                if (mY[i] >> 4 >= floor) {
                    mY[i] = floor << 4;
                    mVy[i] = 0;
                    mState[i] = ADVANCE;
                }
            }
            return;
        }
        if (state == STAGGER) {
            if (clock > 1100) { mState[i] = ADVANCE; }
            return;
        }
        var far = gap < 0 ? -gap : gap;
        if (state == ATTACK) {
            var post = 150 + (mId[i] * 37) % 130;
            mWay[i] = gap > 0 ? -1 : 1;
            if (far > post + 130) {
                mState[i] = ADVANCE;
            } else if (clock > (kind == TROOPER ? 1900 : kind == SHIELD ? 1700 : 1500)) {
                mMs[i] = 0;
                if (far > 460 || !onScreen(row, world.camY)) { return; }
                if (kind == TROOPER) { world.shots.add(ROCKET, x + mWay[i] * 60, row - 74, mWay[i] * 190, 34, 2600, NO_TARGET, 0); }
                else if (kind == SOLDIER && kneels(mId[i])) { world.shots.aim(x + mWay[i] * 48, row - 34, 170, 26); }
                else { world.shots.aim(x + mWay[i] * 48, row - 52, 170, 62); }
            }
            return;
        }
        var way = mWay[i];
        if (kind == DOG) {
            // It overshoots, skids and comes back.
            if (gap * way > 190) {
                way = -way;
                mWay[i] = way;
            }
            if (far < 120 && far > 70 && gap * way < 0 && level.groundAt(x + way * 16) >= row - 24) {
                leap(i, -290);
                world.sound.play(SOUND_BARK);
                return;
            }
            if (world.hero.touches(x, row - 20, 10)) { world.hero.hurt(); }
        } else {
            way = gap > 0 ? -1 : 1;
            mWay[i] = way;
            if (far < 150 + (mId[i] * 37) % 130 && far > 30) {
                mState[i] = ATTACK;
                mMs[i] = world.random() * 3;
                return;
            }
        }
        var next = x + way * 16;
        var wall = row - level.groundAt(next);
        if (wall > 24) {
            hop(i, kind, -Math.sqrt(2 * GRAVITY * (wall + HOP_CLEAR_PX)).toNumber());
            return;
        }
        var floor = level.surface(next, row - 24);
        if (floor > row + 70) {
            if (floor == NO_FLOOR || (floor - row) > 160) { hop(i, kind, -400); return; }
        }
        mX[i] += way * mVx[i] * ms >> 6;
        floor = level.surface(x, row - 24);
        if (floor > row + 24) { leap(i, 0); } else { mY[i] = floor << 4; }
    }

    private function hop(i as Number, kind as Number, speed as Number) as Void {
        if (kind == TROOPER || kind == SHIELD) {
            mState[i] = ATTACK;
            return;
        }
        leap(i, speed);
    }

    private function leap(i as Number, speed as Number) as Void {
        mState[i] = AIRBORNE;
        mVy[i] = speed;
    }

    private function hover(world as World, i as Number, ms as Number, x as Number, clock as Number, hx as Number) as Void {
        var want = hx + (hx < world.camX + 270 ? 150 : -150) + (mId[i] % 3) * 34;
        if (x > want + 30) { mX[i] -= mVx[i] * ms >> 6; }
        else if (x < want - 30) { mX[i] += mVx[i] * ms >> 6; }
        var high = (world.hero.y >> 4) - 150 - (mId[i] % 3) * 24;
        var y = mY[i] >> 4;
        mY[i] += ((y > high + 20 ? -40 : y < high - 20 ? 40 : 0) + (Wave.at((world.clock + mId[i] * 300) / 2) * 24 >> 8)) * ms >> 6;
        mWay[i] = x > hx ? -1 : 1;
        if (clock > 1500 && x < world.camX + SCREEN_W && x > world.camX && y > world.camY) {
            world.shots.aim(x - 34, y + 20, 190, 40);
            // Two rounds, then a longer wait.
            mVy[i] = 1 - mVy[i];
            mMs[i] = mVy[i] == 1 ? 1280 : -300;
        }
    }

    // A mini drone with a grudge: it comes in fast, hangs for a moment, beeps, and goes for the hero.
    private function dive(world as World, i as Number, ms as Number, x as Number, clock as Number, hx as Number) as Boolean {
        var y = mY[i] >> 4;
        var hero = world.hero;
        if (mState[i] == ADVANCE) {
            var far = (x - hx).abs();
            mWay[i] = x > hx ? -1 : 1;
            if (far > 170 + mId[i] % 4 * 14) {
                mX[i] += mWay[i] * 165 * ms >> 6;
                mY[i] += (Wave.at((world.clock + mId[i] * 200)) * 60 >> 8) * ms >> 6;
            } else {
                mState[i] = ATTACK;
                mMs[i] = -420 - mId[i] % 5 * 90;
                world.sound.play(SOUND_CHIRP);
            }
            return false;
        }
        if (clock < 0) { return false; }
        if (mVy[i] == 0) {
            var dx = hx - x;
            var dy = (hero.y >> 4) - 34 - y;
            var far = dx.abs() + dy.abs() / 2 + 1;
            mVx[i] = dx * 270 / far;
            mVy[i] = dy * 270 / far + 1;
        }
        mX[i] += mVx[i] * ms >> 6;
        mY[i] += mVy[i] * ms >> 6;
        var hit = hero.touches(x, y, 8);
        if (hit || clock > 1500 || y > world.level.surface(x, y - 14) - 10) {
            if (hit) { hero.hurt(); }
            world.explode(x, y, false);
            return true;
        }
        return false;
    }

    // The ones who are only here for the day.
    private function idle(world as World, i as Number, ms as Number, x as Number, clock as Number, gap as Number) as Boolean {
        var kind = mKind[i];
        var y = mY[i] >> 4;
        var hero = world.hero;
        var close = hero.touches(x, y - 20, 14);
        if (kind == INTERN) {
            if (mState[i] == ADVANCE) {
                if (!close) { return false; }
                mState[i] = ATTACK;
                mMs[i] = 0;
                world.freed++;
                world.bonus(500, "+500", x, y - 90);
                world.sound.play(SOUND_STAR);
                hero.heal(2);
            }
            return clock > 4200 && mState[i] == ATTACK;
        }
        if (kind == VACUUM) {
            var way = Wave.at((world.clock + mId[i] * 100) / 6) > 0 ? 1 : -1;
            var next = x + way * 20;
            if ((world.level.surface(next, y - 10) - y).abs() < 6) { mX[i] += way * 34 * ms >> 6; }
            if (close && mState[i] == ADVANCE) {
                mState[i] = ATTACK;
                world.bonus(200, "GOOD CAT", x, y - 80);
                meow(world, i);
            }
            return false;
        }
        if (kind == GOOSE) {
            if (mState[i] == ADVANCE) {
                if (gap.abs() < 130) {
                    mState[i] = ATTACK;
                    world.hud.popup("HONK!", x, y - 70, world.clock);
                    world.sound.play(SOUND_GOOSE);
                }
                return false;
            }
            var way = gap > 0 ? -1 : 1;
            var floor = world.level.surface(x + way * 10, y - 26);
            if ((floor - y).abs() < 27) {
                mX[i] += way * 105 * ms >> 6;
                mY[i] = floor << 4;
            }
            if (close) { hero.hurt(); }
            return false;
        }
        if (kind == MONKEY && clock > 1900 && gap.abs() < 330 && onScreen(y, world.camY)) {
            mMs[i] = 0;
            world.shots.add(BANANA, x, y - 44, -gap * 10 / 9, -430, 3000, NO_TARGET, 0);
        }
        return false;
    }

    private function gag(i as Number, clock as Number) as Number {
        var state = mState[i];
        switch (mKind[i]) {
            case INTERN: return state == ADVANCE ? GAG_TIED : clock < 900 ? GAG_CHEER : GAG_COFFEE;
            case TOILET: return GAG_TOILET;
            case SELFIE: return GAG_SELFIE;
            case DECKCHAIR: return GAG_DECKCHAIR;
            case VACUUM: return GAG_CAT;
            case SEAGULL: return GAG_GULL;
            case GOOSE: return GAG_GOOSE;
            case CABIN: return state == DOWN ? GAG_CABIN_OPEN : GAG_CABIN;
            case COW: return GAG_COW;
        }
        return GAG_MONKEY;
    }

    function draw(dc as Graphics.Dc, camX as Number, camY as Number, left as Number, right as Number, head as Number, foot as Number) as Void {
        var world = mWorld as World;
        var side = world.stage.side;
        var level = world.level;
        var all = world.art;
        var shadows = all.shadows;
        var shadowX = shadows.x;
        var shadowY = shadows.y;
        var shadowBuffers = shadows.buffers;
        var shadowByLight = all.shadowByLight;
        var xs = mX;
        var ys = mY;
        var kinds = mKind;
        var states = mState;
        var clocks = mMs;
        var ways = mWay;
        var ids = mId;
        var flashes = mFlash;
        var turn = world.turn;
        var n = count;
        // A figure reaches this far from its feet.
        left -= 60;
        right += 60;
        head -= 60;
        foot += 120;
        for (var i = 0; i < n; i++) {
            var x = (xs[i] >> 4) - camX;
            var y = (ys[i] >> 4) - camY;
            if (x < left || x > right || y < head || y > foot) { continue; }
            var kind = kinds[i];
            var state = states[i];
            var clock = clocks[i];
            var frame = 0;
            var art = kind <= COURIER ? all.crew(kind) : kind <= CRATE ? all.props : all.gags as Sprites;
            var flying = state == FLUNG || state == AIRBORNE;
            if (kind == SOLDIER) {
                if (state == ADVANCE) { frame = (clock + 60000) / 82 % 6; }
                else if (state == ATTACK) { frame = kneels(ids[i]) ? 7 : 6; }
                else if (state == AIRBORNE) { frame = 2; }
                else if (state == FLUNG) { frame = clock < 110 ? 8 : 9 + (clock / 150 & 1); }
                else {
                    if (clock > 500 && (clock >> 6 & 1) == 0) { continue; }
                    frame = 11;
                }
                if (ways[i] > 0 && frame < 8) { frame += SOLDIER_FRAMES; }
            } else if (kind == TROOPER) {
                if (state == ADVANCE || state == AIRBORNE) { frame = clock >> 8 & 1; }
                else if (state == ATTACK) { frame = clock < 260 ? 3 : 2; }
                else { frame = 4; }
            } else if (kind == SHIELD) {
                if (state == ADVANCE || state == AIRBORNE) { frame = clock / 220 & 1; }
                else if (state == ATTACK) { frame = 2; }
                else if (state == DOWN) {
                    if (clock > 500 && (clock >> 6 & 1) == 0) { continue; }
                    frame = 4;
                }
                else { frame = 3; }
            } else if (kind == DOG) {
                if (state == AIRBORNE) { frame = 4; }
                else if (state >= FLUNG) {
                    if (clock > 500 && (clock >> 6 & 1) == 0) { continue; }
                    frame = 5;
                }
                else { frame = (clock + 60000) / 70 & 3; }
                if (ways[i] > 0 && frame < 5) { frame += DOG_FRAMES; }
            } else if (kind == GUNQUAD) {
                flying = true;
                frame = state == FLUNG ? 2 : clock >> 5 & 1;
            } else if (kind == QUAD) {
                flying = true;
                frame = state == FLUNG ? 3 : state == ATTACK && clock > 0 ? 2 : clock >> 5 & 1;
            } else if (kind == COURIER) {
                flying = true;
                frame = state == DOWN ? 2 : clock >> 5 & 1;
            } else if (kind == BARREL || kind == CRATE) {
                frame = kind == BARREL ? 0 : 2;
            } else {
                if (state == DOWN && kind != CABIN && kind != SEAGULL && (clock >> 6 & 1) == 0) { continue; }
                frame = gag(i, clock);
                flying = flying || kind == SEAGULL;
                if (kind == INTERN && state == ATTACK && clock < 900) { y -= clock * (900 - clock) / 5000; }
            }
            var lit = flashes[i] > 0 && kind != COW && kind != VACUUM ? LIT_WHITE : side[(x + SIDE_SPAN) >> 5];
            if (flying) {
                if (((i + turn) & 3) == 0) { mFloor[i] = level.surface(x + camX, y + camY - 4); }
                var row = mFloor[i];
                if (row != NO_FLOOR && row - camY < SCREEN_W) {
                    if (TIGHT) { shadows.stamp(dc, x * PX_MUL >> PX_SHIFT, (row - camY) * PX_MUL >> PX_SHIFT, SHADOW_JUMP, LIT_NONE); }
                    else { dc.drawBitmap(x + shadowX[SHADOW_JUMP], row - camY + shadowY[SHADOW_JUMP], shadowBuffers[SHADOW_JUMP]); }
                }
            } else {
                var cast = shadowByLight[lit];
                if (TIGHT) { shadows.stamp(dc, x * PX_MUL >> PX_SHIFT, y * PX_MUL >> PX_SHIFT, cast, LIT_NONE); }
                else { dc.drawBitmap(x + shadowX[cast], y + shadowY[cast], shadowBuffers[cast]); }
            }
            if (TIGHT) { art.stamp(dc, x * PX_MUL >> PX_SHIFT, y * PX_MUL >> PX_SHIFT, frame, lit); }
            else { dc.drawBitmap(x + art.x[frame], y + art.y[frame], art.buffers[frame * art.ways + art.way[lit]]); }
        }
        if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
    }
}
