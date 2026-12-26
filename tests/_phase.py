"""Shared by the tests of the oscillators driven by a phase signal."""


def value(pd, creation, phase):
    p = pd.patch()
    p.sample('out', p.obj(creation, p.obj('sig~ %.9g' % phase)), 10)
    return p.run().floats('out')[0]


def check(pd, creation, phases, expected):
    """expected: the output as a function of a phase from 0 to 1"""
    for phase in phases:
        found, wanted = value(pd, creation, phase), expected(phase % 1.0)
        assert abs(found - wanted) < 0.001, (creation, phase, found, wanted)


OUTSIDE = (0.125, 1.125, -0.875, 100.125, -99.875)
