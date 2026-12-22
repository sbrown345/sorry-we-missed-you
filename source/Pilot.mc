import Toybox.Lang;

// Plays the game through the same bits as the buttons. It runs the demo on the title screen, and it
// is how every level gets checked from end to end.
class Pilot {
    private var mSeed as Number = 4242;
    private var mTurn as Number = 0;
    private var mBits as Number = 0;
    private var mStuckMs as Number = 0;
    private var mLastX as Number = 0;
    private var mLastY as Number = 0;
    private var mJumpMs as Number = 0;
    private var mGoal as Number = 0;
    private var mOnLift as Boolean = false;

    private function random() as Number {
        mSeed = (mSeed * 1103515245 + 12345) & 0x7FFFFFFF;
        return (mSeed >> 16) & 255;
    }

    function think(world as World, ms as Number) as Number {
        if (mJumpMs > 0) { mJumpMs -= ms; }
        mStuckMs += ms;
        mTurn++;
        // Every other frame is quick enough, and the held buttons stay held.
        if ((mTurn & 1) == 0) { return mBits & HOLDS; }
        var hero = world.hero;
        var hx = hero.x >> 4;
        var hy = hero.y >> 4;
        if ((hx - mLastX).abs() > 24 || (hy - mLastY).abs() > 24) {
            mLastX = hx;
            mLastY = hy;
            mStuckMs = 0;
        }
        var facing = hero.facing;
        var gap = world.foes.nearest(hx, hy - 50, facing) == NO_TARGET ? 999 : (world.foes.aimX - hx).abs();
        var behind = world.foes.nearest(hx, hy - 50, -facing) == NO_TARGET ? 999 : (world.foes.aimX - hx).abs();
        var b = world.boss;
        var fighting = b != null && b.fights();
        var danger = 0;
        if (fighting) {
            var boss = b as Boss;
            var far = (boss.aimX() - hx).abs();
            if ((boss.aimX() - hx) * facing >= 0) { gap = far - 40; } else { behind = far; }
            danger = boss.dodge(hx, hy);
        }
        var bits = 0;
        if (world.flying) { bits = fly(world, hy); }
        else if (danger != 0) { bits = danger; }
        else if (world.level.route.size() > 0 && !fighting) { bits = climb(world, hx, hy); }
        else { bits = go(world, hx, hy, gap, fighting); }
        var threat = world.shots.threat(hx, hy);
        if (!mOnLift && threat < 84 && !hero.airborne()) {
            if (world.shots.ducks) { bits = HELD_DOWN; }
            else if (threat > 14) { bits |= TAP_JUMP; }
        }
        if (gap < 330) {
            bits |= HELD_FIRE;
            if (gap > 110 && random() < 9) { bits |= TAP_BOMB; }
        } else if (behind < 250 && danger == 0 && !mOnLift && !world.flying && !hero.airborne()) {
            // The gun keeps the hero facing one way until it stops.
            bits = facing > 0 ? HELD_LEFT : HELD_RIGHT;
        }
        if (mStuckMs > 1500 && !fighting && gap > 330) {
            bits |= TAP_JUMP;
            mStuckMs = 900;
        }
        if ((bits & TAP_JUMP) != 0) {
            if (mJumpMs > 0) { bits &= ~TAP_JUMP; } else { mJumpMs = 260; }
        }
        if (!world.flying) { bits |= HELD_JUMP; }
        mBits = bits;
        return bits;
    }

    private function go(world as World, hx as Number, hy as Number, gap as Number, fighting as Boolean) as Number {
        var item = world.items.nearest(hx);
        var way = 1;
        if (item >= 0) { way = item > hx + 8 ? 1 : item < hx - 8 ? -1 : 0; }
        else if (gap < 90 && hx > world.camX + 70) { way = -1; }
        else if (gap < 200) { way = 0; }
        else if (fighting) { way = gap > 230 ? 1 : 0; }
        // With its back to the enemy it can't fire, so it only turns when there is room to turn round again.
        return (way > 0 ? HELD_RIGHT : way < 0 ? HELD_LEFT : 0) | cross(world, hx, hy, way);
    }

    // Jumps at an edge or a wall, and again on the way down if there is still nothing to land on.
    private function cross(world as World, hx as Number, hy as Number, way as Number) as Number {
        if (way == 0) { return 0; }
        var level = world.level;
        var next = hx + way * 26;
        if (level.groundAt(next) < hy - STEP_UP) { return TAP_JUMP; }
        if (world.hero.airborne()) { return world.hero.falling() && level.surface(hx + way * 16, hy - 4) > hy + 150 ? TAP_JUMP : 0; }
        return level.surface(next, hy - STEP_UP) > hy + 120 ? TAP_JUMP : 0;
    }

    // Up the tower, from one landing to the next one above.
    private function climb(world as World, hx as Number, hy as Number) as Number {
        var route = world.level.route;
        if (!world.hero.airborne()) {
            mGoal = 0;
            while (mGoal < route.size() - 1 && route[mGoal][1] >= hy - 12) { mGoal++; }
        }
        var x = route[mGoal][0];
        var y = route[mGoal][1];
        mOnLift = false;
        var lifts = world.level.lifts;
        for (var i = 0; i < lifts.size(); i++) {
            var lift = lifts[i];
            var top = lift[1] < lift[2] ? lift[1] : lift[2];
            var foot = lift[1] < lift[2] ? lift[2] : lift[1];
            if (hy > foot + 40 || hy < top + 30 || y > top + 60) { continue; }
            var row = world.level.liftRow(lift, world.clock);
            mOnLift = true;
            // Wait beside the shaft until the cradle is down, then get on and stay on.
            if (hy > foot + 6) {
                if (row < foot - 20) { return (lift[0] - hx).abs() < 100 ? 0 : steer(hx, lift[0]); }
                return steer(hx, lift[0]) | ((lift[0] - hx).abs() < 40 ? TAP_JUMP : 0);
            }
            if (hy > y + 66) { return steer(hx, lift[0]); }
            mOnLift = false;
        }
        var bits = steer(hx, x);
        var gap = (x - hx).abs();
        if (!world.hero.airborne()) {
            if (gap < 120 || world.level.surface(hx + (x > hx ? 26 : -26), hy - STEP_UP) > hy + 30) { bits |= TAP_JUMP; }
        } else if (world.hero.falling() && hy > y - 6) {
            bits |= TAP_JUMP;
        }
        return bits;
    }

    private function steer(hx as Number, x as Number) as Number {
        return x > hx + 7 ? HELD_RIGHT : x < hx - 7 ? HELD_LEFT : 0;
    }

    private function fly(world as World, hy as Number) as Number {
        var want = 262 + (Wave.at(world.clock / 6) * 60 >> 8);
        return hy > want && mJumpMs <= 0 ? TAP_JUMP : 0;
    }
}
