Tests
=====

Each test builds a patch, runs it in a headless Pd and checks what it prints or
records. They need Python 3 and a Pd, and nothing else.

    make check                          # everything: do this before a release
    make check TESTS=moop~              # one object
    make check TESTS="buzz~ synlets"    # a few
    make check PD=/path/to/pd           # choose the Pd

Without PD, the Pd in PDDIR is used, or else the one in the default install
location: /Applications on macOS, "Program Files" on Windows, /usr/local/bin or
/usr/bin on Linux, and failing those, `pd` on the PATH. A change to libshadylib.c or shadylib.h can affect any
object, so run everything after one.

To test a build in another folder without rebuilding this one:

    python3 tests/run.py --lib /path/to/build [object ...]

Memory errors
-------------

Reading past a table or a string often changes nothing that a test can see.
`make check-asan PD=/path/to/pd` builds a copy in asan/ with AddressSanitizer
and runs the tests there. Pd must be built with -fsanitize=address too, for
example:

    ./configure CFLAGS="-fsanitize=address -g" LDFLAGS="-fsanitize=address"

Adding a test
-------------

Put it in the file named after the object. A file that covers several objects
lists them in OBJECTS, so that any of them selects it. A test is a function
`test_something(pd)`; see pdtest.py for what `pd.patch()` offers. Files whose
names start with "_" are shared helpers. Before committing a test for a bug,
check that it fails without the fix.
