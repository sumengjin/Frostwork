"""Build a local-only distribution alias for w3lib's declared dependency.

Never publish this wheel to PyPI: the public frostwork distribution belongs to
the upstream Rust/PyO3 project. DroidPy installs this alias only into its own
isolated Android Python environment.
"""
from pathlib import Path
import re

from setuptools import find_packages, setup

source = Path("src/frostwork/__init__.py").read_text(encoding="utf-8")
version = re.search(r'^__version__ = "([^"]+)"$', source, re.MULTILINE).group(1)

setup(
    name="frostwork",
    version=version,
    description="DroidPy local pure-Python Frostwork compatibility provider",
    packages=find_packages("src"),
    package_dir={"": "src"},
    python_requires=">=3.11",
)
