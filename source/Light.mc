import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;

// Light directions, as art/bake.py numbers them.
const FROM_FRONT = 0;
const FROM_RIGHT = 1;
const FROM_BELOW = 3;
const FROM_LEFT = 5;
const FROM_ABOVE = 7;

const LIGHT_LEVELS = 5;
const LEVEL_STEP = 51;

// One art set's 255 materials: a night colour, and the firelight each reflects with its surface direction.
class Book {
    // [x and y on the sheet, width, height, x and y from the anchor] for each frame.
    var rows as Array<Array<Number>>;
    private var mNight as Array<Number>;
    private var mFire as Array<Number>;
    // The low bits RGB565 drops hold each entry's index, so no two entries ever share a colour, which
    // would merge them in a paletted buffer.
    static private var sMark as Array<Number> = [];

    function initialize(id as ResourceId) {
        var json = Application.loadResource(id) as Dictionary<String, Array>;
        mNight = json["night"] as Array<Number>;
        mFire = json["fire"] as Array<Number>;
        if (sMark.size() == 0) {
            for (var k = 0; k < 256; k++) { sMark.add(((k & 0xE0) << 11) | ((k & 0x18) << 5) | (k & 7)); }
        }
        rows = json.hasKey("rows") ? json["rows"] as Array<Array<Number>> : [];
    }

    // Level 0 is night and 256 the brightest.
    function palette(shade as Array<Number>, level as Number) as Array<Number> {
        var night = mNight;
        var fire = mFire;
        var mark = sMark;
        var out = new Array<Number>[256];
        out[0] = Graphics.COLOR_TRANSPARENT;
        for (var k = 1; k < 256; k++) {
            var f = fire[k];
            var s = shade[f >> 24] * level >> 8;
            out[k] = ((night[k] + (((f & 0xFF00FF) * s >> 8) & 0xFF00FF) + (((f & 0xFF00) * s >> 8) & 0xFF00)) & 0xF8FCF8) | mark[k];
        }
        return out;
    }

    function white() as Array<Number> {
        var out = new Array<Number>[256];
        out[0] = Graphics.COLOR_TRANSPARENT;
        for (var k = 1; k < 256; k++) { out[k] = 0xF8FCF8 | sMark[k]; }
        return out;
    }
}
