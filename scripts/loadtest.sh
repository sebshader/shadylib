#!/bin/sh
# Check that Pd can create every external in a built library folder.
#
# usage: scripts/loadtest.sh PD LIBDIR EXT
# e.g.   scripts/loadtest.sh pd out/shadylib pd_linux
set -eu

pd=$1
root=$(cd "$(dirname "$0")/.." && pwd)
lib=$(cd "$2" && pwd)
ext=$3
# on Windows (git bash) Pd needs a native path
if command -v cygpath >/dev/null 2>&1; then lib=$(cygpath -m "$lib"); fi

work=$(mktemp -d)
cd "$work"

names=""
count=0
for f in "$lib"/*."$ext"; do
    n=$(basename "$f" ".$ext")
    if [ "$n" = libshadylib ]; then continue; fi
    names="$names $n"
    count=$((count + 1))
done

# one external per source file in the repository, apart from the shared library
expected=$(($(ls "$root"/*.c | wc -l) - 1))
if [ "$count" -ne "$expected" ]; then
    echo "::error::found $count .$ext externals, expected $expected"
    exit 1
fi

{
    echo '#N canvas 0 0 600 600 12;'
    y=10
    for n in $names; do
        echo "#X obj 10 $y $n;"
        y=$((y + 20))
    done
} > load.pd

cat > quit.pd <<'EOF'
#N canvas 0 0 200 200 12;
#X obj 10 10 loadbang;
#X obj 10 40 del 500;
#X msg 10 70 \; pd quit;
#X connect 0 0 1 0;
#X connect 1 0 2 0;
EOF

"$pd" -noprefs -nogui -noaudio -nomidi -stderr -verbose -path "$lib" \
    -open load.pd -open quit.pd > log.txt 2>&1 < /dev/null || true

failed=0
for n in $names; do
    if ! grep -qF "/$n.$ext and succeeded" log.txt; then
        echo "::error::$n.$ext did not load"
        failed=1
    fi
done
if grep -q "couldn't create" log.txt; then failed=1; fi

if [ "$failed" -ne 0 ]; then
    grep -iE "couldn't create|error|undefined|symbol" log.txt | head -8 |
        sed 's/^/::error::/'
    exit 1
fi
echo "all $count externals loaded"
