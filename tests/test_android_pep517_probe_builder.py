from pathlib import Path
import sys

import pytest

from tools.android_build.build_pep517_probe import build_pep517_probe
from tools.android_build.build_native_probe import NativeBuildError


def test_pep517_builder_requires_matching_host_python(tmp_path):
    minor = "3.15" if sys.version_info.minor == 14 else "3.14"
    suffix = f".cpython-{minor.replace('.', '')}-aarch64-linux-android.so"
    with pytest.raises(NativeBuildError, match="host Python must match"):
        build_pep517_probe(
            prefix=tmp_path, ndk=tmp_path, python_minor=minor, api=29,
            extension_suffix=suffix, project=tmp_path,
            output_dir=tmp_path / "dist",
        )


def test_pep517_fixture_declares_pinned_isolated_backend():
    project = Path("tests/fixtures/pep517_cpp_probe")
    pyproject = (project / "pyproject.toml").read_text()
    setup = (project / "setup.py").read_text()
    assert 'requires = ["setuptools==80.9.0", "wheel==0.45.1"]' in pyproject
    assert 'build-backend = "setuptools.build_meta"' in pyproject
    assert "class AndroidBuildExt" in setup
    assert "class AndroidBdistWheel" in setup
    assert "self.library_dirs = []" in setup
    assert "self.rpath = []" in setup
    assert 'self.compiler.set_executable(' in setup
    assert '"linker_so"' in setup
    assert '"linker_so_cxx"' in setup
    assert "extension.runtime_library_dirs = []" in setup
    assert "std=c++17" in setup
