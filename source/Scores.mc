import Toybox.Application;
import Toybox.Lang;

const SCORE_ROWS = 8;

typedef Score as [String, Number];

// The high scores and how far the player has got, kept between runs.
module Scores {
    function table() as Array<Score> {
        var saved = Application.Storage.getValue("scores") as Array<Score>?;
        return saved != null ? saved : [["MUM", 60000], ["CAT", 45000], ["COW", 32000], ["SUE", 24000], ["GUS", 16000], ["BOB", 9000], ["TIM", 4000], ["HR.", 100]] as Array<Score>;
    }

    // The row a score would take, or SCORE_ROWS when it is too low.
    function place(score as Number) as Number {
        var rows = table();
        for (var i = 0; i < rows.size(); i++) {
            if (score > rows[i][1]) { return i; }
        }
        return SCORE_ROWS;
    }

    function insert(name as String, score as Number) as Void {
        var at = place(score);
        if (at == SCORE_ROWS) { return; }
        var rows = table();
        var out = rows.slice(0, at) as Array<Score>;
        out.add([name, score]);
        out.addAll(rows.slice(at, SCORE_ROWS - 1));
        Application.Storage.setValue("scores", out as Array<Application.Storage.ValueType>);
    }

    function taught() as Boolean {
        return Application.Storage.getValue("taught") != null;
    }

    function teach() as Void {
        Application.Storage.setValue("taught", true);
    }

    function unlocked() as Number {
        var saved = Application.Storage.getValue("unlocked") as Number?;
        return saved == null ? 0 : saved;
    }

    function unlock(level as Number) as Void {
        if (level > unlocked() && level < LEVELS) { Application.Storage.setValue("unlocked", level); }
    }
}
