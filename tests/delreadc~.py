import _delay

OBJECTS = ['delreadc~', 'delwritec~']

# 30 ms at 48 kHz
SAMPLES = 1440


def delay(pd, text='delreadc~ d 30', block=64, writer_block=64, **options):
    return _delay.delays(pd, [(text, block)], before=[('d', writer_block)],
                         **options)[0]


def test_delay_is_as_asked(pd):
    assert delay(pd) == {SAMPLES}


def test_long_delay_with_large_blocks(pd):
    """read outside the line, and shortened the longest delay"""
    for block in (256, 1024):
        found = delay(pd, 'delreadc~ d 10', block=block, writer_block=block,
                      line=10)
        assert found == {480}, (block, found)


def test_set_matches_naming_the_line(pd):
    """"set" could add a block, or stay silent for a line made later"""
    writers = dict(before=[('early', 64)], after=[('late', 64)])
    for target in ('early', 'late'):
        direct = _delay.delays(pd, [('delreadc~ %s 30' % target, 64)],
                               **writers)[0]
        for created in ('early', 'late', 'nothing'):
            found = _delay.delays(pd, [('delreadc~ %s 30' % created, 64)],
                                  events=[(100, 0, 'set %s' % target)],
                                  **writers)[0]
            assert found == direct, (created, target, found, direct)


def test_readers_with_different_blocks(pd):
    """a later reader with a smaller block got too short a delay"""
    found = _delay.delays(pd, [('delreadc~ d 30', 1024), ('delreadc~ d 30', 64)],
                          after=[('d', 64)])
    assert found == [{SAMPLES}, {SAMPLES}], found


def test_no_line_is_silent(pd):
    p = pd.patch()
    p.sample('out', p.obj('delreadc~ nothing 30'), 20)
    assert p.run(expected=_delay.MISSING).floats('out') == [0]
