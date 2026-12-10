"""Report the ABI facts of the exact CPython runtime executing this module.

Run this module inside the target Android CPython process (for DroidPy, through
its JNI-hosted interpreter). A host-side run is diagnostic only and must not be
used to certify an Android wheel target.
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import sysconfig
from typing import Any


def _config(name: str) -> Any:
    try:
        return sysconfig.get_config_var(name)
    except (KeyError, TypeError, ValueError):
        return None


def collect_runtime_facts(
    *,
    sys_module: Any = sys,
    sysconfig_module: Any = sysconfig,
    platform_module: Any = platform,
    expected_python: str = "3.14",
) -> dict[str, Any]:
    version_info = sys_module.version_info
    version = ".".join(str(part) for part in version_info[:3])
    machine = platform_module.machine().lower()
    normalized_machine = "aarch64" if machine in {"arm64", "aarch64"} else machine
    target_platform = str(sysconfig_module.get_platform())
    implementation = sys_module.implementation.name
    soabi = sysconfig_module.get_config_var("SOABI")
    extension_suffix = sysconfig_module.get_config_var("EXT_SUFFIX")
    ldlibrary = sysconfig_module.get_config_var("LDLIBRARY")

    checks = {
        "cpython": implementation == "cpython",
        "expected_python": version.startswith(expected_python + "."),
        "android_platform": "android" in target_platform.lower(),
        "arm64": normalized_machine == "aarch64",
        "soabi_present": bool(soabi),
        "shared_extension_suffix": bool(extension_suffix) and str(extension_suffix).endswith(".so"),
        "shared_libpython": bool(ldlibrary) and str(ldlibrary).startswith("libpython") and str(ldlibrary).endswith(".so"),
    }
    errors = [name for name, passed in checks.items() if not passed]

    return {
        "schema_version": 1,
        "runtime": {
            "implementation": implementation,
            "version": version,
            "cache_tag": sys_module.implementation.cache_tag,
            "sys_platform": sys_module.platform,
            "machine": machine,
            "normalized_machine": normalized_machine,
            "sysconfig_platform": target_platform,
            "soabi": soabi,
            "extension_suffix": extension_suffix,
            "multiarch": sysconfig_module.get_config_var("MULTIARCH"),
            "abiflags": getattr(sys_module, "abiflags", ""),
            "libpython": ldlibrary,
            "libdir": sysconfig_module.get_config_var("LIBDIR"),
            "py_enable_shared": sysconfig_module.get_config_var("Py_ENABLE_SHARED"),
            "cc": sysconfig_module.get_config_var("CC"),
            "cxx": sysconfig_module.get_config_var("CXX"),
            "ldshared": sysconfig_module.get_config_var("LDSHARED"),
            "cflags": sysconfig_module.get_config_var("CFLAGS"),
            "ldflags": sysconfig_module.get_config_var("LDFLAGS"),
            "android_api_level": (
                sysconfig_module.get_config_var("ANDROID_API_LEVEL")
                or sysconfig_module.get_config_var("ANDROID_API")
            ),
        },
        "validation": {
            "expected_python": expected_python,
            "checks": checks,
            "passed": not errors,
            "errors": errors,
        },
        "certification": "runtime-facts-only; wheel-and-device-compatibility-not-implied",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-python", default="3.14")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Return a non-zero exit status unless this is the expected Android ARM64 CPython runtime.",
    )
    args = parser.parse_args()
    result = collect_runtime_facts(expected_python=args.expected_python)
    print(json.dumps(result, indent=2, sort_keys=True, default=str))
    return 1 if args.strict and not result["validation"]["passed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
