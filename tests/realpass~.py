import _comb


def test_delay_is_as_asked(pd):
    """was one sample more"""
    assert _comb.arrival(pd, 'realpass~ 2 0') == _comb.SAMPLES


def test_recovers_from_nan_feedback(pd):
    _comb.after_nan(pd, 'realpass~ 10 0.5', inlet=2)


def test_tail_reaches_0(pd):
    assert _comb.tail(pd, 'realpass~ 10 0.5', 1340) == 0
