import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;

const NO_ZONE = -1;
// How far a finger slides before it counts as somewhere else, so a thumb that rolls on a spot does nothing.
const SLIDE_PX = 30;

const ZONE_SHOOTS = 0;
const ZONE_THROWS = 1;
const ZONE_DODGES = 2;

const CELL_PX = 39;
const CELLS = 12;
// The fenix 7X's zones are two cells wide, to have half as many. The rows stay, because menus are a row to a choice.
(:roomy)
const CELLS_ACROSS = 1;
(:tight)
const CELLS_ACROSS = 2;
const COLUMN_PX = CELL_PX * CELLS_ACROSS;
const COLUMNS = CELLS / CELLS_ACROSS;
const GRID = COLUMNS * CELLS;
const SHOOTING_ROWS = 8;
// From here down is the edge, which throws and dodges whoever is there.
const EDGE_ROW = 10;
const CORNER_CELLS = 4;
const KEY_SPOT_PX = 5;

// Where the finger is on the screen. Only a zone hears a finger land, and it says which zone and not where in it,
// so a grid of them covers the screen. Everything in here is in game pixels, and App turns the watch's into them. A zone doesn't hear a finger slide in from the next one, and a finger that
// lands right on a zone's edge is reported as a tap or a hold instead, so those come here with their coordinates.
class Thumb {
    // The web page's keys touch exactly these points. They mean straight up, level or halfway, wherever Dash is.
    private static const KEY_SPOTS = [[373, 233, 0], [373, 70, 45], [233, 70, 90], [93, 70, 135], [93, 233, 180]];

    var zone as Number = NO_ZONE;
    var x as Number = 0;
    var y as Number = 0;
    // Whether it landed on an enemy, who gets shot even where a tap would dodge or throw.
    var onFoe as Boolean = false;

    static function layout() as Array<WatchUi.Drawable> {
        var out = [] as Array<WatchUi.Drawable>;
        for (var i = 0; i < GRID; i++) {
            var left = i % COLUMNS * COLUMN_PX;
            var top = i / COLUMNS * CELL_PX;
            if (!seen(left, top)) { continue; }
            out.add(new WatchUi.Selectable({:identifier => i, :locX => px(left), :locY => px(top),
                :width => px(left + COLUMN_PX) - px(left), :height => px(top + CELL_PX) - px(top)}));
        }
        if (TIGHT) { return out; }
        for (var i = 0; i < KEY_SPOTS.size(); i++) {
            var spot = KEY_SPOTS[i];
            out.add(new WatchUi.Selectable({:identifier => GRID + i, :locX => px(spot[0]) - KEY_SPOT_PX / 2, :locY => px(spot[1]) - KEY_SPOT_PX / 2, :width => KEY_SPOT_PX, :height => KEY_SPOT_PX}));
        }
        return out;
    }

    // Whether any of a zone is on the round screen.
    private static function seen(left as Number, top as Number) as Boolean {
        var middle = SCREEN_W / 2;
        var dx = left > middle ? left - middle : left + COLUMN_PX < middle ? middle - left - COLUMN_PX : 0;
        var dy = top > middle ? top - middle : top + CELL_PX < middle ? middle - top - CELL_PX : 0;
        return dx * dx + dy * dy < middle * middle;
    }

    function press(which as Number) as Void {
        zone = which;
        if (which >= GRID) {
            x = KEY_SPOTS[which - GRID][0];
            y = KEY_SPOTS[which - GRID][1];
        } else {
            x = which % COLUMNS * COLUMN_PX + COLUMN_PX / 2;
            y = which / COLUMNS * CELL_PX + CELL_PX / 2;
        }
    }

    function job() as Number {
        if (zone == NO_ZONE) { return -1; }
        if (y < SHOOTING_ROWS * CELL_PX || onFoe && y < EDGE_ROW * CELL_PX) { return ZONE_SHOOTS; }
        return x < CORNER_CELLS * CELL_PX || x >= (CELLS - CORNER_CELLS) * CELL_PX ? ZONE_THROWS : ZONE_DODGES;
    }

    // Which way that is from the gun, which is at gunX and gunY on the screen.
    function way(gunX as Number, gunY as Number, facing as Number) as Number {
        if (job() == ZONE_THROWS) { return Aim.bits(x < SCREEN_W / 2 ? 180 : 0); }
        if (zone >= GRID) { return Aim.bits(KEY_SPOTS[zone - GRID][2]); }
        var dx = x - gunX;
        var dy = gunY - y;
        if (dx.abs() + dy.abs() < CELL_PX) { return Aim.bits(facing < 0 ? 180 : 0); }
        return Aim.bits(Math.toDegrees(Math.atan2(dy, dx)).toNumber());
    }

    function land(toX as Number, toY as Number) as Void {
        var column = toX / COLUMN_PX;
        var row = toY / CELL_PX;
        zone = (row < CELLS ? row : CELLS - 1) * COLUMNS + (column < COLUMNS ? column : COLUMNS - 1);
        x = toX;
        y = toY;
    }

    // Whether the finger has gone far enough to count as sliding.
    function slide(toX as Number, toY as Number, first as Boolean) as Boolean {
        if (first && zone != NO_ZONE) {
            x = toX;
            y = toY;
        } else if (zone == NO_ZONE || (toX - x).abs() > SLIDE_PX || (toY - y).abs() > SLIDE_PX) {
            land(toX, toY);
            return !first;
        }
        return false;
    }
}

// A direction in the player's bits: steps of 3 degrees anticlockwise from the right, plus one, because 0 is none.
module Aim {
    const STEP = 3;
    const TURN = 360;
    const SHIFT = 9;

    function bits(degrees as Number) as Number {
        return (((degrees + TURN + STEP / 2) / STEP) % (TURN / STEP) + 1) << SHIFT;
    }

    function radians(way as Number) as Float {
        return Math.toRadians(((way >> SHIFT) - 1) * STEP).toFloat();
    }
}
