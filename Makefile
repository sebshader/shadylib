# Makefile for shadylib

lib.name = shadylib

# add your .c source files, one object per file, to the SOURCES
# variable, help files will be included automatically, and for GUI
# objects, the matching .tcl file too
class.sources =          moop~.c           prepender.c       shadylook~.c \
bpbuzz~.c         neadsr~.c         rcombf~.c         tabread4hs~.c \
buzz~.c           nead~.c           rectoratord~.c    tcheb~.c \
delreadc~.c       near~.c           rectorator~.c     transpose~.c \
delwritec~.c      nrcombf~.c        rminus~.c         triangulatord~.c \
dsrand~.c         operatord~.c      rootinfo.c        triangulator~.c \
fmod~.c           operator~.c       rover~.c        list-relim.c \
highest~.c        phasorator~.c     sampphase~.c \
inrange.c         pib~.c            scaler.c          vdhs~.c \
pinb~.c           scaler~.c         voisim~.c 		  log2.c \
modf~.c           powclip~.c        shadylook.c		lag~.c \
multatord~.c	  siglinterp~.c		realpass~.c		noteson.c \
list-delim.c      synlets.c			frandom.c		array-redraw.c \
downsample~.c     ripbob~.c			syphon.c		percents.c \
iterate.c

# list all pd objects (i.e. myobject.pd) files here, and their helpfiles will
# be included automatically
datafiles = \
	lmap.pd_lua \
	$(wildcard *.pd) \
	$(wildcard *.txt) \
	$(empty)

datadirs = \
	manual

shared.sources = \
	libshadylib.c

# .. broke after pdlibbuilder 6.6.0
cflags = -DVERSION='"$(lib.version)"' -Wno-implicit-fallthrough

# set by check-asan
cflags += $(SANITIZE)
ldflags += $(SANITIZE)

DATE_FMT = %Y/%m/%d at %H:%M:%S UTC
ifdef SOURCE_DATE_EPOCH
    BUILD_DATE ?= $(shell date -u -d "@$(SOURCE_DATE_EPOCH)" "+$(DATE_FMT)" 2>/dev/null || date -u -r "$(SOURCE_DATE_EPOCH)" "+$(DATE_FMT)" 2>/dev/null || date -u "+$(DATE_FMT)")
endif
ifdef BUILD_DATE
cflags += -DBUILD_DATE='"$(BUILD_DATE)"'
endif

# include Makefile.pdlibbuilder from submodule directory 'pd-lib-builder'
PDLIBBUILDER_DIR=pd-lib-builder/
include $(PDLIBBUILDER_DIR)/Makefile.pdlibbuilder

# pd-lib-builder builds with -ffast-math, which lets the compiler assume that
# there is no NaN or infinity and drop tests for them. Pd turns that part off,
# and so do we. The flag only works after -ffast-math, hence after the include.
c.flags += -fno-finite-math-only

# rebuild when the shared header changes. pd-lib-builder doesn't track headers.
# This has to come after the include, or it would be the default target
$(class.sources:.c=.o) $(shared.sources:.c=.o): shadylib.h

install: install-examples

install-examples: all
	$(INSTALL_DIR) $(installpath)/examples/deprecated
	$(INSTALL_DATA) $(wildcard examples/deprecated/*) \
		"$(installpath)/examples/deprecated"
	$(INSTALL_DATA) $(wildcard examples/*.tcl examples/*.pd examples/*.pd_lua) \
		$(installpath)/examples

# "make check" runs the tests in tests/ against the externals built here.
#   TESTS="moop~ synlets"   only the tests for these objects
#   PD=/path/to/pd          the Pd to test with
PYTHON ?= python3

# Without PD: the Pd in PDDIR, or else in the default install location known to
# pd-lib-builder. It knows none for Linux, where tests/run.py looks for it
ifdef PDDIR
  pd.default = $(PDDIR)/bin/pd
else ifeq ($(system), Darwin)
  pd.default = $(patsubst %/src,%/bin/pd,$(pdincludepath))
endif
ifeq ($(system), Windows)
  pd.default = $(PDBINDIR)/pd.com
endif
PD ?= $(pd.default)
run.tests = $(PYTHON) tests/run.py $(if $(PD),--pd "$(PD)")

.PHONY: check check-asan
check: all
	$(run.tests) $(TESTS)

# the same with AddressSanitizer, which some tests need to see their bug. It
# builds a copy, leaving the normal build alone. PD has to be a Pd that was
# built with -fsanitize=address too
check-asan:
	@test "$(origin PD)" != file || { echo "check-asan needs PD=/path/to/a/pd\
	 built with -fsanitize=address"; exit 1; }
	rm -rf asan
	mkdir asan
	cp -R Makefile pd-lib-builder $(wildcard *.c *.h *-meta.pd) asan
	$(MAKE) -C asan SANITIZE="-fsanitize=address -g"
	$(run.tests) --lib asan $(TESTS)
