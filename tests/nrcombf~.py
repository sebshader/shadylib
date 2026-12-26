import _comb


def test_delay_is_as_asked(pd):
    """was one sample more"""
    for flags in ('', '-n '):
        found = _comb.arrival(pd, 'nrcombf~ %s2 0.5' % flags)
        assert found == _comb.SAMPLES, (flags, found)
