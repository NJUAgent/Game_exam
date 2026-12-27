#!/bin/sh
set -eu
mkdir -p /opt/spd /libgdx /game
fetch(){
    curl --retry 3 --max-time 240 -fsSL "$1" -o "$2"
    echo "$3  $2" | sha256sum -c -
}
fetch https://codeload.github.com/00-Evan/shattered-pixel-dungeon/tar.gz/refs/tags/v3.2.3 /tmp/spd.tar.gz ca5c3124680623fbc730227f510a57e2f32db84405b40c101272489583a51d2a
tar -xf /tmp/spd.tar.gz --strip-components=1 -C /game
cd /game
jar(){
    fetch "https://repo.maven.apache.org/maven2/$1.jar" "/libgdx/${1##*/}.jar" "$2"
}
jar com/badlogicgames/gdx/gdx/1.13.5/gdx-1.13.5 045207dd3e582360b487c60efa99e104e0ecde64d3fddcab394757537d1620db
jar com/badlogicgames/gdx/gdx-freetype/1.13.5/gdx-freetype-1.13.5 485e825e82bb40a8f32bb1e223e69c08d11df214fb56dad2f9bbfa57632e0087
jar com/badlogicgames/gdx/gdx-platform/1.13.5/gdx-platform-1.13.5-natives-desktop dc37a16fbb6d83690c90acd118cfbfce10b652dbd1559e30b4b9354215604ae8
jar com/badlogicgames/gdx/gdx-jnigen-loader/2.5.2/gdx-jnigen-loader-2.5.2 df81f23cfd6785c52d35e108eeaa3930f559d4d2770a6102e75ca7bfa6f9f27a
jar com/badlogicgames/gdx-controllers/gdx-controllers-core/2.2.4/gdx-controllers-core-2.2.4 04da67627b1a3646ef8f214c91d296742a7c05597dbc2167aaab09cbdcc77470
jar org/json/json/20170516/json-20170516 813f37e4820f1854e8a4eb4f80df94bf1b1f2ec6c3b72692f23ab9a556256af6
# Apply display-only hooks to the verified release before compiling.
python3 - <<'PYTHON'
from pathlib import Path

base = Path('/game/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon')


def patch(name, before, after):
    source = base / (name + '.java')
    text = source.read_text()
    if before not in text:
        raise ValueError('Missing UI hook in ' + name)
    source.write_text(text.replace(before, after))


# The desktop scene normally supplies a cell selector, health indicators and
# camera. No display exists in this process. Leave the action handlers intact.
patch('scenes/GameScene', 'public static void ready() {',
      'public static void ready() {\n        if (cellSelector == null) return;')
patch('scenes/GameScene', 'public static void resetKeyHold(){',
      'public static void resetKeyHold(){\n        if (cellSelector == null) return;')
patch('ui/AttackIndicator', 'instance.checkEnemies();', 'if (instance != null) instance.checkEnemies();')
patch('ui/AttackIndicator', 'if (target == null) return;',
      'if (target == null || instance == null) return;')
patch('ui/QuickSlotButton', 'TargetHealthIndicator.instance.target( target );',
      'if (TargetHealthIndicator.instance != null) TargetHealthIndicator.instance.target( target );')
patch('scenes/PixelScene', 'Camera.main.shake(magnitude, duration);',
      'if (Camera.main != null) Camera.main.shake(magnitude, duration);')
patch('effects/Pushing', 'Camera.main.panFollow(ch.sprite, 20f);',
      'if (Camera.main != null) Camera.main.panFollow(ch.sprite, 20f);')
patch('items/scrolls/ScrollOfTeleportation', 'ch.sprite.parent.add( new AlphaTweener',
      'if (ch.sprite.parent != null) ch.sprite.parent.add( new AlphaTweener')
patch('items/scrolls/ScrollOfTeleportation', 'if (Camera.main.followTarget() == ch.sprite)',
      'if (Camera.main != null && Camera.main.followTarget() == ch.sprite)')
patch('actors/hero/Hero', '((HeroSprite)sprite).sprint(',
      'if (sprite instanceof HeroSprite) ((HeroSprite)sprite).sprint(')
patch('actors/hero/Hero', 'GameScene.effectOverFog(new CheckedCell(curr, pos));',
      'if (sprite.parent != null) GameScene.effectOverFog(new CheckedCell(curr, pos));')
patch('actors/hero/Hero', 'heap.sprite.drop();', 'if (heap.sprite != null) heap.sprite.drop();')

# Keep the drop and only omit the item bounce animation. Death is recorded
# immediately after super.die(), before map reveal and campaign cleanup.
for name in ('actors/mobs/Mob', 'actors/mobs/Thief', 'levels/features/HighGrass'):
    patch(name, ').sprite.drop();', ');')
patch('actors/hero/Hero', 'reallyDie( cause );', 'if (sprite.parent != null) reallyDie( cause );')

# Let mobs use their normal off-screen attack path. The actual heroFOV still
# controls targeting, detection and observations. Finish missile callbacks
# synchronously so an effect that depends on impact still takes place.
patch('actors/Char', 'sprite.visible = Dungeon.level.heroFOV[pos];',
      'sprite.visible = sprite.parent != null && Dungeon.level.heroFOV[pos];')
patch('effects/MagicMissile', 'MagicMissile missile = ((MagicMissile)group.recycle',
      'if (group == null) { if (callback != null) callback.call(); return null; }\n'
      '        MagicMissile missile = ((MagicMissile)group.recycle')
patch('actors/blobs/SacrificialFire', 'curEmitter.pour(', 'if (curEmitter != null) curEmitter.pour(')
for name in ('emitter', 'floorEmitter'):
    source = base / 'scenes/GameScene.java'
    text = source.read_text()
    start = text.index('static synchronized Emitter ' + name + '()')
    end = text.index('return null;', start)
    source.write_text(text[:end] + 'return new Emitter();' + text[end+len('return null;'):])

# GameScene normally attaches a sprite and schedules each new monster.
# Retain both operations, including delayed spawns, with no desktop scene.
patch('scenes/GameScene', 'public static void add( Mob mob ) {', '''public static java.util.function.Consumer<Mob> headlessSprite;
    public static void add( Mob mob ) {''')
patch('scenes/GameScene', 'scene.addMobSprite(mob);\n\t\t\tActor.add(mob);', '''scene.addMobSprite(mob);
            Actor.add(mob);
        } else if (headlessSprite != null) {
            headlessSprite.accept(mob);
            Actor.add(mob);''')
patch('scenes/GameScene', 'scene.addMobSprite( mob );', '''if (scene != null) scene.addMobSprite( mob );
        else if (headlessSprite != null) headlessSprite.accept(mob);''')
PYTHON
find SPD-classes/src/main/java core/src/main/java services/src/main/java -name '*.java' > /tmp/sources
javac -encoding UTF-8 --release 11 -classpath '/libgdx/*' -d /opt/spd @/tmp/sources
