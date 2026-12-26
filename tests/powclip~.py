import math

import _tables

# loud and quiet, both signs, and past the clipping point
INPUTS = _tables.floats(
    [sign * x for sign in (1, -1) for x in
     [0, 1e-6, 1e-4, 0.0005, 0.001, 0.01, 0.1, 0.3, 0.5, 0.7, 0.9, 0.999,
      1, 1.5, 100]] + [i / 97 - 0.5 for i in range(98)])


def clipped(x, curve):
    a = min(abs(x), 1)
    if curve <= 0 or a == 0:
        y = a
    elif curve >= 1:
        y = a - a * math.log(a)
    else:
        y = (a - curve * a ** (1 / curve)) / (1 - curve)
    return math.copysign(y, x)


def test_curve(pd):
    """a curve of 1 or more made quiet input too low"""
    for curve in (-1, 0, 0.001, 0.25, 0.5, 0.9, 0.999, 1, 2):
        found = _tables.through(pd, 'powclip~ %g' % curve, INPUTS)
        _tables.check(found, INPUTS,
                      lambda x: clipped(x, _tables.floats([curve])[0]), 2e-6)


def test_curve_from_a_signal(pd):
    values = (-1, 0, 0.001, 0.25, 0.5, 0.9, 0.999, 1, 2)
    curves = _tables.floats(values[i % len(values)]
                            for i in range(len(INPUTS)))
    found = _tables.through(pd, 'powclip~', INPUTS, curves)
    for x, curve, y in zip(INPUTS, curves, found):
        assert abs(y - clipped(x, curve)) < 2e-6, (x, curve, y)


def test_curve_close_to_1(pd):
    """lost precision on ARM"""
    for curve in ('0.99999', '0.999999'):
        p = pd.patch()
        p.sample('out', p.obj('powclip~ %s' % curve, p.obj('sig~ 0.5')), 10)
        found = p.run().floats('out')[0]
        assert abs(found - 0.5 * (1 + math.log(2))) < 1e-4, (curve, found)
