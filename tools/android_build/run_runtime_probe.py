"""Run the ABI probe inside the official CPython Android testbed app.

Android does not provide a system-wide Python executable. The official runtime
must be initialized in embedded mode by an Android app, so this runner delegates
to the testbed shipped with the python.org Android release package.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory


class ProbeRunnerError(ValueError):
    """Raised when an Android runtime package cannot be prepared for probing."""


def extract_release(archive_path: str | Path, destination: str | Path) -> Path:
    """Safely extract a python.org Android package and return its release root."""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)

    with tarfile.open(archive_path, mode="r:gz") as bundle:
        for member in bundle.getmembers():
            path = PurePosixPath(member.name)
            if path.is_absolute() or ".." in path.parts:
                raise ProbeRunnerError(f"unsafe path in Android runtime archive: {member.name}")
        bundle.extractall(destination, filter="data")

    candidates = [
        path.parent
        for path in destination.rglob("android.py")
        if path.is_file()
        and (path.parent / "prefix").is_dir()
        and (path.parent / "testbed" / "app" / "build.gradle.kts").is_file()
    ]
    if len(candidates) != 1:
        raise ProbeRunnerError(
            "expected exactly one release root containing android.py, prefix/, "
            f"and testbed/app/build.gradle.kts; found {len(candidates)}"
        )
    return candidates[0]


def configure_testbed_for_arm64_translation(build_gradle_path: str | Path) -> None:
    """Use Google APIs x86_64 with ARM64 translation for the managed testbed.

    The bundled AOSP ATD image lacks devices.xml in the hosted SDK environment.
    Google APIs x86_64 images support ARM64 native-code translation, so the
    testbed explicitly targets the ARM64 APK while keeping the emulator host-native.
    """
    build_gradle_path = Path(build_gradle_path)
    lines = build_gradle_path.read_text(encoding="utf-8").splitlines()
    matches = [
        i for i, line in enumerate(lines)
        if line.strip() == 'systemImageSource = "aosp_atd"'
    ]
    if len(matches) != 1:
        raise ProbeRunnerError(
            "expected exactly one maxVersion AOSP ATD systemImageSource "
            f"setting in {build_gradle_path}; found {len(matches)}"
        )

    index = matches[0]
    indent = lines[index][: len(lines[index]) - len(lines[index].lstrip())]
    lines[index:index + 1] = [
        f'{indent}systemImageSource = "google_apis"',
        f'{indent}testedAbi = "arm64-v8a"',
    ]
    build_gradle_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_probe_command(
    python_executable: str,
    android_launcher: str | Path,
    site_packages: str | Path,
) -> list[str]:
    """Build the official testbed invocation for the in-app runtime probe."""
    probe_code = (
        "import json; "
        "from frostwork_android_probe import collect_runtime_facts; "
        "result = collect_runtime_facts(); "
        "print('FROSTWORK_ANDROID_RUNTIME_PROBE=' + json.dumps(result, sort_keys=True)); "
        "raise SystemExit(0 if result['validation']['passed'] else 1)"
    )
    return [
        python_executable,
        str(android_launcher),
        "test",
        "--managed",
        "maxVersion",
        "--site-packages",
        str(site_packages),
        "--",
        "-c",
        probe_code,
    ]


def run_runtime_probe(
    archive_path: str | Path,
    probe_path: str | Path,
    *,
    python_executable: str | None = None,
    temp_dir: str | Path,
) -> None:
    """Run the probe in the Android testbed and propagate any test failure."""
    python_executable = python_executable or sys.executable
    temp_dir = Path(temp_dir)
    release_dir = temp_dir / "release"
    release_dir.mkdir(parents=True, exist_ok=True)

    release_root = extract_release(archive_path, release_dir)
    configure_testbed_for_arm64_translation(
        release_root / "testbed" / "app" / "build.gradle.kts"
    )

    site_packages = temp_dir / "probe-site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)
    shutil.copy2(probe_path, site_packages / "frostwork_android_probe.py")

    command = build_probe_command(
        python_executable,
        release_root / "android.py",
        site_packages,
    )
    subprocess.run(command, cwd=release_root, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, help="Official python.org Android runtime tar.gz")
    parser.add_argument("--probe", required=True, help="Path to tools/android_build/probe_runtime.py")
    args = parser.parse_args()

    if not Path(args.probe).is_file():
        parser.error(f"probe script does not exist: {args.probe}")
    if not Path(args.archive).is_file():
        parser.error(f"runtime archive does not exist: {args.archive}")
    android_home = os.environ.get("ANDROID_HOME")
    if not android_home:
        parser.error("ANDROID_HOME must point to the installed Android SDK")
    with TemporaryDirectory(prefix="frostwork-android-runtime-probe-") as temp:
        run_runtime_probe(args.archive, args.probe, temp_dir=temp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
