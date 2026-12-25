import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

const LIGHT_REACH = 230;
const SIDE_SPAN = 64;
const SIDE_BUCKETS = 20;

// Draws the level through the camera and gives each cell of it the light it should have.
class Stage {
    var level as Level;
    private var mCells as Array<Number>;
    private var mColumns as Number;
    private var mRows as Number;
    private var mChunks as Array<Graphics.BufferedBitmap?>;
    (:tight)
    private var mFirstColumn as Number = -1;
    (:tight)
    private var mFetching as Boolean = false;
    private var mChunkX as Array<Number>;
    private var mChunkY as Array<Number>;
    private var mPalettes as Array<Array<Array<Number>>>;
    private var mSplit as Number;

    // The light state each cell was asked for this frame, and the one its buffer holds.
    private var mWanted as Array<Number>;
    private var mShown as Array<Number>;
    private var mLit as Array<Number> = [];
    private var mWasLit as Array<Number> = [];

    // Which side sprites are lit from, in 32-pixel buckets across the screen.
    var side as Array<Number> = new Array<Number>[SIDE_BUCKETS];
    private var mSideUsed as Boolean = true;
    private var mCamX as Number = 0;
    private var mCamY as Number = 0;

    // How much of either side the round screen hides, by the distance from its middle row in eighths.
    private var mHidden as Array<Number> = [];

    function initialize(from as Level) {
        level = from;
        mCells = from.cells;
        mColumns = from.columns;
        mRows = from.cellRows;
        mChunks = TIGHT ? from.held : from.chunks.buffers;
        mChunkX = from.chunks.x;
        mChunkY = from.chunks.y;
        mPalettes = from.palettes;
        mSplit = from.split;
        var n = mCells.size();
        mWanted = new Array<Number>[n];
        mShown = new Array<Number>[n];
        for (var i = 0; i < n; i++) {
            mWanted[i] = 0;
            mShown[i] = 0;
        }
        var half = SCREEN_W / 2;
        for (var i = 0; i <= half / 8; i++) { mHidden.add(half - Math.sqrt(half * half - i * i * 64).toNumber()); }
    }

    (:roomy)
    function follow(camX as Number) as Void {
    }

    // Fetches the pieces of level the camera is coming to, one a frame, and drops those well out of view. The screen
    // reaches into a fourth column once the camera is halfway across its first.
    (:tight)
    function follow(camX as Number) as Void {
        var first = camX / CELL_W;
        var chunks = mChunks;
        if (first != mFirstColumn) {
            mFirstColumn = first;
            mFetching = true;
            for (var cell = mCells.size() - 1; cell >= 0; cell--) {
                var col = cell % mColumns;
                if (mCells[cell] >= 0 && (col < first - 1 || col > first + 4)) { chunks[mCells[cell]] = null; }
            }
        }
        if (!mFetching) { return; }
        var seen = (camX + SCREEN_W) / CELL_W;
        for (var col = first; col <= first + 3 && col < mColumns; col++) {
            for (var cell = col; cell < mCells.size(); cell += mColumns) {
                var piece = mCells[cell];
                if (piece < 0 || chunks[piece] != null) { continue; }
                level.fetch(piece, mShown[cell]);
                if (col > seen) { return; }
            }
        }
        mFetching = false;
    }

    function beginLights(camX as Number, camY as Number) as Void {
        mCamX = camX;
        mCamY = camY;
        if (mSideUsed) {
            var s = side;
            for (var i = 0; i < SIDE_BUCKETS; i++) { s[i] = LIT_NONE; }
            mSideUsed = false;
        }
    }

    function light(x as Number, y as Number, power as Number) as Void {
        var wanted = mWanted;
        var cells = mCells;
        var columns = mColumns;
        var first = (x - LIGHT_REACH) / CELL_W;
        var last = (x + LIGHT_REACH) / CELL_W;
        var seen = mCamX / CELL_W;
        if (first < seen) { first = seen; }
        seen = (mCamX + SCREEN_W) / CELL_W;
        if (last > seen) { last = seen; }
        if (last >= columns) { last = columns - 1; }
        var top = (y - LIGHT_REACH) / CELL_H;
        var foot = (y + LIGHT_REACH) / CELL_H;
        seen = mCamY / CELL_H;
        if (top < seen) { top = seen; }
        seen = (mCamY + SCREEN_W) / CELL_H;
        if (foot > seen) { foot = seen; }
        if (foot >= mRows) { foot = mRows - 1; }
        for (var col = first; col <= last; col++) {
            var dx = x - col * CELL_W - CELL_W / 2;
            var ax = dx < 0 ? -dx : dx;
            for (var row = top; row <= foot; row++) {
                var cell = row * columns + col;
                if (cells[cell] < 0) { continue; }
                var dy = y - row * CELL_H - CELL_H / 2;
                var strength = (power - power * (dx * dx + dy * dy) / (LIGHT_REACH * LIGHT_REACH) + LEVEL_ROUND) / LEVEL_STEP;
                if (strength <= 0) { continue; }
                if (strength > LIGHT_LEVELS) { strength = LIGHT_LEVELS; }
                var now = wanted[cell];
                if (now > 0) {
                    if ((now - 1) % LIGHT_LEVELS + 1 >= strength) { continue; }
                } else {
                    mLit.add(cell);
                }
                var ay = dy < 0 ? -dy : dy;
                var from = 0;
                if (ax + ay < 62) { from = FROM_FRONT; }
                else if (ay * 2 < ax) { from = dx > 0 ? FROM_RIGHT : FROM_LEFT; }
                else if (ax * 2 < ay) { from = dy > 0 ? FROM_BELOW : FROM_ABOVE; }
                else if (dy > 0) { from = dx > 0 ? FROM_BELOW - 1 : FROM_BELOW + 1; }
                else { from = dx > 0 ? FROM_ABOVE + 1 : FROM_ABOVE - 1; }
                wanted[cell] = from * LIGHT_LEVELS + strength;
            }
        }
        if (power < 70) { return; }
        mSideUsed = true;
        var s = side;
        var at = (x - mCamX + SIDE_SPAN) >> 5;
        var strong = power > 130 ? 3 : 1;
        for (var b = at - 6; b <= at + 6; b++) {
            if (b < 0 || b >= SIDE_BUCKETS) { continue; }
            var gap = b - at;
            if (gap < 0) {
                var lit = gap >= -strong ? LIT_RIGHT : LIT_RIGHT_DIM;
                if (s[b] < lit) { s[b] = lit; }
            } else {
                var lit = gap <= strong ? LIT_LEFT : LIT_LEFT_DIM;
                if (s[b] != LIT_RIGHT && s[b] < lit) { s[b] = lit; }
            }
        }
    }

    // Hands the cells whose light changed a new palette. No buffer changes palette twice in a frame.
    function applyLights() as Void {
        var wanted = mWanted;
        var shown = mShown;
        var was = mWasLit;
        for (var i = was.size() - 1; i >= 0; i--) {
            var cell = was[i];
            if (wanted[cell] == 0) { show(cell, 0); }
        }
        var lit = mLit;
        for (var i = lit.size() - 1; i >= 0; i--) {
            var cell = lit[i];
            if (wanted[cell] != shown[cell]) { show(cell, wanted[cell]); }
            wanted[cell] = 0;
        }
        mWasLit = lit;
        mLit = [];
    }

    private function show(cell as Number, state as Number) as Void {
        var chunk = mCells[cell];
        mShown[cell] = state;
        var buffer = mChunks[chunk];
        if (buffer != null) { buffer.setPalette(mPalettes[TIGHT ? chunk : chunk < mSplit ? 0 : 1][state]); }
    }

    private function cutOff(y as Number, height as Number) as Number {
        var middle = SCREEN_W / 2;
        var gap = y > middle ? y - middle : y + height < middle ? middle - y - height : 0;
        return gap >= middle ? middle : mHidden[gap >> 3];
    }

    // Only what shows between left and right and between head and foot is drawn: a zoom shows part of the frame.
    function draw(dc as Graphics.Dc, camX as Number, camY as Number, shake as Number, clock as Number, left as Number, right as Number, head as Number, foot as Number) as Void {
        var columns = mColumns;
        var firstRow = (camY + head) / CELL_H;
        var lastRow = (camY + foot - 1) / CELL_H;
        if (lastRow >= mRows) { lastRow = mRows - 1; }
        if (shake != 0 || !covered(camX, firstRow, lastRow, camY, left, right)) { drawFar(dc, camX, camY, clock, left, right); }
        var cells = mCells;
        var chunks = mChunks;
        var xs = mChunkX;
        var ys = mChunkY;
        var top = (camY - shake) * PX_MUL >> PX_SHIFT;
        var across = camX * PX_MUL >> PX_SHIFT;
        for (var row = firstRow; row <= lastRow; row++) {
            var at = row * columns;
            var margin = cutOff(row * CELL_H - camY, CELL_H);
            var from = margin > left ? margin : left;
            var to = SCREEN_W - margin < right ? SCREEN_W - margin : right;
            var last = (camX + to - 1) / CELL_W;
            if (last >= columns) { last = columns - 1; }
            for (var col = (camX + from) / CELL_W; col <= last; col++) {
                var c = cells[at + col];
                if (c >= 0) { dc.drawBitmap(xs[c] - across, ys[c] - top, chunks[c] as Graphics.BufferedBitmap); }
            }
            // The next column's faded edge reaches back over the last few pixels of this one.
            if (last + 1 < columns) {
                var c = cells[at + last + 1];
                if (c >= 0 && xs[c] - across < to * PX_MUL >> PX_SHIFT) { dc.drawBitmap(xs[c] - across, ys[c] - top, chunks[c] as Graphics.BufferedBitmap); }
            }
        }
    }

    // True when solid scenery hides the whole backdrop.
    private function covered(camX as Number, firstRow as Number, lastRow as Number, camY as Number, left as Number, right as Number) as Boolean {
        var opaque = level.opaque;
        for (var row = firstRow; row <= lastRow; row++) {
            var margin = cutOff(row * CELL_H - camY, CELL_H);
            var last = row * mColumns + (camX + (SCREEN_W - margin < right ? SCREEN_W - margin : right) - 1) / CELL_W;
            for (var cell = row * mColumns + (camX + (margin > left ? margin : left)) / CELL_W; cell <= last; cell++) {
                if (opaque[cell] == 0) { return false; }
            }
        }
        return true;
    }

    private function drawFar(dc as Graphics.Dc, camX as Number, camY as Number, clock as Number, left as Number, right as Number) as Void {
        var from = level;
        var sky = from.sky as Graphics.BufferedBitmap;
        var drop = from.height - SCREEN_W - camY;
        // It ends where the far layer hides all of it.
        dc.drawBitmap(-(camX * (sky.getWidth() - SCREEN_PX) / from.width), 0, sky);
        if (from.voidColour >= 0) {
            dc.setColor(from.voidColour, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(0, sky.getHeight(), SCREEN_PX, SCREEN_PX - sky.getHeight());
        }
        var line = from.far;
        var buffers = line.buffers;
        var xs = line.x;
        var ys = line.y;
        var count = buffers.size();
        var y = drop * from.farParallax >> 8;
        if (y > SCREEN_W) { return; }
        y = y * PX_MUL >> PX_SHIFT;
        var end = right * PX_MUL >> PX_SHIFT;
        var start = (left * PX_MUL >> PX_SHIFT) - 200;
        var x = -(camX * from.farParallax >> 8);
        var loop = from.farLoop;
        if (loop > 0) {
            x = -((camX * from.farParallax / 256 + clock * from.farSpeed / 1000) % loop);
        }
        for (; x < right; x += loop) {
            for (var i = 0; i < count; i++) {
                var at = (x * PX_MUL >> PX_SHIFT) + xs[i];
                if (at < end && at > start) { dc.drawBitmap(at, y + ys[i], buffers[i]); }
            }
            if (loop == 0) { return; }
        }
    }

    // The GPU starts on a command list once the list is full, and a list has room for 187 bitmaps but
    // only 13 circles (profile key Gpu.outline). These dots fill it. The rounds are drawn over them.
    function submit(dc as Graphics.Dc) as Void {
        dc.setColor(0xFF5030, Graphics.COLOR_TRANSPARENT);
        for (var i = 0; i < SUBMIT_DOTS; i++) { dc.drawCircle(SUBMIT_X, SUBMIT_Y, 1); }
    }
}
