import com.codingame.game.GameExamTrace;
import com.codingame.gameengine.runner.SoloGameRunner;
import com.google.gson.Gson;
import com.google.gson.JsonParser;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;

public class GameExamMain {
    public static void main(String[] args) throws Exception {
        System.setProperty("game.exam.actions", args[1]);
        SoloGameRunner runner = new SoloGameRunner();
        runner.setTestCase(new File(args[0]));
        runner.setAgent(GameExamPlayer.class);
        var result = runner.simulate();
        if (result.failCause != null || !result.scores.containsKey(0)) {
            throw new IllegalStateException("native runner failure: " + result.failCause);
        }
        var commands = Files.readAllLines(Path.of(args[1]));
        var delivered = GameExamTrace.outputs.stream().map(String::stripTrailing).toList();
        var expected = new ArrayList<String>();
        for (int month = 0; month < GameExamTrace.packets.size(); month++) {
            expected.add(month < commands.size() ? commands.get(month).stripTrailing() : GameExamPlayer.PROBE_STOP);
        }
        if (!delivered.equals(expected)) {
            throw new IllegalStateException("local runner did not deliver each submitted line to the referee");
        }
        int score = JsonParser.parseString(result.metadata).getAsJsonObject()
            .get("points").getAsBigDecimal().intValueExact();
        var output = new LinkedHashMap<String, Object>();
        output.put("inputs", GameExamTrace.packets);
        output.put("score", score);
        output.put("months_completed", GameExamTrace.monthsCompleted);
        output.put("referee_verdict", result.scores.get(0));
        // Only the offline verifier requests the native viewer stream.
        if (args.length == 4 && "--views".equals(args[3])) {
            output.put("views", result.views);
        }
        Files.writeString(Path.of(args[2]), new Gson().toJson(output));
    }
}
