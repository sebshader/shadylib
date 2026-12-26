"""Every object can be made and run for a moment."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def names():
    """the objects built, from the Makefile's class.sources"""
    with open(os.path.join(ROOT, 'Makefile')) as f:
        listed = re.search(r'^class\.sources\s*=((?:.*\\\n)*.*)', f.read(), re.M)
    return re.findall(r'(\S+)\.c\b', listed.group(1))


def test_every_object_loads(pd):
    found = names()
    assert len(found) > 50, found
    p = pd.patch()
    for name in found:
        p.obj(name)
    p.run(until=20)
