def first(pd, seed):
    """the value after the first falling edge"""
    p = pd.patch()
    trigger = p.obj('sig~')
    dsrand = p.obj('dsrand~', trigger)
    p.at(1, 'seed %s' % seed, dsrand)
    p.at(4, '1', trigger)
    p.at(7, '0', trigger)
    p.sample('out', dsrand, 15)
    return p.run().floats('out')[0]


def test_negative_seed_is_the_same_everywhere(pd):
    """ARM took every negative seed as 0"""
    for seed, value in ((-1, 0.716804), (-451, -0.721437), (451, 0.721438)):
        found = first(pd, seed)
        assert abs(found - value) < 1e-5, (seed, found)
