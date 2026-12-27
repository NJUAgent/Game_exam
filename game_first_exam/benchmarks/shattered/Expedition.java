// SPDX-License-Identifier: GPL-3.0-or-later
import com.badlogic.gdx.Application;
import com.badlogic.gdx.Files;
import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Preferences;
import com.badlogic.gdx.files.FileHandle;
import com.shatteredpixel.shatteredpixeldungeon.Dungeon;
import com.shatteredpixel.shatteredpixeldungeon.GamesInProgress;
import com.shatteredpixel.shatteredpixeldungeon.Statistics;
import com.shatteredpixel.shatteredpixeldungeon.actors.Actor;
import com.shatteredpixel.shatteredpixeldungeon.actors.Char;
import com.shatteredpixel.shatteredpixeldungeon.actors.buffs.Hunger;
import com.shatteredpixel.shatteredpixeldungeon.actors.hero.Hero;
import com.shatteredpixel.shatteredpixeldungeon.actors.hero.HeroAction;
import com.shatteredpixel.shatteredpixeldungeon.actors.hero.HeroClass;
import com.shatteredpixel.shatteredpixeldungeon.actors.mobs.Mob;
import com.shatteredpixel.shatteredpixeldungeon.items.Heap;
import com.shatteredpixel.shatteredpixeldungeon.items.Item;
import com.shatteredpixel.shatteredpixeldungeon.levels.Level;
import com.shatteredpixel.shatteredpixeldungeon.levels.Terrain;
import com.shatteredpixel.shatteredpixeldungeon.levels.traps.Trap;
import com.shatteredpixel.shatteredpixeldungeon.scenes.GameScene;
import com.shatteredpixel.shatteredpixeldungeon.sprites.CharSprite;
import com.watabou.noosa.Game;
import com.watabou.noosa.audio.Sample;
import com.watabou.utils.Callback;
import com.watabou.utils.FileUtils;
import com.watabou.utils.GameSettings;
import com.watabou.utils.PointF;
import com.watabou.utils.Random;
import java.lang.reflect.Proxy;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Scanner;

public class Expedition {
    private static final List<String> DIRECTIONS = List.of("NW", "N", "NE", "W", "E", "SW", "S", "SE");
    private static final int[] DX = {-1, 0, 1, -1, 1, -1, 0, 1};
    private static final int[] DY = {-1, -1, -1, 0, 0, 1, 1, 1};
    private static final Thread actors = new Thread(Actor::process, "Dungeon actors");

    // Movement animations have no duration here. Complete the attack callback
    // immediately so Hero.onAttackComplete still rolls damage and spends time.
    static class HeadlessSprite extends CharSprite {
        private final Char owner;
        HeadlessSprite(Char owner) {
            this.owner = owner;
            visible = false;
            owner.sprite = this;
        }
        public void idle() {}
        public void move(int from, int to) {}
        public void place(int to) {}
        public boolean looping() { return false; }
        public void attack(int cell, Callback callback) {
            if (callback == null) owner.onAttackComplete();
            else callback.call();
        }
        public void operate(int cell) {}
        public void showStatusWithIcon(int color, String text, int icon, Object... args) {}
        public void showLost() {}
        public void showAlert() {}
        public void bloodBurstA(PointF source, int damage) {}
        public void die() {}
    }

    // The native actor thread signals its monitor when a character yields.
    // Resume through attack completion, paralysis and other automatic turns.
    private static void advance() throws InterruptedException {
        synchronized (actors) {
            do {
                if (actors.getState() == Thread.State.NEW) actors.start();
                else actors.notify();
                actors.wait();
                if (!actors.isAlive()) throw new IllegalStateException("Actor thread stopped");
            } while (!Dungeon.hero.ready && Dungeon.hero.isAlive());
        }
    }

    private static void initialize(String[] args) {
        new Game(null, null) {{ requestedReset = false; }};
        Gdx.app = (Application)Proxy.newProxyInstance(Application.class.getClassLoader(),
                new Class[]{Application.class}, (p, method, a) -> {
                    if (method.getName().equals("getType")) return Application.ApplicationType.Desktop;
                    return null;
                });
        GameSettings.set((Preferences)Proxy.newProxyInstance(Preferences.class.getClassLoader(),
                new Class[]{Preferences.class}, (p, method, a) -> {
                    // Tutorial mode suspends hunger and alters secret detection.
                    if (a != null && a.length > 0 && "intro".equals(a[0])) return false;
                    if (a != null && a.length == 2) return a[1];
                    if (method.getReturnType() == boolean.class) return false;
                    return null;
                }));
        Gdx.files = (Files)Proxy.newProxyInstance(Files.class.getClassLoader(), new Class[]{Files.class},
                (p, method, a) -> new FileHandle((method.getName().equals("internal")
                        ? "/game/core/src/main/assets/" : "") + a[0]));
        FileUtils.setDefaultFileProperties(Files.FileType.Local, "/tmp/profile-" + ProcessHandle.current().pid() + "/");
        Sample.INSTANCE.enable(false);
        com.badlogic.gdx.utils.GdxNativesLoader.load();
        Game.version = "3.2.3";
        Game.versionCode = 868;
        GamesInProgress.selectedClass = HeroClass.WARRIOR;
        Dungeon.seed = Long.parseLong(args[0]);
        Dungeon.init();
        Dungeon.depth = Integer.parseInt(args[1]);
        Level floor = Dungeon.newLevel();
        Dungeon.level = floor;
        // Level generation has its own seed. Fix the otherwise random stream
        // used by the game during the expedition, including enemy decisions.
        Random.pushGenerator(Dungeon.seed);
        new HeadlessSprite(Dungeon.hero);
        for (Mob m : floor.mobs) new HeadlessSprite(m);
        GameScene.headlessSprite = HeadlessSprite::new;
        Dungeon.switchLevel(floor, floor.entrance());
        actors.setDaemon(true);
        actors.setUncaughtExceptionHandler((thread, error) -> {
            error.printStackTrace();
            System.exit(1);
        });
    }

    private static boolean loose(Heap heap) {
        return heap != null && heap.type == Heap.Type.HEAP && heap.peek() != null;
    }

    private static boolean walkable(Level floor, int i) {
        return floor.passable[i] || (floor.avoid[i] && !floor.pit[i]);
    }

    private static char terrain(Level floor, int i) {
        Trap trap = floor.traps.get(i);
        if (!walkable(floor, i)) return '#';
        if (trap != null && trap.visible && trap.active) return '!';
        if (i == floor.exit()) return '>';
        if (i == floor.entrance()) return '<';
        if (loose(floor.heaps.get(i))) return '*';
        if (floor.map[i] == Terrain.DOOR) return '+';
        return '.';
    }

    private static void observe(char[] memory, int count, int pickup, String name) {
        Hero hero = Dungeon.hero;
        Level floor = Dungeon.level;
        Hunger hunger = hero.buff(Hunger.class);
        int hungry = hunger == null ? 0 : hunger.hunger();
        System.out.println("@exam " + hero.pos + " " + count + " " + (hero.pos == floor.exit() ? 1 : 0)
                + " " + Math.max(hero.HP, 0) + " " + hero.HT + " " + hungry + " " + (hero.rooted ? 1 : 0)
                + " " + (Statistics.duration + Actor.now()) + " " + pickup + " " + name);
        StringBuilder grid = new StringBuilder();
        for (int i = 0; i < memory.length; i++) {
            boolean visible = floor.heroFOV[i];
            if (visible) memory[i] = terrain(floor, i);
            char symbol = memory[i];
            Char occupant = visible ? Actor.findChar(i) : null;
            if (occupant instanceof Mob && occupant.invisible == 0)
                symbol = occupant.alignment == Char.Alignment.ENEMY ? 'M' : 'N';
            grid.append(symbol);
            if ((i + 1) % floor.width() == 0) grid.append('\n');
        }
        System.out.print(grid);
        System.out.println("@end");
        System.out.flush();
    }

    private static void act(HeroAction action) throws InterruptedException {
        Hero hero = Dungeon.hero;
        hero.curAction = action;
        hero.busy();
        hero.next();
        advance();
    }

    public static void main(String[] args) throws Exception {
        initialize(args);
        Hero hero = Dungeon.hero;
        Level floor = Dungeon.level;
        advance();
        HashSet<Integer> collected = new HashSet<>();
        char[] memory = new char[floor.length()];
        Arrays.fill(memory, '?');
        Scanner in = new Scanner(System.in);
        observe(memory, 0, -1, "-");
        while (hero.isAlive() && in.hasNextLine()) {
            String action = in.nextLine();
            int pos = hero.pos;
            int pickup = -1;
            String name = "-";
            if (action.equals("take")) {
                Heap heap = floor.heaps.get(pos);
                if (loose(heap)) {
                    Item item = heap.peek();
                    act(new HeroAction.PickUp(pos));
                    if (heap.peek() != item && collected.add(pos)) {
                        pickup = pos;
                        name = item.name();
                    }
                }
            } else if (action.equals("wait")) {
                hero.rest(false);
                advance();
            } else if (action.equals("search")) {
                hero.search(true);
                advance();
            } else {
                int index = DIRECTIONS.indexOf(action);
                if (index < 0) throw new IllegalArgumentException("Unknown action");
                int next = pos + DX[index] + DY[index] * floor.width();
                if (next >= 0 && next < floor.length() && floor.adjacent(pos, next) && walkable(floor, next)) {
                    Char target = Actor.findChar(next);
                    if (target != null && hero.fieldOfView[next] && target.invisible == 0
                            && target.alignment == Char.Alignment.ENEMY)
                        act(new HeroAction.Attack(target));
                    else act(new HeroAction.Move(next));
                }
            }
            observe(memory, collected.size(), pickup, name);
        }
    }
}
