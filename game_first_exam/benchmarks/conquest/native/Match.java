import conquest.engine.Engine;
import conquest.engine.RunGame;
import conquest.tournament.run.ConquestFightRound;
import java.io.File;

public final class Match {
    public static void main(String[] args) {
        RunGame.Config cfg = new RunGame.Config();
        cfg.visualize = false;
        cfg.engine.seed = Integer.parseInt(args[0]);
        cfg.engine.fullyObservableGame = true;
        cfg.engine.botCommandTimeoutMillis = 10000;
        cfg.engine.startingArmies = 5;
        cfg.engine.maxGameRounds = 100;
        cfg.engine.fight = Engine.FightMode.CONTINUAL_1_1_A60_D70;
        cfg.bot1Init = "process:node worker.cjs PLR1";
        cfg.bot2Init = "process:node worker.cjs PLR2";
        cfg.replayLog = new File("match.log");
        System.out.println("VERDICT " + new ConquestFightRound(cfg).run().asString());
        System.exit(0);
    }
}
