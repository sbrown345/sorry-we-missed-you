import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

(:debug)
const DIAGNOSTICS = true;
(:release)
const DIAGNOSTICS = false;

const LOG_MS = 2000;
const MAX_STEP_MS = 50;

class MissedYouApp extends Application.AppBase {
    function initialize() {
        AppBase.initialize();
    }

    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        var view = new MissedYouView();
        return [view, new MissedYouInput(view.flow)];
    }
}

class MissedYouView extends WatchUi.View {
    var flow as Flow = new Flow();
    private var mLast as Number = 0;
    private var mFrames as Number = 0;
    private var mWork as Number = 0;
    private var mFrom as Number = 0;

    function initialize() {
        View.initialize();
    }

    function onLayout(dc as Graphics.Dc) as Void {
        var half = dc.getWidth() / 2;
        setLayout([
            new WatchUi.Selectable({:identifier => "left", :locX => 0, :locY => 0, :width => half, :height => dc.getHeight()}),
            new WatchUi.Selectable({:identifier => "right", :locX => half, :locY => 0, :width => half, :height => dc.getHeight()})
        ]);
    }

    function onShow() as Void {
        mLast = 0;
        WatchUi.requestUpdate();
    }

    function onHide() as Void {
        flow.sound.stop();
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        var now = System.getTimer();
        var step = mLast == 0 ? 22 : now - mLast;
        if (step > MAX_STEP_MS) { step = MAX_STEP_MS; }
        if (step < 1) { step = 1; }
        mLast = now;
        flow.frame(dc, step);
        if (DIAGNOSTICS) { log(now); }
        WatchUi.requestUpdate();
    }

    private function log(now as Number) as Void {
        if (mFrom == 0) { mFrom = now; }
        mFrames++;
        mWork += System.getTimer() - now;
        if (now - mFrom < LOG_MS) { return; }
        var world = flow.world;
        System.println("#F fps=" + (mFrames * 1000 / (now - mFrom)) + " work=" + (mWork / mFrames) + " screen=" + flow.screen
            + (world == null ? "" : " " + world.census()) + " free=" + System.getSystemStats().freeMemory);
        mFrames = 0;
        mWork = 0;
        mFrom = now;
    }
}

class MissedYouInput extends WatchUi.BehaviorDelegate {
    private var mFlow as Flow;

    function initialize(flow as Flow) {
        BehaviorDelegate.initialize();
        mFlow = flow;
    }

    function onSelectable(event as WatchUi.SelectableEvent) as Boolean {
        var side = event.getInstance();
        var way = "left".equals(side.identifier) ? HELD_LEFT : HELD_RIGHT;
        if (side.getState() == :stateHighlighted) {
            mFlow.touch(way);
        } else if (event.getPreviousState() == :stateHighlighted) {
            mFlow.touch(0);
        }
        return true;
    }

    function onKeyPressed(event as WatchUi.KeyEvent) as Boolean {
        return mFlow.press(event.getKey());
    }

    function onKeyReleased(event as WatchUi.KeyEvent) as Boolean {
        mFlow.release(event.getKey());
        return true;
    }

    // Presses are dealt with as they happen. Returning false for BACK lets the watch leave the app.
    function onKey(event as WatchUi.KeyEvent) as Boolean {
        return event.getKey() != WatchUi.KEY_ESC || !mFlow.leaving();
    }

    function onMenu() as Boolean {
        mFlow.pause();
        return true;
    }
}
