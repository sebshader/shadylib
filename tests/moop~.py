def run(pd, events, samples, outlet, onset=None):
    """play a ramp table, sending (time, message) events; returns an outlet's
    value at each of the sample times. Outlets: 0 audio, 1 phase, 2 position"""
    p = pd.patch()
    p.array('ramp', list(range(1024)))
    moop = p.obj('moop~ 1000 0 ramp')
    if onset is not None:
        p.connect(p.obj('sig~ %g' % onset), moop, 0, 1)
    for when, message in events:
        p.at(when, message, moop)
    p.sample('out', moop, *samples, outlet=outlet)
    return p.run().floats('out')


PHASE, POSITION = 1, 2


def test_period_0_stops_and_can_be_restarted(pd):
    """the phase became infinite, for good"""
    events = [(10, 'times 100 x'), (100, 'period 0'), (200, 'times 100')]
    held, held_later, restarted = run(pd, events, [150, 180, 255], POSITION)
    assert held == held_later, (held, held_later)
    assert 0 < restarted < 3000, restarted
    for phase in run(pd, events, [150, 255], PHASE):
        assert 0 <= phase < 1, phase


def test_loop_stopped_partway_resumes(pd):
    for stop in ('times 0', 'period 0'):
        events = [(10, 'times 100 x'), (100, stop), (200, 'times 100 x')]
        stopped, resumed = run(pd, events, [150, 255], POSITION)
        fresh = run(pd, [(200, 'times 100')], [255], POSITION)[0]
        assert abs(resumed - (stopped + fresh) % 4800) <= 1, (stop, stopped, resumed)


def test_finished_loop_starts_over(pd):
    """read on past the end of the loop"""
    fresh = run(pd, [(200, 'times 100')], [255], POSITION)
    for first in ('times 100', 'times 30 2'):
        found = run(pd, [(10, first), (200, 'times 100 x')], [255], POSITION)
        assert found == fresh, (first, found, fresh)


def test_position_just_below_0_holds_the_first_value(pd):
    """overshot it. The first point read is number 1 of the table"""
    p = pd.patch()
    p.array('ramp', list(range(1024)))
    moop = p.obj('moop~ 1000 0 ramp', None, p.obj('sig~ -0.5'))
    p.at(0, 'times 1000', moop)
    p.record('out', moop, 64)
    assert p.run().samples('out')[0] == 1


def test_short_array_is_silent(pd):
    """read outside an array of fewer than 4 points"""
    p = pd.patch()
    p.array('short', [1, 1, 1])
    moop = p.obj('moop~ 1000 0 short')
    p.at(5, 'times 10 x', moop)
    p.sample('out', moop, 30)
    assert p.run().floats('out') == [0]
