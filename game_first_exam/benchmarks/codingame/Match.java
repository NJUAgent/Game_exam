package com.codingame.gameengine.runner;

import com.google.gson.Gson;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

/** Run one native match per JVM, so referee statics never cross matches. */
public final class Match {
    public static void main(String[] args) throws Exception {
        Path destination = Path.of(args[0]);
        int league = Integer.parseInt(args[1]);
        long seed = Long.parseLong(args[2]);
        GameRunner runner;
        if (!args[3].equals("-")) {
            SoloGameRunner solo = new SoloGameRunner();
            solo.setTestCase(new File(args[3]));
            solo.setAgent(args[4], "Submission", null);
            runner = solo;
        } else {
            MultiplayerGameRunner multi = new MultiplayerGameRunner();
            multi.setSeed(seed);
            // SDK 2.5 (LOCM) selects its league through this system property.
            System.setProperty("league.level", Integer.toString(league));
            try {
                multi.getClass().getMethod("setLeagueLevel", int.class).invoke(multi, league);
            } catch (NoSuchMethodException legacySdk) {
                if (!"locm".equals(System.getProperty("gameexam.exam"))) throw legacySdk;
            }
            multi.setGameParameters(new Properties());
            for (int seat = 4; seat < args.length; seat++) {
                multi.addAgent(args[seat], (args[seat].contains("baseline.py") || args[seat].contains("/boss/")) ? "Baseline " + (seat - 3) : "Submission", null);
            }
            runner = multi;
        }
        runner.simulate();
        // This is the SDK's native replay DTO. The official viewer uses its
        // init metadata and view stream, in addition to the final scoreboard.
        String replay = new Gson().toJson(runner.gameResult);
        Files.writeString(destination, replay);
        if (Boolean.getBoolean("gameexam.viewer")) {
            Renderer.generateView(replay, "");
            // generateView loads each game's own modules and asset index.
            Path generated = Path.of(System.getProperty("java.io.tmpdir"), "codingame");
            if (!Files.isRegularFile(generated.resolve("test.html"))) {
                throw new IllegalStateException("SDK viewer not exported");
            }
        }
    }
}
