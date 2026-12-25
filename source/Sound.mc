import Toybox.Application;
import Toybox.Attention;
import Toybox.Lang;

const SOUND_SHOT = 0;
const SOUND_FLAME = 1;
const SOUND_SPREAD = 2;
const SOUND_LASER = 3;
const SOUND_JUMP = 4;
const SOUND_SWAP = 5;
const SOUND_CHIRP = 6;
const SOUND_BARK = 7;
const SOUND_ROCKET = 8;
const SOUND_BOOM = 9;
const SOUND_SQUEAK = 10;
const SOUND_PICKUP = 11;
const SOUND_STAR = 12;
const SOUND_GOOSE = 13;
const SOUND_CAT = 14;
const SOUND_HURT = 15;
const SOUND_ALARM = 16;
const SOUND_MEGA = 17;
const SOUND_SELECT = 18;
const SOUND_START = 19;

const MUSIC_TITLE = 0;
const MUSIC_STORY = 1;
const MUSIC_SCORES = 2;

const KEEP_WARM_MS = 1500;

(:roomy)
// One sound plays at a time. Playing the clip that is already playing stops it on the fenix 9 Pro
// (profile facts.audioReplayStops), so the ones that repeat quickly alternate between two clips.
class Sound {
    // A sound gives way only to one of a higher rank until its milliseconds are up.
    private const RANK = [1, 1, 2, 2, 1, 2, 2, 3, 3, 4, 3, 5, 5, 5, 5, 4, 6, 8, 7, 7];
    private const LASTS = [330, 300, 300, 260, 90, 120, 60, 200, 260, 420, 300, 300, 420, 400, 420, 260, 900, 1200, 60, 700];

    var musicOn as Boolean = true;
    private var mClips as Array<Array<Toybox.Audio.AudioResource>> = [];
    private var mSilence as Toybox.Audio.AudioResource?;
    private var mWorks as Boolean = false;
    private var mFlip as Number = 0;
    private var mRank as Number = 0;
    private var mBusyMs as Number = 0;
    private var mQuietMs as Number = 0;
    private var mTune as Number = -1;
    private var mTuneMs as Number = 0;
    private var mMusic as Toybox.Audio.AudioResource?;
    private var mLast as Toybox.Audio.AudioResource?;
    private var mNext as Toybox.Audio.AudioResource?;

    function initialize() {
        if (!(Toybox has :Audio) || !(Toybox.Audio has :Output)) { return; }
        var ids = [
            [Rez.Audios.SfxBurstA, Rez.Audios.SfxBurstB], [Rez.Audios.SfxFlameA, Rez.Audios.SfxFlameB], [Rez.Audios.SfxSpreadA, Rez.Audios.SfxSpreadB],
            [Rez.Audios.SfxLaserA, Rez.Audios.SfxLaserB], [Rez.Audios.SfxJump], [Rez.Audios.SfxSwap], [Rez.Audios.SfxChirp], [Rez.Audios.SfxBark],
            [Rez.Audios.SfxRocket], [Rez.Audios.SfxBoomA, Rez.Audios.SfxBoomB], [Rez.Audios.SfxSqueak], [Rez.Audios.SfxPickup], [Rez.Audios.SfxStar],
            [Rez.Audios.SfxGoose], [Rez.Audios.SfxCat], [Rez.Audios.SfxHurt], [Rez.Audios.SfxBossdown], [Rez.Audios.SfxMega], [Rez.Audios.SfxSelect],
            [Rez.Audios.SfxStart]];
        for (var i = 0; i < ids.size(); i++) {
            var pair = [] as Array<Toybox.Audio.AudioResource>;
            for (var k = 0; k < ids[i].size(); k++) { pair.add(clip(ids[i][k])); }
            mClips.add(pair);
        }
        mSilence = clip(Rez.Audios.SfxSilence);
        mWorks = true;
        keepWarm();
    }

    private function clip(id as ResourceId) as Toybox.Audio.AudioResource {
        return Application.loadResource(id) as Toybox.Audio.AudioResource;
    }

    function tick(ms as Number) as Void {
        if (!mWorks) { return; }
        if (mBusyMs > 0) { mBusyMs -= ms; }
        if (mTune >= 0) {
            loop(ms);
            return;
        }
        mQuietMs += ms;
        if (mQuietMs > KEEP_WARM_MS) { keepWarm(); }
    }

    // Starting a sound after a silence longer than facts.audioColdAfterMs stops the app for
    // Audio.play.first. The first of these runs while the loading bar is up.
    private function keepWarm() as Void {
        mQuietMs = 0;
        var silence = mSilence;
        if (silence != null) { start(silence); }
    }

    private function loop(ms as Number) as Void {
        mTuneMs += ms;
        if (mTuneMs < 500 || !musicOn) { return; }
        mTuneMs = 0;
        var music = mMusic;
        if (music != null && mBusyMs <= 0 && Toybox.Audio.Output.getState() != Toybox.Audio.Output.PLAYBACK_PLAYING) { start(music); }
    }

    // A menu tune, over and over, or -1 for none.
    function music(tune as Number) as Void {
        if (!mWorks || tune == mTune) { return; }
        mTune = tune;
        mTuneMs = 0;
        mMusic = null;
        stop();
        if (tune < 0) {
            keepWarm();
            return;
        }
        mMusic = clip([Rez.Audios.MusicTitle, Rez.Audios.MusicStory, Rez.Audios.MusicScores][tune]);
        if (musicOn) { start(mMusic as Toybox.Audio.AudioResource); }
    }

    function toggleMusic() as Void {
        musicOn = !musicOn;
        mTuneMs = 0;
        var music = mMusic;
        if (!mWorks || music == null) { return; }
        if (musicOn) { start(music); } else { stop(); }
    }

    private function start(clip as Toybox.Audio.AudioResource) as Void {
        try {
            if (clip == mLast && Toybox.Audio.Output.getState() == Toybox.Audio.Output.PLAYBACK_PLAYING) { return; }
            mLast = clip;
            Toybox.Audio.Output.play(clip, 0);
        } catch (e) {
            mWorks = false;
        }
    }

    function play(which as Number) as Void {
        // An effect would cut the tune off.
        if (!mWorks || mTune >= 0 && musicOn) { return; }
        var rank = RANK[which];
        if (mBusyMs > 0 && rank <= mRank) { return; }
        mFlip = 1 - mFlip;
        mRank = rank;
        mBusyMs = LASTS[which];
        mQuietMs = 0;
        var pair = mClips[which];
        var next = pair[mFlip % pair.size()];
        mNext = next == mLast ? pair[(mFlip + 1) % pair.size()] : next;
    }

    // Starts what the frame asked for last. Every start stops the app for Audio.play.cutIn, and a second one
    // in the same frame would cut the first off before anyone heard it.
    function flush() as Void {
        var next = mNext;
        if (next == null) { return; }
        mNext = null;
        start(next);
    }

    function stop() as Void {
        mNext = null;
        if (!mWorks) { return; }
        try {
            Toybox.Audio.Output.stop();
        } catch (e) {
            mWorks = false;
        }
    }
}

// The fenix 7X has a beeper and no Toybox.Audio. It starts quiet, and each sound is a few short notes.
(:tight)
class Sound {
    // Hz and milliseconds of each note, by sound.
    private const NOTES = [
        [1900, 25], [500, 40], [1500, 20, 1100, 25], [3200, 20, 2300, 30], [700, 25, 1050, 30], [1200, 25, 1700, 25], [2600, 25], [380, 45, 300, 45],
        [600, 30, 900, 30, 1300, 40], [320, 60, 220, 90], [2900, 30, 3400, 30], [1300, 40, 1950, 60], [1300, 50, 1650, 50, 1950, 50, 2600, 90],
        [650, 70, 480, 90], [1100, 60, 850, 90], [420, 70, 300, 100], [1800, 120, 1200, 120, 1800, 120, 1200, 120], [260, 120, 520, 120, 1040, 160],
        [1600, 25], [1050, 80, 1300, 80, 1560, 80, 2100, 140]] as Array<Array<Number>>;
    // A sound gives way only to one of a higher rank until its notes are over.
    private const RANK = [1, 1, 2, 2, 1, 2, 2, 3, 3, 4, 3, 5, 5, 5, 5, 4, 6, 8, 7, 7] as Array<Number>;
    private const REST_MS = 70;

    // Whether it beeps. The roomy watches have music here.
    var musicOn as Boolean = false;
    private var mTones as Array<Array<Attention.ToneProfile>> = [];
    private var mLasts as Array<Number> = [];
    private var mRank as Number = 0;
    private var mWaitMs as Number = 0;
    private var mNext as Number = -1;

    function initialize() {
        for (var i = 0; i < NOTES.size(); i++) {
            var notes = NOTES[i];
            var tones = [] as Array<Attention.ToneProfile>;
            var lasts = REST_MS;
            for (var k = 0; k < notes.size(); k += 2) {
                tones.add(new Attention.ToneProfile(notes[k], notes[k + 1]));
                lasts += notes[k + 1];
            }
            mTones.add(tones);
            mLasts.add(lasts);
        }
    }

    function tick(ms as Number) as Void {
        if (mWaitMs > 0) { mWaitMs -= ms; }
    }

    function music(tune as Number) as Void {}

    function toggleMusic() as Void {
        musicOn = !musicOn;
    }

    function play(which as Number) as Void {
        if (!musicOn || mWaitMs > 0 && RANK[which] <= mRank) { return; }
        if (mNext < 0 || RANK[which] > RANK[mNext]) { mNext = which; }
    }

    function flush() as Void {
        var next = mNext;
        if (next < 0) { return; }
        mNext = -1;
        mRank = RANK[next];
        mWaitMs = mLasts[next];
        Attention.playTone({:toneProfile => mTones[next]});
    }

    function stop() as Void {
        mNext = -1;
    }
}
