import math


def test_huge_center_frequency(pd):
    """could crash"""
    for center in ('1e30', '1e38'):
        p = pd.patch()
        large = p.obj('sig~ %s' % center)
        # 1e38 times 10 overflows to infinity
        infinite = p.obj('*~ %d' % (10 if center == '1e38' else 1), large)
        voisim = p.obj('voisim~ 0.5 1', p.obj('sig~ 100'), infinite)
        p.sample('out', voisim, 100)
        assert math.isfinite(p.run().floats('out')[0])
