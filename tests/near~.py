OBJECTS = ['near~', 'nead~', 'neadsr~']


def levels(pd, creation, events, times, until=0, upsample=1, settings=()):
    """the envelope's level at each time, after (time, message) events"""
    p = pd.patch()
    canvas = p
    if upsample > 1:
        _, canvas = p.sub()
        canvas.obj('block~ 64 1 %d' % upsample)
    envelope = canvas.obj(creation)
    canvas.connect(canvas.obj('r gate'), envelope)
    for message in settings:
        # a loadbang in a subpatch comes before the one that starts DSP
        canvas.connect(canvas.msg(message, canvas.obj('loadbang')), envelope)
    for when, message in events:
        p.send(when, 'gate', message)
    canvas.sample('level', envelope, *times)
    return p.run(until=until).floats('level')


def test_change_to_linear_while_releasing(pd):
    """could stick above 0"""
    cases = (
        ('near~ 10 1000', 'curves 0.33 0', [(100, '0')], 'release'),
        ('nead~ 10 1000', 'curves 0.33 0', [], 'decay'),
        ('neadsr~ 10 10 0.5 1000', 'curves 0.33 0 0', [(100, '0')], 'release'),
    )
    for creation, curves, off, stage in cases:
        events = [(0, curves), (1, '1')] + off + [(400, '%s 1000 1' % stage)]
        assert levels(pd, creation, events, [20000]) == [0], creation


def test_upsampled_linear_attack(pd):
    """linear stages were instant or NaN after a change of sample rate"""
    for creation in ('near~ 100 100', 'neadsr~ 100 100 0.5 100'):
        found = levels(pd, creation, [(1, '1')], [51], upsample=2,
                       settings=['attack 100 1'])[0]
        assert 0.4 < found < 0.6, (creation, found)


def test_upsampled_curved_release_reaches_0(pd):
    events = [(1, '1'), (300, '0')]
    for creation in ('near~ 100 100', 'neadsr~ 100 100 1 100'):
        assert levels(pd, creation, events, [900], upsample=2) == [0], creation


def test_long_nearly_linear_attack_finishes(pd):
    """could stop short of 1, so that nead~ never decayed"""
    events = [(0, 'attack 10000 0.999'), (1, '1')]
    assert levels(pd, 'near~ 10 100', events, [11000]) == [1]
