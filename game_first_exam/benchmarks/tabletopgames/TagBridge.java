import com.google.gson.Gson;
import core.AbstractGameState;
import core.AbstractPlayer;
import core.actions.AbstractAction;
import core.components.Component;
import games.GameType;
import games.coltexpress.ColtExpressGameState;
import games.coltexpress.ColtExpressTypes.CharacterType;
import games.coltexpress.components.Loot;
import games.lawnandorder.LawnAndOrderGameState;
import games.lawnandorder.LawnAndOrderParameters;
import games.lawnandorder.components.LawnCard;
import games.sushigo.SGGameState;
import gui.AbstractGUIManager;
import gui.GUIMessages;
import gui.GamePanel;
import players.PlayerConstants;
import players.human.ActionController;
import players.human.HumanGUIPlayer;
import players.mcts.MCTSParams;

import javax.imageio.ImageIO;
import javax.swing.JFrame;
import javax.swing.SwingUtilities;
import java.awt.image.BufferedImage;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintWriter;
import java.io.UncheckedIOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.IntStream;

/** One TAG Game.run() episode. The assessed native player waits on a private pipe at each decision. */
public final class TagBridge {
    private final Gson gson = new Gson();
    private final BufferedReader commands = new BufferedReader(new InputStreamReader(System.in));
    private final PrintWriter replies = new PrintWriter(System.out, true);
    private final ActionController controller = new ActionController();
    private final GameType type;
    private final int seat;
    private final core.Game game;
    private final Path framePath;
    private final AbstractPlayer reference;
    private AbstractGUIManager gui;
    private JFrame window;
    private int frameWidth;
    private int frameHeight;

    private TagBridge(String[] args) {
        System.setOut(System.err); // Keep upstream diagnostics out of the protocol.
        type = GameType.valueOf(args[0]);
        int players = Integer.parseInt(args[1]);
        seat = Integer.parseInt(args[2]);
        long seed = Long.parseLong(args[3]);
        int iterations = Integer.parseInt(args[4]);
        framePath = Path.of(args[5]);
        reference = args.length > 6 ? bot(Long.parseLong(args[7]), Integer.parseInt(args[6])) : null;
        var params = type.createParameters(seed);
        params.setRedeterminisationSeed(seed);
        game = type.createGameInstance(players, seed, params);
        var lineup = new ArrayList<AbstractPlayer>();
        for (int p = 0; p < players; p++) {
            lineup.add(p == seat ? human() : bot(seed + p + 1, iterations));
        }
        game.reset(lineup);
    }

    static AbstractPlayer bot(long seed, int iterations) {
        var params = new MCTSParams();
        params.setParameterValue("randomSeed", (int) seed);
        params.setParameterValue("budgetType", PlayerConstants.BUDGET_ITERATIONS);
        params.setParameterValue("budget", iterations);
        params.setParameterValue("rolloutLength", 40);
        return params.instantiate();
    }

    private AbstractPlayer human() {
        return new HumanGUIPlayer(controller) {
            @Override
            public void initializePlayer(AbstractGameState state) {
                if (reference != null) {
                    reference.setPlayerID(seat);
                    reference.setForwardModel(getForwardModel());
                    reference.initializePlayer(state);
                }
            }

            @Override
            public AbstractAction _getAction(AbstractGameState state, List<AbstractAction> actions) {
                var observation = board(state);
                observation.put("legal_actions", IntStream.range(0, actions.size())
                        .mapToObj(i -> Map.of("id", Integer.toString(i), "label", actions.get(i).getString(state, seat)))
                        .toList());
                if (reference != null) {
                    var action = actions.size() == 1 ? actions.getFirst() : reference.getAction(state, actions);
                    observation.put("reference_action", Integer.toString(actions.indexOf(action)));
                    emit(observation);
                    return action;
                }
                emit(observation);
                return actions.get(Integer.parseInt(readCommand()));
            }
        };
    }

    private static List<Integer> seats(AbstractGameState state) {
        return IntStream.range(0, state.getNPlayers()).boxed().toList();
    }

    private static List<String> names(List<? extends Component> components) {
        return components.stream().map(Component::getComponentName).toList();
    }

    private static List<String> loot(List<Loot> tokens) {
        return tokens.stream().map(token -> token.getLootType().name()).toList();
    }

    private static List<Double> scores(AbstractGameState state) {
        return seats(state).stream().map(state::getGameScore).toList();
    }

    private static List<List<Integer>> tracks(LawnAndOrderGameState lawn) {
        return seats(lawn).stream().map(p -> Arrays.stream(LawnCard.Category.values())
                .map(category -> lawn.getTrackScore(p, category)).toList()).toList();
    }

    private Map<String, Object> board(AbstractGameState state) {
        var view = new LinkedHashMap<String, Object>();
        view.put("seat", seat);
        view.put("players", state.getNPlayers());
        view.put("round", state.getRoundCounter());
        view.put("tick", state.getGameTick());
        view.put("phase", state.getGamePhase().toString());
        switch (state) {
            case SGGameState sushi -> {
                view.put("hand", sushi.getPlayerHands().get(seat).getComponents().stream().map(Object::toString).toList());
                view.put("tableaus", sushi.getPlayedCards().stream()
                        .map(deck -> deck.getComponents().stream().map(Object::toString).toList()).toList());
                view.put("puddings", seats(state).stream()
                        .map(p -> sushi.getPlayedCardTypesAllGame()[p].get(games.sushigo.cards.SGCard.SGCardType.Pudding).getValue()).toList());
                view.put("scores", scores(state));
            }
            case ColtExpressGameState colt -> {
                view.put("hand", colt.getPlayerHandCards().get(seat).getComponents().stream()
                        .map(card -> card.cardType.name()).toList());
                view.put("characters", seats(state).stream().map(p -> colt.getPlayerCharacters().get(p).name()).toList());
                view.put("bullets_left", colt.getBulletsLeft());
                view.put("loot_types", colt.getPlayerLoot().stream().map(deck -> loot(deck.getComponents())).toList());
                view.put("train", colt.getTrainCompartments().stream().map(car -> Map.of(
                        "id", car.getCompartmentID(), "inside", car.playersInsideCompartment, "roof", car.playersOnTopOfCompartment,
                        "marshal", car.containsMarshal, "inside_loot", loot(car.lootInside.getComponents()),
                        "roof_loot", loot(car.lootOnTop.getComponents()))).toList());
                // TAG prepends new cards and executes from the tail. Mask before reversing the view.
                view.put("planned", colt.getPlannedActions().getVisibleComponents(seat).reversed().stream()
                        .map(card -> card == null ? Map.of("card", "hidden")
                                : Map.of("card", card.cardType.name(), "seat", card.playerID)).toList());
                var round = colt.getRounds().get(state.getRoundCounter());
                var event = round.getEndRoundCardEvent();
                // RoundCardBraking.toString() is null in this revision. The card carries the stable event name.
                view.put("round_event", event == null ? "None" : round.getComponentName());
                view.put("round_schedule", round.getTurnTypes());
                view.put("turn_type", colt.getCurrentTurnType().name());
                view.put("hidden_turn", state.getGamePhase() == ColtExpressGameState.ColtExpressGamePhase.PlanActions
                        && (colt.isHiddenTurn() || (colt.getPlayerCharacters().get(seat) == CharacterType.Ghost
                        && colt.getFullPlayerTurnCounter() == 0)));
            }
            case LawnAndOrderGameState lawn -> {
                view.put("hand", names(lawn.getHand(seat).getComponents()));
                view.put("lawns", seats(state).stream().map(p -> names(lawn.getLawn(p).getComponents())).toList());
                view.put("tips", lawn.getInsiderTips().getVisibleComponents(seat).stream()
                        .filter(rule -> rule != null).map(Component::getComponentName).toList());
                view.put("revealed_rules", names(lawn.getRevealedRules().getComponents()));
                view.put("citations", seats(state).stream().map(lawn::getCitations).toList());
                view.put("citation_limits", seats(state).stream().map(lawn::getCitationLimit).toList());
                view.put("status", seats(state).stream().map(lawn::getStatus).toList());
                view.put("goodwill", seats(state).stream().map(lawn::hasGoodwill).toList());
                view.put("track_scores", tracks(lawn));
                view.put("target", ((LawnAndOrderParameters) lawn.getGameParameters()).targetScore);
            }
            default -> throw new IllegalArgumentException("unsupported TAG game");
        }
        return view;
    }

    private void emit(Map<String, Object> data) {
        replies.println(gson.toJson(data));
    }

    private String readCommand() {
        try {
            String line;
            while ("frame".equals(line = commands.readLine())) {
                try {
                    render();
                    emit(Map.of("frame", true));
                } catch (Exception e) {
                    var cause = e.getCause() == null ? e : e.getCause();
                    emit(Map.of("frame", false, "error", cause.toString()));
                }
            }
            if (line == null || line.equals("close")) System.exit(0);
            return line;
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private void render() throws Exception {
        SwingUtilities.invokeAndWait(() -> {
            if (window == null) {
                // The native desktop UI pauses for modal notices. The recorder has no user to dismiss them.
                GUIMessages.setHandler((parent, title, message) -> {});
                window = new JFrame();
                window.setUndecorated(true);
                var panel = new GamePanel();
                window.setContentPane(panel);
                gui = type.createGUIManager(panel, game, controller);
                window.pack();
                // H.264 yuv420p requires even, constant dimensions. X11 resizes asynchronously.
                frameWidth = (Math.max(1200, window.getWidth()) + 1) & ~1;
                frameHeight = (Math.max(800, window.getHeight()) + 1) & ~1;
                window.setSize(frameWidth, frameHeight);
                window.setVisible(true);
            }
            var state = game.getGameState();
            gui.update(game.getPlayers().get(seat), state, false);
            window.validate();
            var root = window.getRootPane();
            root.setSize(frameWidth, frameHeight);
            root.validate();
            var image = new BufferedImage(frameWidth, frameHeight, BufferedImage.TYPE_INT_RGB);
            var graphics = image.createGraphics();
            root.paint(graphics);
            graphics.dispose();
            try {
                ImageIO.write(image, "png", framePath.toFile());
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
        });
    }

    public static void main(String[] args) {
        var bridge = new TagBridge(args);
        bridge.game.run();
        var state = bridge.game.getGameState();
        var end = new LinkedHashMap<String, Object>(Map.of(
                "seat", bridge.seat, "players", state.getNPlayers(), "round", state.getRoundCounter(),
                "tick", state.getGameTick(), "phase", "terminal", "legal_actions", List.of(),
                "game_status", state.getGameStatus(), "results", state.getPlayerResults(), "scores", scores(state)));
        // Extra trusted evidence for the verifier; not part of the public terminal projection.
        if (state instanceof LawnAndOrderGameState lawn) {
            end.put("tracks", tracks(lawn));
        } else {
            end.put("tiebreak", seats(state).stream().map(p -> state.getTiebreak(p, 1)).toList());
        }
        bridge.emit(end);
        if (bridge.reference == null) bridge.readCommand(); // keep the board available for final-frame capture
    }
}
