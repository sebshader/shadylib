import math

import _tables


def test_divisor_of_0_counts_as_1(pd):
    """was NaN"""
    p = pd.patch()
    fmod = p.obj('fmod~ 1', p.obj('sig~ 1.5'))
    p.at(0, '0', fmod, inlet=1)
    p.sample('out', fmod, 10)
    assert p.run().floats('out') == [0.5]


def test_matches_fmodf(pd):
    """including next to multiples of the divisor, where a rounded division is
    off by a whole period"""
    for divisor in (1, 0.1, 0.3, -0.7, 1000, 0.001):
        f = _tables.floats([divisor])[0]
        multiples = _tables.floats(k * f for k in range(-100, 100))
        # one float either side of each, and some ratios too big to take the
        # short way, each in a block of their own
        near = _tables.floats(x * (1 + side * 2 ** -23)
                              for side in (-1, 1) for x in multiples[::4])
        inputs = multiples + near + [0] * 20
        inputs += _tables.floats([1e12, -3e15, 7e20, 123456.78] + [0] * 60)
        found = _tables.through(pd, 'fmod~ %.9g' % f, inputs)
        for x, y in zip(inputs, found):
            assert y == math.fmod(x, f), (x, f, y, math.fmod(x, f))
