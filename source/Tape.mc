import Toybox.Application;
import Toybox.Lang;

const TAPE_BLOCK = 2048;
const TAPE_MOST = 12;
const TAPE_LOW_FOLLOWS = 0x40;
const TAPE_HIGH_FOLLOWS = 0x80;
// Goes up when the rules change, because an older tape would play a different game.
const TAPE_RULES = 6;

// A played level as the game's own inputs: one byte for a frame's milliseconds, and one or two more when
// the buttons or the finger changed. The rules use nothing else, so playing it back is playing the level again.
class Tape {
    var level as Number;
    var seed as Number;
    // Health, lives, weapon, score, then the rounds for each weapon.
    var before as Array<Number>;
    var score as Number = 0;
    var ms as Number = 0;
    var bits as Number = 0;
    private var mBlocks as Array<ByteArray> = [];
    private var mLength as Number = 0;
    private var mAt as Number = 0;

    function initialize(which as Number, start as Number, kit as Array<Number>) {
        level = which;
        seed = start;
        before = kit;
    }

    function full() as Boolean {
        return mLength >= TAPE_BLOCK * TAPE_MOST - 3;
    }

    function record(step as Number, now as Number) as Void {
        if (full()) { return; }
        var changed = now ^ bits;
        var low = (changed & 0xFF) != 0;
        var high = changed > 0xFF;
        put(step | (low ? TAPE_LOW_FOLLOWS : 0) | (high ? TAPE_HIGH_FOLLOWS : 0));
        if (low) { put(now & 0xFF); }
        if (high) { put(now >> 8); }
        // Taps last one frame, so the next frame is expected without them.
        bits = now & HOLDS;
    }

    private function put(value as Number) as Void {
        if (mLength % TAPE_BLOCK == 0) { mBlocks.add(new [TAPE_BLOCK]b); }
        mBlocks[mLength / TAPE_BLOCK][mLength % TAPE_BLOCK] = value;
        mLength++;
    }

    private function get() as Number {
        var value = mBlocks[mAt / TAPE_BLOCK][mAt % TAPE_BLOCK];
        mAt++;
        return value;
    }

    // Reads the next frame into ms and bits. False at the end.
    function next() as Boolean {
        if (mAt >= mLength) { return false; }
        var step = get();
        ms = step & 0x3F;
        bits &= HOLDS;
        if ((step & TAPE_LOW_FOLLOWS) != 0) { bits = bits & ~0xFF | get(); }
        if ((step & TAPE_HIGH_FOLLOWS) != 0) { bits = bits & 0xFF | get() << 8; }
        return true;
    }

    function rewind() as Void {
        mAt = 0;
        bits = 0;
    }

    function save(total as Number) as Void {
        score = total;
        try {
            for (var i = 0; i < mBlocks.size(); i++) { Application.Storage.setValue("tape" + level + "." + i, mBlocks[i]); }
            Application.Storage.setValue("tape" + level, [mLength, seed, score, TAPE_RULES].addAll(before));
        } catch (e) {
            Application.Storage.deleteValue("tape" + level);
        }
    }

    static function saved(which as Number) as Array<Number>? {
        var head = Application.Storage.getValue("tape" + which) as Array<Number>?;
        return head == null || head[3] != TAPE_RULES || head.size() != 4 + 4 + WEAPONS ? null : head;
    }

    static function open(which as Number) as Tape? {
        var head = saved(which);
        if (head == null) { return null; }
        var tape = new Tape(which, head[1], head.slice(4, null));
        tape.fill(head[0], head[2]);
        return tape;
    }

    function fill(length as Number, total as Number) as Void {
        mLength = length;
        score = total;
        for (var i = 0; i * TAPE_BLOCK < length; i++) { mBlocks.add(Application.Storage.getValue("tape" + level + "." + i) as ByteArray); }
    }
}
