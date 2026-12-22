import Toybox.Graphics;
import Toybox.Lang;

const DUCK_CUE_PX = 190;
// A jump that starts sooner is over before the round gets there.
const JUMP_CUE_PX = 130;
const CUES = 8;

// In the first mission, says what to do about a round while it is still on its way. It only draws, so a tape
// doesn't need it.
class Cue {
    private var mDuck as Words;
    private var mJump as Words;
    private var mLeft as Number = CUES;
    private var mShowing as Boolean = false;
    private var mClock as Number = 0;

    function initialize(art as Art) {
        mDuck = new Words(art.big as Alphabet, "DUCK!").bake();
        mJump = new Words(art.big as Alphabet, "JUMP!").bake();
    }

    function draw(dc as Graphics.Dc, world as World, bits as Number, ms as Number) as Void {
        if (mLeft == 0) { return; }
        mClock += ms;
        var hero = world.hero;
        var gap = world.shots.threat(hero.x >> 4, hero.y >> 4);
        var duck = world.shots.ducks;
        var coming = world.state == PLAYING && !hero.airborne() && gap < (duck ? DUCK_CUE_PX : JUMP_CUE_PX);
        if (mShowing && !coming) { mLeft--; }
        mShowing = coming;
        if (!coming || duck && (bits & HELD_DOWN) != 0) { return; }
        Marks.finger(dc, SCREEN_W / 2, duck ? 405 : 96, mClock);
        (duck ? mDuck : mJump).centre(dc, duck ? 330 : 178);
    }
}
