import math

import _tables


def recording(pd, frequency, block=64, phase=None, length=8192):
    p = pd.patch()
    box, inner = p.sub()
    inner.obj('block~ %d' % block)
    operator = inner.obj('operator~ 1 0', inner.obj('sig~ %g' % frequency))
    if phase is not None:
        inner.connect(inner.obj('r phase'), operator, 0, 3)
        p.send(0, 'phase', phase)
    inner.record('out', operator, length)
    return p.run().samples('out')


def error(samples, frequency, phase=0.0):
    """how far from a cosine"""
    return max(abs(v - math.cos(2 * math.pi * (frequency * i / 48000.0 + phase)))
               for i, v in enumerate(samples))


def test_starts_as_a_cosine(pd):
    assert error(recording(pd, 100), 100) < 1e-6


def test_pitch_in_large_blocks(pd):
    """was wrong above about 64 cycles per block"""
    found = error(recording(pd, 1000, block=4096), 1000)
    assert found < 1e-6, found


def test_blocks_of_any_size(pd):
    """the phases are added up four at a time"""
    for block in (1, 2, 4, 128):
        found = error(recording(pd, -1234.5, block=block, length=512), -1234.5)
        assert found < 1e-6, (block, found)


def test_large_phase_value(pd):
    for phase in (100.25, -99.75):
        found = error(recording(pd, 0, phase=phase), 0, 0.25)
        assert found < 1e-6, (phase, found)


def expected(frequencies):
    """the cosine of the running total of the frequencies"""
    total, found = 0.0, []
    for f in frequencies:
        found.append(math.cos(2 * math.pi * total))
        total += f / 48000.0
    return found


def test_frequency_modulation(pd):
    """with scale and offset from signals too"""
    frequencies = _tables.ramp(-20000, 100000, 512)
    scale, offset = _tables.ramp(2, 3, 512), _tables.ramp(-1, 1, 512)
    found = _tables.through(pd, 'operator~', frequencies, scale, offset)
    for c, a, b, y in zip(expected(frequencies), scale, offset, found):
        assert abs(y - (a * c + b)) < 3e-6, (c, a, b, y)


def test_recovers_from_a_huge_frequency(pd):
    inputs = _tables.floats([1e38, -1e38] + [100] * 254)
    found = _tables.through(pd, 'operator~ 1 0', inputs)
    assert all(-1.000001 <= y <= 1.000001 for y in found), found[:8]
