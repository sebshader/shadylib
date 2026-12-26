"""Test externals in a headless Pd: build a patch, run it, and read back what it
printed or recorded.

    p = pd.patch()
    x = p.obj('fmod~ 1', p.obj('sig~ 1.5'))   # extra arguments are inputs
    p.sample('out', x, 10)                    # print the signal at 10 ms
    assert p.run().floats('out') == [0.5]

Time is in milliseconds from the moment DSP starts.
"""
import array
import os
import re
import struct
import subprocess
import tempfile

SR = 48000
BLOCK = 64


class PdError(AssertionError):
    pass


def ms(samples):
    """samples as milliseconds, for delay times"""
    return samples * 1000.0 / SR


def _number(x):
    return '%.9g' % x if isinstance(x, float) else str(x)


def _atoms(text):
    """escape the characters that end a line or a message in a patch file"""
    return _number(text).replace(';', ' \\;').replace(',', ' \\,')


class Box:
    def __init__(self, canvas, index):
        self.canvas, self.index = canvas, index


class Canvas:
    """the contents of a patch or subpatch"""

    def __init__(self, patch):
        self.patch = patch or self
        self.items = []
        self.wires = []

    def _add(self, item, inputs=()):
        self.items.append(item)
        box = Box(self, len(self.items) - 1)
        for inlet, source in enumerate(inputs):
            if source is None:
                continue
            outlet = 0
            if isinstance(source, tuple):
                source, outlet = source
            self.connect(source, box, outlet, inlet)
        return box

    def obj(self, text, *inputs):
        """an object box. Each further argument, a box or a (box, outlet)
        pair, is connected to the next inlet; None skips one"""
        return self._add(lambda: '#X obj 10 10 %s;\n' % _number(text), inputs)

    def msg(self, text, *inputs):
        return self._add(lambda: '#X msg 10 10 %s;\n' % _atoms(text), inputs)

    def sub(self, *inputs):
        """a subpatch; returns its box in this canvas and its contents. Wiring
        subpatches together with inlet~ and outlet~ fixes their DSP order"""
        inner = Canvas(self.patch)
        self.patch.subpatches += 1
        name = 'sub%d' % self.patch.subpatches
        box = self._add(lambda: '#N canvas 0 0 450 300 %s 0;\n%s'
                        '#X restore 10 10 pd %s;\n' % (name, inner.text(), name),
                        inputs)
        return box, inner

    # sampling and recording work on boxes in subpatches too
    def sample(self, label, box, *times, **options):
        self.patch.sample(label, box, *times, **options)

    def record(self, name, box, length, outlet=0):
        self.patch.record(name, box, length, outlet)

    def connect(self, source, box, outlet=0, inlet=0):
        assert source.canvas is self and box.canvas is self
        self.wires.append((source.index, outlet, box.index, inlet))

    def text(self):
        return (''.join(item() for item in self.items) +
                ''.join('#X connect %d %d %d %d;\n' % w for w in self.wires))


class Patch(Canvas):
    def __init__(self, pd):
        super().__init__(None)
        self.pd = pd
        self.subpatches = 0
        self.end = 0.0
        self.recordings = {}
        self._start = self.obj('loadbang')
        self.connect(self._start, self.msg('; pd dsp 1'))

    # -- input --------------------------------------------------------------
    def _timer(self, when):
        delay = self.obj('del %s' % _number(float(when)), self._start)
        self.end = max(self.end, when)
        return delay

    def at(self, when, message, box, inlet=0):
        """send a message to an inlet of a box in the top canvas"""
        msg = self.msg(message, self._timer(when))
        self.connect(msg, box, 0, inlet)

    def send(self, when, receiver, message):
        """send a message to a receive name"""
        self.msg('; %s %s' % (receiver, _number(message)), self._timer(when))

    def array(self, name, values):
        """a table holding values"""
        self.obj('array define %s %d' % (name, len(values)))
        self.msg('; %s 0 %s' % (name, ' '.join(_number(v) for v in values)),
                 self._start)

    # -- output -------------------------------------------------------------
    def watch(self, label, box, outlet=0):
        """print every message from an outlet"""
        canvas = box.canvas
        canvas.connect(box, canvas.obj('print %s' % label), outlet)

    def sample(self, label, box, *times, outlet=0):
        """print the value of a signal outlet at each of the times"""
        canvas = box.canvas
        snapshot = canvas.obj('snapshot~')
        canvas.connect(box, snapshot, outlet)
        self.watch(label, snapshot)
        for when in times:
            name = '__sample%d' % len(canvas.items)
            canvas.connect(canvas.obj('r %s' % name), snapshot)
            self.send(when, name, 'bang')

    def record(self, name, box, length, outlet=0):
        """keep the first length samples of a signal outlet"""
        canvas = box.canvas
        self.obj('array define %s %d' % (name, length))
        writer = canvas.obj('tabwrite~ %s' % name)
        canvas.connect(box, writer, outlet)
        canvas.connect(canvas.obj('r __start'), writer)
        self.recordings[name] = length
        self.end = max(self.end, ms(length) + 2 * ms(BLOCK))

    # -- running ------------------------------------------------------------
    def run(self, until=0, timeout=60, expected=None):
        """run the patch until "until" ms, or 10 ms past its last event.
        Raises on anything Pd reports as wrong, apart from lines matching the
        expected pattern"""
        if self.recordings:
            self.send(0, '__start', 'bang')
        finish = self.obj('t b b', self._timer(max(until, self.end + 10)))
        quit_ = self.msg('; pd quit')
        self.connect(finish, quit_, 0)
        for name in self.recordings:
            write = self.msg('write -wave -bytes 4 %s.wav %s' % (name, name))
            self.connect(finish, write, 1)
            self.connect(write, self.obj('soundfiler'))
        return self.pd.run(self, timeout, expected)


def _read_wave(path):
    with open(path, 'rb') as f:
        data = f.read()
    at = 12
    while at + 8 <= len(data):
        chunk, size = data[at:at + 4], struct.unpack('<I', data[at + 4:at + 8])[0]
        if chunk == b'data':
            values = array.array('f')
            values.frombytes(data[at + 8:at + 8 + size])
            return values
        at += 8 + size + (size & 1)
    raise PdError('no data in %s' % path)


class Result:
    def __init__(self, text, returncode, recordings):
        self.text, self.returncode, self._recordings = text, returncode, recordings

    def lines(self, label):
        """what was printed under a label, in order"""
        prefix = label + ': '
        return [line[len(prefix):] for line in self.text.split('\n')
                if line.startswith(prefix)]

    def floats(self, label):
        return [float(line.split()[-1]) for line in self.lines(label)]

    def samples(self, name):
        return self._recordings[name]


class Pd:
    def __init__(self, executable, paths):
        self.executable, self.paths = executable, paths

    def patch(self):
        return Patch(self)

    def run(self, patch, timeout, expected):
        with tempfile.TemporaryDirectory() as folder:
            name = os.path.join(folder, 'test.pd')
            with open(name, 'w') as f:
                f.write('#N canvas 0 0 450 300 12;\n' + patch.text())
            command = [self.executable, '-nogui', '-noaudio', '-batch',
                       '-noprefs', '-nostdpath', '-stderr', '-r', str(SR)]
            for path in self.paths:
                command += ['-path', path]
            environment = dict(os.environ)
            environment.setdefault('ASAN_OPTIONS', 'detect_leaks=0:halt_on_error=1')
            try:
                process = subprocess.run(command + ['-open', name],
                                         stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT,
                                         timeout=timeout, env=environment)
            except subprocess.TimeoutExpired:
                raise PdError('Pd did not finish in %g s' % timeout)
            text = process.stdout.decode('utf-8', 'replace')
            for line in text.split('\n'):
                wrong = re.search(r'AddressSanitizer|couldn\'t create|^error:|'
                                  r'no method for', line)
                if wrong and not (expected and re.search(expected, line)):
                    raise PdError(line.strip())
            if process.returncode:
                raise PdError('Pd exited with %d\n%s' %
                              (process.returncode, text[-2000:]))
            recordings = {}
            for array_name, length in patch.recordings.items():
                values = _read_wave(os.path.join(folder, array_name + '.wav'))
                assert len(values) == length, (len(values), length)
                recordings[array_name] = values
            return Result(text, process.returncode, recordings)
