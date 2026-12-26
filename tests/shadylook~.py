import math

import _tables

OBJECTS = ['shadylook', 'shadylook~']

END = 2047 / 2048  # where the curves finish
CURVES = {
    'rexp': lambda u: (math.exp(u * math.log(0.001)) - 0.001) / 0.999,
    'gauss': lambda u: math.exp(-16 * u * u),
    'cauchy': lambda u: 1 / (1 + 1024 * u * u),
}


def curve(name):
    return lambda x: CURVES[name](min(max(x / END, 0), 1))


def test_signal_curves(pd):
    inputs = _tables.ramp(-0.5, 1.5)
    for name in CURVES:
        found = _tables.through(pd, 'shadylook~ %s' % name, inputs)
        _tables.check(found, inputs, curve(name), 1e-6)


def test_ends_are_exact(pd):
    inputs = _tables.floats([-1, 0, END, 1, 2] + [0] * 59)
    ends = {'rexp': 0, 'gauss': CURVES['gauss'](1), 'cauchy': 1 / 1025}
    for name, last in ends.items():
        found = _tables.through(pd, 'shadylook~ %s' % name, inputs)
        assert found[:2] == [1, 1], (name, found[:2])
        for y in found[2:5]:
            assert abs(y - last) < 1e-7, (name, y, last)
    assert _tables.through(pd, 'shadylook~ rexp', inputs)[3] == 0


def test_control_curves(pd):
    for name in CURVES:
        p = pd.patch()
        look = p.obj('shadylook %s' % name)
        p.watch('out', look)
        for when, x in enumerate((0, 0.25, 0.75, 1)):
            p.at(when, '%g' % x, look)
        found = p.run().floats('out')
        for x, y in zip((0, 0.25, 0.75, 1), found):
            assert abs(y - curve(name)(x)) < 1e-5, (name, x, y)
