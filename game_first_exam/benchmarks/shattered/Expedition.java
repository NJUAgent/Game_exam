// SPDX-License-Identifier: GPL-3.0-or-later
import com.badlogic.gdx.*;
import com.badlogic.gdx.files.FileHandle;
import com.watabou.noosa.audio.Sample;
import com.watabou.utils.FileUtils;
import com.watabou.utils.GameSettings;
import com.shatteredpixel.shatteredpixeldungeon.Dungeon;
import com.shatteredpixel.shatteredpixeldungeon.GamesInProgress;
import com.shatteredpixel.shatteredpixeldungeon.actors.hero.HeroClass;
import com.shatteredpixel.shatteredpixeldungeon.levels.Level;
import com.shatteredpixel.shatteredpixeldungeon.levels.Terrain;
import java.lang.reflect.Proxy;
import java.util.Scanner;
import java.util.HashSet;
import com.shatteredpixel.shatteredpixeldungeon.items.Heap;
import com.shatteredpixel.shatteredpixeldungeon.items.Item;
import com.watabou.utils.PathFinder;

public class Expedition {
    public static void main(String[] args) {
        GameSettings.set((Preferences)Proxy.newProxyInstance(Preferences.class.getClassLoader(),
              new Class[]{Preferences.class}, (p, method, a) -> {
                if (a != null && a.length == 2) return a[1];
                if (method.getReturnType() == boolean.class) return false;
                return null;
              }));
        Gdx.files = (Files)Proxy.newProxyInstance(Files.class.getClassLoader(), new Class[]{Files.class},
                (p, method, a) -> new FileHandle((method.getName().equals("internal") ? "/game/core/src/main/assets/" : "") + a[0]));
        FileUtils.setDefaultFileProperties(Files.FileType.Local, "/tmp/profile/");
        Sample.INSTANCE.enable(false);
        com.badlogic.gdx.utils.GdxNativesLoader.load();
        com.watabou.noosa.Game.version = "3.2.3";
        com.watabou.noosa.Game.versionCode = 868;
        GamesInProgress.selectedClass = HeroClass.WARRIOR;
        Dungeon.seed = Long.parseLong(args[0]);
        Dungeon.init();
        Dungeon.depth = Integer.parseInt(args[1]);
        Dungeon.level = Dungeon.newLevel();
        Level floor = Dungeon.level;
        Dungeon.hero.pos = floor.entrance();
        Dungeon.hero.fieldOfView = floor.heroFOV;
        Dungeon.hero.viewDistance = floor.viewDistance;
        Dungeon.hero.flying = true;
        PathFinder.setMapSize(floor.width(), floor.height());
        HashSet<Integer> collected = new HashSet<>();
        Scanner in = new Scanner(System.in);
        String last = "-";
        while (true) {
            int pos = Dungeon.hero.pos;
            floor.updateFieldOfView(Dungeon.hero, floor.heroFOV);
            System.out.println("@exam " + pos + " " + collected.size() + " " +
                    (pos == floor.exit() ? 1 : 0) + " " + last);
            StringBuilder grid = new StringBuilder();
            for (int i = 0; i < floor.length(); i++) {
                floor.visited[i] |= floor.heroFOV[i];
                char symbol = '?';
                if (floor.visited[i]) {
                    if (!floor.passable[i]) symbol = '#';
                    else if (i == floor.exit()) symbol = '>';
                    else if (i == floor.entrance()) symbol = '<';
                    else if (treasure(floor, i) && !collected.contains(i)) symbol = '*';
                    else if (floor.map[i] == Terrain.DOOR) symbol = '+';
                    else symbol = '.';
                }
                grid.append(symbol);
                if ((i+1)%floor.width() == 0) grid.append((char)10);
            }
            System.out.print(grid);
            System.out.println("@end");
            System.out.flush();
            if (!in.hasNextLine()) break;
            String action = in.nextLine();
            last = "-";
            if (action.equals("take")) {
                if (treasure(floor, pos) && !collected.contains(pos)) {
                    Item item = floor.heaps.get(pos).pickUp();
                    if (item != null) {
                        last = item.getClass().getSimpleName();
                        collected.add(pos);
                    }
                }
            } else {
                int[] dx = {-1,0,1,-1,1,-1,0,1};
                int[] dy = {-1,-1,-1,0,0,1,1,1};
                int index = java.util.Arrays.asList("NW N NE W E SW S SE".split(" ")).indexOf(action);
                if (index < 0) throw new IllegalArgumentException("Unknown action");
                int next = pos + dx[index] + dy[index]*floor.width();
                if (next >= 0 && next < floor.length() && floor.adjacent(pos, next) && floor.passable[next])
                    Dungeon.hero.move(next, false);
            }
        }
    }

    static boolean treasure(Level floor, int position) {
        Heap heap = floor.heaps.get(position);
        return heap != null && heap.type == Heap.Type.HEAP && heap.peek() != null;
    }
}
