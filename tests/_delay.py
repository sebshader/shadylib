"""Measure the delay of delreadc~ and vdhs~. Both the delay line and a local
counter are fed 1, 2, 3, ... so that their difference is the delay in samples."""

# every subpatch is connected to the next, which sets their order in the chain
MISSING = 'no such delwritec~'
LENGTH = 24000
SETTLED = 12000


def _counter(canvas):
    return canvas.obj('rpole~ 1', canvas.obj('sig~ 1'))


def _writer(patch, name, line, block):
    box, inner = patch.sub()
    inner.obj('block~ %d' % block)
    inner.obj('inlet~')
    inner.obj('outlet~')
    inner.obj('delwritec~ %s %g' % (name, line), _counter(inner))
    return box


def _reader(patch, text, block, record, asked, control):
    box, inner = patch.sub()
    inner.obj('block~ %d' % block)
    inner.obj('inlet~')
    inner.obj('outlet~')
    if text.startswith('vdhs~'):
        reader = inner.obj(text, inner.obj('sig~ %.9g' % asked))
    else:
        reader = inner.obj(text)
    inner.connect(inner.obj('r %s' % control), reader)
    difference = inner.obj('-~', _counter(inner), reader)
    inner.record(record, difference, LENGTH)
    return box


def delays(pd, readers, before=(), after=(), line=100, asked=30, events=()):
    """run writers "before" (name, block), then readers (object text, block),
    then writers "after". Returns for each reader the set of delays it had once
    the line was full. events: (time, reader number, message)"""
    p = pd.patch()
    chain = [_writer(p, name, line, block) for name, block in before]
    for number, (text, block) in enumerate(readers):
        chain.append(_reader(p, text, block, 'delay%d' % number, asked,
                             'reader%d' % number))
    chain += [_writer(p, name, line, block) for name, block in after]
    for first, second in zip(chain, chain[1:]):
        p.connect(first, second)
    for when, number, message in events:
        p.send(when, 'reader%d' % number, message)
    result = p.run(expected=MISSING)
    return [set(result.samples('delay%d' % number)[SETTLED:])
            for number in range(len(readers))]
