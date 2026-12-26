def test_divisor_of_0_counts_as_1(pd):
    """was NaN"""
    p = pd.patch()
    fmod = p.obj('fmod~ 1', p.obj('sig~ 1.5'))
    p.at(0, '0', fmod, inlet=1)
    p.sample('out', fmod, 10)
    assert p.run().floats('out') == [0.5]
