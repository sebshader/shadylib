"""Shared by the tests of the comb and allpass filters."""
import math

import pdtest

# 2 ms
SAMPLES = 96


def arrival(pd, creation):
    """the sample at which the delayed input first shows, with input 1"""
    p = pd.patch()
    p.record('out', p.obj(creation, p.obj('sig~ 1')), 400)
    out = p.run().samples('out')
    return next((i for i, v in enumerate(out) if abs(v - out[0]) > 0.2), None)


def after_nan(pd, creation, inlet):
    """send NaN to the feedback inlet for a while; the output long after"""
    p = pd.patch()
    filtered = p.obj(creation, p.obj('sig~ 1'))
    large = p.obj('sig~')
    product = p.obj('*~ 1e38', large)
    # infinity minus infinity is NaN, and 0 minus 0 leaves the 0.5
    p.connect(p.obj('+~ 0.5', p.obj('-~', product, product)), filtered, 0, inlet)
    p.at(100, '1e38', large)
    p.at(200, '0', large)
    p.sample('out', filtered, 1000)
    value = p.run().floats('out')[0]
    assert math.isfinite(value) and value != 0, value
    return value


def tail(pd, creation, when):
    """the output long after the input stops"""
    p = pd.patch()
    source = p.obj('sig~ 1')
    p.sample('out', p.obj(creation, source), when)
    p.at(50, '0', source)
    return p.run(until=when + 10).floats('out')[0]


ms = pdtest.ms
