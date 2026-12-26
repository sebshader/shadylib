def test_holds_a_new_frequency_after_a_wrap_at_a_block_end(pd):
    """at 750 Hz, one cycle per block at 48 kHz, it never read one again"""
    p = pd.patch()
    frequency = p.obj('sig~ 750')
    phasor = p.obj('sampphase~ 750', frequency)
    p.sample('held', phasor, 200, outlet=1)
    p.at(100, '375', frequency)
    assert p.run().floats('held') == [375]
