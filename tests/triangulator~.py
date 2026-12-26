import _accum


def triangle(p):
    return 4 * p - 1 if p < 0.5 else 3 - 4 * p


def test_adds_up_its_frequency(pd):
    """starts at 0, rising"""
    _accum.test_oscillator(pd, 'triangulator~', triangle, start=0.25)


def test_phase_message(pd):
    _accum.check_phase_message(pd, 'triangulator~', triangle, shift=0.25)
