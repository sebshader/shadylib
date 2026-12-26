def test_dsp_message_does_not_crash(pd):
    p = pd.patch()
    reader = p.obj('tabread4hs~')
    p.at(0, 'dsp', reader)
    p.run(expected="bad arguments for message 'dsp'|no method for 'dsp'")


def test_short_array_is_silent(pd):
    """read outside an array of fewer than 4 points"""
    p = pd.patch()
    p.array('short', [1, 1, 1])
    p.sample('out', p.obj('tabread4hs~ short', p.obj('sig~ 1.3')), 20)
    assert p.run().floats('out') == [0]
