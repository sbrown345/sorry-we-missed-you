import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

const STATUS_W = 132;
const STATUS_H = 44;
const GEAR_W = 110;
const GEAR_H = 34;
const TITLE_TOP = 104;
const START_TITLE_MS = 2600;
const BAR_Y = 72;
const NAME_Y = 84;
const NAME_MS = 2400;
const SPEAKER_Y = 98;
const CAPTION_Y = 122;

// Score, health and words over the game. Each part is painted into a buffer when it changes, and
// there are two of each because the GPU may still be reading the last one.
class Hud {
    private var mArt as Art;
    private var mTitle as Array<Words> = [];
    private var mWon as Array<Words>;
    private var mLost as Array<Words>;
    private var mStatus as Array<Graphics.BufferedBitmap>;
    private var mStatusAt as Number = 0;
    private var mStatusShown as Number = -1;
    private var mGear as Array<Graphics.BufferedBitmap>;
    private var mGearAt as Number = 0;
    private var mGearShown as Number = -1;
    private var mSpeaker as Words;
    // Everything M.U.M. says in this level, in the order she says it. Laid out while it loads, because that takes
    // long enough to see. The next one is baked a letter a frame.
    private var mLines as Array<String>;
    private var mCaptions as Array<Paragraph> = [];
    private var mSaid as Number = 0;
    private var mBaking as Boolean = false;
    private var mCaption as Paragraph?;
    private var mCaptionMs as Number = 0;
    private var mTitleMs as Number = 0;
    private var mBossName as Words;
    private var mNameMs as Number = NAME_MS;

    private var mPhrases as Dictionary<String, Words> = {};
    private var mPopups as Number = 0;
    private var mPopupWords as Array<Words?> = new Array<Words?>[MAX_POPUPS];
    private var mPopupX as Array<Number> = new Array<Number>[MAX_POPUPS];
    private var mPopupY as Array<Number> = new Array<Number>[MAX_POPUPS];
    private var mPopupBorn as Array<Number> = new Array<Number>[MAX_POPUPS];

    function initialize(art as Art, level as Level) {
        mArt = art;
        var big = art.big as Alphabet;
        for (var i = 0; i < level.title.size(); i++) { mTitle.add(new Words(big, level.title[i])); }
        mWon = [new Words(big, "MISSION"), new Words(big, "COMPLETE!")];
        mLost = [new Words(big, "RETURN TO"), new Words(big, "SENDER")];
        mBossName = new Words(art.blue as Alphabet, level.bossName).bake();
        mStatus = [Art.clearBuffer(STATUS_W, STATUS_H), Art.clearBuffer(STATUS_W, STATUS_H)];
        mGear = [Art.clearBuffer(GEAR_W, GEAR_H), Art.clearBuffer(GEAR_W, GEAR_H)];
        mSpeaker = new Words(art.blue as Alphabet, "M.U.M.:").bake();
        mLines = [].addAll(level.lines).addAll(Boss.lines(level.number)) as Array<String>;
        for (var i = 0; i < mLines.size(); i++) { mCaptions.add(new Paragraph(art.white as Alphabet, mLines[i], 23, 0)); }
        while (mCaptions[0].bakeMore()) {}
        addPhrases(ITEM_NAMES);
        addPhrases([FALL_WORDS, KNOCKED_OUT]);
        for (var i = 0; i < level.cast.size(); i++) { addPhrases(Foes.phrases(level.cast[i])); }
    }

    // Words that pop up in play, laid out now because that takes long enough to see. They are never baked: that
    // takes longer still, and all of them ready would fill 1% of the graphics pool.
    private function addPhrases(texts as Array<String>) as Void {
        for (var i = 0; i < texts.size(); i++) {
            if (!mPhrases.hasKey(texts[i])) { mPhrases.put(texts[i], new Words(mArt.blue as Alphabet, texts[i])); }
        }
    }

    // Something M.U.M. says over the loudspeakers.
    function say(line as String) as Void {
        var at = mLines.indexOf(line);
        var last = mCaption;
        if (last != null && last != mCaptions[at]) { last.unbake(); }
        mCaption = mCaptions[at];
        mCaptionMs = CAPTION_MS;
        mSaid = at;
        mBaking = true;
    }

    function popup(text as String, x as Number, y as Number, clock as Number) as Void {
        if (mPopups == MAX_POPUPS) { dropPopup(); }
        var words = mPhrases[text];
        mPopupWords[mPopups] = words == null ? new Words(mArt.blue as Alphabet, text) : words;
        for (var i = 0; i < mPopups; i++) {
            // One on top of another can't be read, so the new one goes underneath.
            var risen = mPopupY[i] - (clock - mPopupBorn[i]) / 28;
            if ((risen - y).abs() < 20 && (mPopupX[i] - x).abs() < 110) { y = risen + 20; }
        }
        mPopupX[mPopups] = x;
        mPopupY[mPopups] = y;
        mPopupBorn[mPopups] = clock;
        mPopups++;
    }

    private function dropPopup() as Void {
        mPopups--;
        for (var i = 0; i < mPopups; i++) {
            mPopupWords[i] = mPopupWords[i + 1];
            mPopupX[i] = mPopupX[i + 1];
            mPopupY[i] = mPopupY[i + 1];
            mPopupBorn[i] = mPopupBorn[i + 1];
        }
    }

    function speaking(world as World) as Boolean {
        return mCaptionMs > 0 && mTitleMs >= START_TITLE_MS && world.state == PLAYING;
    }

    // One row of words at a time: a boss's name waits until M.U.M. has finished.
    private function naming(world as World) as Boolean {
        var boss = world.boss;
        return mNameMs > 0 && boss != null && boss.state <= BOSS_FIGHTS && !speaking(world);
    }

    // The highest row a popup can use without covering the words at the top.
    private function popupTop(world as World) as Number {
        if (speaking(world)) { return CAPTION_Y + (mCaption as Paragraph).height(); }
        return naming(world) ? NAME_Y + 24 : BAR_Y + 10;
    }

    function drawPopups(dc as Graphics.Dc, world as World, camX as Number, camY as Number, clock as Number) as Void {
        while (mPopups > 0 && clock - mPopupBorn[0] > POPUP_MS) { dropPopup(); }
        if (mPopups == 0) { return; }
        var top = popupTop(world);
        for (var i = 0; i < mPopups; i++) {
            var words = mPopupWords[i] as Words;
            var x = mPopupX[i] - camX - words.width / 2;
            var y = mPopupY[i] - camY - (clock - mPopupBorn[i]) / 28;
            if (y < top) {
                y = top;
                top += 20;
            }
            var radius = SCREEN_W / 2;
            var off = y + 10 - radius;
            var edge = off.abs() < radius ? radius + 8 - Math.sqrt(radius * radius - off * off).toNumber() : radius;
            if (x < edge) { x = edge; }
            if (x + words.width > SCREEN_W - edge) { x = SCREEN_W - edge - words.width; }
            words.draw(dc, x, y);
        }
    }

    function draw(dc as Graphics.Dc, world as World, ms as Number) as Void {
        var hero = world.hero;
        var by = world.multiplier();
        var status = world.score << 4 | by;
        if (status != mStatusShown) {
            mStatusShown = status;
            mStatusAt = 1 - mStatusAt;
            paintStatus(mStatus[mStatusAt].getDc(), world.score, by);
        }
        dc.drawBitmap((SCREEN_W - STATUS_W) / 2 + 25, 22, mArt.hearts[hero.hp]);
        dc.drawBitmap((SCREEN_W - STATUS_W) / 2, 22, mStatus[mStatusAt]);
        var gear = hero.ammo[hero.weapon] << 6 | hero.weapon << 3 | hero.lives;
        if (gear != mGearShown) {
            mGearShown = gear;
            mGearAt = 1 - mGearAt;
            paintGear(mGear[mGearAt].getDc(), hero);
        }
        dc.drawBitmap((SCREEN_W - GEAR_W) / 2, 418, mGear[mGearAt]);
        if (naming(world)) {
            mNameMs -= ms;
            if ((world.clock >> 8 & 3) != 0) { mBossName.centre(dc, NAME_Y); }
        }
        if (speaking(world)) {
            mCaptionMs -= ms;
            mSpeaker.centre(dc, SPEAKER_Y);
            (mCaption as Paragraph).draw(dc, CAPTION_Y, 99);
        }
        if (mBaking) { mBaking = mCaptions[mSaid].bakeMore() || mSaid + 1 < mCaptions.size() && mCaptions[mSaid + 1].bakeMore(); }
        mTitleMs += ms;
        if (mTitleMs < START_TITLE_MS) { stack(dc, mTitle, mTitleMs); }
        if (world.state == WON && world.stateMs > 900) { stack(dc, mWon, world.stateMs - 900); }
        if (world.state == LOST) { stack(dc, mLost, world.stateMs); }
        var boss = world.boss;
        if (boss != null && boss.fights()) {
            dc.setColor(0x071738, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(133, BAR_Y, 200, 7);
            dc.setColor(0x60D2FF, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(133, BAR_Y, 200 * boss.hp / boss.full, 7);
        }
    }

    private function stack(dc as Graphics.Dc, lines as Array<Words>, ms as Number) as Void {
        for (var i = 0; i < lines.size(); i++) { lines[i].drop(dc, TITLE_TOP + i * 52, ms - i * 260); }
    }

    private function paintStatus(dc as Graphics.Dc, score as Number, by as Number) as Void {
        dc.setColor(Graphics.COLOR_TRANSPARENT, Graphics.COLOR_TRANSPARENT);
        dc.clear();
        var blue = mArt.blue as Alphabet;
        blue.number(dc, score, by > 1 ? 98 : 112, 20, 5);
        if (by > 1) {
            new Words(mArt.white as Alphabet, "X" + by).draw(dc, 100, 20);
        }
    }

    private function paintGear(dc as Graphics.Dc, hero as Hero) as Void {
        dc.setColor(Graphics.COLOR_TRANSPARENT, Graphics.COLOR_TRANSPARENT);
        dc.clear();
        var blue = mArt.blue as Alphabet;
        if (hero.weapon == RIFLE) {
            var lives = new Words(blue, "DASH X" + hero.lives);
            lives.draw(dc, (GEAR_W - lives.width) / 2, 6);
            return;
        }
        var items = mArt.items;
        var frame = hero.weapon;
        dc.drawBitmap(32 + items.x[frame], 17 + items.y[frame], items.buffers[frame * items.ways]);
        blue.number(dc, hero.ammo[hero.weapon], 100, 6, 2);
    }
}
