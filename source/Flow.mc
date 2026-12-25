import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

const SCREEN_BOOT = 0;
const SCREEN_TITLE = 1;
const SCREEN_MENU = 2;
const SCREEN_STORY = 3;
const SCREEN_BRIEF = 4;
const SCREEN_PLAY = 5;
const SCREEN_TALLY = 6;
const SCREEN_ENTRY = 7;
const SCREEN_SCORES = 8;
const SCREEN_HELP = 9;

const BY_PLAYER = 0;
const BY_PILOT = 1;
const BY_TAPE = 2;

const TYPE_MS = 34;
const ATTRACT_MS = 24000;
const DEMO_MS = 60000;
const TITLE_Y = 48;
const TITLE_LINE = 51;
const SUBTITLE_Y = 366;
const FADE_MS = 260;
const POKE_AFTER_MS = 400;
const NO_LEVEL = -1;
const BRIEF_LEAST_MS = 1800;
const BRIEF_COPIES = 24;
const FLARE_MS = 220;
const SCOLD_MS = 1800;

// Which screen is up and what comes after it. World plays the levels.
class Flow {
    var sound as Sound = new Sound();
    var screen as Number = SCREEN_BOOT;
    var world as World?;
    var thumb as Thumb = new Thumb();
    private var mArt as Art = new Art();
    private var mMs as Number = 0;
    private var mStep as Number = 0;
    private var mPicture as WatchUi.BitmapResource?;
    private var mDim as Boolean = false;

    private var mHead as Array<Words> = [];
    private var mMasthead as Array<Words> = [];
    private var mSubtitle as Words?;
    private var mText as Paragraph?;
    private var mHint as Words?;
    private var mChoices as Array<Words> = [];
    private var mChoicesLit as Array<Words> = [];
    private var mChoiceIds as Array<Number or Symbol> = [];
    private var mChoiceIcons as Array<Number> = [];
    private var mChoice as Number = 0;

    private var mPages as Array<Array> = [];
    private var mPage as Number = 0;
    private var mAfterStory as Symbol = :showTitle;

    private var mLevel as Level?;
    private var mPlaying as Number = 0;
    private var mBy as Number = BY_PLAYER;
    private var mDemo as Number = FIRST_LEVEL;
    private var mWholeDemo as Boolean = false;

    // Whether the last key went down where BACK quits. It comes up a few frames later, when the screen may have changed.
    var leaving as Boolean = false;

    private var mPilot as Pilot = new Pilot();
    private var mCoach as Coach?;
    private var mAfterHelp as Number = NO_LEVEL;
    private var mTape as Tape?;
    var paused as Boolean = false;
    private var mBits as Number = 0;
    private var mTouch as Number = 0;
    private var mZone as Number = NO_ZONE;
    private var mPoking as Boolean = false;
    private var mListTop as Number = 0;
    private var mFlare as Number = NO_ZONE;
    private var mFlareMs as Number = 0;
    private var mMarks as Array<Graphics.BufferedBitmap> = [];
    private const mMarkX = [165, 26, 340];
    private const mMarkY = [450, 341, 341];
    private var mScold as Words?;
    private var mScoldMs as Number = 0;
    private var mFast as Boolean = false;
    private var mCarry as Array<Number> = [];
    private var mReminders as Array<Words> = [];
    private var mReminding as Boolean = false;

    private var mRows as Array<Array<Words>> = [];
    private var mRating as Number = 0;
    private var mReview as Paragraph?;
    private var mInitials as Array<Number> = [0, 0, 0];
    private var mLetter as Number = 0;
    private var mTotal as Number = 0;

    function initialize() {
        var music = Application.Storage.getValue("music") as Boolean?;
        if (!TIGHT && music != null) { sound.musicOn = music; }
    }

    private function big(text as String) as Words {
        return new Words(mArt.big as Alphabet, text);
    }

    private function blue(text as String) as Words {
        return new Words(mArt.blue as Alphabet, text);
    }

    private function white(text as String) as Words {
        return new Words(mArt.white as Alphabet, text);
    }

    private function enter(which as Number, picture as ResourceId?, dim as Boolean) as Void {
        screen = which;
        mMs = 0;
        mStep = 0;
        mDim = dim;
        mHead = [];
        mText = null;
        mHint = null;
        mCoach = null;
        mChoices = [];
        mChoicesLit = [];
        mChoiceIds = [];
        mChoiceIcons = [];
        mChoice = 0;
        if (picture != null) {
            mLevel = null;
            mArt.dismissAll();
        }
        mPicture = picture == null ? null : Application.loadResource(picture) as WatchUi.BitmapResource;
    }

    private function choices(entries as Array<Array>) as Void {
        mChoices = [];
        mChoicesLit = [];
        mChoiceIds = [];
        mChoiceIcons = [];
        mChoice = 0;
        for (var i = 0; i < entries.size(); i++) {
            mChoices.add(white(entries[i][0] as String));
            mChoicesLit.add(blue(entries[i][0] as String));
            mChoiceIds.add(entries[i][1] as Number or Symbol);
            if (entries[i].size() > 2) { mChoiceIcons.add(entries[i][2] as Number); }
        }
    }

    // The finger landed, lifted or slid to another zone.
    function touched() as Void {
        var landed = thumb.zone != mZone && thumb.zone != NO_ZONE;
        var lifted = mZone != NO_ZONE && thumb.zone == NO_ZONE;
        mZone = thumb.zone;
        var now = world;
        if (landed || lifted) { thumb.onFoe = landed && now != null && now.foes.under(thumb.x + now.camX, thumb.y + now.camY); }
        mTouch = thumb.job() == ZONE_SHOOTS ? HELD_FIRE : 0;
        if (lifted && screen == SCREEN_ENTRY) { askName(); }
        if (screen != SCREEN_PLAY || paused) {
            if (landed) { mPoking = true; }
            else if (lifted && mPoking) { poke(); }
        }
        if (lifted) { mPoking = false; }
        if (!landed || screen != SCREEN_PLAY || paused || now == null) { return; }
        if (mBy == BY_PILOT) { showTitle(); }
        if (mBy != BY_PLAYER) { return; }
        mFlareMs = FLARE_MS;
        var job = thumb.job();
        mFlare = job;
        if (job == ZONE_DODGES) { mBits |= mPilot.dodge(now); }
        else { mBits = mBits & ~TOWARD | (job == ZONE_SHOOTS ? TAP_FIRE : TAP_BOMB) | pointed(now); }
        var hint = now.cue;
        if (hint != null) { hint.did(job); }
    }

    // A tap anywhere but in play. It only counts when the finger landed there too, and not at once, because someone
    // still shooting when a mission ends would skip what comes next.
    private function poke() as Void {
        if (mReminding) {
            mReminding = false;
        } else if (!paused && mMs < POKE_AFTER_MS) {
            return;
        } else if (screen == SCREEN_TITLE || screen == SCREEN_STORY || screen == SCREEN_SCORES || screen == SCREEN_TALLY) {
            select();
        } else if (paused || screen == SCREEN_MENU) {
            var row = thumb.y < mListTop ? -1 : (thumb.y - mListTop) / CELL_PX;
            if (row < 0 || row >= mChoiceIds.size()) { return; }
            mChoice = row;
            sound.play(SOUND_SELECT);
            choose(mChoiceIds[row]);
        }
    }

    private function pointed(now as World) as Number {
        var hero = now.hero;
        return thumb.way((hero.x >> 4) - now.camX, (hero.y >> 4) - now.camY - GUN_HEIGHT, hero.facing);
    }

    // Every move of a sliding finger costs the watch time, so the frames stretch until it stops.
    function slid() as Void {
        if (screen == SCREEN_PLAY && mBy == BY_PLAYER) { mScoldMs = SCOLD_MS; }
    }

    // A ring where the last shot was aimed, over faint marks for the parts of the edge that don't shoot.
    private function edge(dc as Graphics.Dc, ms as Number) as Void {
        for (var i = 0; i < mMarks.size(); i++) { dc.drawBitmap(mMarkX[i] * PX_MUL >> PX_SHIFT, mMarkY[i] * PX_MUL >> PX_SHIFT, mMarks[i]); }
        if (mFlareMs > 0) {
            mFlareMs -= ms;
            if (mFlare == ZONE_SHOOTS) {
                dc.setColor(0xFFE8A0, Graphics.COLOR_TRANSPARENT);
                dc.setPenWidth(px(4));
                dc.drawCircle(px(thumb.x), px(thumb.y), px(14 + mFlareMs / 16));
                dc.setPenWidth(1);
            } else {
                arc(dc, mFlare == ZONE_DODGES ? 270 : thumb.x < SCREEN_W / 2 ? 225 : 315, mFlare == ZONE_THROWS ? 0xFF9A20 : 0x4AA8FF, px(14));
            }
        }
        if (mScoldMs > 0) {
            mScoldMs -= ms;
            (mScold as Words).centre(dc, 356);
        }
    }

    // The marks never change, and a picture of an arc costs the GPU and the app less than half of what the arc does.
    private function drawMarks() as Void {
        var degrees = [270, 225, 315];
        var colours = [0x1B4A8C, 0x7A4A10, 0x7A4A10];
        var wide = [136, 100, 100];
        var tall = [16, 100, 100];
        for (var i = 0; i < 3; i++) {
            var mark = Graphics.createBufferedBitmap({:width => px(wide[i]), :height => px(tall[i]), :palette => [Graphics.COLOR_TRANSPARENT, colours[i]]}).get() as Graphics.BufferedBitmap;
            var dc = mark.getDc();
            dc.setColor(colours[i], Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(px(5));
            dc.drawArc(SCREEN_PX / 2 - px(mMarkX[i]), SCREEN_PX / 2 - px(mMarkY[i]), SCREEN_PX / 2 - px(3), Graphics.ARC_COUNTER_CLOCKWISE, degrees[i] - 16, degrees[i] + 16);
            mMarks.add(mark);
        }
    }

    private function arc(dc as Graphics.Dc, degrees as Number, colour as Number, wide as Number) as Void {
        dc.setColor(colour, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(wide);
        dc.drawArc(SCREEN_PX / 2, SCREEN_PX / 2, SCREEN_PX / 2 - wide / 2, Graphics.ARC_COUNTER_CLOCKWISE, degrees - 16, degrees + 16);
        dc.setPenWidth(1);
    }

    function press(key as WatchUi.Key) as Boolean {
        leaving = screen == SCREEN_TITLE || screen == SCREEN_BOOT;
        if (screen == SCREEN_PLAY && !paused) {
            playKey(key);
            return true;
        }
        if (screen == SCREEN_HELP) {
            if (key == WatchUi.KEY_ESC) { leaveHelp(); } else { ask(key); }
            return true;
        }
        if (mReminding) { mReminding = false; }
        else if (key == WatchUi.KEY_ENTER) { select(); }
        else if (key == WatchUi.KEY_UP) { step(-1); }
        else if (key == WatchUi.KEY_DOWN) { step(1); }
        else if (key == WatchUi.KEY_ESC) { back(); }
        return true;
    }

    private function playKey(key as WatchUi.Key) as Void {
        if (mBy == BY_PILOT) {
            showTitle();
        } else if (mBy == BY_TAPE) {
            if (key == WatchUi.KEY_ENTER) { mFast = !mFast; }
            else if (key == WatchUi.KEY_ESC) { showReplays(); }
        } else if (key == WatchUi.KEY_ESC) {
            pause();
        } else {
            ask(key);
        }
    }

    private function ask(key as WatchUi.Key) as Void {
        if (key == WatchUi.KEY_UP) { mBits |= TAP_FIRE | HELD_FIRE; }
        else if (key == WatchUi.KEY_DOWN) { mBits |= TAP_BOMB; }
        else if (key == WatchUi.KEY_ENTER) { mBits |= TAP_SWAP; }
    }

    function release(key as WatchUi.Key) as Void {
        // Held past the point where the watch would open a menu, UP comes up as MENU.
        if (key == WatchUi.KEY_UP || key == WatchUi.KEY_MENU) { mBits &= ~HELD_FIRE; }
    }

    private function pause() as Void {
        paused = true;
        mBits = 0;
        mHead = [big("PAUSED")];
        choices([["RESUME", :resume, ICON_RESUME], ["START AGAIN", :again, ICON_AGAIN], ["CONTROLS", :controls, ICON_PAD], ["GIVE UP", :quit, ICON_FLAG]]);
    }

    private function step(by as Number) as Void {
        if (screen == SCREEN_ENTRY) {
            mInitials[mLetter] = (mInitials[mLetter] + by + 26) % 26;
            return;
        }
        if (screen == SCREEN_TITLE) {
            // DOWN runs the demo at once, UP picks the level it shows.
            if (by < 0) { mDemo = levelAfter(mDemo); } else { startDemo(true); }
            return;
        }
        var n = mChoices.size();
        if (n == 0) { return; }
        mChoice = (mChoice + by + n) % n;
        sound.play(SOUND_SELECT);
    }

    private function back() as Void {
        if (paused) { unpause(); }
        else if (screen == SCREEN_STORY) { method(mAfterStory).invoke(); }
        else if (screen == SCREEN_MENU && mHead.size() > 0) { showMenu(); }
        else if (screen == SCREEN_MENU) { showTitle(); }
        else if (screen == SCREEN_SCORES) { showMenu(); }
        else if (screen == SCREEN_TALLY) { showEntry(); }
        else if (screen == SCREEN_ENTRY && mLetter > 0) { mLetter--; }
        else if (screen == SCREEN_ENTRY) { signInitials(); }
    }

    private function select() as Void {
        if (screen == SCREEN_TITLE) { showMenu(); }
        else if (screen == SCREEN_STORY) { turnPage(); }
        else if (screen == SCREEN_SCORES) { showMenu(); }
        else if (screen == SCREEN_TALLY && mMs > 600) { afterTally(); }
        else if (screen == SCREEN_ENTRY) { nextLetter(); }
        else if (mChoiceIds.size() > 0) { choose(mChoiceIds[mChoice]); }
    }

    private function choose(id as Number or Symbol) as Void {
        if (id == :play) { tellStory(); }
        else if (id == :missions) { showMissions(); }
        else if (id == :replays) { showReplays(); }
        else if (id == :scores) { showScores(-1); }
        else if (id == :help) { mReminding = true; }
        else if (id == :music) { switchMusic(); }
        else if (id == :menu || id == :quit) { showMenu(); }
        else if (id == :resume) { unpause(); }
        else if (id == :controls) { mReminding = true; }
        else if (id == :again) { startLevel(mPlaying, BY_PLAYER); }
        else if (id == :exit) { System.exit(); }
        else if (id instanceof Number) {
            if (id >= 100) { startReplay(id - 100); } else { startGame(id); }
        }
    }

    function showTitle() as Void {
        closeWorld();
        enter(SCREEN_TITLE, Rez.Drawables.Title, false);
        mHead = masthead();
        mSubtitle = subtitle();
        mHint = blue("TAP TO START");
        sound.music(MUSIC_TITLE);
    }

    function showMenu() as Void {
        closeWorld();
        enter(SCREEN_MENU, Rez.Drawables.Title, true);
        mMasthead = masthead();
        offer();
        sound.music(MUSIC_TITLE);
    }

    (:tight)
    private function offer() as Void {
        choices([["PLAY", :play], ["REPLAY", :replays], ["HIGH SCORES", :scores], ["HOW TO PLAY", :help], [sound.musicOn ? "BEEPS: ON" : "BEEPS: OFF", :music], ["QUIT", :exit]]);
    }

    (:roomy)
    private function offer() as Void {
        choices([["PLAY", :play], ["MISSIONS", :missions], ["REPLAYS", :replays], ["HIGH SCORES", :scores], ["HOW TO PLAY", :help],
            [sound.musicOn ? "MUSIC: ON" : "MUSIC: OFF", :music], ["QUIT", :exit]]);
    }

    private function switchMusic() as Void {
        sound.toggleMusic();
        if (!TIGHT) { Application.Storage.setValue("music", sound.musicOn); }
        var at = mChoice;
        var says = (TIGHT ? "BEEPS: " : "MUSIC: ") + (sound.musicOn ? "ON" : "OFF");
        mChoices[at] = white(says);
        mChoicesLit[at] = blue(says);
    }

    private function showMissions() as Void {
        var names = ["PIER PRESSURE", "TRACK & TRACE", "TEMPLE RUNTIME", "ELEVATOR PITCH", "HEAD IN THE CLOUD"];
        var entries = [] as Array<Array>;
        for (var i = 0; i < LEVELS; i++) {
            if (i <= Scores.unlocked()) { entries.add([names[i], i]); }
        }
        if (entries.size() < LEVELS) { entries.add(["? ? ?", :missions]); }
        entries.add(["BACK", :menu]);
        choices(entries);
        mHead = [blue("CHOOSE A MISSION")];
    }

    function showReplays() as Void {
        if (screen != SCREEN_MENU) { showMenu(); }
        var names = ["PIER", "TRAIN", "TEMPLE", "TOWER", "CLOUD"];
        var entries = [] as Array<Array>;
        for (var i = 0; i < LEVELS; i++) {
            var head = Tape.saved(i);
            if (head != null) { entries.add([names[i] + "  " + head[2], 100 + i]); }
        }
        mHead = [blue(entries.size() == 0 ? "NOTHING ON TAPE YET" : "ROLL THE TAPE")];
        entries.add(["BACK", :menu]);
        choices(entries);
    }

    // With a level, that level starts when the lesson is over.
    private function showHelp(then as Number) as Void {
        mAfterHelp = then;
        enter(SCREEN_HELP, null, false);
        mBits = 0;
        mCoach = new Coach(mArt, sound);
        sound.music(-1);
    }

    private function leaveHelp() as Void {
        Scores.teach();
        if (mAfterHelp == NO_LEVEL) { showMenu(); } else { startGame(mAfterHelp); }
    }

    private function showStory(pages as Array<Array>, then as Symbol) as Void {
        closeWorld();
        mPages = pages;
        mPage = -1;
        mAfterStory = then;
        screen = SCREEN_STORY;
        sound.music(MUSIC_STORY);
        turnPage();
    }

    private function turnPage() as Void {
        var text = mText;
        // The first press finishes the typing, the second turns the page.
        if (mPage >= 0 && text != null && mMs / TYPE_MS < text.letters) {
            mMs = text.letters * TYPE_MS;
            return;
        }
        mPage++;
        if (mPage >= mPages.size()) {
            method(mAfterStory).invoke();
            return;
        }
        enter(SCREEN_STORY, mPages[mPage][0] as ResourceId, false);
        mText = new Paragraph(mArt.white as Alphabet, mPages[mPage][1] as String, 25, 3);
    }

    // The pictures aren't made for this watch.
    (:tight)
    private function tellStory() as Void {
        startFirst();
    }

    (:roomy)
    private function tellStory() as Void {
        showStory([
            [Rez.Drawables.Story1, "DAY OFF. ONE PARCEL DUE. SGT. DASH FLINT WAITS."],
            [Rez.Drawables.Story2, "'SORRY WE MISSED YOU.' DASH WAS RIGHT THERE."],
            [Rez.Drawables.Story3, "M.U.M. RUNS IT ALL NOW. PEOPLE SLOW HER DOWN."],
            [Rez.Drawables.Story4, "SO DASH WENT TO COLLECT IT IN PERSON."]], :startFirst);
    }

    function startFirst() as Void {
        startGame(FIRST_LEVEL);
    }

    private function startGame(level as Number) as Void {
        mCarry = [HERO_HP, HERO_LIVES, RIFLE, 0, 0, 0, 0, 0, 0];
        startLevel(level, BY_PLAYER);
    }

    private function startDemo(whole as Boolean) as Void {
        mWholeDemo = whole;
        mPilot = new Pilot();
        mTape = null;
        startLevel(mDemo, BY_PILOT);
        mDemo = levelAfter(mDemo);
    }

    private function levelAfter(level as Number) as Number {
        return TIGHT ? FIRST_LEVEL : (level + 1) % LEVELS;
    }

    private function startReplay(level as Number) as Void {
        mTape = Tape.open(level);
        if (mTape == null) { return; }
        startLevel(level, BY_TAPE);
    }

    private function closeWorld() as Void {
        var old = world;
        if (old != null) { old.close(); }
        world = null;
        paused = false;
    }

    // The mission card. The level loads behind it, a step a frame.
    private function startLevel(level as Number, by as Number) as Void {
        closeWorld();
        enter(SCREEN_BRIEF, null, false);
        mPlaying = level;
        mBy = by;
        mBits = 0;
        mPilot = new Pilot();
        mFast = false;
        sound.music(-1);
        sound.play(SOUND_START);
        var kept = mLevel;
        if (kept != null && kept.number != level) { mLevel = null; }
    }

    private function brief(dc as Graphics.Dc) as Void {
        dc.setColor(0x030C22, 0x030C22);
        dc.clear();
        dc.setColor(0x092454, Graphics.COLOR_TRANSPARENT);
        for (var y = 90; y < 390; y += 12) { dc.fillRectangle(0, px(y), SCREEN_PX, TIGHT ? 1 : 2); }
        var level = mLevel;
        if (level == null) {
            level = new Level(mArt, mPlaying);
            mLevel = level;
            mStep = 0;
            mArt.dismiss(level.cast, level.lead > 0);
        } else if (mHead.size() == 0) {
            if (level.loaded()) { mStep = Level.STEPS - Level.STEPS_AGAIN; }
            mArt.dim(level.due(0, CAST_AHEAD));
            mHead = [blue("MISSION " + (mPlaying + 1 - (TIGHT ? FIRST_LEVEL : 0)))];
            for (var i = 0; i < level.title.size(); i++) { mHead.add(big(level.title[i])); }
            mHint = white(level.tip);
        } else if (mStep < Level.STEPS) {
            level.load(mStep);
            mStep++;
        } else if (mArt.hire(level.cast, level.lead > 0)) {
            // One of them a frame.
        } else if (mArt.light(level.due(0, CAST_AHEAD), BRIEF_COPIES)) {
            // Their pictures are all decoded by now.
        } else if (mMs > BRIEF_LEAST_MS) {
            begin(level);
            return;
        }
        if (mHead.size() > 0) {
            mHead[0].centre(dc, 112);
            for (var i = 1; i < mHead.size(); i++) { mHead[i].drop(dc, 100 + i * 52, mMs - i * 160); }
            (mHint as Words).centre(dc, 288);
        }
        conveyor(dc, 340, mStep * 1000 / Level.STEPS);
    }

    // A parcel on a belt says how far the loading has got.
    private function conveyor(dc as Graphics.Dc, y as Number, done as Number) as Void {
        dc.setColor(0x103575, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(px(103), px(y + 16), px(260), px(7));
        dc.setColor(0x268CFF, Graphics.COLOR_TRANSPARENT);
        for (var x = 0; x < 260; x += 20) { dc.fillRectangle(px(103 + (x + mMs / 12) % 260), px(y + 17), px(5), px(5)); }
        if (done > 1000) { done = 1000; }
        var x = 108 + 216 * done / 1000;
        dc.setColor(0xF4C888, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon([[px(x), px(y - 4)], [px(x + 9), px(y - 13)], [px(x + 39), px(y - 13)], [px(x + 30), px(y - 4)]]);
        dc.setColor(0x8E582A, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon([[px(x + 30), px(y - 4)], [px(x + 39), px(y - 13)], [px(x + 39), px(y + 7)], [px(x + 30), px(y + 16)]]);
        dc.setColor(0xD6924E, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(px(x), px(y - 4), px(30), px(20));
        dc.setColor(0x0064FF, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon([[px(x + 11), px(y - 4)], [px(x + 20), px(y - 13)], [px(x + 27), px(y - 13)], [px(x + 18), px(y - 4)]]);
        dc.fillRectangle(px(x + 11), px(y - 4), px(7), px(6));
        dc.setColor(0xF4FCFF, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(px(x + 17), px(y + 5), px(10), px(8));
        dc.setColor(0x030C22, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(px(x + 19), px(y + 7), px(6), 1);
        dc.fillRectangle(px(x + 19), px(y + 10), px(4), 1);
    }

    private function begin(level as Level) as Void {
        var tape = mTape;
        var seed = System.getTimer() & 0xFFFF;
        var kit = mBy == BY_PLAYER ? mCarry : [HERO_HP, HERO_LIVES, RIFLE, 0, 0, 24, 16, 90, 10];
        if (mBy == BY_TAPE && tape != null) {
            seed = tape.seed;
            kit = tape.before;
            tape.rewind();
        }
        var next = new World(mArt, sound, level, seed);
        next.hero.hp = kit[0];
        next.hero.lives = kit[1];
        next.hero.weapon = kit[2];
        next.score = kit[3];
        for (var i = 0; i < WEAPONS; i++) { next.hero.ammo[i] = kit[4 + i]; }
        if (mBy == BY_PLAYER) { mTape = new Tape(mPlaying, seed, kit); }
        if (mBy == BY_PLAYER && mPlaying == FIRST_LEVEL) { next.cue = new Cue(mArt); }
        world = next;
        if (mMarks.size() == 0) { drawMarks(); }
        mScold = blue("TAP, DON'T SLIDE").bake();
        screen = SCREEN_PLAY;
        mMs = 0;
        mHint = blue(mBy == BY_PILOT ? "DEMO  PRESS START" : "REPLAY").bake();
    }

    private function unpause() as Void {
        paused = false;
        mHead = [];
    }

    private function playOn(dc as Graphics.Dc, ms as Number) as Void {
        var now = world as World;
        if (paused) {
            dc.setColor(0x030C22, 0x030C22);
            dc.clear();
            if (mReminding) {
                remind(dc);
                return;
            }
            mHead[0].centre(dc, 90);
            iconList(dc, 5);
            return;
        }
        var tape = mTape;
        if (mBy == BY_TAPE && tape != null) {
            for (var skip = mFast ? 3 : 0; skip > 0 && tape.next(); skip--) { now.step(tape.ms, tape.bits); }
            if (!tape.next() || now.state != PLAYING && now.stateMs > 4200) {
                showReplays();
                return;
            }
            now.frame(dc, tape.ms, tape.bits);
            if ((mMs >> 9 & 1) == 0 || mFast) { (mHint as Words).centre(dc, 384); }
            return;
        }
        if (mTouch != 0) { mTouch = HELD_FIRE | pointed(now); }
        var bits = mBy == BY_PILOT ? mPilot.think(now, ms)
            : mPilot.guide(now, ms, mZone != NO_ZONE && thumb.job() == ZONE_DODGES) | ((mBits & TOWARD) == 0 ? mBits | mTouch : mBits | mTouch & ~TOWARD);
        if (mBy == BY_PLAYER && (bits & TOWARD) == 0 && (bits & (TAP_FIRE | HELD_FIRE)) != 0) { bits |= Aim.bits(now.hero.facing < 0 ? 180 : 0); }
        mBits &= HELD_FIRE;
        if (mBy == BY_PLAYER && tape != null) { tape.record(ms, bits); }
        now.frame(dc, ms, bits);
        if (mBy == BY_PLAYER) { edge(dc, ms); }
        if (mBy == BY_PILOT) {
            if ((mMs >> 9 & 1) == 0) { (mHint as Words).centre(dc, 384); }
            if (now.state != PLAYING && now.stateMs > 4200 || !mWholeDemo && mMs > DEMO_MS) { showTitle(); }
            return;
        }
        if (now.state != PLAYING && now.stateMs > 4200) { finish(now); }
    }

    // What each button and each part of the screen does, where it is on the watch.
    private function remind(dc as Graphics.Dc) as Void {
        if (mReminders.size() == 0) {
            var words = ["DASH RUNS.", "TAP WHERE YOU", "WANT TO SHOOT", "DODGE", "SWAP", "PAUSE"];
            for (var i = 0; i < words.size(); i++) { mReminders.add(i < 3 ? white(words[i]) : blue(words[i])); }
        }
        Marks.button(dc, EDGE_START, 0xF4FCFF, px(10));
        Marks.button(dc, EDGE_BACK, 0xF4FCFF, px(10));
        for (var i = 0; i < 3; i++) { mReminders[i].centre(dc, 186 + i * 32); }
        mReminders[3].centre(dc, 424);
        mReminders[4].draw(dc, px(368) - mReminders[4].width, px(128));
        mReminders[5].draw(dc, px(372) - mReminders[5].width, px(306));
        icon(dc, ICON_SWAP, false, 392, 138);
        icon(dc, ICON_PAUSE, false, 396, 316);
        icon(dc, ICON_GUN, true, 233, 40);
        icon(dc, ICON_GUN, true, 98, 98);
        icon(dc, ICON_GUN, true, 330, 66);
        icon(dc, ICON_GUN, true, 36, 233);
        icon(dc, ICON_GUN, true, 430, 233);
        icon(dc, ICON_GRENADE, true, 104, 362);
        icon(dc, ICON_GRENADE, true, 346, 380);
        dash(dc, POSE_DUCK, 233, 412);
    }

    private function icon(dc as Graphics.Dc, which as Number, lit as Boolean, x as Number, y as Number) as Void {
        mArt.icon(dc, lit ? which : which + ICONS, px(x), px(y));
    }

    // Dash, standing at x, y.
    private function dash(dc as Graphics.Dc, pose as Number, x as Number, y as Number) as Void {
        mArt.hero.stamp(dc, px(x), px(y), pose, LIT_NONE);
        if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
    }

    private const REVIEWS = ["", "DRIVER WAS RUDE. 1 STAR.", "PARCEL DENTED. SO AM I.", "ARRIVED. SOME FIRE.", "PROMPT. LOUD. THOROUGH.", "ARRIVED EARLY. ON FIRE."];

    // The level is over, one way or the other: save the tape, then count up or give up.
    private function finish(now as World) as Void {
        var hero = now.hero;
        var won = now.state == WON;
        var time = now.clock / 1000;
        var quick = won && time < 240 ? (240 - time) * 25 : 0;
        var clean = won && hero.hits == 0 ? 10000 : 0;
        var health = won ? hero.hp * 200 : 0;
        mTotal = now.score + quick + clean + health;
        var tape = mTape;
        if (tape != null) { tape.save(now.score); }
        mCarry = [hero.hp > 3 ? hero.hp : 4, hero.lives, hero.weapon, mTotal].addAll(hero.ammo);
        if (!won) {
            closeWorld();
            mPlaying = -1;
            giveUp();
            return;
        }
        Scores.unlock(mPlaying + 1);
        mRating = 5 - (hero.hits > 9 ? 3 : hero.hits > 4 ? 2 : hero.hits > 1 ? 1 : 0) - (HERO_LIVES - hero.lives > 1 ? 1 : 0);
        if (now.interns > 0 && now.freed == now.interns && mRating < 5) { mRating++; }
        if (mRating < 1) { mRating = 1; }
        mRows = [
            [white("TIME"), blue("+" + quick)],
            [white("HEALTH"), blue("+" + health)],
            [white("INTERNS"), blue(now.freed + "/" + now.interns)],
            [white("BEST CHAIN"), blue("X" + now.bestCombo)],
            [white(clean > 0 ? "UNHURT" : "TOTAL"), blue(clean > 0 ? "+" + clean : mTotal.toString())]];
        closeWorld();
        enter(SCREEN_TALLY, null, false);
        mHead = [blue("CUSTOMER REVIEW")];
        mReview = new Paragraph(mArt.white as Alphabet, REVIEWS[mRating], 24, 3);
        sound.music(MUSIC_SCORES);
    }

    (:tight)
    private function giveUp() as Void {
        showEntry();
    }

    (:roomy)
    private function giveUp() as Void {
        showStory([[Rez.Drawables.Gameover, "NOT DELIVERED. A CARD HAS BEEN LEFT."]], :showEntry);
    }

    private function tally(dc as Graphics.Dc) as Void {
        dc.setColor(0x030C22, 0x030C22);
        dc.clear();
        mHead[0].centre(dc, 58);
        var stars = mArt.items;
        for (var i = 0; i < 5; i++) {
            var age = mMs - 500 - i * 260;
            var x = 133 + i * 50;
            if (i < mRating && age > 0) {
                var bump = age < 160 ? (160 - age) / 6 : 0;
                stars.stamp(dc, px(x), px(112 - bump), ITEM_STAR, age < 120 ? LIT_WHITE : LIT_NONE);
                if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
            } else {
                dc.setColor(0x164083, Graphics.COLOR_TRANSPARENT);
                dc.fillCircle(px(x), px(112), px(5));
            }
        }
        (mReview as Paragraph).draw(dc, 140, (mMs - 1900) / TYPE_MS);
        for (var i = 0; i < mRows.size() && mMs > 2400 + i * 220; i++) {
            var y = 204 + i * 29;
            var inset = i < 4 ? 78 : 96;
            mRows[i][0].draw(dc, px(inset), px(y));
            mRows[i][1].draw(dc, SCREEN_PX - px(inset) - mRows[i][1].width, px(y));
        }
        if (mMs > 4000 && (mMs >> 9 & 1) == 0) { blue("TAP TO GO ON").centre(dc, 372); }
    }

    (:tight)
    private function afterTally() as Void {
        showEntry();
    }

    (:roomy)
    private function afterTally() as Void {
        if (mPlaying + 1 < LEVELS) {
            startLevel(mPlaying + 1, BY_PLAYER);
            return;
        }
        showStory([
            [Rez.Drawables.Ending1, "M.U.M. WAS TURNED OFF. NOBODY ASKED TWICE."],
            [Rez.Drawables.Ending2, "INSIDE THE BOX: A BOX. INSIDE THAT: A DUCK. BEST DAY EVER."]], :showEntry);
    }

    function showEntry() as Void {
        if (Scores.place(mTotal) == SCORE_ROWS) {
            showScores(-1);
            return;
        }
        enter(SCREEN_ENTRY, null, false);
        mInitials = [3, 5, 0];
        mLetter = 0;
        mHead = [blue("SIGN HERE"), white("UP, DOWN, START"), blue(mTotal.toString()), white("TAP TO TYPE")];
        sound.music(MUSIC_SCORES);
        askName();
    }

    // The watch's own keyboard goes on top. BACK there leaves the three initials to set with the buttons.
    private function askName() as Void {
        WatchUi.pushView(new WatchUi.TextPicker(Scores.signer()), new Signature(self), WatchUi.SLIDE_UP);
    }

    function signed(typed as String) as Void {
        var name = Scores.spell(typed);
        if (name.length() == 0) { return; }
        Scores.remember(name);
        sign(name);
    }

    private function sign(name as String) as Void {
        var row = Scores.place(mTotal);
        Scores.insert(name, mTotal);
        showScores(row);
    }

    private function nextLetter() as Void {
        mLetter++;
        if (mLetter < 3) { return; }
        signInitials();
    }

    private function signInitials() as Void {
        var letters = CHARACTERS.toCharArray();
        sign(letters[mInitials[0]].toString() + letters[mInitials[1]] + letters[mInitials[2]]);
    }

    private function entry(dc as Graphics.Dc) as Void {
        dc.setColor(0x030C22, 0x030C22);
        dc.clear();
        mHead[0].centre(dc, 90);
        mHead[2].centre(dc, 126);
        var alphabet = mArt.big as Alphabet;
        for (var i = 0; i < 3; i++) {
            var x = 143 + i * 66;
            if (i != mLetter || (mMs >> 8 & 1) == 0) { alphabet.sprites.stamp(dc, px(x + 7), px(196), mInitials[i], LIT_NONE); }
            if (TIGHT) { dc.setClip(0, 0, SCREEN_PX, SCREEN_PX); }
            dc.setColor(i == mLetter ? 0xFFBC48 : 0x225398, Graphics.COLOR_TRANSPARENT);
            dc.fillRectangle(px(x), px(250), px(50), px(5));
        }
        mHead[1].centre(dc, 300);
        mHead[3].centre(dc, 336);
    }

    private function showScores(mine as Number) as Void {
        enter(SCREEN_SCORES, Rez.Drawables.Title, true);
        mChoice = mine;
        mHead = [blue("MOST FEARED CUSTOMERS")];
        var table = Scores.table();
        mRows = [];
        for (var i = 0; i < table.size(); i++) {
            var row = table[i];
            mRows.add(i == mine ? [blue((i + 1) + " " + row[0]), blue("" + row[1])] : [white((i + 1) + " " + row[0]), white("" + row[1])]);
        }
        sound.music(MUSIC_SCORES);
    }

    function frame(dc as Graphics.Dc, ms as Number) as Void {
        mMs += ms;
        sound.tick(ms);
        if (dc has :setAntiAlias) { dc.setAntiAlias(false); }
        if (screen == SCREEN_PLAY) {
            playOn(dc, ms);
        } else if (screen == SCREEN_BOOT) {
            boot(dc);
        } else if (screen == SCREEN_BRIEF) {
            brief(dc);
        } else if (screen == SCREEN_TALLY) {
            tally(dc);
        } else if (screen == SCREEN_ENTRY) {
            entry(dc);
        } else if (screen == SCREEN_HELP) {
            (mCoach as Coach).frame(dc, ms, mBits | mTouch);
            mBits &= HELD_FIRE;
            if (mAfterHelp != NO_LEVEL && (mCoach as Coach).taught()) { leaveHelp(); }
        } else {
            page(dc);
        }
        sound.flush();
        if (mMs < FADE_MS && screen != SCREEN_BRIEF) {
            dc.setFill(Graphics.createColor(255 - 255 * mMs / FADE_MS, 0, 0, 0));
            dc.fillRectangle(0, 0, SCREEN_PX, SCREEN_PX);
        }
    }

    private function masthead() as Array<Words> {
        return [big("SORRY WE"), big("MISSED YOU")];
    }

    private function subtitle() as Words {
        return white("HE WAS IN ALL DAY");
    }

    private function stack(dc as Graphics.Dc, lines as Array<Words>) as Void {
        for (var i = 0; i < lines.size(); i++) { lines[i].centre(dc, TITLE_Y + i * TITLE_LINE); }
    }

    private function boot(dc as Graphics.Dc) as Void {
        if (mPicture == null) { mPicture = Application.loadResource(Rez.Drawables.Title) as WatchUi.BitmapResource; }
        dc.drawBitmap(0, 0, mPicture as WatchUi.BitmapResource);
        if (mStep > 0) {
            stack(dc, masthead());
            subtitle().centre(dc, SUBTITLE_Y);
        }
        dc.setColor(0x030C22, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(px(100), px(316), px(266), px(46));
        conveyor(dc, 330, mStep * 1000 / Art.STEPS);
        if (mStep < Art.STEPS) {
            mArt.load(mStep);
            mStep++;
        } else {
            showTitle();
            mMs = FADE_MS;
        }
    }

    private function page(dc as Graphics.Dc) as Void {
        dc.drawBitmap(0, 0, mPicture as WatchUi.BitmapResource);
        if (mReminding) {
            dc.setColor(0x030C22, 0x030C22);
            dc.clear();
            remind(dc);
            return;
        }
        if (mDim) {
            dc.setFill(0xC0031030);
            dc.fillRectangle(0, 0, SCREEN_PX, SCREEN_PX);
        }
        if (screen == SCREEN_TITLE) {
            mHead[0].drop(dc, TITLE_Y, mMs);
            mHead[1].drop(dc, TITLE_Y + TITLE_LINE, mMs - 320);
            (mSubtitle as Words).drop(dc, SUBTITLE_Y, mMs - 900);
            if (mMs > 1900 && (mMs >> 9 & 1) == 0) { (mHint as Words).centre(dc, 396); }
            if (mMs > ATTRACT_MS) { startDemo(false); }
        } else if (screen == SCREEN_MENU) {
            if (mHead.size() > 0) {
                mHead[0].centre(dc, 84);
                list(dc, 3);
            } else {
                stack(dc, mMasthead);
                list(dc, 4);
            }
        } else if (screen == SCREEN_STORY) {
            var text = mText as Paragraph;
            text.draw(dc, 352, mMs / TYPE_MS);
        } else {
            mHead[0].centre(dc, 84);
            for (var i = 0; i < mRows.size() && mMs > i * 90; i++) {
                var y = 124 + i * 31;
                if (i == mChoice && (mMs >> 8 & 1) == 1) { continue; }
                mRows[i][0].draw(dc, px(100), px(y));
                mRows[i][1].draw(dc, px(370) - mRows[i][1].width, px(y));
            }
        }
    }

    // Each choice sits in the middle of a row of touch zones, which is as finely as a finger is placed.
    private function list(dc as Graphics.Dc, zoneRow as Number) as Void {
        mListTop = zoneRow * CELL_PX;
        for (var i = 0; i < mChoices.size(); i++) {
            var y = mListTop + i * CELL_PX + 10;
            if (i != mChoice) {
                mChoices[i].centre(dc, y);
                continue;
            }
            var line = mChoicesLit[i];
            line.centre(dc, y);
            var gap = line.width / 2 + px(20 + (Wave.at(mMs) * 4 >> 8));
            mArt.parcel(dc, SCREEN_PX / 2 - gap - px(6), px(y + 2));
            mArt.parcel(dc, SCREEN_PX / 2 + gap - px(6), px(y + 2));
        }
    }

    // A column of icons with their words lined up beside it.
    private function iconList(dc as Graphics.Dc, zoneRow as Number) as Void {
        mListTop = zoneRow * CELL_PX;
        var widest = 0;
        for (var i = 0; i < mChoices.size(); i++) {
            if (mChoices[i].width > widest) { widest = mChoices[i].width; }
        }
        var x = (SCREEN_W - gamePixels(widest) - 44) / 2;
        for (var i = 0; i < mChoices.size(); i++) {
            var y = mListTop + i * CELL_PX + 9;
            var lit = i == mChoice;
            icon(dc, mChoiceIcons[i], lit, x + 14, y + 11);
            (lit ? mChoicesLit : mChoices)[i].draw(dc, px(x + 44), px(y));
            if (lit) { mArt.parcel(dc, px(x - 24 - (Wave.at(mMs) * 4 >> 8)), px(y + 5)); }
        }
    }
}

class Signature extends WatchUi.TextPickerDelegate {
    private var mFlow as Flow;

    function initialize(flow as Flow) {
        TextPickerDelegate.initialize();
        mFlow = flow;
    }

    function onTextEntered(text as String, changed as Boolean) as Boolean {
        mFlow.signed(text);
        return true;
    }

    function onCancel() as Boolean {
        return true;
    }
}
