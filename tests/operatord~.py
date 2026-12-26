import math

import _phase
import _tables


def sine(p):
    return math.sin(2 * math.pi * p)


def test_wraps_its_phase(pd):
    """wrong beyond 64 cycles"""
    _phase.check(pd, 'operatord~ 1 0', _phase.OUTSIDE, sine)


def test_sine(pd):
    inputs = _tables.ramp(-1.5, 1.5)
    found = _tables.through(pd, 'operatord~ 1 0', inputs)
    _tables.check(found, inputs, sine, 5e-7)


def test_huge_phase(pd):
    """a float this big is a whole number of cycles"""
    inputs = _tables.floats([1e12, -1e12, 3e20, -16777216] + [0] * 60)
    found = _tables.through(pd, 'operatord~ 1 0', inputs)
    assert found[:4] == [0, 0, 0, 0], found[:4]


def test_scale_and_offset_from_signals(pd):
    inputs = _tables.ramp(0, 1)
    scale, offset = _tables.ramp(2, 3), _tables.ramp(-1, 1)
    found = _tables.through(pd, 'operatord~', inputs, scale, offset)
    for x, a, b, y in zip(inputs, scale, offset, found):
        assert abs(y - (a * sine(x) + b)) < 2e-6, (x, a, b, y)
