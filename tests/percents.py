def first(pd, seed):
    p = pd.patch()
    percents = p.obj('percents 50 50')
    p.watch('out', percents, outlet=1)
    p.at(0, 'seed %s' % seed, percents)
    p.at(5, 'bang', percents)
    return p.run().lines('out')[0]


def test_negative_seed_is_the_same_everywhere(pd):
    """ARM took every negative seed as 0"""
    assert first(pd, -1) == '85.8402'
    assert first(pd, -451) == '13.9281'
    assert first(pd, 451) == '86.0719'
