import Toybox.Graphics;
import Toybox.Lang;

const DODGE_CUE_PX = 170;
const THROW_CUE_MS = 6000;

// In the first mission, points at the edge to tap: to shoot, then to dodge a round on its way, then to throw
// once M.U.M. has finished talking.
// It only draws, so a tape doesn't need it.
class Cue {
    private var mShoot as Words;
    private var mDodge as Words;
    private var mThrow as Words;
    private var mShots as Number = 4;
    private var mDodges as Number = 3;
    private var mThrowMs as Number = THROW_CUE_MS;
    private var mClock as Number = 0;

    function initialize(art as Art) {
        var big = art.big as Alphabet;
        mShoot = new Words(big, "TAP TO SHOOT").bake();
        mDodge = new Words(big, "DODGE!").bake();
        mThrow = new Words(big, "GRENADE!").bake();
    }

    function did(job as Number) as Void {
        if (job == ZONE_SHOOTS) { mShots--; }
        else if (job == ZONE_DODGES) { mDodges--; }
        else { mThrowMs = 0; }
    }

    function draw(dc as Graphics.Dc, world as World, ms as Number) as Void {
        mClock += ms;
        var hero = world.hero;
        if (world.state != PLAYING || world.clock < START_TITLE_MS || hero.down()) { return; }
        if (mDodges > 0 && !hero.airborne() && world.shots.threat(hero.x >> 4, hero.y >> 4) < DODGE_CUE_PX) {
            Marks.finger(dc, SCREEN_W / 2, 412, mClock);
            mDodge.centre(dc, 330);
        } else if (mShots > 0) {
            var found = world.foes.nearest(hero.x >> 4, (hero.y >> 4) - GUN_HEIGHT, 1) != NO_TARGET;
            var atX = found ? world.foes.aimX - world.camX : 414;
            Marks.finger(dc, atX < 414 ? atX : 414, found ? world.foes.aimY - world.camY : 233, mClock);
            mShoot.centre(dc, 180);
        } else if (mThrowMs > 0 && world.foes.fighting() > 2 && !world.hud.speaking(world)) {
            mThrowMs -= ms;
            Marks.finger(dc, 380, 370, mClock);
            mThrow.centre(dc, 180);
        }
    }
}
