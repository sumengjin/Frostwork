# Android native build backend — bootstrap

This repository's Phase 5 is a native extension build backend for Python packages, not a C++/Rust IDE and not a native rewrite of Frostwork's HTML engine.

## Pinned runtime targets

| Field | CPython 3.14 baseline | CPython 3.15 baseline |
|---|---|---|
| Runtime | Official python.org Android embeddable CPython 3.14.11 | Official python.org Android embeddable CPython 3.15.3 |
| Architecture | aarch64-linux-android / arm64-v8a | aarch64-linux-android / arm64-v8a |
| Android minimum API | 29 | 29 |
| Wheel platform tag | android_29_arm64_v8a | android_29_arm64_v8a |
| C library | Bionic | Bionic |
| Android NDK | r30 LTS, revision 30.0.16248370 | r30 LTS, revision 30.0.16248370 |
| C/C++ compiler | NDK LLVM clang / clang++ | NDK LLVM clang / clang++ |
| Linker | LLD | LLD |
| Rust target | aarch64-linux-android | aarch64-linux-android |

Each runtime URL, archive name, SHA-256, and libpython name is pinned in its versioned lock under `toolchains/`. CI downloads both official archives, checks their digest, verifies the matching libpython is ELF64 AArch64, then extracts each release package and runs the ABI probe through CPython's embedded Android testbed app on a managed emulator. The emulator probe is a separate gate from the static archive check and must pass before the actual SOABI/configuration is treated as known.

## ABI rules

- SOABI must be queried from the exact official Android CPython runtime/testbed. It is intentionally not guessed from the archive filename.
- Android wheels must use the Android platform tag and exact CPython ABI.
- Every extension module must explicitly link against the matching version's libpython shared library and use Bionic-compatible dependencies.
- A Linux manylinux wheel or a Termux wheel must never be renamed and treated as an official CPython Android wheel.
- Rust build scripts must use the NDK clang driver for aarch64-linux-android rather than a host linker.

## Verified first C-extension proof

CI run [48669809127](https://github.com/sumengjin/Frostwork/actions/runs/48669809127) completed successfully with all 20 jobs passing. For both official Android CPython runtimes, it:

1. Compiled `frostwork_native_probe` with the pinned NDK r30 Clang driver for `aarch64-linux-android29`.
2. Produced the exact runtime-specific extension filename:
   - `frostwork_native_probe.cpython-314-aarch64-linux-android.so`
   - `frostwork_native_probe.cpython-315-aarch64-linux-android.so`
3. Audited ELF machine = AArch64, SONAME = ABI-tagged output filename, and DT_NEEDED includes the matching `libpython3.14.so` or `libpython3.15.so`.
4. Ran the Android runtime probe and imported the extension inside the official Android testbed. The extension's compile-time Python major/minor, `Py_GetVersion()`, and installed filename suffix matched the running interpreter.

The first end-to-end wheel proof is complete for CPython 3.14.11 and 3.15.3 in the managed testbed. CI builds a PEP 427 wheel, installs it through pip inside Android, imports the installed extension, and checks the compile-time Python version, Py_GetVersion(), and runtime EXT_SUFFIX. The two Android jobs each passed 32 backend tests. Physical ARM64 hardware compatibility and DroidPy's package-manager lifecycle remain outstanding.

## Remaining verification boundary

1. The first ELF policy gate parses the ELF64 binary header and program-header table directly, then checks AArch64/ET_DYN identity, retained section headers, SONAME, DT_NEEDED path hygiene, RPATH/RUNPATH policy, DT_TEXTREL, W^X load segments, 16 KiB PT_LOAD alignment, and records undefined dynamic imports. A complete dependency-export resolver and physical-device loader check remain open.
2. Repeat the install/import/API test on a physical ARM64 device.
3. Verify installation, upgrade, and uninstall through DroidPy's real pip/package-manager flow.
4. Extend the builder to representative third-party C/C++ packages, then Rust/PyO3 packages, with reproducible dependency recipes.

The checked-in baselines remain marked not device verified until the physical-device gates pass.


## Android wheel packaging and pip gate

The native probe now has a dedicated PEP 427 wheel packager. It emits exact CPython ABI and Android platform tags (for example, `cp314-cp314-android_29_arm64_v8a`), includes METADATA/WHEEL/RECORD, uses SHA-256 RECORD entries, and validates archive paths, contents, filename/tag agreement, and recorded hashes/sizes before CI accepts it.

The managed Android testbed receives the wheel in a separate wheelhouse and invokes pip from inside the Android interpreter with `--no-index --no-deps --target`. Because this managed testbed runs the ARM64-targeted app through x86_64 translation, the runner explicitly supplies the wheel's Android platform, CPython version, implementation, and ABI to pip. It then imports and exercises the installed extension. This is a real pip installation gate, distinct from direct-`.so` copying. If the runtime cannot bootstrap or execute pip, the job fails rather than silently treating file extraction as installation.

This wheel proof remains deliberately narrow: it does not certify third-party package builds, physical ARM64 hardware, or DroidPy's package manager. The static ELF gate is an initial policy audit; it records undefined dynamic imports but does not yet prove that every import is exported by the complete runtime dependency closure.


## CPython 3.10–3.13 source-build expansion

The current Android wheel/pip/import proof is complete for the official CPython 3.14.11 and 3.15.3 Android runtimes. The source inputs for CPython 3.10.22, 3.11.18, 3.12.16, and 3.13.18 are now SHA-256 pinned in toolchains/android-arm64-cpython-source-matrix.json. The source-build plan is documented in ANDROID_RUNTIME_SOURCE_BUILD_MATRIX.md. CPython and native dependency source hashes are pinned; the Frostwork NDK dependency builder and legacy 3.10–3.12 runtime driver are still to be implemented. Python 3.10.22 is end-of-life.
