package com.codingame.game;

import java.util.ArrayList;
import java.util.List;

public final class GameExamTrace {
    private static final List<String> input = new ArrayList<>();
    public static final List<List<String>> packets = new ArrayList<>();
    public static final List<String> outputs = new ArrayList<>();
    public static int monthsCompleted;

    private GameExamTrace() {}

    static void send(Player player, String line) {
        player.sendInputLine(line);
        input.add(line);
    }

    static void beginMonth(int month) {
        if (month != packets.size() + 1) {
            throw new IllegalStateException("out-of-order native month");
        }
        packets.add(List.copyOf(input));
        input.clear();
    }

}
