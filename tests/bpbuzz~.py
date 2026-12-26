import math


def test_pulse_width_modulation(pd):
    """could leave the second phase running backwards for good. Modulate the
    width fast, with "phase" messages too, then hold it and compare with an
    object that was never modulated"""
    p = pd.patch()
    frequency = p.obj('sig~ 8000')
    modulation = p.obj('+~ 0.5', p.obj('*~ 0.5', p.obj('osc~ 1900')))
    switch = p.obj('line~')     # 1: modulate, 0: hold the width at 0.5
    width = p.obj('+~', p.obj('*~', modulation, switch),
                  p.obj('+~ 0.5', p.obj('*~ -0.5', switch)))
    buzz = p.obj('bpbuzz~', frequency, width)
    steady = p.obj('bpbuzz~', frequency, p.obj('sig~ 0.5'))
    p.at(0, '1', switch)
    for number in range(20):
        p.at(50 + 7 * number, '%g' % (0.1 * number), buzz, inlet=2)
    p.at(300, '0', switch)
    p.at(350, '0', buzz, inlet=2)
    p.at(350, '0', steady, inlet=2)
    p.record('modulated', buzz, 24000)
    p.record('steady', steady, 24000)
    result = p.run()
    modulated, never = result.samples('modulated'), result.samples('steady')
    assert all(math.isfinite(v) and abs(v) <= 2.01 for v in modulated)
    worst = max(abs(a - b) for a, b in zip(modulated[18000:], never[18000:]))
    assert worst < 0.01, worst


def test_phase_just_below_0(pd):
    """read past a table: only AddressSanitizer sees that"""
    values = []
    for phase in ('-1e-20', '0'):
        p = pd.patch()
        buzz = p.obj('bpbuzz~', p.obj('sig~ 100'))
        p.at(0, phase, buzz, inlet=2)
        p.sample('out', buzz, 20)
        values.append(p.run().floats('out'))
    assert values[0] == values[1], values
