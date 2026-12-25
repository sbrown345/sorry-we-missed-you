import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;

// How firelight falls on a sprite.
const LIT_NONE = 0;
const LIT_LEFT_DIM = 1;
const LIT_LEFT = 2;
const LIT_RIGHT_DIM = 3;
const LIT_RIGHT = 4;
const LIT_WHITE = 5;

// Sprites whose frames can be on screen several times at once keep a buffer per light, because a
// buffer has one palette and the GPU may still be reading it when the next draw would change it.
// The graphics pool has no room for every light of everyone, so these say which buffer stands in for each.
const LIT_ALL = [0, 1, 2, 1, 3, 4];
const LIT_NO_FLASH = [0, 1, 2, 1, 3, 0];
const LIT_GLINT = [0, 0, 0, 0, 0, 1];

const SOLO_FRONT_DIM = 5;
const SOLO_FRONT = 6;

const SMOKE_NIGHT = 0;
const SMOKE_BELOW = 1;
const SMOKE_LEFT = 2;
const SMOKE_RIGHT = 3;
const SMOKE_WAYS = 4;

const SHADOW_UNDER = 0;
const SHADOW_CAST_RIGHT = 1;
const SHADOW_CAST_LEFT = 2;
const SHADOW_JUMP = 3;
const SHADOW_BOSS = 4;

const TURNS = 32;

typedef Turn as {:transform as Graphics.AffineTransform, :filterMode as Graphics.FilterMode};

(:roomy)
class Sprites {
    var buffers as Array<Graphics.BufferedBitmap> = [];
    var x as Array<Number> = [];
    var y as Array<Number> = [];
    var width as Array<Number> = [];
    var height as Array<Number> = [];
    var way as Array<Number> = [0, 0, 0, 0, 0, 0];
    var ways as Number = 1;

    // One frame, standing at left, top on the screen. What draws many a frame does this itself, to save the call.
    function stamp(dc as Graphics.Dc, left as Number, top as Number, frame as Number, lit as Number) as Void {
        dc.drawBitmap(left + x[frame], top + y[frame], buffers[frame * ways + way[lit]]);
    }

    // Which buffer holds a frame that has only one light at a time.
    function sheet(frame as Number) as Number {
        return frame;
    }

    function place(row as Array<Number>) as Void {
        x.add(row[4]);
        y.add(row[5]);
        width.add(row[2]);
        height.add(row[3]);
    }
}

// A picture of each frame, and copies of it for the other lights. The copies are drawn from the picture, so
// they can be dropped and made again during play without decoding anything. Until a copy is made, the
// night picture stands in for it.
(:roomy)
class Figure extends Sprites {
    private var mPalettes as Array<Array<Number>>;
    private var mFrames as Array<Number> = [];
    private var mMade as Number = 0;

    function initialize(palettes as Array<Array<Number>>, reflects as Array<Number>) {
        Sprites.initialize();
        mPalettes = palettes;
        way = reflects;
        ways = palettes.size();
    }

    function add(sheet as Sheet, frame as Number) as Void {
        mFrames.add(x.size());
        sheet.cut(self, sheet.book.rows, frame, frame + 1, [mPalettes[0]]);
        var night = buffers[buffers.size() - 1];
        for (var w = 1; w < ways; w++) { buffers.add(night); }
    }

    // Keeps the numbering when nobody in the level needs this frame.
    function skip(row as Array<Number>, nobody as Graphics.BufferedBitmap) as Void {
        place(row);
        for (var w = 0; w < ways; w++) { buffers.add(nobody); }
    }

    // False when every copy is made.
    function light(most as Number) as Boolean {
        var copies = ways - 1;
        var all = mFrames.size() * copies;
        for (; most > 0 && mMade < all; most--) {
            var at = mFrames[mMade / copies] * ways;
            var w = mMade % copies + 1;
            var night = buffers[at];
            var copy = Sheet.blank(night.getWidth(), night.getHeight());
            night.setPalette(Sheet.index);
            copy.getDc().drawBitmap(0, 0, night);
            night.setPalette(mPalettes[0]);
            copy.setPalette(mPalettes[w]);
            buffers[at + w] = copy;
            mMade++;
        }
        return mMade < all;
    }

    function dim() as Void {
        if (mMade == 0) { return; }
        for (var i = 0; i < mFrames.size(); i++) {
            var at = mFrames[i] * ways;
            for (var w = 1; w < ways; w++) { buffers[at + w] = buffers[at]; }
        }
        mMade = 0;
    }
}

// One resource of index pictures with its codebook, open while its frames are cut out.
(:roomy)
class Sheet {
    static var index as Array<Number> = [];
    var book as Book;
    private var mPicture as WatchUi.BitmapResource;

    function initialize(bookId as ResourceId, pictureId as ResourceId) {
        book = new Book(bookId);
        mPicture = Application.loadResource(pictureId) as WatchUi.BitmapResource;
        fillIndex();
    }

    private static function fillIndex() as Void {
        if (index.size() > 0) { return; }
        for (var i = 0; i < 256; i++) { index.add(((i >> 5) << 21) | (((i >> 2) & 7) << 13) | ((i & 3) << 6)); }
    }

    static function blank(w as Number, h as Number) as Graphics.BufferedBitmap {
        return Graphics.createBufferedBitmap({:width => w, :height => h, :palette => index}).get() as Graphics.BufferedBitmap;
    }

    // A single picture with a palette of its own.
    static function whole(pictureId as ResourceId, palette as Array<Number>) as Graphics.BufferedBitmap {
        fillIndex();
        var picture = Application.loadResource(pictureId) as WatchUi.BitmapResource;
        var buffer = blank(picture.getWidth(), picture.getHeight());
        buffer.getDc().drawBitmap(0, 0, picture);
        buffer.setPalette(palette);
        return buffer;
    }

    function cut(into as Sprites, rows as Array<Array<Number>>, from as Number, to as Number, palettes as Array<Array<Number>>) as Void {
        for (var i = from; i < to; i++) {
            var row = rows[i];
            into.place(row);
            for (var p = 0; p < palettes.size(); p++) {
                var buffer = blank(row[2], row[3]);
                buffer.getDc().drawBitmap(-row[0], -row[1], mPicture);
                buffer.setPalette(palettes[p]);
                into.buffers.add(buffer);
            }
        }
    }

    function all(palettes as Array<Array<Number>>) as Sprites {
        var out = new Sprites();
        cut(out, book.rows, 0, book.rows.size(), palettes);
        return out;
    }
}

(:roomy)
class Art {
    static const STEPS = 9;

    var shade as Array<Array<Number>> = Baked.shade();
    var big as Alphabet?;
    var blue as Alphabet?;
    var white as Alphabet?;
    var rounds as Sprites = new Sprites();
    // Indexed by the ICON_ constants, in blue and then again in white.
    var icons as Array<Graphics.BufferedBitmap> = [];

    // The hero's health in rounds, for each number of them left.
    var hearts as Array<Graphics.BufferedBitmap> = [];

    var hero as Sprites = new Sprites();
    var heroPalettes as Array<Array<Number>> = [];
    var gags as Figure?;
    var props as Sprites = new Sprites();
    var items as Sprites = new Sprites();
    var ride as Figure?;
    var smoke as Sprites = new Sprites();
    var boom as Sprites = new Sprites();
    var shadows as Sprites = new Sprites();
    // Indexed by the LIT_ constants: strong firelight throws the shadow the other way.
    var shadowByLight as Array<Number> = [SHADOW_UNDER, SHADOW_UNDER, SHADOW_CAST_RIGHT, SHADOW_UNDER, SHADOW_CAST_LEFT, SHADOW_UNDER];
    var gibs as Array<Graphics.BufferedBitmap> = [];
    var stuffing as Array<Graphics.BufferedBitmap> = [];
    var glows as Array<Graphics.BufferedBitmap> = [];
    var tracer as Graphics.BufferedBitmap?;
    var pellet as Graphics.BufferedBitmap?;
    var orb as Graphics.BufferedBitmap?;
    var muzzle as Graphics.BufferedBitmap?;
    private var mCrew as Array<Figure?> = new Array<Figure?>[COURIER + 1];

    // Loads what every level shares, one step a call.
    function load(step as Number) as Void {
        if (step == 0) { loadLetters(); }
        else if (step == 1) { loadHero(); }
        else if (step == 2) { props = lit(Rez.JsonData.PropsBook, Rez.Drawables.Props, LIT_NO_FLASH); }
        else if (step == 3) { items = lit(Rez.JsonData.ItemsBook, Rez.Drawables.Items, LIT_GLINT); }
        else if (step == 4) { loadSmoke(); }
        else if (step == 5) { boom = night(Rez.JsonData.BoomBook, Rez.Drawables.Boom); }
        else if (step == 6) { loadGlows(); }
        else if (step == 7) {
            gibs = pieces(Rez.Drawables.Gibs, GIB_SIZE, 8);
            stuffing = pieces(Rez.Drawables.Stuffing, STUFFING_SIZE, 16);
        }
        else if (step == 8) { shadows = cutAlpha(Rez.Drawables.Shadow, Rez.JsonData.ShadowBook); }
    }

    // Lets go of everyone the next level has no part for, before its scenery needs the room.
    function dismiss(cast as Array<Number>, flying as Boolean) as Void {
        for (var kind = SOLDIER; kind <= COURIER; kind++) {
            if (cast.indexOf(kind) < 0) { mCrew[kind] = null; }
        }
        gags = null;
        if (!flying) { ride = null; }
    }

    // Leaves only what every screen shares, so that a full-screen picture has room to decode.
    function dismissAll() as Void {
        dismiss([], false);
    }

    // Loads one of a level's figures, in its night colours only. False when they are all in.
    function hire(cast as Array<Number>, flying as Boolean) as Boolean {
        for (var i = 0; i < cast.size(); i++) {
            var kind = cast[i];
            if (kind <= COURIER && mCrew[kind] == null) {
                mCrew[kind] = member(kind);
                return true;
            }
        }
        if (gags == null) {
            gags = loadGags(cast);
            return true;
        }
        if (flying && ride == null) {
            ride = figure(Rez.JsonData.RideBook, Rez.Drawables.Ride, LIT_NO_FLASH);
            return true;
        }
        return false;
    }

    // Makes up to this many lit copies of the figures that are due, soonest first. False when they have them all.
    function light(due as Array<Number>, most as Number) as Boolean {
        for (var i = 0; i < due.size(); i++) {
            var figure = mCrew[due[i]];
            if (figure != null && figure.light(most)) { return true; }
        }
        return gags != null && (gags as Figure).light(most) || ride != null && (ride as Figure).light(most);
    }

    // Drops the lit copies of everyone else.
    function dim(due as Array<Number>) as Void {
        for (var kind = SOLDIER; kind <= COURIER; kind++) {
            var figure = mCrew[kind];
            if (figure != null && due.indexOf(kind) < 0) { figure.dim(); }
        }
    }

    function crew(kind as Number) as Sprites {
        return mCrew[kind] as Sprites;
    }

    private function member(kind as Number) as Figure {
        switch (kind) {
            case SOLDIER: return figure(Rez.JsonData.SoldierBook, Rez.Drawables.Soldier, LIT_NO_FLASH);
            case TROOPER: return figure(Rez.JsonData.TrooperBook, Rez.Drawables.Trooper, LIT_ALL);
            case SHIELD: return figure(Rez.JsonData.ShieldBook, Rez.Drawables.Shield, LIT_ALL);
            case DOG: return figure(Rez.JsonData.DogBook, Rez.Drawables.Dog, LIT_NO_FLASH);
            case GUNQUAD: return figure(Rez.JsonData.GunquadBook, Rez.Drawables.Gunquad, LIT_ALL);
            case QUAD: return figure(Rez.JsonData.QuadBook, Rez.Drawables.Quad, LIT_NO_FLASH);
        }
        return figure(Rez.JsonData.CourierBook, Rez.Drawables.Courier, LIT_NO_FLASH);
    }

    private function loadGags(cast as Array<Number>) as Figure {
        var sheet = new Sheet(Rez.JsonData.GagsBook, Rez.Drawables.Gags);
        var palettes = lights(sheet.book, LIT_NO_FLASH);
        var out = new Figure(palettes, LIT_NO_FLASH);
        // Who each picture belongs to, in the sheet's order.
        var owner = [TOILET, SELFIE, DECKCHAIR, INTERN, INTERN, INTERN, VACUUM, SEAGULL, GOOSE, CABIN, CABIN, COW, MONKEY];
        var rows = sheet.book.rows;
        var nobody = clearBuffer(1, 1);
        for (var i = 0; i < rows.size(); i++) {
            if (cast.indexOf(owner[i]) >= 0) { out.add(sheet, i); } else { out.skip(rows[i], nobody); }
        }
        return out;
    }

    private function loadLetters() as Void {
        var all = night(Rez.JsonData.LettersBook, Rez.Drawables.Letters);
        var bigs = BIG_CHARACTERS.length();
        var count = CHARACTERS.length();
        big = new Alphabet(all, BIG_CHARACTERS, 0, 18, 4);
        blue = new Alphabet(all, CHARACTERS, bigs, 9, 2);
        white = new Alphabet(all, CHARACTERS, bigs + count, 9, 2);
        rounds.buffers = all.buffers.slice(bigs + count * 2, -2 * ICONS);
        icons = all.buffers.slice(-2 * ICONS, null);
        var round = rounds.buffers;
        for (var hp = 0; hp <= HERO_HP; hp++) {
            var row = Art.clearBuffer((HERO_HP - 1) * ROUND_PITCH + round[0].getWidth(), round[0].getHeight());
            for (var p = 0; p < HERO_HP; p++) { row.getDc().drawBitmap(p * ROUND_PITCH, 0, round[p < hp ? 1 : 0]); }
            hearts.add(row);
        }
    }

    function soloPalettes(book as Book) as Array<Array<Number>> {
        var out = [book.palette(shade[0], 0)] as Array<Array<Number>>;
        var ways = [FROM_LEFT, FROM_RIGHT, FROM_FRONT];
        for (var w = 0; w < 3; w++) {
            for (var l = 1; l <= 2; l++) { out.add(book.palette(shade[ways[w]], l * 128)); }
        }
        return out;
    }

    private function loadHero() as Void {
        var sheet = new Sheet(Rez.JsonData.HeroBook, Rez.Drawables.Hero);
        heroPalettes = soloPalettes(sheet.book);
        hero = sheet.all([heroPalettes[0]]);
    }

    function night(book as ResourceId, picture as ResourceId) as Sprites {
        var sheet = new Sheet(book, picture);
        return sheet.all([sheet.book.palette(shade[0], 0)]);
    }

    private function lights(book as Book, way as Array<Number>) as Array<Array<Number>> {
        if (way == LIT_GLINT) { return [book.palette(shade[0], 0), book.white()]; }
        var out = [book.palette(shade[0], 0), book.palette(shade[FROM_FRONT], 110), book.palette(shade[FROM_LEFT], 256), book.palette(shade[FROM_RIGHT], 256)];
        if (way == LIT_ALL) { out.add(book.white()); }
        return out;
    }

    private function lit(book as ResourceId, picture as ResourceId, way as Array<Number>) as Sprites {
        var sheet = new Sheet(book, picture);
        var palettes = lights(sheet.book, way);
        var out = sheet.all(palettes);
        out.way = way;
        out.ways = palettes.size();
        return out;
    }

    private function figure(book as ResourceId, picture as ResourceId, way as Array<Number>) as Figure {
        var sheet = new Sheet(book, picture);
        var out = new Figure(lights(sheet.book, way), way);
        for (var i = 0; i < sheet.book.rows.size(); i++) { out.add(sheet, i); }
        return out;
    }

    private function loadSmoke() as Void {
        var sheet = new Sheet(Rez.JsonData.SmokeBook, Rez.Drawables.Smoke);
        var b = sheet.book;
        smoke = sheet.all([b.palette(shade[0], 0), b.palette(shade[FROM_BELOW], 256), b.palette(shade[FROM_LEFT], 200), b.palette(shade[FROM_RIGHT], 200)]);
    }

    private function loadGlows() as Void {
        var ids = [Rez.Drawables.Glow0, Rez.Drawables.Glow1, Rez.Drawables.Glow2, Rez.Drawables.Glow3, Rez.Drawables.Glow4];
        for (var i = 0; i < ids.size(); i++) { glows.add(opaque(ids[i])); }
        tracer = opaque(Rez.Drawables.Tracer);
        pellet = opaque(Rez.Drawables.TracerUp);
        orb = opaque(Rez.Drawables.Orb);
        muzzle = opaque(Rez.Drawables.Muzzle);
    }

    private function pieces(id as ResourceId, size as Number, count as Number) as Array<Graphics.BufferedBitmap> {
        var strip = Application.loadResource(id) as WatchUi.BitmapResource;
        var out = [] as Array<Graphics.BufferedBitmap>;
        for (var i = 0; i < count; i++) {
            var piece = Art.clearBuffer(size, size);
            piece.getDc().drawBitmap(-i * size, 0, strip);
            out.add(piece);
        }
        return out;
    }

    private function opaque(id as ResourceId) as Graphics.BufferedBitmap {
        var image = Application.loadResource(id) as WatchUi.BitmapResource;
        var buffer = Graphics.createBufferedBitmap({:width => image.getWidth(), :height => image.getHeight(), :colorDepth => 16}).get() as Graphics.BufferedBitmap;
        buffer.getDc().drawBitmap(0, 0, image);
        return buffer;
    }

    // The whole picture, for the camera to zoom into. 16-bit, half the size of the default.
    // Null when the level has left no room for it.
    static function lens() as Graphics.BufferedBitmap? {
        try {
            return Graphics.createBufferedBitmap({:width => SCREEN_W, :height => SCREEN_W, :colorDepth => 16}).get() as Graphics.BufferedBitmap;
        } catch (e) {
            return null;
        }
    }

    static function clearBuffer(w as Number, h as Number) as Graphics.BufferedBitmap {
        var buffer = Graphics.createBufferedBitmap({:width => w, :height => h, :alphaBlending => Graphics.ALPHA_BLENDING_PARTIAL}).get() as Graphics.BufferedBitmap;
        var dc = buffer.getDc();
        dc.setColor(Graphics.COLOR_TRANSPARENT, Graphics.COLOR_TRANSPARENT);
        dc.clear();
        return buffer;
    }

    static function cutAlpha(picture as ResourceId, book as ResourceId) as Sprites {
        var out = new Sprites();
        var sheet = Application.loadResource(picture) as WatchUi.BitmapResource;
        var rows = (Application.loadResource(book) as Dictionary)["rows"] as Array<Array<Number>>;
        for (var i = 0; i < rows.size(); i++) {
            var row = rows[i];
            var buffer = clearBuffer(row[2], row[3]);
            buffer.getDc().drawBitmap(-row[0], -row[1], sheet);
            out.buffers.add(buffer);
            out.place(row);
        }
        return out;
    }

    // Every turn of a picture about its middle, clockwise, for drawBitmap2.
    static function turns(w as Number, h as Number) as Array<Turn> {
        return Turns.of(w, h);
    }

    // Icons are numbered by the ICON_ constants, in blue and then again in white. x and y are the middle.
    function icon(dc as Graphics.Dc, which as Number, x as Number, y as Number) as Void {
        var picture = icons[which];
        dc.drawBitmap(x - picture.getWidth() / 2, y - picture.getHeight() / 2, picture);
    }

    // The parcel that stands for one round of health.
    function parcel(dc as Graphics.Dc, x as Number, y as Number) as Void {
        dc.drawBitmap(x, y, rounds.buffers[1]);
    }
}

module Turns {
    function of(w as Number, h as Number) as Array<Turn> {
        var out = [] as Array<Turn>;
        var cx = w / 2.0;
        var cy = h / 2.0;
        for (var i = 0; i < TURNS; i++) {
            var a = i * Math.PI * 2 / TURNS;
            var cos = Math.cos(a).toFloat();
            var sin = Math.sin(a).toFloat();
            var turn = new Graphics.AffineTransform();
            turn.setMatrix([cos, -sin, cx - cx * cos + cy * sin, sin, cos, cy - cx * sin - cy * cos]);
            out.add({:transform => turn, :filterMode => Graphics.FILTER_MODE_POINT});
        }
        return out;
    }
}
