import _delay

OBJECTS = ['vdhs~', 'delwritec~']

HERMITE, LINEAR, NONE = 0, 1, 2
SAMPLES = 1440


def delay(pd, mode=HERMITE, block=64, **options):
    return _delay.delays(pd, [('vdhs~ d %d' % mode, block)],
                         before=[('d', block)], **options)[0]


def test_delay_is_as_asked(pd):
    """linear and non-interpolating modes were one sample short"""
    for mode in (HERMITE, LINEAR, NONE):
        found = delay(pd, mode)
        assert found == {SAMPLES}, (mode, found)


def test_longest_delay_is_the_line_length(pd):
    for block in (64, 256, 1024):
        found = delay(pd, block=block, line=10, asked=10)
        assert found == {480}, (block, found)


def test_interpolation_changes_while_running(pd):
    """a new type only took effect when DSP restarted"""
    half = 30 + 0.5 / 48
    p = pd.patch()
    ramp = p.obj('rpole~ 1', p.obj('sig~ 1'))
    p.obj('delwritec~ d 100', ramp)
    reader = p.obj('vdhs~ d %d' % LINEAR, p.obj('sig~ %.9g' % half))
    difference = p.obj('-~', ramp, reader)
    p.sample('delay', difference, 200, 400)
    p.at(300, str(NONE), reader, inlet=1)
    linear, none = p.run().floats('delay')
    assert abs(linear - (SAMPLES + 0.5)) < 0.1, linear
    assert none == int(none), none


def test_set_matches_naming_the_line(pd):
    writers = dict(before=[('early', 64)], after=[('late', 64)])
    for target in ('early', 'late'):
        direct = _delay.delays(pd, [('vdhs~ %s' % target, 64)], **writers)[0]
        for created in ('early', 'late', 'nothing'):
            found = _delay.delays(pd, [('vdhs~ %s' % created, 64)],
                                  events=[(100, 0, 'set %s' % target)],
                                  **writers)[0]
            assert found == direct, (created, target, found, direct)


def test_no_line_is_silent(pd):
    """passed its input, or other leftovers, through"""
    p = pd.patch()
    p.sample('out', p.obj('vdhs~ nothing', p.obj('sig~ 0.7')), 20)
    assert p.run(expected=_delay.MISSING).floats('out') == [0]
