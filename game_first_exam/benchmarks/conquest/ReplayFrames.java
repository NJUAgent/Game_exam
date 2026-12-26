// Post-match export only. Keep this in the engine package to read RunGame's recorded snapshots.
package conquest.engine;

import conquest.game.RegionData;
import conquest.game.move.AttackTransferMove;
import conquest.game.move.Move;
import conquest.game.move.MoveResult;
import conquest.game.move.PlaceArmiesMove;
import java.io.BufferedWriter;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Paths;

public final class ReplayFrames {
    private static int seat(String player) {
        switch (player) {
            case "PLR1": return 1;
            case "PLR2": return 2;
            case "neutral": return 0;
            default: throw new IllegalArgumentException("Unknown player");
        }
    }

    public static void main(String[] args) throws Exception {
        RunGame.Config cfg = new RunGame.Config();
        cfg.visualize = false;
        RunGame run = new RunGame(cfg);
        RunGame.GameResult result = run.goReplay(new File(args[0]));
        try (BufferedWriter out = Files.newBufferedWriter(Paths.get(args[1]))) {
            out.write(result.asString());
            out.newLine();
            for (MoveResult snapshot : run.fullPlayedGame) {
                if (snapshot == null) {
                    out.write("-");
                    out.newLine();
                    continue;
                }
                Move move = snapshot.getMove();
                int from = 0, to = 0, amount = 0;
                if (move instanceof PlaceArmiesMove) {
                    PlaceArmiesMove place = (PlaceArmiesMove) move;
                    to = place.getRegion().getId();
                    amount = place.getArmies();
                } else if (move instanceof AttackTransferMove) {
                    AttackTransferMove order = (AttackTransferMove) move;
                    from = order.getFromRegion().getId();
                    to = order.getToRegion().getId();
                    amount = order.getArmies();
                } else if (move != null) {
                    throw new IllegalArgumentException("Unknown move");
                }
                out.write((move == null ? 0 : seat(move.getPlayerName())) + " " + from + " " + to + " " + amount);
                for (int id = 1; id <= 42; id++) {
                    RegionData region = snapshot.getMap().getRegion(id);
                    out.write(" " + seat(region.getPlayerName()) + " " + region.getArmies());
                }
                out.write("|");
                if (move != null) out.write(move.getIllegalMove());
                out.newLine();
            }
        }
    }
}
