#!/bin/sh
# Build shadylib and "make install" it into OUTDIR/shadylib. That folder is
# the content of a binary package; sources are packaged by sources.sh.
# Rebuilds everything in the source folder.
#
# usage: scripts/build.sh OUTDIR [make arguments...]
# e.g.   scripts/build.sh /tmp/mac PDINCLUDEDIR=../pure-data/src arch="x86_64 arm64"
#        scripts/build.sh /tmp/win PDINCLUDEDIR=pd/src PDBINDIR=pd/bin \
#            PLATFORM=x86_64-w64-mingw32
set -eu

mkdir -p "$1"
out=$(cd "$1" && pwd)
shift
cd "$(dirname "$0")/.."

# -B: never reuse objects left over from a build for another target
make -B "$@" all
make "$@" PDLIBDIR="$out" objectsdir="$out" install
