"""Build and audit a tiny CPython Android C extension with the pinned NDK."""
from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path


class NativeBuildError(RuntimeError):
    """Raised when the Android native probe cannot be built or audited."""


def compiler_command(*, clang: Path, source: Path, output: Path,
                     include_dir: Path, lib_dir: Path,
                     python_minor: str, api: int) -> list[str]:
    major, minor = python_minor.split(".", 1)
    return [
        str(clang),
        f"--target=aarch64-linux-android{api}",
        "-fPIC",
        "-fvisibility=hidden",
        "-shared",
        "-Wl,--no-undefined",
        f"-Wl,-soname,{output.name}",
        f"-I{include_dir}",
        f"-L{lib_dir}",
        str(source),
        f"-lpython{major}.{minor}",
        "-o",
        str(output),
    ]


def build_native_probe(*, prefix: str | Path, ndk: str | Path,
                       python_minor: str, api: int, extension_suffix: str,
                       source: str | Path, output_dir: str | Path) -> Path:
    if not re.fullmatch(r"3\.(14|15)", python_minor):
        raise NativeBuildError(f"unsupported CPython minor: {python_minor}")
    if api != 29:
        raise NativeBuildError("the initial Frostwork Android wheel target is fixed at API 29")
    expected_suffix = f".cpython-{python_minor.replace('.', '')}-aarch64-linux-android.so"
    if extension_suffix != expected_suffix:
        raise NativeBuildError(
            f"extension suffix does not match the probed ARM64 ABI: {extension_suffix!r}"
        )

    prefix, ndk = Path(prefix).resolve(), Path(ndk).resolve()
    source, output_dir = Path(source).resolve(), Path(output_dir).resolve()
    include_dir = prefix / "include" / f"python{python_minor}"
    lib_dir = prefix / "lib"
    libpython = lib_dir / f"libpython{python_minor}.so"
    prebuilt = ndk / "toolchains" / "llvm" / "prebuilt" / "linux-x86_64"
    clang, readelf = prebuilt / "bin" / "clang", prebuilt / "bin" / "llvm-readelf"

    for required in (include_dir / "Python.h", libpython, clang, readelf, source):
        if not required.is_file():
            raise NativeBuildError(f"required build input is missing: {required}")

    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"frostwork_native_probe{extension_suffix}"
    subprocess.run(
        compiler_command(
            clang=clang, source=source, output=output,
            include_dir=include_dir, lib_dir=lib_dir,
            python_minor=python_minor, api=api,
        ),
        check=True, text=True, capture_output=True,
    )
    header = subprocess.run(
        [str(readelf), "-h", str(output)], check=True, text=True, capture_output=True,
    ).stdout
    dynamic = subprocess.run(
        [str(readelf), "-d", str(output)], check=True, text=True, capture_output=True,
    ).stdout
    if not re.search(r"Machine:\s+AArch64", header):
        raise NativeBuildError("built extension is not ELF AArch64")
    if f"Shared library: [libpython{python_minor}.so]" not in dynamic:
        raise NativeBuildError("extension DT_NEEDED does not reference matching libpython")
    if f"Library soname: [{output.name}]" not in dynamic:
        raise NativeBuildError("extension SONAME does not match its ABI-tagged filename")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True, help="prefix/ from the official CPython Android archive")
    parser.add_argument("--ndk", required=True, help="Installed Android NDK r30 directory")
    parser.add_argument("--python-minor", required=True, choices=("3.14", "3.15"))
    parser.add_argument("--api", type=int, default=29)
    parser.add_argument("--extension-suffix", required=True, help="Exact suffix observed by the Android runtime probe")
    parser.add_argument("--source", default="tools/android_build/native_probe.c")
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    output = build_native_probe(
        prefix=args.prefix, ndk=args.ndk, python_minor=args.python_minor,
        api=args.api, extension_suffix=args.extension_suffix,
        source=args.source, output_dir=args.output_dir,
    )
    print(f"FROSTWORK_NATIVE_EXTENSION={output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
