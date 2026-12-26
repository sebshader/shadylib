#!/usr/bin/env python3
"""Run the tests: all of them, or only those for the objects named.

    python3 tests/run.py [--pd PD] [--lib DIR] [object ...]

Each file in this folder holds the tests for one object, or for a few that share
code (listed in its OBJECTS), apart from this one, pdtest.py and helpers, whose
names start with "_". A test is a function called test_..., taking a pdtest.Pd.
"""
import argparse
import glob
import importlib.util
import os
import shutil
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pdtest  # noqa: E402


def find_pd():
    """the Pd in the default install location, as pd-lib-builder has it"""
    if sys.platform == 'darwin':
        places = sorted(glob.glob(
            '/Applications/Pd*.app/Contents/Resources/bin/pd'))
    elif sys.platform == 'win32':
        places = [os.path.join(os.environ.get('PROGRAMFILES', ''),
                               'Pd', 'bin', 'pd.com')]
    else:
        places = ['/usr/local/bin/pd', '/usr/bin/pd']
    for place in places + [shutil.which('pd')]:
        if place and os.access(place, os.X_OK):
            return place
    sys.exit('No Pd found: give one with --pd, or make check PD=/path/to/pd')


def load():
    modules = {}
    for path in sorted(glob.glob(os.path.join(HERE, '*.py'))):
        name = os.path.splitext(os.path.basename(path))[0]
        if name in ('run', 'pdtest') or name.startswith('_'):
            continue
        spec = importlib.util.spec_from_file_location(
            'test_' + name.replace('~', '_tilde').replace('-', '_'), path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        modules[name] = module
    return modules


def select(modules, names):
    if not names:
        return modules
    chosen = {}
    for wanted in names:
        found = {name: m for name, m in modules.items()
                 if wanted == name or wanted in getattr(m, 'OBJECTS', [])}
        if not found:
            known = sorted(set(modules).union(
                *(getattr(m, 'OBJECTS', []) for m in modules.values())))
            sys.exit('No tests for "%s". There are tests for: %s' %
                     (wanted, ' '.join(known)))
        chosen.update(found)
    return chosen


def run_one(job):
    name, test, pd = job
    try:
        test(pd)
        return name, None
    except pdtest.PdError as error:
        return name, str(error)
    except Exception as error:
        line = traceback.extract_tb(error.__traceback__)[-1].line
        return name, '%s: %s\n  at: %s' % (type(error).__name__, error, line)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('objects', nargs='*', help='default: everything')
    parser.add_argument('--pd', help='the Pd to run')
    parser.add_argument('--lib', default=ROOT,
                        help='folder with the built externals')
    parser.add_argument('-v', '--verbose', action='store_true')
    args = parser.parse_args()

    lib = os.path.abspath(args.lib)
    paths = [lib] if lib == ROOT else [lib, ROOT]
    pd = pdtest.Pd(args.pd or find_pd(), paths)
    jobs = [('%s: %s' % (name, function[len('test_'):]), getattr(module, function), pd)
            for name, module in select(load(), args.objects).items()
            for function in vars(module) if function.startswith('test_')]

    start, failed = time.time(), 0
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for name, error in pool.map(run_one, jobs):
            if error:
                failed += 1
                print('FAIL %s\n  %s' % (name, error.replace('\n', '\n  ')))
            elif args.verbose:
                print('ok   %s' % name)
    print('%d tests, %d failed (%.1f s, %s)' %
          (len(jobs), failed, time.time() - start, pd.executable))
    return 1 if failed or not jobs else 0


if __name__ == '__main__':
    sys.exit(main())
