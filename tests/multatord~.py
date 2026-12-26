import math

import _phase

WAVES = (lambda p: math.sin(2 * math.pi * p),
         lambda p: 1 if p < 0.5 else -1,
         lambda p: 4 * p - 1 if p < 0.5 else 3 - 4 * p,
         lambda p: 2 * p - 1)


def test_wraps_its_phase(pd):
    """was clipped instead of wrapped on ARM; the sine was wrong beyond 64
    cycles"""
    for number, wave in enumerate(WAVES):
        _phase.check(pd, 'multatord~ 1 0 %d' % number, _phase.OUTSIDE, wave)
