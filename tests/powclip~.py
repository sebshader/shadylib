import math


def test_curve_close_to_1(pd):
    """lost precision on ARM"""
    for curve in ('0.99999', '0.999999'):
        p = pd.patch()
        p.sample('out', p.obj('powclip~ %s' % curve, p.obj('sig~ 0.5')), 10)
        found = p.run().floats('out')[0]
        assert abs(found - 0.5 * (1 + math.log(2))) < 1e-4, (curve, found)
