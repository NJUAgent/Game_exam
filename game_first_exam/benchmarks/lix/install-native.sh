#!/bin/sh
set -eu

# Usage: install-native.sh LIX_SOURCE_TARBALL INSTALL_DIRECTORY [DUB_ARCHIVE_DIR]
# The optional archive directory also allows an offline build.
source_archive=$1
install_dir=$2
archive_dir=${3:-}
benchmark_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
build_dir=$(mktemp -d)
trap 'rm -rf "$build_dir"' EXIT
mkdir -p "$build_dir/source" "$install_dir"
tar -xzf "$source_archive" --strip-components=1 -C "$build_dir/source"
export DUB_HOME="$build_dir/dub"
while read -r name version repo commit sha256; do
    mkdir -p "$build_dir/$name"
    tarball="$build_dir/$name.tar.gz"
    if [ -n "$archive_dir" ]; then
        cp "$archive_dir/$name.tar.gz" "$tarball"
    else
        curl -fsSL --retry 3 "https://codeload.github.com/$repo/tar.gz/$commit" -o "$tarball"
    fi
    printf '%s  %s\n' "$sha256" "$tarball" | sha256sum -c -
    tar -xzf "$tarball" --strip-components=1 -C "$build_dir/$name"
    dub add-local "$build_dir/$name" "$version"
done < "$benchmark_dir/dub-archives.txt"

cd "$build_dir/source"
cp "$benchmark_dir/bridge.d" src/exam_bridge.d
sed -i '/^    Cmdargs cmdargs = new Cmdargs(args);$/i\    if (args.length > 1 \&\& args[1] == "--exam") { import exam_bridge; runExam(args); return; }' src/main.d
# Debian uses unversioned linker names. List all direct Allegro dependencies.
sed -i '/"libs-posix": \[/a\        "allegro", "allegro_audio", "allegro_font", "allegro_main",' dub.json
sed -i 's/-5",/",/' dub.json
dub build -b release --compiler=ldc2 --skip-registry=all
cp -R data images bin "$install_dir/"
cp doc/copying.txt "$install_dir/COPYING"
