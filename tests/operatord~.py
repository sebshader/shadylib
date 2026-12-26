import math

import _phase


def test_wraps_its_phase(pd):
    """wrong beyond 64 cycles"""
    _phase.check(pd, 'operatord~ 1 0', _phase.OUTSIDE,
                 lambda p: math.sin(2 * math.pi * p))
