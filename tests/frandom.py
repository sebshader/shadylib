def first(pd, seed):
    p = pd.patch()
    frandom = p.obj('frandom 100')
    p.watch('out', frandom)
    p.at(0, 'seed %s' % seed, frandom)
    p.at(5, 'bang', frandom)
    return p.run().lines('out')[0]


def test_negative_seed_is_the_same_everywhere(pd):
    """ARM took every negative seed as 0"""
    assert first(pd, -1) == '85.8402'
    assert first(pd, -451) == '13.9281'
    assert first(pd, 451) == '86.0719'
