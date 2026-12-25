import Toybox.Graphics;
import Toybox.Lang;

const LESSON_RUN = 0;
const LESSON_JUMP = 1;
const LESSON_LEAP = 2;
const LESSON_DUCK = 3;
const LESSON_FIRE = 4;
const LESSON_GRENADE = 5;
const LESSON_SWAP = 6;
const LESSONS = 7;

// Short, because a thumb that wobbles slows the frames, and with them the game's clock.
const HOLD_TO_LEARN_MS = 350;
const PRAISE_MS = 800;
const SEND_OFF_MS = 2200;

// Where each button is on the watch's edge, in degrees anticlockwise from 3 o'clock.
const EDGE_START = 30;
const EDGE_UP = 180;
const EDGE_DOWN = 210;
const EDGE_BACK = 330;

module Marks {
    // Lights up the watch's edge beside a button.
    function button(dc as Graphics.Dc, degrees as Number, colour as Number, wide as Number) as Void {
        dc.setColor(colour, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(wide);
        dc.drawArc(SCREEN_PX / 2, SCREEN_PX / 2, SCREEN_PX / 2 - wide / 2, Graphics.ARC_COUNTER_CLOCKWISE, degrees - 9, degrees + 9);
        dc.setPenWidth(1);
    }

    // Rings that close in on the spot to touch.
    function finger(dc as Graphics.Dc, x as Number, y as Number, clock as Number) as Void {
        var in = clock / 6 % 100;
        x = px(x);
        y = px(y);
        dc.setPenWidth(px(4));
        dc.setColor(0x268CFF, Graphics.COLOR_TRANSPARENT);
        dc.drawCircle(x, y, px(62 - in * 32 / 100));
        dc.setColor(0xFFFFFF, Graphics.COLOR_TRANSPARENT);
        dc.drawCircle(x, y, px(28));
        dc.setPenWidth(1);
        dc.fillCircle(x, y, px(9));
    }
}

// Teaches one move at a time, and goes on when the player has made it.
class Lesson {
    private const WORDS = ["RUN", "JUMP", "LEAP", "DUCK", "FIRE", "GRENADE", "SWAP GUNS"];
    private const HOW = ["HOLD A SIDE", "TAP THE TOP", "HOLD A TOP CORNER", "HOLD THE BOTTOM", "HOLD THE UP BUTTON", "PRESS THE DOWN BUTTON", "PRESS THE START BUTTON"];
    private const FINGER = [[388, 245], [233, 84], [378, 96], [233, 392]];
    private const EDGE = [EDGE_UP, EDGE_DOWN, EDGE_START];

    var step as Number = 0;
    private var mWords as Array<Words> = [];
    private var mHow as Array<Words> = [];
    private var mPraise as Words;
    private var mGo as Words;
    private var mPause as Words;
    private var mSkip as Words;
    private var mClock as Number = 0;
    private var mHeldMs as Number = 0;
    private var mPraiseMs as Number = 0;
    private var mEndMs as Number = SEND_OFF_MS;

    function initialize(art as Art) {
        var big = art.big as Alphabet;
        var white = art.white as Alphabet;
        for (var i = 0; i < LESSONS; i++) {
            mWords.add(new Words(big, WORDS[i]));
            mHow.add(new Words(white, HOW[i]));
        }
        mPraise = new Words(big, "NICE!");
        mGo = new Words(big, "GO GET IT");
        mPause = new Words(white, "BACK PAUSES");
        mSkip = new Words(art.blue as Alphabet, "BACK: SKIP");
    }

    function over() as Boolean {
        return mEndMs <= 0;
    }

    function wants(which as Number) as Boolean {
        return step == which && mPraiseMs <= 0;
    }

    function praises(which as Number) as Boolean {
        return step == which && mPraiseMs > 0;
    }

    // True on the frame a move is learnt.
    function follow(ms as Number, bits as Number, ducked as Boolean) as Boolean {
        mClock += ms;
        if (step == LESSONS) {
            mEndMs -= ms;
            return false;
        }
        if (mPraiseMs > 0) {
            mPraiseMs -= ms;
            if (mPraiseMs <= 0) { step++; }
            return false;
        }
        if (!made(ms, bits, ducked)) { return false; }
        mPraiseMs = PRAISE_MS;
        mHeldMs = 0;
        return true;
    }

    private function made(ms as Number, bits as Number, ducked as Boolean) as Boolean {
        var ways = bits & (HELD_LEFT | HELD_RIGHT);
        switch (step) {
            case LESSON_RUN: return held(ms, ways != 0);
            case LESSON_JUMP: return (bits & TAP_JUMP) != 0;
            case LESSON_LEAP: return (bits & TAP_JUMP) != 0 && ways != 0;
            case LESSON_DUCK: return ducked;
            case LESSON_FIRE: return held(ms, (bits & HELD_FIRE) != 0);
            case LESSON_GRENADE: return (bits & TAP_BOMB) != 0;
        }
        return (bits & TAP_SWAP) != 0;
    }

    private function held(ms as Number, on as Boolean) as Boolean {
        if (on) { mHeldMs += ms; }
        return mHeldMs >= HOLD_TO_LEARN_MS;
    }

    function draw(dc as Graphics.Dc) as Void {
        if (step == LESSONS) {
            mGo.centre(dc, 254);
            mPause.centre(dc, 312);
            Marks.button(dc, EDGE_BACK, 0xF4FCFF, 12);
            return;
        }
        for (var i = 0; i < LESSONS; i++) {
            dc.setColor(i < step || i == step && mPraiseMs > 0 ? 0xFFBC48 : i == step ? 0xF4FCFF : 0x225398, Graphics.COLOR_TRANSPARENT);
            dc.fillCircle(SCREEN_W / 2 + (i - LESSONS / 2) * 20, 346, i == step ? 6 : 4);
        }
        if (mPraiseMs > 0) {
            mPraise.centre(dc, 254);
            return;
        }
        mWords[step].centre(dc, 250);
        mHow[step].centre(dc, 306);
        if (step != LESSON_DUCK) { mSkip.centre(dc, 392); }
        if (step < FINGER.size()) {
            Marks.finger(dc, FINGER[step][0], FINGER[step][1], mClock);
        } else {
            Marks.button(dc, EDGE[step - FINGER.size()], (mClock >> 8 & 1) == 0 ? 0xF4FCFF : 0x268CFF, 22);
        }
    }
}
