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
find SPD-classes/src/main/java core/src/main/java services/src/main/java -name '*.java' > /tmp/sources
javac -encoding UTF-8 --release 11 -classpath '/libgdx/*' -d /opt/spd @/tmp/sources
