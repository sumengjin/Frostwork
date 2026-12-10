"""Run the ABI probe and optional native-extension proof in CPython's Android testbed."""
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
        path.parent for path in destination.rglob("android.py")
        if path.is_file() and (path.parent / "prefix").is_dir()
        and (path.parent / "testbed" / "app" / "build.gradle.kts").is_file()
    ]
    if len(candidates) != 1:
        raise ProbeRunnerError(
            "expected exactly one release root containing android.py, prefix/, "
            f"and testbed/app/build.gradle.kts; found {len(candidates)}"
        )
    return candidates[0]


def configure_testbed_for_arm64_translation(build_gradle_path: str | Path) -> None:
    """Use Google APIs x86_64 with ARM64 translation for the managed testbed."""
    build_gradle_path = Path(build_gradle_path)
    lines = build_gradle_path.read_text(encoding="utf-8").splitlines()
    matches = [i for i, line in enumerate(lines) if line.strip() == 'systemImageSource = "aosp_atd"']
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
    *,
    native_extension: bool = False,
) -> list[str]:
    """Build the official testbed invocation for runtime and optional C-extension probes."""
    probe_code = (
        "import json; "
        "from frostwork_android_probe import collect_runtime_facts; "
        "result = collect_runtime_facts(); "
        "print('FROSTWORK_ANDROID_RUNTIME_PROBE=' + json.dumps(result, sort_keys=True)); "
        "assert result['validation']['passed'], result['validation']['errors']; "
    )
    if native_extension:
        probe_code += (
            "import sys, sysconfig; "
            "import frostwork_native_probe as native; "
            "native_info = native.build_info(); "
            "assert native_info['compile_major'] == sys.version_info.major; "
            "assert native_info['compile_minor'] == sys.version_info.minor; "
            "assert native_info['runtime_version'].startswith('.'.join(map(str, sys.version_info[:2])) + '.'); "
            "assert native.__file__.endswith(sysconfig.get_config_var('EXT_SUFFIX')); "
            "print('FROSTWORK_ANDROID_NATIVE_EXTENSION=' + json.dumps(native_info, sort_keys=True)); "
        )
    probe_code += "raise SystemExit(0)"
    return [
        python_executable, str(android_launcher), "test", "--managed", "maxVersion",
        "--site-packages", str(site_packages), "--", "-c", probe_code,
    ]


def run_runtime_probe(
    archive_path: str | Path,
    probe_path: str | Path,
    *,
    python_executable: str | None = None,
    temp_dir: str | Path,
    native_extension_path: str | Path | None = None,
) -> None:
    """Run runtime and optional native-extension checks inside the Android testbed."""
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
    if native_extension_path is not None:
        native_extension_path = Path(native_extension_path)
        if not native_extension_path.is_file():
            raise ProbeRunnerError(f"native extension does not exist: {native_extension_path}")
        if not native_extension_path.name.startswith("frostwork_native_probe."):
            raise ProbeRunnerError("native extension has an unexpected module filename")
        shutil.copy2(native_extension_path, site_packages / native_extension_path.name)
    command = build_probe_command(
        python_executable, release_root / "android.py", site_packages,
        native_extension=native_extension_path is not None,
    )
    subprocess.run(command, cwd=release_root, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, help="Official python.org Android runtime tar.gz")
    parser.add_argument("--probe", required=True, help="Path to tools/android_build/probe_runtime.py")
    parser.add_argument("--native-extension", help="Optional ABI-tagged .so to import in the Android testbed")
    args = parser.parse_args()
    if not Path(args.probe).is_file():
        parser.error(f"probe script does not exist: {args.probe}")
    if not Path(args.archive).is_file():
        parser.error(f"runtime archive does not exist: {args.archive}")
    if args.native_extension and not Path(args.native_extension).is_file():
        parser.error(f"native extension does not exist: {args.native_extension}")
    if not os.environ.get("ANDROID_HOME"):
        parser.error("ANDROID_HOME must point to the installed Android SDK")
    with TemporaryDirectory(prefix="frostwork-android-runtime-probe-") as temp:
        run_runtime_probe(
            args.archive, args.probe, temp_dir=temp,
            native_extension_path=args.native_extension,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
