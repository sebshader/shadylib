#!/bin/sh
# Stage the library's source in OUTDIR/shadylib, for the Sources package:
# every file tracked by git, except pd-lib-builder (a separate project) and
# the packaging tooling.
#
# usage: scripts/sources.sh OUTDIR
set -eu

mkdir -p "$1/shadylib"
out=$(cd "$1/shadylib" && pwd)
cd "$(dirname "$0")/.."

git ls-files -z -- . ':!pd-lib-builder' ':!scripts' ':!debian' ':!.github' \
    ':!.gitignore' ':!.gitattributes' |
    tar --null -T - -cf - | tar -xf - -C "$out"
