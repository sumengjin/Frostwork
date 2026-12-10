# Exact Android CPython runtime probe

The archive verifier proves only that a pinned download is intact and contains an ELF64 AArch64 libpython matching its lock. It cannot reveal the SOABI, extension suffix, sysconfig platform, compiler flags, or Android API configuration actually exposed by the interpreter.

`tools.android_build.probe_runtime` must therefore be run **inside the exact official Android CPython runtime**. In DroidPy, invoke it through the JNI-hosted interpreter; do not assume that the embeddable runtime provides a Termux-style executable or shell prefix.

Example invocation from the target interpreter:

```sh
python -m tools.android_build.probe_runtime --strict
```

The probe automatically checks the runtime's own CPython major/minor version unless `--expected-python` is supplied. The JSON report records the interpreter version, cache tag, SOABI, extension suffix, sysconfig platform, architecture, libpython name, build flags, and Android API value when the runtime exposes one. The API value is reported only from explicit sysconfig variables; it is never inferred from the device's marketing Android version.

A strict pass requires CPython, an Android sysconfig platform, ARM64, a non-empty SOABI, a shared-object extension suffix, and a shared libpython matching the running CPython minor version. A host Linux run is diagnostic only and must fail the Android checks.

This probe is an ABI discovery gate, not a wheel certification. CI now extracts each pinned python.org Android release package and runs the probe through CPython's official embedded Android testbed app on a managed Android emulator. The runner is in `tools/android_build/run_runtime_probe.py`; it passes the probe as a temporary site-packages module and records a `FROSTWORK_ANDROID_RUNTIME_PROBE=` JSON line from the interpreter running inside Android. Before launching the testbed, it switches only the `maxVersion` managed device from AOSP ATD to the x86_64 Google APIs image and sets `testedAbi = "arm64-v8a"`. This avoids the missing `devices.xml` failure observed with the hosted AOSP ATD image while preserving an ARM64 test APK through emulator native-code translation. Run it independently inside both the official CPython 3.14 and 3.15 Android runtimes before building native extensions. The next gate remains a minimal C extension built against the reported ABI, linked to the exact libpython, installed and imported in the official Android testbed, then verified on an ARM64 physical device and through DroidPy's package manager.
