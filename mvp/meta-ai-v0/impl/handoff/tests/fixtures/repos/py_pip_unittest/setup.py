import sys

from setuptools import setup

REQUIRES = ["tqdm>=4", "PyYAML"]

if "--fixture-guard" in sys.argv:
    raise SystemExit("setup.py must never be executed by detection")

setup(
    name="toy-pip",
    version="0.1.0",
    install_requires=REQUIRES,
    extras_require={"viz": ["seaborn"]},
    test_suite="tests",
)
