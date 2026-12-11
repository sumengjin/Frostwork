from pathlib import Path
import sys, zipfile
import pytest
from tools.android_build.build_pyyaml_android import retag_wheel, build_pyyaml, NativeBuildError

def test_retag_pyyaml_wheel_and_rebuild_record(tmp_path):
    old="yaml/_yaml.cpython-314-x86_64-linux-gnu.so"; dist="pyyaml-6.0.4.dist-info"
    files={old:b"ELF-placeholder",f"{dist}/METADATA":b"Metadata-Version: 2.1\nName: PyYAML\nVersion: 6.0.4\n\n",
        f"{dist}/WHEEL":b"Wheel-Version: 1.0\nRoot-Is-Purelib: false\nTag: cp314-cp314-linux_x86_64\n\n",
        f"{dist}/RECORD":b""}
    source=tmp_path/"pyyaml-6.0.4-cp314-cp314-linux_x86_64.whl"
    with zipfile.ZipFile(source,"w") as z:
        for n,d in files.items(): z.writestr(n,d)
    target,ext=retag_wheel(source,"3.14",29)
    assert target.name=="pyyaml-6.0.4-cp314-cp314-android_29_arm64_v8a.whl"
    assert ext=="yaml/_yaml.cpython-314-aarch64-linux-android.so"
    with zipfile.ZipFile(target) as z:
        assert ext in z.namelist() and old not in z.namelist()
        assert b"Tag: cp314-cp314-android_29_arm64_v8a" in z.read(f"{dist}/WHEEL")
        assert z.read(f"{dist}/RECORD")

def test_builder_rejects_mismatched_host_python(tmp_path):
    minor="3.15" if sys.version_info.minor==14 else "3.14"
    with pytest.raises(NativeBuildError,match="host Python must match"):
        build_pyyaml(prefix=tmp_path,ndk=tmp_path,python_minor=minor,api=29,
            pyyaml_archive=tmp_path/"p.tar.gz",libyaml_archive=tmp_path/"l.tar.gz",output_dir=tmp_path/"out")
