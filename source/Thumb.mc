import Toybox.Lang;
import Toybox.WatchUi;

const NO_ZONE = -1;
// How far a finger slides before it counts as somewhere else, so a thumb that rolls on an edge does nothing.
const SLIDE_PX = 30;

// Where the finger is on the screen, as one of the zones. A zone hears a finger land and lift, which costs
// nothing while it rests. It doesn't hear one slide in from the next zone, and a finger that lands right on a
// zone's edge is reported as a tap or a hold instead, so those come here with their coordinates.
class Thumb {
    // Left, top, width and height, then what a finger there asks for.
    static const ZONES = [
        [0, 0, 156, 160, HELD_LEFT | HELD_JUMP],
        [156, 0, 154, 160, HELD_JUMP],
        [310, 0, 156, 160, HELD_RIGHT | HELD_JUMP],
        [0, 160, 233, 170, HELD_LEFT],
        [233, 160, 233, 170, HELD_RIGHT],
        [0, 330, 133, 136, HELD_LEFT],
        [133, 330, 200, 136, HELD_DOWN],
        [333, 330, 133, 136, HELD_RIGHT]];

    var zone as Number = NO_ZONE;
    private var mX as Number = 0;
    private var mY as Number = 0;

    static function layout() as Array<WatchUi.Drawable> {
        var out = [] as Array<WatchUi.Drawable>;
        for (var i = 0; i < ZONES.size(); i++) {
            var z = ZONES[i];
            out.add(new WatchUi.Selectable({:identifier => i, :locX => z[0], :locY => z[1], :width => z[2], :height => z[3]}));
        }
        return out;
    }

    function bits() as Number {
        return zone == NO_ZONE ? 0 : ZONES[zone][4];
    }

    function land(x as Number, y as Number) as Void {
        mX = x;
        mY = y;
        for (var i = 0; i < ZONES.size(); i++) {
            var z = ZONES[i];
            if (x >= z[0] && x < z[0] + z[2] && y >= z[1] && y < z[1] + z[3]) { zone = i; }
        }
    }

    function slide(x as Number, y as Number, first as Boolean) as Void {
        if (first && zone != NO_ZONE) {
            mX = x;
            mY = y;
        } else if (zone == NO_ZONE || (x - mX).abs() > SLIDE_PX || (y - mY).abs() > SLIDE_PX) {
            land(x, y);
        }
    }
}
