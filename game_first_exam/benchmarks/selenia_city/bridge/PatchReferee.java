import java.nio.file.Files;
import java.nio.file.Path;

/** Tee native monthly inputs and completion without changing referee decisions. */
class PatchReferee {
    public static void main(String[] args) throws Exception {
        Path target = Path.of("src/main/java/com/codingame/game/Referee.java");
        String original = Files.readString(target);
        if (original.split("gameManager.getPlayer\\(\\).sendInputLine\\(", -1).length != 9
                || !original.contains("gameManager.getPlayer().execute();")
                || !original.contains("List<String> outputs = gameManager.getPlayer().getOutputs();")
                || !original.contains("totalScore += monthScore;")) {
            throw new IllegalStateException("unexpected pinned referee source");
        }
        String updated = original.replace("gameManager.getPlayer().sendInputLine(",
                "GameExamTrace.send(gameManager.getPlayer(), ")
            .replace("gameManager.getPlayer().execute();",
                "GameExamTrace.beginMonth(currentMonth);\n            gameManager.getPlayer().execute();")
            .replace("List<String> outputs = gameManager.getPlayer().getOutputs();",
                "List<String> outputs = gameManager.getPlayer().getOutputs();\n                GameExamTrace.outputs.addAll(outputs);")
            .replace("totalScore += monthScore;",
                "totalScore += monthScore;\n            GameExamTrace.monthsCompleted = currentMonth;");
        Files.writeString(target, updated);
        Files.copy(Path.of("/bridge/GameExamTrace.java"), target.resolveSibling("GameExamTrace.java"));
        Files.copy(Path.of("/bridge/GameExamMain.java"), Path.of("src/test/java/GameExamMain.java"));
        Files.copy(Path.of("/bridge/GameExamPlayer.java"), Path.of("src/test/java/GameExamPlayer.java"));
    }
}
