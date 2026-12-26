import _comb


def test_delay_is_as_asked(pd):
    """was one sample more"""
    for flags in ('', '-n '):
        found = _comb.arrival(pd, 'rcombf~ %s2 0.5' % flags)
        assert found == _comb.SAMPLES, (flags, found)


def test_recovers_from_nan_feedback(pd):
    """stayed NaN until "clear\""""
    for flags in ('', '-n '):
        _comb.after_nan(pd, 'rcombf~ %s10 0.5' % flags, inlet=2)


def test_tail_reaches_0(pd):
    """went on in denormal numbers"""
    assert _comb.tail(pd, 'rcombf~ 10 0.5', 1340) == 0
    assert _comb.tail(pd, 'rcombf~ 1 0.9', 20000) == 0
