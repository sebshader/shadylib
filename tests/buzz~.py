import math


def value(pd, creation, frequency, phase=None):
    p = pd.patch()
    buzz = p.obj(creation, p.obj('sig~ %g' % frequency))
    if phase is not None:
        p.at(0, '%g' % phase, buzz, inlet=2)
    p.sample('out', buzz, 20)
    return p.run().floats('out')[0]


def test_0_hz_without_a_harmonic_limit(pd):
    """was NaN"""
    for creation in ('buzz~', 'buzz~ 0'):
        found = value(pd, creation, 0, phase=0.5)
        assert math.isfinite(found), (creation, found)


def test_phase_just_below_0(pd):
    """read past a table: only AddressSanitizer sees that"""
    for creation in ('buzz~', 'buzz~ 1000'):
        assert (value(pd, creation, 100, phase=-1e-20) ==
                value(pd, creation, 100, phase=0)), creation
