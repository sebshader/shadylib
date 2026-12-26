"""Shared by the tests that put a whole table of values through a signal
object."""
import array
import math

import pdtest


def floats(values):
    """values as Pd's floats hold them"""
    return list(array.array('f', values))


def through(pd, creation, *inputs, outlet=0):
    """the output of an object fed the tables of values, one for each of its
    signal inlets"""
    p = pd.patch()
    start = p.obj('r __start')
    players = []
    for number, values in enumerate(inputs):
        p.array('in%d' % number, values)
        players.append(p.obj('tabplay~ in%d' % number, start))
    p.record('out', p.obj(creation, *players), len(inputs[0]), outlet)
    return list(p.run().samples('out'))


def ramp(low, high, length=4 * pdtest.BLOCK):
    return floats(low + (high - low) * i / (length - 1) for i in range(length))


def check(found, inputs, expected, tolerance, relative=False):
    for x, y in zip(inputs, found):
        wanted = expected(x)
        allowed = tolerance * abs(wanted) if relative else tolerance
        assert math.isclose(y, wanted, rel_tol=0, abs_tol=allowed), (x, y, wanted)
