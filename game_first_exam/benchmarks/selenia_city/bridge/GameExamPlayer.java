import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.file.Files;
import java.nio.file.Path;

public class GameExamPlayer {
    public static final String PROBE_STOP = "GAME_EXAM_PROBE_STOP";

    public static void main(String[] args) throws Exception {
        var actions = Files.readAllLines(Path.of(System.getProperty("game.exam.actions")));
        var input = new BufferedReader(new InputStreamReader(System.in));
        for (int month = 0; input.readLine() != null; month++) {
            for (int block = 0; block < 3; block++) {
                int count = Integer.parseInt(input.readLine());
                for (int line = 0; line < count; line++) {
                    input.readLine();
                }
            }
            // End the internal probe at the next decision point using the native rejection.
            System.out.println(month < actions.size() ? actions.get(month) : PROBE_STOP);
        }
    }
}
