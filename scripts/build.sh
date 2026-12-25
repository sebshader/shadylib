#!/bin/sh
# Build shadylib and stage a deken-ready folder in OUTDIR/shadylib,
# including the sources. Run from a clean checkout.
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

make "$@" all
make "$@" PDLIBDIR="$out" objectsdir="$out" install

pkg="$out/shadylib"
cp ./*.c shadylib.h Makefile "$pkg/"
mkdir -p "$pkg/pd-lib-builder"
cp pd-lib-builder/* "$pkg/pd-lib-builder/"
