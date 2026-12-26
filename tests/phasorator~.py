import _accum


def saw(p):
    return p


def test_adds_up_its_frequency(pd):
    _accum.test_oscillator(pd, 'phasorator~', saw, edges=(0,))


def test_phase_message(pd):
    _accum.check_phase_message(pd, 'phasorator~', saw)
