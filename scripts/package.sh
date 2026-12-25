#!/bin/sh
# Make a deken package from a folder staged by build.sh or sources.sh.
# The version comes from shadylib-meta.pd.
#
# usage: scripts/package.sh STAGEDIR OUTDIR
# e.g.   scripts/package.sh /tmp/mac/shadylib dist
set -eu

root=$(cd "$(dirname "$0")/.." && pwd)
version=$(sed -n 's/^#X text [0-9]* [0-9]* VERSION \(.*\);$/\1/p' \
    "$root/shadylib-meta.pd")

mkdir -p "$2"
deken package --version "$version" --no-sign-gpg --output-dir "$2" \
    --objects "$root/shadylib-objects.txt" "$1"
