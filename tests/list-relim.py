OBJECTS = ['list-relim', 'list-delim']


def round_trip(pd, message, delimiter='/'):
    """send a message through list-relim and back through list-delim"""
    p = pd.patch()
    source = p.msg(message)
    relim = p.obj('list-relim %s' % delimiter, source)
    p.watch('relim', relim)
    p.watch('back', p.obj('list-delim %s' % delimiter, relim))
    p.at(0, 'bang', source)
    result = p.run()
    return result.lines('relim'), result.lines('back')


def test_round_trip(pd):
    assert round_trip(pd, 'list a / b') == (['list a // b'], ['list a / b'])


def test_empty_symbol_survives(pd):
    """became the delimiter, so list-delim split there"""
    p = pd.patch()
    empty = p.obj('symbol')
    built = p.obj('list append b', p.obj('list prepend a', empty))
    relim = p.obj('list-relim /', built)
    p.watch('back', p.obj('list-delim /', relim))
    p.at(0, 'bang', empty)
    assert p.run().lines('back') == ['list a  b']


def test_no_delimiter_does_not_hang(pd):
    for name in ('list-delim', 'list-relim'):
        p = pd.patch()
        symbol = p.msg('symbol foo')
        p.watch('out', p.obj(name, symbol))
        p.at(0, 'bang', symbol)
        assert p.run(timeout=10).lines('out') == ['symbol foo'], name


def test_empty_symbol_is_not_read_past(pd):
    """only AddressSanitizer sees this one"""
    p = pd.patch()
    empty = p.obj('symbol')
    p.obj('list-delim /', empty)
    p.at(0, 'bang', empty)
    p.run()


def long_symbol(patch, length):
    """a box giving a symbol of that many slashes when banged"""
    codes = patch.msg(' '.join(['47'] * length))
    return codes, patch.obj('list tosymbol', codes)


def lengths(pd, symbol_length, delimiter_length=1):
    p = pd.patch()
    relim = p.obj('list-relim /')
    delim = p.obj('list-delim /')
    p.connect(relim, delim)
    for label, source in (('relim', relim), ('back', delim)):
        p.watch(label, p.obj('list length', p.obj('list fromsymbol', source)))
    if delimiter_length > 1:
        codes, delimiter = long_symbol(p, delimiter_length)
        both = p.obj('t s s', delimiter)
        p.connect(both, relim, 0, 1)
        p.connect(both, delim, 1, 1)
        p.at(0, 'bang', codes)
    codes, symbol = long_symbol(p, symbol_length)
    p.connect(symbol, relim)
    p.at(5, 'bang', codes)
    result = p.run()
    return result.floats('relim'), result.floats('back')


def test_long_symbol_is_not_cut_short(pd):
    for length in (997, 998, 999, 5000):
        assert lengths(pd, length) == ([length + 1], [length]), length


def test_long_delimiter(pd):
    """1000 characters or more crashed"""
    assert lengths(pd, 3000, delimiter_length=1500) == ([4500], [3000])
