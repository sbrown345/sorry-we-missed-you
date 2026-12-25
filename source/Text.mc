import Toybox.Graphics;
import Toybox.Lang;

// One size and colour of the hand-drawn lettering.
class Alphabet {
    var sprites as Sprites;
    var first as Number;
    var space as Number;
    var overlap as Number;
    var height as Number;
    private var mByCode as Array<Number> = new Array<Number>[96];

    function initialize(from as Sprites, characters as String, at as Number, gap as Number, tuck as Number) {
        sprites = from;
        first = at;
        space = gap;
        overlap = tuck;
        height = from.height[at];
        for (var i = 0; i < 96; i++) { mByCode[i] = -1; }
        var all = characters.toCharArray();
        for (var i = 0; i < all.size(); i++) { mByCode[all[i].toNumber() - 32] = i; }
    }

    // -1 for a space, and for anything the lettering doesn't have.
    function glyph(letter as Char) as Number {
        var code = letter.toNumber() - 32;
        return code < 0 || code >= 96 ? -1 : mByCode[code];
    }

    function number(dc as Graphics.Dc, value as Number, right as Number, y as Number, digits as Number) as Void {
        for (; digits > 0 || value > 0; digits--) {
            var g = first + 26 + value % 10;
            right -= sprites.width[g] - overlap;
            sprites.stamp(dc, right, y, g, LIT_NONE);
            value /= 10;
        }
    }
}

const DROP_STAGGER_MS = 45;
const DROP_MS = 170;
const BOUNCE_MS = 120;

// A line of lettering, laid out once.
class Words {
    var width as Number = 0;
    var count as Number = 0;
    private var mAlphabet as Alphabet;
    private var mGlyphs as Array<Number> = [];
    private var mX as Array<Number> = [];
    private var mWhole as Graphics.BufferedBitmap?;
    private var mPart as Graphics.BufferedBitmap?;
    private var mDone as Number = 0;

    function initialize(alphabet as Alphabet, text as String) {
        mAlphabet = alphabet;
        var letters = text.toCharArray();
        var widths = alphabet.sprites.width;
        for (var i = 0; i < letters.size(); i++) {
            var g = alphabet.glyph(letters[i]);
            if (g < 0) {
                width += alphabet.space;
                continue;
            }
            mGlyphs.add(alphabet.first + g);
            mX.add(width);
            width += widths[alphabet.first + g] - alphabet.overlap;
        }
        count = mGlyphs.size();
    }

    // One picture instead of a draw per letter, for words that stay up during play.
    function bake() as Words {
        while (bakeMore()) {}
        return self;
    }

    // Does one step of bake, because a letter into a buffer takes as long as seven onto the screen. False when it's done.
    function bakeMore() as Boolean {
        if (mWhole != null) { return false; }
        var part = mPart;
        if (part == null) {
            mPart = Art.clearBuffer(width + mAlphabet.overlap, mAlphabet.height);
            mDone = 0;
            return true;
        }
        if (mDone < count) {
            mAlphabet.sprites.stamp(part.getDc(), mX[mDone], 0, mGlyphs[mDone], LIT_NONE);
            mDone++;
            return true;
        }
        mWhole = part;
        mPart = null;
        return false;
    }

    function unbake() as Void {
        mWhole = null;
        mPart = null;
    }

    function whole() as Graphics.BufferedBitmap {
        bake();
        return mWhole as Graphics.BufferedBitmap;
    }

    function draw(dc as Graphics.Dc, x as Number, y as Number) as Void {
        drawSome(dc, x, y, count);
    }

    // y is in game pixels here and in drop, and in screen pixels in draw.
    function centre(dc as Graphics.Dc, y as Number) as Void {
        drawSome(dc, (SCREEN_PX - width) / 2, y * PX_MUL >> PX_SHIFT, count);
    }

    function drawSome(dc as Graphics.Dc, x as Number, y as Number, most as Number) as Void {
        var whole = mWhole;
        if (whole != null && most >= count) {
            dc.drawBitmap(x, y, whole);
            return;
        }
        var glyphs = mGlyphs;
        var sprites = mAlphabet.sprites;
        var buffers = sprites.buffers;
        var xs = mX;
        if (most > count) { most = count; }
        if (TIGHT) {
            for (var i = 0; i < most; i++) { sprites.stamp(dc, x + xs[i], y, glyphs[i], LIT_NONE); }
            dc.setClip(0, 0, SCREEN_PX, SCREEN_PX);
            return;
        }
        for (var i = 0; i < most; i++) { dc.drawBitmap(x + xs[i], y, buffers[glyphs[i]]); }
    }

    // Letters fall in one after another, bounce once and hold.
    function drop(dc as Graphics.Dc, y as Number, ms as Number) as Void {
        var sprites = mAlphabet.sprites;
        var left = (SCREEN_PX - width) / 2;
        for (var i = 0; i < count; i++) {
            var age = ms - i * DROP_STAGGER_MS;
            if (age <= 0) { break; }
            var at = y;
            if (age < DROP_MS) {
                at -= 260 - 260 * age * age / (DROP_MS * DROP_MS);
            } else if (age < DROP_MS + BOUNCE_MS) {
                var t = age - DROP_MS;
                at -= 14 * 4 * t * (BOUNCE_MS - t) / (BOUNCE_MS * BOUNCE_MS);
            }
            sprites.stamp(dc, left + mX[i], at * PX_MUL >> PX_SHIFT, mGlyphs[i], LIT_NONE);
        }
        if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
    }
}

// Text broken into centred lines, as many letters of it as have been typed.
class Paragraph {
    var letters as Number = 0;
    private var mLines as Array<Words> = [];
    private var mPitch as Number;

    // The first line holds up to most letters, and each one after it taper fewer: the screen is round.
    function initialize(alphabet as Alphabet, text as String, most as Number, taper as Number) {
        mPitch = alphabet.height + LINE_GAP;
        var line = "";
        while (text.length() > 0) {
            var cut = text.find(" ");
            var word = cut == null ? text : text.substring(0, cut) as String;
            text = cut == null ? "" : text.substring(cut + 1, text.length()) as String;
            if (line.length() > 0 && line.length() + word.length() >= most) {
                mLines.add(new Words(alphabet, line));
                line = "";
                most -= taper;
            }
            line = line.length() == 0 ? word : line + " " + word;
        }
        mLines.add(new Words(alphabet, line));
        for (var i = 0; i < mLines.size(); i++) { letters += mLines[i].count; }
    }

    function bakeMore() as Boolean {
        for (var i = 0; i < mLines.size(); i++) {
            if (mLines[i].bakeMore()) { return true; }
        }
        return false;
    }

    function unbake() as Void {
        for (var i = 0; i < mLines.size(); i++) { mLines[i].unbake(); }
    }

    function height() as Number {
        return mLines.size() * mPitch;
    }

    function draw(dc as Graphics.Dc, y as Number, typed as Number) as Void {
        y = y * PX_MUL >> PX_SHIFT;
        for (var i = 0; i < mLines.size() && typed > 0; i++) {
            var line = mLines[i];
            line.drawSome(dc, (SCREEN_PX - line.width) / 2, y, typed);
            typed -= line.count;
            y += mPitch;
        }
    }
}
