#!/bin/sh
set -eu
archive=source.tar.gz
if [ ! -e "$archive" ]; then
    node -e '
      const fs = require("node:fs");
      const {EnvHttpProxyAgent, fetch} = require("undici");
      fetch("https://codeload.github.com/tailuge/billiards/tar.gz/cd1a9ce98bef06f94bd6921e5aae059e50724ba3",
            {dispatcher: new EnvHttpProxyAgent()}).then(async r => {
        if (!r.ok) throw Error(r.status);
        fs.writeFileSync("source.tar.gz", Buffer.from(await r.arrayBuffer()));
      });
    '
fi
echo 'b0933c38ea9c9a14eff64525e455c441f5f326d9cb2d1482e665031e7db9216f  source.tar.gz' | sha256sum -c -
mkdir -p upstream
tar -xzf "$archive" --strip-components=1 -C upstream
./node_modules/.bin/esbuild engine.ts --bundle --platform=node --format=esm --legal-comments=eof --outfile=engine.mjs
