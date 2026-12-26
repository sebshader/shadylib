"""Shared by the tests of the oscillators that add up their own phase."""
import math

import _tables

SR = 48000.0
LENGTH = 512


def frequencies(low=-4000, high=20000):
    """changing all the time, through 0 and backwards"""
    return _tables.floats(low + (high - low) * ((i * 37) % 101) / 101.0 + 0.37
                          for i in range(LENGTH))


def phases(inputs, start=0.0):
    """the phase at each sample, in cycles from 0 to 1"""
    phase, found = start, []
    for f in inputs:
        found.append(phase % 1.0)
        phase += f / SR
    return found


def check(found, phase, wave, scale=None, offset=None, edges=()):
    """compare to wave(phase), skipping samples that are right at one of the
    edges, where the wave jumps"""
    for i, (y, p) in enumerate(zip(found, phase)):
        if any(abs((p - e + 0.5) % 1.0 - 0.5) < 1e-4 for e in edges):
            continue
        wanted = wave(p)
        if scale:
            wanted = wanted * scale[i] + offset[i]
        assert abs(y - wanted) < 1e-4, (i, p, y, wanted)


def test_oscillator(pd, name, wave, start=0.0, edges=()):
    inputs = frequencies()
    found = _tables.through(pd, '%s 1 0' % name, inputs)
    check(found, phases(inputs, start), wave, edges=edges)
    # scale and offset from signals
    scale = _tables.ramp(2, 3, LENGTH)
    offset = _tables.ramp(-1, 1, LENGTH)
    found = _tables.through(pd, name, inputs, scale, offset)
    check(found, phases(inputs, start), wave, scale, offset, edges=edges)
    # a scale from a signal, an offset from the second argument
    found = _tables.through(pd, '%s 0.5' % name, inputs, scale)
    check(found, phases(inputs, start), wave, scale, [0.5] * LENGTH,
          edges=edges)


def check_phase_message(pd, name, wave, shift=0.0):
    """the phase set by a message to the last inlet, then held by a frequency
    of 0"""
    for phase in (0.125, 0.875, 1.125, -0.625, 100.375, -99.875):
        p = pd.patch()
        oscillator = p.obj('%s 1 0' % name, p.obj('sig~ 0'))
        p.at(1, '%g' % phase, oscillator, inlet=3)
        p.sample('out', oscillator, 10)
        found = p.run().floats('out')[0]
        wanted = wave((phase + shift) % 1.0)
        assert abs(found - wanted) < 1e-4, (name, phase, found, wanted)
