def completions(pd, creation, steps, feedback=None):
    """send (inlet, message) steps; returns after which of them the completion
    bang came. feedback: (outlet, inlet): a 0 from there bangs that inlet"""
    p = pd.patch()
    synlets = p.obj('synlets %s' % creation)
    p.watch('done', synlets)
    if feedback:
        p.connect(p.obj('sel 0', (synlets, feedback[0])), synlets, 0, feedback[1])
    marker = p.msg('next')
    p.watch('step', marker)
    for number, (inlet, message) in enumerate(steps):
        p.at(10 * number + 1, 'bang', marker)
        p.at(10 * number + 2, message, synlets, inlet=inlet)
    found, step = [], -1
    for line in p.run().text.split('\n'):
        if line.startswith('step:'):
            step += 1
        elif line.startswith('done:'):
            found.append(step)
    return found


LEFT, RIGHT, THIRD = (0, 'bang'), (1, 'bang'), (2, 'bang')


def test_waits_for_every_inlet(pd):
    steps = [LEFT, RIGHT, LEFT, LEFT, RIGHT, LEFT]
    assert completions(pd, '2 1', steps) == [2, 5]


def test_limit_0_counts_as_done_every_time(pd):
    """after new limits of 0, a bang did not send the completion bang"""
    steps = [(0, '0'), (1, '0'), LEFT, RIGHT, LEFT]
    assert completions(pd, '1 1', steps) == [1, 2, 3, 4]


def test_set_on_a_limit_0_inlet(pd):
    """could complete early, with an inlet never touched"""
    steps = [(1, 'set 0'), LEFT, LEFT]
    assert completions(pd, '1 0 5', steps) == []


def test_new_limit_of_0(pd):
    """after it completed a round, the bang could stop coming"""
    steps = [LEFT, (1, '0'), LEFT, LEFT]
    assert completions(pd, '1 1', steps) == [1, 2, 3]


def test_count_fed_back(pd):
    """later rounds completed before every inlet was done"""
    steps = [RIGHT, LEFT, LEFT, LEFT, RIGHT]
    assert completions(pd, '1 1', steps, feedback=(2, 0)) == [1, 4]
