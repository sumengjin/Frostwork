# Android native build backend — bootstrap

This repository's Phase 5 is a native extension build backend for Python packages, not a C++/Rust IDE and not a native rewrite of Frostwork's HTML engine.

## First pinned target

| Field | Pinned baseline |
|---|---|
| Runtime | Official python.org Android embeddable CPython 3.14.11 |
| Architecture | aarch64-linux-android / arm64-v8a |
| Android minimum API | 29 |
| Wheel platform tag | android_29_arm64_v8a |
| C library | Bionic |
| Android NDK | r30 LTS, revision 30.0.16248370 |
| C/C++ compiler | NDK LLVM clang / clang++ |
| Linker | LLD |
| Rust target | aarch64-linux-android |

The CPython archive URL and SHA-256 are pinned in toolchains/android-arm64-cpython-3.14.json. The bootstrap CI downloads that exact official archive, checks its digest, and verifies that libpython3.14.so is ELF64 AArch64. It does not extract the archive.

## ABI rules

- SOABI must be queried from the exact official Android CPython runtime/testbed. It is intentionally not guessed from the archive filename.
- Android wheels must use the Android platform tag and exact CPython ABI.
- Every extension module must explicitly link against the matching libpython3.14.so and use Bionic-compatible dependencies.
- A Linux manylinux wheel or a Termux wheel must never be renamed and treated as an official CPython Android wheel.
- Rust build scripts must use the NDK clang driver for aarch64-linux-android rather than a host linker.

## Verification boundary

The first CI gate is only a runtime archive identity check. It does not establish that NDK builds, Python extension linking, wheel installation, or device execution work. Those remain separate gates:

1. Official runtime archive and AArch64 ELF verification.
2. Exact SOABI and Python configuration probe in the official CPython Android testbed.
3. Minimal C extension build, explicit libpython link, import and API test.
4. Minimal C++ extension build using the same Android ABI.
5. Minimal Rust/PyO3 extension build using Cargo and the NDK linker.
6. Wheel metadata and ELF dependency audit.
7. Official Android testbed/emulator verification.
8. ARM64 physical-device and DroidPy package-flow verification.

The checked-in baseline is marked not device verified until the final two gates pass.
