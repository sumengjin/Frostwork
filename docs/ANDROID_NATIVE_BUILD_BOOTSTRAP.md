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

## Verification boundary

The CI archive gate proves that each pinned download is intact and contains the expected ELF64 AArch64 libpython. It does not establish that NDK builds, Python extension linking, wheel installation, or device execution work. Those remain separate gates:

1. Official runtime archive and AArch64 ELF verification for each supported CPython minor.
2. Exact SOABI and Python configuration probe in each official CPython Android testbed.
3. Minimal C extension build, explicit matching libpython link, import and API test.
4. Minimal C++ extension build using the same Android ABI.
5. Minimal Rust/PyO3 extension build using Cargo and the NDK linker.
6. Wheel metadata and ELF dependency audit.
7. Official Android testbed/emulator verification.
8. ARM64 physical-device and DroidPy package-flow verification.

The checked-in baselines remain marked not device verified until the final gates pass.
