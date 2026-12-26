import _accum


def square(p):
    return 1 if p < 0.5 else -1


def test_adds_up_its_frequency(pd):
    _accum.test_oscillator(pd, 'rectorator~', square, edges=(0, 0.5))


def test_phase_message(pd):
    _accum.check_phase_message(pd, 'rectorator~', square)
