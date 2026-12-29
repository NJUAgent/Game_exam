#!/bin/sh
# Compile the pinned native engines and the upstream Pygame bridge.
set -eu
archive=$1
destination=$2
echo "3a308bf33f13b65a8cc11193d9eb04e10061bffe4b04ee8d50360efe1e2b84c6  $archive" | sha256sum -c -
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
tar -xzf "$archive" --strip-components=1 -C "$build"
cd "$build"
python_config=${PYTHON_CONFIG:-python3-config}
includes=$("$python_config" --includes)
mkdir -p "$destination/rlp/lib" "$destination/licenses"
cp rlp/*.py "$destination/rlp/"
cp -r rlp/envs "$destination/rlp/"
cp LICENSE "$destination/licenses/RLP"
cp puzzles/LICENCE "$destination/licenses/Simon-Tatham"

# The upstream font callback declares a return value and its caller uses it.
# Supply the missing return so optimized builds can render numbered tiles.
sed -i '/if (fe->fonts\[index\]\.font == NULL)/{n;a\    return fe->fonts[index].font;
}' rlp/pygame.c

# get_py_calls receives borrowed references from the module dictionary. Its
# cleanup releases them, so give each callback one owned reference.
sed -i '/^    py_obj = PyDict_GetItemString/a\    Py_XINCREF(py_obj); \\' rlp/pygame.c
sed -i '/^    Py_DECREF(pDict);/d; 0,/^    Py_XDECREF(fe->py_calls->pDrawText);$/{/^    Py_XDECREF(fe->py_calls->pDrawText);$/d;}' rlp/pygame.c

# Upstream's headless Pygame frontend does not require GTK or desktop icons.
# shellcheck disable=SC2086
cc -O2 -shared -fPIC $includes -Ipuzzles rlp/pygame.c \
    $(printf 'puzzles/%s.c ' combi divvy drawing dsf findloop grid latin laydomino \
        loopgen malloc matching midend misc penrose hat ps random sort tdq tree234 version printing) \
    -lm -o "$destination/rlp/lib/libcommon_pygame.so"
cc -O2 -shared -fPIC -Ipuzzles puzzles/blackbox.c puzzles/no-icon.c \
    -L"$destination/rlp/lib" -lcommon_pygame -Wl,-rpath,'$ORIGIN' -lm \
    -o "$destination/rlp/lib/libblackbox.so"
# shellcheck disable=SC2086
cc -O2 -shared -fPIC $includes rlp/constants/puzzle_constants.c \
    -o "$destination/rlp/constants$("$python_config" --extension-suffix)"
