import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;

// Where a script event puts its thing, as art/missions.py numbers them.
const FROM_THE_RIGHT = 0;
const FROM_THE_LEFT = 1;
const AT_PLACE = 2;

// How long before someone comes on their lit copies are made, in pixels of the camera's way. At a run that is
// over two seconds, and the most copies anyone has take under two.
const CAST_AHEAD = 300;

const LIFT_HALF = 46;
const LIFT_SPEED = 150;
const LIFT_WAIT_MS = 1100;

// Everything that belongs to one level: its picture in cells, its palettes for every light, the
// backdrop, the terrain, the script and the words. Loads one step a call.
class Level {
    static const STEPS = 3 + 2 * (LIGHT_DIRS + 1);

    var number as Number;
    var width as Number = 0;
    var height as Number = 0;
    var columns as Number = 0;
    var cellRows as Number = 0;
    var cells as Array<Number> = [];
    var opaque as Array<Number> = [];
    var split as Number = 0;
    var chunks as Sprites = new Sprites();
    // Per half of the level, the palettes for light state 0 (night) and 1 + direction * LIGHT_LEVELS + level.
    var palettes as Array<Array<Array<Number>>> = [[], []];
    var sky as Graphics.BufferedBitmap?;
    var far as Sprites = new Sprites();
    var farParallax as Number = 0;
    var farSpeed as Number = 0;
    var farLoop as Number = 0;
    // What is below a far layer that stops short of the screen's foot, or -1.
    var voidColour as Number = 0;

    var most as Number = 0;
    var tiers as Array<Number> = [];
    var ground as Array<Number> = [];
    var startX as Number = 0;
    var startY as Number = 0;
    var lead as Number = 0;
    // [x, highest row, lowest row] each.
    var lifts as Array<Array<Number>> = [];
    // Places the autopilot heads for, in order.
    var route as Array<Array<Number>> = [];

    var events as Array<Array<Number>> = [];
    var lines as Array<String> = [];
    // Every kind of foe and gag that can turn up.
    var cast as Array<Number> = [];
    var title as Array<String> = [];
    var tip as String = "";
    var bossName as String = "";
    var boss as Sprites = new Sprites();
    // Who the boss calls for.
    var bossCrew as Array<Number> = [];
    var bossPalettes as Array<Array<Number>> = [];
    var extra as Sprites = new Sprites();
    // Every way the spider's two leg bones can lie. Working them out takes longer than a frame.
    var boneTurns as Array<Array<Turn>> = [];

    private var mArt as Art;
    private var mIds as Array<ResourceId>;
    private var mRows as Array<Array<Number>> = [];
    private var mSkyPalette as Array<Number> = [];
    private var mFarRows as Array<Array<Number>> = [];
    private var mSheet as Sheet?;

    function initialize(art as Art, which as Number) {
        mArt = art;
        number = which;
        mIds = Baked.levelArt()[which];
        read(Application.loadResource(mIds[0]) as Dictionary<String, Array>);
    }

    private function read(json as Dictionary<String, Array>) as Void {
        var size = json["size"] as Array<Number>;
        width = size[0];
        height = size[1];
        columns = size[2];
        cellRows = size[3];
        split = size[4];
        cells = json["cells"] as Array<Number>;
        opaque = json["opaque"] as Array<Number>;
        most = json["most"] as Number;
        tiers = json["tiers"] as Array<Number>;
        ground = json["ground"] as Array<Number>;
        mRows = json["chunks"] as Array<Array<Number>>;
        mFarRows = json["far"] as Array<Array<Number>>;
        mSkyPalette = json["sky"] as Array<Number>;
        var start = json["start"] as Array<Number>;
        startX = start[0];
        startY = start[1];
        lead = json["lead"] as Number;
        lifts = json["lifts"] as Array<Array<Number>>;
        route = json["route"] as Array<Array<Number>>;
        var scroll = json["scroll"] as Array<Number>;
        farParallax = scroll[0];
        farSpeed = scroll[1];
        farLoop = scroll[2];
        voidColour = scroll[3];
        var script = json["events"] as Dictionary<String, Array>;
        events = script["list"] as Array<Array<Number>>;
        lines = script["say"] as Array<String>;
        cast = script["cast"] as Array<Number>;
        bossCrew = script["bossCrew"] as Array<Number>;
        var words = json["words"] as Array;
        title = words[0] as Array<String>;
        tip = words[1] as String;
        bossName = words[2] as String;
    }

    function load(step as Number) as Void {
        if (step == 0) {
            sky = Sheet.whole(mIds[7], mSkyPalette);
            mSkyPalette = [];
        } else if (step == 1) {
            var sheet = new Sheet(mIds[6], mIds[5]);
            sheet.cut(far, mFarRows, 0, mFarRows.size(), [sheet.book.palette(mArt.shade[0], 0)]);
            mFarRows = [];
        } else if (step == 2) {
            loadBoss();
        } else {
            step -= 3;
            loadHalf(step / (LIGHT_DIRS + 1), step % (LIGHT_DIRS + 1));
        }
    }

    // One light direction a call, because all of them at once run past the watchdog. The pictures come last.
    private function loadHalf(half as Number, direction as Number) as Void {
        var out = palettes[half];
        if (direction == 0) {
            mSheet = new Sheet(mIds[3 + half], mIds[1 + half]);
            out.add((mSheet as Sheet).book.palette(mArt.shade[0], 0));
        }
        var sheet = mSheet as Sheet;
        if (direction == LIGHT_DIRS) {
            sheet.cut(chunks, mRows, half == 0 ? 0 : split, half == 0 ? split : mRows.size(), [out[0]]);
            mSheet = null;
            return;
        }
        for (var level = 1; level <= LIGHT_LEVELS; level++) { out.add(sheet.book.palette(mArt.shade[direction], level * LEVEL_STEP)); }
    }

    private function loadBoss() as Void {
        var books = [Rez.JsonData.TankBook, Rez.JsonData.HexaBook, Rez.JsonData.PythonBook, Rez.JsonData.SpiderBook, Rez.JsonData.MumBook];
        var pictures = [Rez.Drawables.Tank, Rez.Drawables.Hexa, Rez.Drawables.Python, Rez.Drawables.Spider, Rez.Drawables.Mum];
        var sheet = new Sheet(books[number], pictures[number]);
        bossPalettes = mArt.soloPalettes(sheet.book);
        boss = sheet.all([bossPalettes[0]]);
        if (number == BOSS_SPIDER) {
            extra = Art.cutAlpha(Rez.Drawables.Limbs, Rez.JsonData.LimbsBook);
            for (var i = 0; i < 2; i++) { boneTurns.add(Art.turns(extra.width[i], extra.height[i])); }
        }
        if (number == BOSS_MUM) { extra = Art.cutAlpha(Rez.Drawables.Faces, Rez.JsonData.FacesBook); }
    }

    // Which of the crew come on before the camera gets this far, soonest first, from the first event still to come.
    function due(next as Number, until as Number) as Array<Number> {
        var out = [] as Array<Number>;
        for (; next < events.size() && events[next][0] < until; next++) {
            var kind = events[next][1];
            if (kind == BOSS) { out.addAll(bossCrew); }
            else if (kind <= COURIER && out.indexOf(kind) < 0) { out.add(kind); }
        }
        return out;
    }

    // The first walkable row at or below y.
    function surface(x as Number, y as Number) as Number {
        var rows = tiers;
        var each = most;
        var at = (x < 0 ? 0 : x >> 4) * each;
        if (at >= rows.size()) { at = rows.size() - each; }
        for (var end = at + each; at < end; at++) {
            var row = rows[at];
            if (row >= y) { return row; }
        }
        return NO_FLOOR;
    }

    // Whether this floor goes on for a step to either side. A lift never counts.
    function firm(x as Number, row as Number) as Boolean {
        if (row == NO_FLOOR) { return false; }
        for (var at = x - 24; at <= x + 24; at += 24) {
            if (surface(at, row - STEP_UP) > row + STEP_UP) { return false; }
        }
        return true;
    }

    function groundAt(x as Number) as Number {
        var column = x < 0 ? 0 : x >> 4;
        return ground[column < ground.size() ? column : ground.size() - 1];
    }

    // Lifts go up and down for ever, resting at both ends.
    function liftRow(lift as Array<Number>, clock as Number) as Number {
        var travel = (lift[1] - lift[2]).abs() * 1000 / LIFT_SPEED;
        var top = lift[1] < lift[2] ? lift[1] : lift[2];
        var foot = lift[1] < lift[2] ? lift[2] : lift[1];
        var at = clock % ((travel + LIFT_WAIT_MS) * 2);
        if (at < LIFT_WAIT_MS) { return foot; }
        at -= LIFT_WAIT_MS;
        if (at < travel) { return foot - at * LIFT_SPEED / 1000; }
        at -= travel;
        if (at < LIFT_WAIT_MS) { return top; }
        return top + (at - LIFT_WAIT_MS) * LIFT_SPEED / 1000;
    }
}
