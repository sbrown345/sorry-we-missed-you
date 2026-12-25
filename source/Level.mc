import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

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
    (:roomy)
    static const STEPS = 3 + 2 * (LIGHT_DIRS + 1);
    (:roomy)
    static const STEPS_AGAIN = 0;
    (:tight)
    static const STEPS_AGAIN = 4 * 3;
    (:tight)
    static const STEPS = 3 + 13 + STEPS_AGAIN;

    var number as Number;
    var width as Number = 0;
    var height as Number = 0;
    var columns as Number = 0;
    var cellRows as Number = 0;
    var cells as Array<Number> = [];
    var opaque as Array<Number> = [];
    var split as Number = 0;
    var chunks as Sprites = new Sprites();
    // The pieces near the camera, by their number.
    (:tight)
    var held as Array<Graphics.BufferedBitmap?> = [];
    (:tight)
    private var mPictures as Array<ResourceId> = [
        Rez.Drawables.Train0, Rez.Drawables.Train1, Rez.Drawables.Train2, Rez.Drawables.Train3, Rez.Drawables.Train4, Rez.Drawables.Train5, Rez.Drawables.Train6, Rez.Drawables.Train7, Rez.Drawables.Train8, Rez.Drawables.Train9,
        Rez.Drawables.Train10, Rez.Drawables.Train11, Rez.Drawables.Train12, Rez.Drawables.Train13, Rez.Drawables.Train14, Rez.Drawables.Train15, Rez.Drawables.Train16, Rez.Drawables.Train17, Rez.Drawables.Train18, Rez.Drawables.Train19,
        Rez.Drawables.Train20, Rez.Drawables.Train21, Rez.Drawables.Train22, Rez.Drawables.Train23, Rez.Drawables.Train24, Rez.Drawables.Train25, Rez.Drawables.Train26, Rez.Drawables.Train27, Rez.Drawables.Train28, Rez.Drawables.Train29,
        Rez.Drawables.Train30, Rez.Drawables.Train31, Rez.Drawables.Train32, Rez.Drawables.Train33, Rez.Drawables.Train34, Rez.Drawables.Train35, Rez.Drawables.Train36, Rez.Drawables.Train37, Rez.Drawables.Train38, Rez.Drawables.Train39,
        Rez.Drawables.Train40, Rez.Drawables.Train41, Rez.Drawables.Train42, Rez.Drawables.Train43, Rez.Drawables.Train44, Rez.Drawables.Train45, Rez.Drawables.Train46, Rez.Drawables.Train47, Rez.Drawables.Train48, Rez.Drawables.Train49,
        Rez.Drawables.Train50];
    // The palettes for light state 0 (night) and direction * LIGHT_LEVELS + level, for each half of a roomy level
    // or each piece of a tight one.
    (:roomy)
    var palettes as Array<Array<Array<Number>>> = [[], []];
    (:tight)
    var palettes as Array<Array<Array<Number>>> = [];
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

    (:roomy)
    private var mArt as Art;
    (:roomy)
    private var mIds as Array<ResourceId>;
    private var mRows as Array<Array<Number>> = [];
    private var mSkyPalette as Array<Number> = [];
    private var mFarRows as Array<Array<Number>> = [];
    (:roomy)
    private var mSheet as Sheet?;

    (:tight)
    function initialize(art as Art, which as Number) {
        if (which != FIRST_LEVEL) { throw new Lang.InvalidValueException("Only the train is made for this watch"); }
        number = which;
        read(Application.loadResource(Rez.JsonData.TrainLevel) as Dictionary<String, Array>);
    }

    // Everything but the pieces of the level, which come and go with the camera.
    (:tight)
    function loaded() as Boolean {
        return palettes.size() == mRows.size();
    }

    (:tight)
    function load(step as Number) as Void {
        if (step == 0) {
            var picture = Application.loadResource(Rez.Drawables.TrainSky) as WatchUi.BitmapResource;
            sky = Sheet.piece(picture, 0, 0, picture.getWidth(), picture.getHeight(), mSkyPalette);
            for (var i = 0; i < mRows.size(); i++) { chunks.place(mRows[i]); }
        } else if (step == 1) {
            copyOut(far, mFarRows, 0, Rez.Drawables.TrainFar, Application.loadResource(Rez.JsonData.TrainFarBook) as Array<Array<Number>>);
        } else if (step == 2) {
            var sheet = new Sheet(Rez.JsonData.HexaBook, Rez.Drawables.Hexa);
            bossPalettes = sheet.palettes;
            sheet.cut(boss, false);
        } else if (step < STEPS - STEPS_AGAIN) {
            var books = [Rez.JsonData.Train0Book, Rez.JsonData.Train1Book, Rez.JsonData.Train2Book, Rez.JsonData.Train3Book, Rez.JsonData.Train4Book, Rez.JsonData.Train5Book, Rez.JsonData.Train6Book,
                Rez.JsonData.Train7Book, Rez.JsonData.Train8Book, Rez.JsonData.Train9Book, Rez.JsonData.Train10Book, Rez.JsonData.Train11Book, Rez.JsonData.Train12Book];
            palettes.addAll(Application.loadResource(books[step - 3]) as Array<Array<Array<Number>>>);
        } else {
            step -= STEPS - STEPS_AGAIN;
            if (step == 0) { held = new Array<Graphics.BufferedBitmap?>[mRows.size()]; }
            var cell = step % cellRows * columns + step / cellRows;
            if (cells[cell] >= 0) { fetch(cells[cell], 0); }
        }
    }

    // Decodes one piece, in the colours of this light state.
    (:tight)
    function fetch(piece as Number, state as Number) as Void {
        var row = mRows[piece];
        held[piece] = Sheet.piece(Application.loadResource(mPictures[piece]) as WatchUi.BitmapResource, 0, 0, row[3], row[4], palettes[piece][state]);
    }

    // The pieces that are on one sheet, each with its own colours.
    (:tight)
    private function copyOut(into as Sprites, rows as Array<Array<Number>>, sheet as Number, from as ResourceId, colours as Array<Array<Number>>) as Void {
        var picture = Application.loadResource(from) as WatchUi.BitmapResource;
        var next = 0;
        for (var i = 0; i < rows.size(); i++) {
            var row = rows[i];
            if (row[0] != sheet) { continue; }
            into.buffers.add(Sheet.piece(picture, row[1], row[2], row[3], row[4], colours[next]));
            into.place(row);
            next++;
        }
    }

    (:roomy)
    function loaded() as Boolean {
        return palettes[1].size() > 1;
    }

    (:roomy)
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

    (:roomy)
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

    (:roomy)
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

    (:roomy)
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

    (:tight)
    function pieces() as Array<Graphics.BufferedBitmap?> {
        return held;
    }

    (:roomy)
    function pieces() as Array<Graphics.BufferedBitmap?> {
        return chunks.buffers;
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
