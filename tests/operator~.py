import math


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
    assert error(recording(pd, 100), 100) < 0.001


def test_pitch_in_large_blocks(pd):
    """was wrong above about 64 cycles per block"""
    found = error(recording(pd, 1000, block=4096), 1000)
    assert found < 0.001, found


def test_large_phase_value(pd):
    found = error(recording(pd, 0, phase=100.25), 0, 0.25)
    assert found < 0.001, found
