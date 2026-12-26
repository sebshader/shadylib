import _tables


def test_ratios(pd):
    inputs = _tables.ramp(-60, 60)
    found = _tables.through(pd, 'transpose~', inputs)
    _tables.check(found, inputs, lambda x: 2 ** (x / 12), 1e-6, relative=True)


def test_octaves_are_exact(pd):
    octaves = range(-8, 9)
    inputs = _tables.floats([12 * n for n in octaves] + [0] * (64 - len(octaves)))
    found = _tables.through(pd, 'transpose~', inputs)
    assert found[:len(octaves)] == [2.0 ** n for n in octaves], found
