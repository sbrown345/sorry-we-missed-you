import Toybox.Graphics;
import Toybox.Lang;

const COACH_W = 233;
const COACH_H = 118;
const COACH_TOP = 4;
const COACH_FLOOR = 103;
const DASH_X = 78;
const CRATE_AT = 228;
const CRATE_LAP = 320;
const ROW_TOP = 243;
const ROW_PITCH = 26;
const ROW_LIT_MS = 1100;
const GUN_X = 162;
const GUN_Y = 34;
const GUN_NAME_TOP = 306;
const GUN_DROP_MS = 200;
const GUN_GLINT_MS = 90;
const ORB_HEIGHT = 62;
const ORB_WAIT_MS = 900;

const ROW_RUN = 0;
const ROW_JUMP = 1;
const ROW_DUCK = 2;
const ROW_FIRE = 3;
const ROW_GRENADE = 4;
const ROW_SWAP = 5;

// The HOW TO PLAY screen: Dash on a parcel belt, doing what each touch and button does. A lesson comes first,
// and after it a list of every move to try.
// Heights are thousandths of a pixel above the belt, and x runs from the left of his little stage.
class Coach {
    private const ROWS = ["HOLD A SIDE: RUN", "TAP THE TOP: JUMP", "HOLD THE BOTTOM: DUCK", "UP: FIRE", "DOWN: GRENADE", "START: SWAP WEAPON"];
    private const ASIDES = ["BACK: MENU", "HOLD TOP: HIGHER", "TAP TWICE: AGAIN", "HE STANDS? DUCK", "HE KNEELS? JUMP", "FREE THE INTERNS", "SPARE THE CAT"];
    private const WEAPON_NAMES = ["RIFLE", "SPREADSHEET", "LASER POINTER", "HOT TAKE", "PUSH NOTIFICATION"];
    private const GAP_BY_WEAPON = [74, 330, 400, 62, 460];
    private const BURST_BY_WEAPON = [BURST, 1, 1, 8, 1];

    private var mArt as Art;
    private var mSound as Sound;
    private var mStage as Graphics.BufferedBitmap?;
    private var mLook as Graphics.AffineTransform = new Graphics.AffineTransform();
    private var mRows as Array<Words> = [];
    private var mRowsLit as Array<Words> = [];
    private var mNames as Array<Words> = [];
    private var mAsides as Array<Words> = [];
    private var mRow as Number = -1;
    private var mRowMs as Number = 0;

    private var mLesson as Lesson;
    // A round fired at Dash while he learns to duck, in thousandths of a pixel, or 0 while the next one waits.
    private var mOrbX as Number = 0;
    private var mOrbWaitMs as Number = 0;
    private var mHurtMs as Number = 0;

    private var mClock as Number = 0;
    private var mLow as Boolean = false;
    private var mLeaping as Boolean = false;
    private var mFacing as Number = 1;
    private var mWay as Number = 0;
    private var mStrideMs as Number = 0;
    private var mScroll as Number = 0;
    private var mStillMs as Number = 0;
    private var mRise as Number = 0;
    private var mSpeed as Number = 0;
    private var mJumps as Number = 0;
    private var mIdleMs as Number = 0;

    private var mWeapon as Number = RIFLE;
    private var mSwapMs as Number = 0;
    private var mBurst as Number = 0;
    private var mGapMs as Number = 0;
    private var mAimMs as Number = 0;
    private var mMuzzleMs as Number = 0;
    private var mBeamMs as Number = 0;
    private var mThrowMs as Number = 0;
    // Each is kind, x, height, sideways and upward speed in pixels a second, and how long it has left.
    private var mShots as Array<Array<Number>> = [];
    private var mBoomMs as Number = 0;
    private var mBoomX as Number = 0;
    private var mBoomY as Number = 0;
    private var mBrokenMs as Number = 0;

    function initialize(art as Art, sound as Sound) {
        mArt = art;
        mSound = sound;
        mLesson = new Lesson(art);
        mStage = Graphics.createBufferedBitmap({:width => COACH_W, :height => COACH_H, :colorDepth => 16}).get() as Graphics.BufferedBitmap;
        mLook.setMatrix([2.0, 0.0, 0.0, 0.0, 2.0, COACH_TOP.toFloat()]);
        var blue = art.blue as Alphabet;
        var white = art.white as Alphabet;
        for (var i = 0; i < ROWS.size(); i++) {
            mRows.add(new Words(blue, ROWS[i]).bake());
            mRowsLit.add(new Words(white, ROWS[i]));
        }
        for (var i = 0; i < WEAPONS; i++) { mNames.add(new Words(white, WEAPON_NAMES[i])); }
        for (var i = 0; i < ASIDES.size(); i++) { mAsides.add(new Words(white, ASIDES[i])); }
    }

    function taught() as Boolean {
        return mLesson.over();
    }

    private function show(row as Number) as Void {
        mRow = row;
        mRowMs = ROW_LIT_MS;
        mIdleMs = 0;
    }

    function frame(dc as Graphics.Dc, ms as Number, bits as Number, zone as Number) as Void {
        mClock += ms;
        if (mRowMs > 0) { mRowMs -= ms; }
        act(ms, bits);
        if (mLesson.follow(ms, bits, shootAtHim(ms))) { mSound.play(SOUND_PICKUP); }
        var stage = mStage as Graphics.BufferedBitmap;
        draw(stage.getDc());
        dc.setColor(0x030C22, 0x030C22);
        dc.clear();
        dc.drawBitmap2(0, 0, stage, {:transform => mLook, :filterMode => Graphics.FILTER_MODE_POINT});
        if (mLesson.over()) {
            list(dc);
        } else {
            mLesson.draw(dc);
            if (mLesson.praises(LESSON_SWAP)) { mNames[mWeapon].centre(dc, GUN_NAME_TOP); }
        }
        if (zone != NO_ZONE) {
            var z = Thumb.ZONES[zone];
            dc.setFill(0x50268CFF);
            dc.fillRectangle(z[0], z[1], z[2], z[3]);
        }
    }

    private function list(dc as Graphics.Dc) as Void {
        for (var i = 0; i < mRows.size(); i++) {
            var y = ROW_TOP + i * ROW_PITCH;
            if (i != mRow || mRowMs <= 0) {
                mRows[i].centre(dc, y);
                continue;
            }
            var line = i == ROW_SWAP ? mNames[mWeapon] : mRowsLit[i];
            dc.setColor(0x0050D8, Graphics.COLOR_TRANSPARENT);
            dc.fillRoundedRectangle((SCREEN_W - line.width) / 2 - 14, y - 2, line.width + 28, ROW_PITCH, 9);
            line.centre(dc, y);
        }
        mAsides[mClock / 2600 % mAsides.size()].centre(dc, ROW_TOP + ROWS.size() * ROW_PITCH + 4);
    }

    // True when a round has gone over his head.
    private function shootAtHim(ms as Number) as Boolean {
        if (mHurtMs > 0) { mHurtMs -= ms; }
        if (!mLesson.wants(LESSON_DUCK)) {
            mOrbX = 0;
            return false;
        }
        if (mOrbX == 0) {
            mOrbWaitMs += ms;
            if (mOrbWaitMs < ORB_WAIT_MS) { return false; }
            mOrbWaitMs = 0;
            mOrbX = (COACH_W + 10) * 1000;
            mSound.play(SOUND_CHIRP);
        }
        var before = mOrbX;
        mOrbX -= 105 * ms;
        if (!mLow && mRise < 40000 && mOrbX < (DASH_X + 14) * 1000 && before > (DASH_X - 14) * 1000) {
            mOrbX = 0;
            mHurtMs = 420;
            mSound.play(SOUND_HURT);
            return false;
        }
        if (mOrbX < (DASH_X - 24) * 1000 && mLow) { return true; }
        if (mOrbX < -10000) { mOrbX = 0; }
        return false;
    }

    private function act(ms as Number, bits as Number) as Void {
        if (mGapMs > 0) { mGapMs -= ms; }
        if (mAimMs > 0) { mAimMs -= ms; }
        if (mMuzzleMs > 0) { mMuzzleMs -= ms; }
        if (mBeamMs > 0) { mBeamMs -= ms; }
        if (mThrowMs > 0) { mThrowMs -= ms; }
        if (mBoomMs > 0) { mBoomMs -= ms; }
        if (mBrokenMs > 0) { mBrokenMs -= ms; }
        mSwapMs += ms;
        mIdleMs += ms;
        mWay = (bits & HELD_LEFT) != 0 ? -1 : (bits & HELD_RIGHT) != 0 ? 1 : 0;
        mLow = (bits & HELD_DOWN) != 0 && mJumps == 0;
        if (mLow && (mRowMs <= 0 || mRow == ROW_DUCK || mRow == ROW_RUN)) { show(ROW_DUCK); }
        if (mWay != 0) {
            mFacing = mWay;
            mStrideMs += ms;
            mScroll += mWay * ms;
            if ((bits & (TAPS | HELD_FIRE | HELD_JUMP)) == 0 && (mRowMs <= 0 || mRow == ROW_RUN)) { show(ROW_RUN); }
        }
        mStillMs = mWay != 0 ? 0 : mStillMs + ms;
        if (mStillMs > 500) { bringBack(ms); }
        if ((bits & TAP_JUMP) != 0) { jump(); }
        if (mJumps > 0) {
            if (mLeaping && (bits & HELD_JUMP) == 0) {
                mLeaping = false;
                if (mSpeed > 75) { mSpeed = 75; }
            }
            mSpeed -= 520 * ms / 1000;
            mRise += mSpeed * ms;
            if (mRise <= 0) {
                mRise = 0;
                mJumps = 0;
            }
        }
        if ((bits & TAP_BOMB) != 0) { lob(); }
        if ((bits & TAP_SWAP) != 0) {
            mWeapon = (mWeapon + 1) % WEAPONS;
            mBurst = 0;
            mSwapMs = 0;
            mSound.play(SOUND_SWAP);
            show(ROW_SWAP);
        }
        if ((bits & TAP_FIRE) != 0) { mBurst = BURST_BY_WEAPON[mWeapon]; }
        if ((bits & HELD_FIRE) != 0 && mBurst == 0) { mBurst = 1; }
        if (mBurst > 0 && mGapMs <= 0) {
            mBurst--;
            fire();
        }
        fly(ms);
    }

    // The belt carries the crate back to where there is room to shoot at it.
    private function bringBack(ms as Number) as Void {
        var lap = CRATE_LAP * 8;
        mScroll = (mScroll % lap + lap) % lap;
        var gap = mScroll > lap / 2 ? lap - mScroll : -mScroll;
        mScroll += gap > ms ? ms : gap < -ms ? -ms : gap;
    }

    private function jump() as Void {
        show(ROW_JUMP);
        if (mJumps >= 2) { return; }
        mSpeed = mJumps == 0 ? 190 : 175;
        mJumps++;
        mLeaping = true;
        mSound.play(SOUND_JUMP);
    }

    private function lob() as Void {
        show(ROW_GRENADE);
        mThrowMs = 230;
        mShots.add([GRENADE, (DASH_X + mFacing * 14) * 1000, mRise + 66000, mFacing * 105, 170, 3000]);
    }

    private function muzzleX() as Number {
        return DASH_X + mFacing * 44;
    }

    private function gunHeight() as Number {
        return mLow ? DUCK_GUN_HEIGHT : GUN_HEIGHT;
    }

    private function fire() as Void {
        show(ROW_FIRE);
        mGapMs = GAP_BY_WEAPON[mWeapon];
        mMuzzleMs = 46;
        mAimMs = 260;
        var x = muzzleX() * 1000;
        var y = mRise + gunHeight() * 1000;
        if (mWeapon == RIFLE) {
            mShots.add([TRACER, x, y, mFacing * 480, 0, 600]);
            mSound.play(SOUND_SHOT);
        } else if (mWeapon == SPREADSHEET) {
            for (var i = -2; i <= 2; i++) { mShots.add([PELLET, x, y, mFacing * 420, i * 75, 420]); }
            mSound.play(SOUND_SPREAD);
        } else if (mWeapon == LASER_POINTER) {
            mBeamMs = 130;
            mSound.play(SOUND_LASER);
        } else if (mWeapon == HOT_TAKE) {
            mShots.add([FLAME, x, y, mFacing * 260, (mClock & 31) * 2 - 31, 380]);
            mSound.play(SOUND_FLAME);
        } else {
            mShots.add([HOMING, x, y, mFacing * 190, 0, 1500]);
            mSound.play(SOUND_ROCKET);
        }
    }

    private function crateX() as Number {
        var at = (CRATE_AT * 8 - mScroll) % (CRATE_LAP * 8);
        return (at < 0 ? at + CRATE_LAP * 8 : at) / 8 - 40;
    }

    private function fly(ms as Number) as Void {
        var crate = crateX();
        for (var i = mShots.size() - 1; i >= 0; i--) {
            var shot = mShots[i];
            var kind = shot[0];
            if (kind == GRENADE) { shot[4] -= 420 * ms / 1000; }
            // What he runs past goes by him, shots and all.
            shot[1] += shot[3] * ms - mWay * ms * 125;
            shot[2] += shot[4] * ms;
            shot[5] -= ms;
            var x = shot[1] / 1000;
            var met = mBrokenMs <= 0 && (x - crate).abs() < 24 && shot[2] < 58000;
            var landed = shot[2] <= 0;
            if (!met && !landed && shot[5] > 0 && x > -30 && x < COACH_W + 30) { continue; }
            if ((kind == GRENADE || kind == HOMING) && (met || landed)) { burst(x, shot[2] / 1000, crate); }
            mShots.remove(shot);
        }
    }

    private function burst(x as Number, height as Number, crate as Number) as Void {
        mBoomMs = BOOM_FRAMES * BOOM_FRAME_MS;
        mBoomX = x;
        mBoomY = height < 12 ? 12 : height;
        if ((x - crate).abs() < 46) { mBrokenMs = 1700; }
        mSound.play(SOUND_BOOM);
    }

    private function pose() as Number {
        if (mHurtMs > 0) { return POSE_KNOCKED; }
        if (mThrowMs > 0) { return POSE_THROW; }
        if (mJumps > 0) { return mAimMs > 0 ? POSE_AIR_FIRE : mSpeed < -110 ? POSE_FALL : POSE_JUMP; }
        if (mLow) { return mMuzzleMs > 0 ? POSE_DUCK_FIRE : POSE_DUCK; }
        if (mWay != 0) { return mStrideMs / 74 % 6; }
        if (mMuzzleMs > 0) { return AIM_RECOIL; }
        return mIdleMs > 3000 && mIdleMs % 5000 > 2800 ? POSE_WATCH : AIM_LEVEL;
    }

    private function draw(dc as Graphics.Dc) as Void {
        var art = mArt;
        // The view goes up with a high jump, or his head would leave the screen.
        var above = mRise / 1000 - 12;
        var floor = COACH_FLOOR + (above > 0 ? above : 0);
        dc.setColor(0x030C22, 0x030C22);
        dc.clear();
        dc.setColor(0x092454, Graphics.COLOR_TRANSPARENT);
        for (var y = floor % 8; y < floor; y += 8) { dc.fillRectangle(0, y, COACH_W, 1); }
        dc.setColor(0x103575, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(0, floor, COACH_W, 11);
        dc.setColor(0x60D2FF, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(0, floor, COACH_W, 2);
        dc.setColor(0x268CFF, Graphics.COLOR_TRANSPARENT);
        var slide = -(mScroll / 8) % 20;
        for (var x = slide - 20; x < COACH_W; x += 20) { dc.fillRectangle(x, floor + 5, 6, 4); }

        var lit = LIT_NONE;
        if (mBoomMs > 200) { lit = mBoomX > DASH_X ? LIT_RIGHT : LIT_LEFT; }
        else if (mMuzzleMs > 0) { lit = mFacing > 0 ? LIT_RIGHT_DIM : LIT_LEFT_DIM; }
        var props = art.props;
        var crate = crateX();
        if (mBrokenMs <= 0 || mBrokenMs < 500 && (mBrokenMs >> 6 & 1) == 0) { drawProp(dc, props, 2, crate, floor + 1, lit); }
        else if (mBrokenMs >= 500) { drawProp(dc, props, 3, crate, floor + 1, lit); }
        var shadows = art.shadows;
        var cast = mJumps == 0 ? art.shadowByLight[lit] : SHADOW_JUMP;
        dc.drawBitmap(DASH_X + shadows.x[cast], floor + shadows.y[cast], shadows.buffers[cast]);

        if (mWeapon != RIFLE) { drawGun(dc); }
        var hero = art.hero;
        var frame = pose() + (mFacing < 0 ? HERO_FRAMES : 0);
        var buffer = hero.buffers[frame];
        buffer.setPalette(art.heroPalettes[lit]);
        dc.drawBitmap(DASH_X + hero.x[frame], floor + 1 - mRise / 1000 + hero.y[frame], buffer);
        for (var i = 0; i < mShots.size(); i++) { drawShot(dc, mShots[i], floor); }
        if (mOrbX > 0) { dc.drawBitmap(mOrbX / 1000 - 10, floor - ORB_HEIGHT - 10, mArt.orb as Graphics.BufferedBitmap); }
        drawFlash(dc, floor - mRise / 1000 - gunHeight());
        if (mBoomMs > 0) { drawBoom(dc, floor - mBoomY); }
    }

    // The gun START has just picked drops in beside him, and stays until the next one. The rifle is in his hands.
    private function drawGun(dc as Graphics.Dc) as Void {
        var y = mSwapMs < GUN_DROP_MS ? GUN_Y - (GUN_DROP_MS - mSwapMs) / 4 : GUN_Y;
        var items = mArt.items;
        var lit = mSwapMs >= GUN_DROP_MS && mSwapMs < GUN_DROP_MS + GUN_GLINT_MS ? LIT_WHITE : LIT_NONE;
        dc.drawBitmap(GUN_X + items.x[mWeapon], y + items.y[mWeapon], items.buffers[mWeapon * items.ways + items.way[lit]]);
    }

    private function drawProp(dc as Graphics.Dc, props as Sprites, which as Number, x as Number, y as Number, lit as Number) as Void {
        dc.drawBitmap(x + props.x[which], y + props.y[which], props.buffers[which * props.ways + props.way[lit]]);
    }

    private function drawShot(dc as Graphics.Dc, shot as Array<Number>, floor as Number) as Void {
        var kind = shot[0];
        var x = shot[1] / 1000;
        var y = floor - shot[2] / 1000;
        if (kind == FLAME) {
            var boom = mArt.boom;
            var flame = BOOM_FRAMES + (380 - shot[5]) / 90;
            dc.drawBitmap(x + boom.x[flame], y + boom.y[flame], boom.buffers[flame]);
            return;
        }
        if (kind == GRENADE || kind == HOMING) {
            drawProp(dc, mArt.props, kind == GRENADE ? PROP_GRENADE : shot[3] > 0 ? PROP_ROCKET_RIGHT : PROP_ROCKET, x, y, LIT_RIGHT);
            return;
        }
        dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
        if (kind == TRACER) { dc.drawBitmap(x - 23, y - 6, mArt.tracer as Graphics.BufferedBitmap); }
        else { dc.drawBitmap(x - 6, y - 6, mArt.pellet as Graphics.BufferedBitmap); }
        dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
    }

    private function drawFlash(dc as Graphics.Dc, y as Number) as Void {
        if (mMuzzleMs <= 0 && mBeamMs <= 0) { return; }
        var x = muzzleX();
        dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
        if (mMuzzleMs > 0) {
            dc.drawBitmap(x - 30 + mFacing * 4, y - 30, mArt.muzzle as Graphics.BufferedBitmap);
            dc.drawBitmap(x - 56, y - 56, mArt.glows[3]);
        }
        if (mBeamMs > 0) { Hero.drawBeam(dc, x, y, x + mFacing * COACH_W, y, mBeamMs * 9 / 130); }
        dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
    }

    private function drawBoom(dc as Graphics.Dc, y as Number) as Void {
        var boom = mArt.boom;
        var frame = BOOM_FRAMES - 1 - (mBoomMs - 1) / BOOM_FRAME_MS;
        dc.drawBitmap(mBoomX + boom.x[frame], y + boom.y[frame], boom.buffers[frame]);
        if (mBoomMs < 260) { return; }
        dc.setBlendMode(Graphics.BLEND_MODE_ADDITIVE);
        dc.drawBitmap(mBoomX - GLOW_HALF[2], y - GLOW_HALF[2], mArt.glows[2]);
        dc.setBlendMode(Graphics.BLEND_MODE_DEFAULT);
    }
}
