import Toybox.Lang;

// The game is laid out and played in the fenix 9 Pro's pixels on every watch, so its rules and tapes don't depend on
// the screen. Drawing turns those game pixels into the watch's own: v * PX_MUL >> PX_SHIFT.
//
// roomy is for watches like the fenix 9 Pro, and tight for the fenix 7X, with a 280 x 280 screen of 64 colours,
// 1 MB for pictures and no speaker for clips. The jungle files leave one of the two out of each build.
const SCREEN_W = 466;

(:roomy)
const TIGHT = false;
(:tight)
const TIGHT = true;

(:roomy)
const SCREEN_PX = 466;
(:tight)
const SCREEN_PX = 280;

(:roomy)
const PX_MUL = 1;
(:roomy)
const PX_SHIFT = 0;
(:tight)
const PX_MUL = 154;
(:tight)
const PX_SHIFT = 8;
// For positions kept in sixteenths of a pixel.
const FINE_SHIFT = PX_SHIFT + 4;

// The close camera needs a 16-bit buffer, which the fenix 7X refuses to make.
const ZOOMS = !TIGHT;

(:roomy)
const FIRST_LEVEL = 0;
(:tight)
const FIRST_LEVEL = 1;

(:roomy)
const LIGHT_LEVELS = 5;
(:roomy)
const LEVEL_STEP = 51;
(:roomy)
const LEVEL_ROUND = 30;
(:tight)
const LIGHT_LEVELS = 3;
(:tight)
const LEVEL_STEP = 85;
(:tight)
const LEVEL_ROUND = 50;

// The rest are in the watch's own pixels.
(:roomy)
const SUBMIT_DOTS = 13;
(:roomy)
const SUBMIT_X = 196;
(:roomy)
const SUBMIT_Y = 35;
(:tight)
const SUBMIT_DOTS = 1;
(:tight)
const SUBMIT_X = 119;
(:tight)
const SUBMIT_Y = 16;

(:roomy)
const GLOW_HALF = [120, 100, 80, 56, 36];
(:tight)
const GLOW_HALF = [64, 56, 48, 32, 21];

(:roomy)
const MUZZLE_HALF = 30;
(:roomy)
const MUZZLE_AHEAD = 4;
(:roomy)
const BEAM_WIDE = 9;
(:roomy)
const TRACER_HALF = 23;
(:roomy)
const PELLET_HALF = 6;
(:roomy)
const PELLET_TAIL = 90;
(:roomy)
const ORB_HALF = 11;
(:roomy)
const ROCKET_TAIL = 24;
(:roomy)
const TEAR_R = 4;
(:roomy)
const FOAM_R = 7;
(:roomy)
const SPARK_W = 4;
(:roomy)
const SPARK_H = 3;
(:roomy)
const FLAKE_W = 5;
(:roomy)
const FLAKE_H = 3;
(:tight)
const MUZZLE_HALF = 18;
(:tight)
const MUZZLE_AHEAD = 2;
(:tight)
const BEAM_WIDE = 6;
(:tight)
const TRACER_HALF = 14;
(:tight)
const PELLET_HALF = 4;
(:tight)
const PELLET_TAIL = 150;
(:tight)
const ORB_HALF = 7;
(:tight)
const ROCKET_TAIL = 14;
(:tight)
const TEAR_R = 3;
(:tight)
const FOAM_R = 4;
(:tight)
const SPARK_W = 3;
(:tight)
const SPARK_H = 2;
(:tight)
const FLAKE_W = 3;
(:tight)
const FLAKE_H = 2;

(:roomy)
const ROUND_PITCH = 14;
(:roomy)
const LINE_GAP = 3;
(:roomy)
const POPUP_LINE = 20;
(:roomy)
const POPUP_EDGE = 8;
(:roomy)
const BAR_H = 7;
// How near one another two popups can start, in game pixels.
(:roomy)
const POPUP_CLEAR_X = 110;
(:roomy)
const POPUP_CLEAR_Y = 20;
(:tight)
const POPUP_CLEAR_X = 190;
(:tight)
const POPUP_CLEAR_Y = 22;
(:tight)
const ROUND_PITCH = 8;
(:tight)
const LINE_GAP = 2;
(:tight)
const POPUP_LINE = 13;
(:tight)
const POPUP_EDGE = 5;
(:tight)
const BAR_H = 4;

function px(v as Number) as Number {
    return v * PX_MUL >> PX_SHIFT;
}

function gamePixels(v as Number) as Number {
    return (v << PX_SHIFT) / PX_MUL;
}
