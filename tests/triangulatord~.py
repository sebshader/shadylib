import _phase


def test_wraps_its_phase(pd):
    """was clipped instead of wrapped on ARM"""
    _phase.check(pd, 'triangulatord~ 1 0', _phase.OUTSIDE,
                 lambda p: 4 * p - 1 if p < 0.5 else 3 - 4 * p)
