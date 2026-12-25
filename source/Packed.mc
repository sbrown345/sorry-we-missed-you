import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;

// Art for a tight graphics pool, as art/fenix7x/bake.ts makes it. The roomy half is in Art.mc and Light.mc.

// How wide a page is. A buffer's rows are padded to 64 bytes, which is this many pixels at 4 bits.
(:tight)
const PAGE_W = 128;

// 7X pixels for each of the scrap and stuffing pictures, and game pixels across a cell of the level.
(:tight)
const GIB_SIZE = 16;
(:tight)
const STUFFING_SIZE = 10;
(:tight)
const CELL_W = 188;

// Many frames on each 4-bit page, because a buffer of its own for a frame is mostly padding.
(:tight)
class Sprites {
    var buffers as Array<Graphics.BufferedBitmap> = [];
    var x as Array<Number> = [];
    var y as Array<Number> = [];
    var width as Array<Number> = [];
    var height as Array<Number> = [];
    var way as Array<Number> = [0, 0, 0, 0, 0, 0];
    var ways as Number = 1;
    // Each frame's x and y from the anchor, width, height, where its page's corner is from the anchor, and its page.
    private var mFrames as Array<Array<Number>> = [];

    // [page, x and y on it, width, height, x and y from the anchor]
    function place(row as Array<Number>) as Void {
        mFrames.add([row[5], row[6], row[3], row[4], row[5] - row[1], row[6] - row[2], row[0]]);
        width.add(row[3]);
        height.add(row[4]);
        x.add(row[5]);
        y.add(row[6]);
    }

    // The page a frame is on.
    function sheet(frame as Number) as Number {
        return mFrames[frame][6];
    }

    // One frame, standing at left, top on the screen. It leaves the clip on the frame, and whoever draws last sets
    // it back to the whole screen: clearClip takes four times as long as setClip.
    function stamp(dc as Graphics.Dc, left as Number, top as Number, frame as Number, lit as Number) as Void {
        var cut = mFrames[frame];
        var pageX = left + cut[4];
        var pageY = top + cut[5];
        left += cut[0];
        top += cut[1];
        var w = cut[2];
        var h = cut[3];
        if (left < 0) {
            w += left;
            left = 0;
        }
        if (top < 0) {
            h += top;
            top = 0;
        }
        if (w <= 0 || h <= 0 || left >= SCREEN_PX || top >= SCREEN_PX) { return; }
        dc.setClip(left, top, w, h);
        dc.drawBitmap(pageX, pageY, buffers[cut[6] * ways + way[lit]]);
    }
}

// Pages in night colours, and copies of them for the other lights. The copies are drawn from the night pages, so they
// can be dropped and made again during play without decoding anything. Until a copy is made, the night page stands in.
(:tight)
class Figure extends Sprites {
    private var mPalettes as Array<Array<Number>>;
    private var mMade as Number = 0;

    function initialize(sheet as Sheet, reflects as Array<Number>) {
        Sprites.initialize();
        mPalettes = sheet.palettes;
        way = reflects;
        ways = mPalettes.size();
        sheet.cut(self, true);
    }

    // False when every copy is made.
    function light(most as Number) as Boolean {
        var copies = ways - 1;
        var all = buffers.size() / ways * copies;
        for (; most > 0 && mMade < all; most--) {
            var at = mMade / copies * ways;
            var w = mMade % copies + 1;
            var night = buffers[at];
            var copy = Sheet.blank(night.getWidth(), night.getHeight());
            night.setPalette(Sheet.codes());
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
        for (var at = 0; at < buffers.size(); at += ways) {
            for (var w = 1; w < ways; w++) { buffers[at + w] = buffers[at]; }
        }
        mMade = 0;
    }
}

// One picture of material numbers, open while its pages are copied out.
(:tight)
class Sheet {
    static private var sCodes as Array<Number> = [];
    var palettes as Array<Array<Number>>;
    private var mPages as Array<Number>;
    private var mRows as Array<Array<Number>>;
    private var mPicture as WatchUi.BitmapResource;

    function initialize(book as ResourceId, picture as ResourceId) {
        var json = Application.loadResource(book) as Dictionary<String, Array>;
        mPages = json["pages"] as Array<Number>;
        mRows = json["rows"] as Array<Array<Number>>;
        palettes = json["palettes"] as Array<Array<Number>>;
        mPicture = Application.loadResource(picture) as WatchUi.BitmapResource;
    }

    // The colour that stands for each material number in the resources, from the 64 the watch can keep apart.
    static function codes() as Array<Number> {
        if (sCodes.size() == 0) {
            for (var i = 0; i < 16; i++) { sCodes.add((i >> 2) * 0x550000 + (i & 3) * 0x5500); }
        }
        return sCodes;
    }

    static function blank(w as Number, h as Number) as Graphics.BufferedBitmap {
        return Graphics.createBufferedBitmap({:width => w, :height => h, :palette => codes()}).get() as Graphics.BufferedBitmap;
    }

    static function piece(picture as WatchUi.BitmapResource, x as Number, y as Number, w as Number, h as Number, palette as Array<Number>) as Graphics.BufferedBitmap {
        var buffer = blank(w, h);
        buffer.getDc().drawBitmap(-x, -y, picture);
        buffer.setPalette(palette);
        return buffer;
    }

    // Every page in every light, or with nightly in its night colours, which then stand in for the other lights.
    function cut(into as Sprites, nightly as Boolean) as Void {
        var top = 0;
        for (var p = 0; p < mPages.size(); p++) {
            var night = piece(mPicture, 0, top, PAGE_W, mPages[p], palettes[0]);
            for (var w = 0; w < into.ways; w++) { into.buffers.add(w == 0 || nightly ? night : piece(mPicture, 0, top, PAGE_W, mPages[p], palettes[w])); }
            top += mPages[p];
        }
        for (var i = 0; i < mRows.size(); i++) { into.place(mRows[i]); }
    }
}

(:tight)
class Art {
    static const STEPS = 9;

    var big as Alphabet?;
    var blue as Alphabet?;
    var white as Alphabet?;
    var letters as Sprites = new Sprites();
    var iconsAt as Number = 0;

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
        else if (step == 4) { smoke = lit(Rez.JsonData.SmokeBook, Rez.Drawables.Smoke, [SMOKE_NIGHT, SMOKE_BELOW, SMOKE_LEFT, SMOKE_RIGHT]); }
        else if (step == 5) { boom = lit(Rez.JsonData.BoomBook, Rez.Drawables.Boom, [0, 0, 0, 0, 0, 0]); }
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
        if (gags != null) { return false; }
        gags = new Figure(new Sheet(Rez.JsonData.GagsBook, Rez.Drawables.Gags), LIT_NO_FLASH);
        return true;
    }

    // Makes up to this many lit copies of the figures that are due, soonest first. False when they have them all.
    function light(due as Array<Number>, most as Number) as Boolean {
        for (var i = 0; i < due.size(); i++) {
            var figure = mCrew[due[i]];
            if (figure != null && figure.light(most)) { return true; }
        }
        return gags != null && (gags as Figure).light(most);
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
        var books = [Rez.JsonData.SoldierBook, Rez.JsonData.TrooperBook, Rez.JsonData.ShieldBook, Rez.JsonData.DogBook, Rez.JsonData.GunquadBook, Rez.JsonData.QuadBook, Rez.JsonData.CourierBook];
        var pictures = [Rez.Drawables.Soldier, Rez.Drawables.Trooper, Rez.Drawables.Shield, Rez.Drawables.Dog, Rez.Drawables.Gunquad, Rez.Drawables.Quad, Rez.Drawables.Courier];
        return new Figure(new Sheet(books[kind], pictures[kind]), kind == TROOPER || kind == SHIELD || kind == GUNQUAD ? LIT_ALL : LIT_NO_FLASH);
    }

    private function loadLetters() as Void {
        new Sheet(Rez.JsonData.LettersBook, Rez.Drawables.Letters).cut(letters, false);
        var bigs = BIG_CHARACTERS.length();
        var count = CHARACTERS.length();
        big = new Alphabet(letters, BIG_CHARACTERS, 0, 10, 2);
        blue = new Alphabet(letters, CHARACTERS, bigs, 5, 1);
        white = new Alphabet(letters, CHARACTERS, bigs + count, 5, 1);
        var lost = bigs + count * 2;
        iconsAt = lost + 2;
        for (var hp = 0; hp <= HERO_HP; hp++) {
            var row = clearBuffer((HERO_HP - 1) * ROUND_PITCH + letters.width[lost], letters.height[lost]);
            var dc = row.getDc();
            for (var p = 0; p < HERO_HP; p++) { letters.stamp(dc, p * ROUND_PITCH, 0, p < hp ? lost + 1 : lost, LIT_NONE); }
            hearts.add(row);
        }
    }

    // Icons are numbered by the ICON_ constants, in blue and then again in white. x and y are the middle.
    function icon(dc as Graphics.Dc, which as Number, x as Number, y as Number) as Void {
        var frame = iconsAt + which;
        letters.stamp(dc, x - letters.width[frame] / 2, y - letters.height[frame] / 2, frame, LIT_NONE);
        dc.setClip(0, 0, SCREEN_PX, SCREEN_PX);
    }

    // The parcel that stands for one round of health.
    function parcel(dc as Graphics.Dc, x as Number, y as Number) as Void {
        letters.stamp(dc, x, y, iconsAt - 1, LIT_NONE);
        dc.setClip(0, 0, SCREEN_PX, SCREEN_PX);
    }

    private function loadHero() as Void {
        var sheet = new Sheet(Rez.JsonData.HeroBook, Rez.Drawables.Hero);
        heroPalettes = sheet.palettes;
        sheet.cut(hero, false);
    }

    private function lit(book as ResourceId, picture as ResourceId, way as Array<Number>) as Sprites {
        var sheet = new Sheet(book, picture);
        var out = new Sprites();
        out.way = way;
        out.ways = sheet.palettes.size();
        sheet.cut(out, false);
        return out;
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
            var piece = clearBuffer(size, size);
            piece.getDc().drawBitmap(-i * size, 0, strip);
            out.add(piece);
        }
        return out;
    }

    private function opaque(id as ResourceId) as Graphics.BufferedBitmap {
        var image = Application.loadResource(id) as WatchUi.BitmapResource;
        var buffer = Graphics.createBufferedBitmap({:width => image.getWidth(), :height => image.getHeight()}).get() as Graphics.BufferedBitmap;
        buffer.getDc().drawBitmap(0, 0, image);
        return buffer;
    }

    // Never asked for: see ZOOMS.
    static function lens() as Graphics.BufferedBitmap? {
        return null;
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
            out.place([i, 0, 0, row[2], row[3], row[4], row[5]]);
        }
        return out;
    }

    // Every turn of a picture about its middle, clockwise, for drawBitmap2.
    static function turns(w as Number, h as Number) as Array<Turn> {
        return Turns.of(w, h);
    }
}
