import math

import _tables


def test_huge_center_frequency(pd):
    """could crash"""
    for center in ('1e30', '1e38'):
        p = pd.patch()
        large = p.obj('sig~ %s' % center)
        # 1e38 times 10 overflows to infinity
        infinite = p.obj('*~ %d' % (10 if center == '1e38' else 1), large)
        voisim = p.obj('voisim~ 0.5 1', p.obj('sig~ 100'), infinite)
        p.sample('out', voisim, 100)
        assert math.isfinite(p.run().floats('out')[0])


def test_sine_squared(pd):
    """with no fundamental it's sine squared at the center frequency"""
    center = 1234.5
    found = _tables.through(pd, 'voisim~ 1 1', _tables.floats([0] * 512),
                            _tables.floats([center] * 512))
    for i, y in enumerate(found):
        assert abs(y - math.sin(math.pi * center * i / 48000) ** 2) < 1e-4, (i, y)


def steady(fundamental, center, decay, duty, length):
    """the output for frequencies that don't change, worked out from the time
    since the start: each pulse fades in as room for it opens up"""
    conv = _tables.floats([1 / 48000])[0]
    outer, inner = _tables.floats([fundamental * conv, center * conv])
    ratio = inner / outer
    latest = min(1 - 1 / ratio, duty)
    for n in range(length):
        pulse, phase = divmod(n * outer % 1 * ratio, 1)
        amp = 1
        for k in range(1, int(pulse) + 1):
            amp *= decay * min(max((latest - k / ratio) * ratio, 0), 1)
        yield amp * math.sin(math.pi * phase) ** 2


def test_every_period_is_the_same(pd):
    """the period is no whole number of samples, and the pulses keep their
    places and heights within it all the same"""
    for center, ratio, duty in ((1100, 5.5, 1), (3100, 5.5, 1),
                                (9000, 5.5, 1), (3100, 7.3, 0.5)):
        fundamental = _tables.floats([center / ratio])[0]
        found = _tables.through(pd, 'voisim~ 0.8 %g' % duty,
                                _tables.floats([fundamental] * 2048),
                                _tables.floats([center] * 2048))
        wanted = steady(fundamental, center, 0.8, duty, 2048)
        for i, (y, w) in enumerate(zip(found, wanted)):
            assert abs(y - w) < 1e-3, (center, ratio, duty, i, y, w)


def test_faded_pulse_leaves_later_ones_alone(pd):
    """the center frequency rises during a pulse that barely fitted"""
    # 480 samples a period: the second pulse starts at 192, at half height
    found = _tables.through(pd, 'voisim~ 1 1', _tables.floats([100] * 448),
                            _tables.floats([250] * 256 + [1000] * 192))
    assert abs(max(found[192:385]) - 0.5) < 0.01, max(found[192:385])
    # the one after it has all the room it needs
    assert abs(max(found[385:432]) - 1) < 0.01, max(found[385:432])
