import _accum
import _tables


def held(inputs, start):
    """the phase and frequency of each sample, reading a new frequency after
    each cycle, or at once after 0"""
    phase, frequency, wrapped, found = 0.0, start, False, []
    for f in inputs:
        if wrapped or (frequency == 0 and f != 0):
            frequency = f
        found.append((phase, frequency))
        phase += frequency / _accum.SR
        wrapped = not 0 <= phase < 1
        phase %= 1.0
    return found


def outputs(pd, creation, inputs):
    return [_tables.through(pd, creation, inputs, outlet=n) for n in (0, 1)]


def test_holds_its_frequency_for_a_cycle(pd):
    # a new frequency every sample, with a stretch of 0
    inputs = _accum.frequencies()
    inputs[200:260] = [0] * 60
    for start in (5000, -5000):
        phase, frequency = outputs(pd, 'sampphase~ %d' % start, inputs)
        wanted = held(inputs, start)
        assert frequency == [f for _, f in wanted]
        _accum.check(phase, [p for p, _ in wanted], lambda p: p, edges=(0,))


def test_follows_its_frequency_when_not_holding(pd):
    inputs = _accum.frequencies()
    phase, frequency = outputs(pd, 'sampphase~ 0 1', inputs)
    assert frequency == inputs
    _accum.check(phase, _accum.phases(inputs), lambda p: p, edges=(0,))


def test_phase_message(pd):
    """a phase outside one cycle also reads a new frequency"""
    for phase, wanted in ((0.25, 100), (1.25, 200), (-0.75, 200)):
        p = pd.patch()
        frequency = p.obj('sig~ 100')
        phasor = p.obj('sampphase~ 100', frequency)
        p.at(1, '200', frequency)
        p.at(2, '%g' % phase, phasor, inlet=1)
        p.sample('held', phasor, 5, outlet=1)
        assert p.run().floats('held') == [wanted], phase


def test_holds_a_new_frequency_after_a_wrap_at_a_block_end(pd):
    """at 750 Hz, one cycle per block at 48 kHz, it never read one again"""
    p = pd.patch()
    frequency = p.obj('sig~ 750')
    phasor = p.obj('sampphase~ 750', frequency)
    p.sample('held', phasor, 200, outlet=1)
    p.at(100, '375', frequency)
    assert p.run().floats('held') == [375]


def test_whole_periods_read_on_time(pd):
    """holding, a new frequency is read right after each cycle"""
    for frequency, period in ((1000, 48), (500, 96), (300, 160),
                              (-1000, 48), (-500, 96), (-300, 160)):
        inputs = _tables.floats([frequency] * 4096)
        phase = _tables.through(pd, 'sampphase~ %d' % frequency, inputs)
        late = [i for i, y in enumerate(phase)
                if abs(y - (i % period if frequency > 0 else -i % period)
                       / period) > 1e-4]
        assert not late, (frequency, late[:4])


def test_stands_still_at_0(pd):
    """holding 0, the phase does not move at all, whether it started at 0 or
    read it after a cycle"""
    for start, inputs, first in ((0, [0] * 4096, 0),
                                 (12000, [12000] * 4 + [0] * 4092, 4)):
        phase = _tables.through(pd, 'sampphase~ %d' % start, inputs)
        moved = [i for i in range(first, len(phase)) if phase[i] != phase[first]]
        assert not moved, (start, moved[:4])


def test_tiny_negative_frequency_goes_down(pd):
    """from 0, straight to the top of the cycle"""
    inputs = _tables.floats([-1e-10] * 64)
    phase = _tables.through(pd, 'sampphase~ -1e-10', inputs)
    assert phase[0] == 0 and min(phase[1:]) > 0.5, phase[:4]
