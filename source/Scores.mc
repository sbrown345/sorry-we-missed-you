import Toybox.Application;
import Toybox.Lang;

const SCORE_ROWS = 8;
// As wide as the table has room for beside a six-figure score.
const NAME_LETTERS = 7;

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

    // A typed name in the capitals and signs the game's lettering has, or "" when none of it can be drawn.
    function spell(typed as String) as String {
        var letters = typed.toUpper().toCharArray();
        var name = "";
        var gap = "";
        for (var i = 0; i < letters.size(); i++) {
            var letter = letters[i].toString();
            if (letter.equals(" ")) {
                gap = name.length() == 0 ? "" : " ";
            } else if (CHARACTERS.find(letter) != null) {
                if (name.length() + gap.length() >= NAME_LETTERS) { break; }
                name += gap + letter;
                gap = "";
            }
        }
        return name;
    }

    // The name typed last time, so nobody types it twice.
    function signer() as String {
        var saved = Application.Storage.getValue("name") as String?;
        return saved == null ? "" : saved;
    }

    function remember(name as String) as Void {
        Application.Storage.setValue("name", name);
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
