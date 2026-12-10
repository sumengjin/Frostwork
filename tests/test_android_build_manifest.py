import hashlib
import tarfile
from io import BytesIO

import pytest

from tools.android_build.verify_runtime import (
    VerificationError,
    validate_lock,
    verify_runtime_archive,
)


def sample_lock():
    return {
        "schema_version": 1,
        "target": {
            "platform": "android", "architecture": "aarch64", "android_abi": "arm64-v8a",
            "minimum_api": 29, "wheel_platform_tag": "android_29_arm64_v8a",
            "autoconf_triplet": "aarch64-linux-android", "rust_target": "aarch64-linux-android",
            "libc": "bionic",
        },
        "cpython": {
            "distribution": "official-python.org-android-embeddable", "version": "3.14.11",
            "archive": "python-3.14.11-aarch64-linux-android.tar.gz",
            "url": "https://www.python.org/ftp/python/3.14.11/runtime.tar.gz",
            "sha256": "0" * 64, "libpython": "libpython3.14.so",
            "soabi_policy": "probe-from-exact-official-android-runtime",
        },
        "android_ndk": {
            "release": "r30", "revision": "30.0.16248370", "channel": "LTS",
            "host": "linux-x86_64", "compiler_family": "LLVM clang/clang++", "linker": "LLD",
        },
        "rust": {"target": "aarch64-linux-android", "linker_driver": "Android NDK clang"},
        "verification": {"status": "pending"},
    }


def make_archive(path, libpython_header):
    with tarfile.open(path, "w:gz") as bundle:
        payload = libpython_header + b"\x00" * 64
        info = tarfile.TarInfo("lib/libpython3.14.so")
        info.size = len(payload)
        bundle.addfile(info, BytesIO(payload))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def valid_elf_header(machine=183):
    header = bytearray(64)
    header[:4] = b"\x7fELF"
    header[4] = 2
    header[5] = 1
    header[18:20] = machine.to_bytes(2, "little")
    return bytes(header)


def test_lock_enforces_android_arm64_wheel_tag():
    lock = sample_lock()
    validate_lock(lock)
    lock["target"]["wheel_platform_tag"] = "manylinux_2_28_aarch64"
    with pytest.raises(VerificationError, match="wheel_platform_tag"):
        validate_lock(lock)


def test_lock_rejects_glibc_targets():
    lock = sample_lock()
    lock["target"]["libc"] = "glibc"
    with pytest.raises(VerificationError, match="Bionic"):
        validate_lock(lock)


def test_runtime_archive_verifies_hash_and_aarch64_elf(tmp_path):
    archive = tmp_path / "runtime.tar.gz"
    digest = make_archive(archive, valid_elf_header())
    lock = sample_lock()
    lock["cpython"]["sha256"] = digest
    result = verify_runtime_archive(lock, archive)
    assert result["status"] == "verified"
    assert result["elf_machine"] == "AArch64"
    assert result["wheel_platform_tag"] == "android_29_arm64_v8a"
    assert result["soabi"] == "not-probed-by-static-archive-check"


def test_runtime_archive_rejects_hash_mismatch(tmp_path):
    archive = tmp_path / "runtime.tar.gz"
    make_archive(archive, valid_elf_header())
    with pytest.raises(VerificationError, match="SHA-256 mismatch"):
        verify_runtime_archive(sample_lock(), archive)


def test_runtime_archive_rejects_non_aarch64_libpython(tmp_path):
    archive = tmp_path / "runtime.tar.gz"
    digest = make_archive(archive, valid_elf_header(machine=62))
    lock = sample_lock()
    lock["cpython"]["sha256"] = digest
    with pytest.raises(VerificationError, match="AArch64"):
        verify_runtime_archive(lock, archive)


def test_runtime_archive_rejects_path_traversal(tmp_path):
    archive = tmp_path / "runtime.tar.gz"
    with tarfile.open(archive, "w:gz") as bundle:
        payload = valid_elf_header()
        info = tarfile.TarInfo("../libpython3.14.so")
        info.size = len(payload)
        bundle.addfile(info, BytesIO(payload))
    lock = sample_lock()
    lock["cpython"]["sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
    with pytest.raises(VerificationError, match="unsafe path"):
        verify_runtime_archive(lock, archive)
