def value(pd, position):
    p = pd.patch()
    inputs = p.obj('sig~ 1'), p.obj('sig~ 3'), p.obj('sig~ %g' % position)
    p.sample('out', p.obj('siglinterp~', *inputs), 10)
    return p.run().floats('out')[0]


def test_ends(pd):
    assert value(pd, 0) == 1
    assert value(pd, 1) == 3


def test_position_just_below_0_holds_the_first_value(pd):
    """overshot it"""
    assert value(pd, -0.5) == 1
