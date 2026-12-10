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

Each runtime URL, archive name, SHA-256, and libpython name is pinned in its versioned lock under `toolchains/`. CI downloads both official archives, checks their digest, verifies the matching libpython is ELF64 AArch64, then extracts each release package and runs the ABI probe through CPython's embedded Android testbed app on a managed emulator.

## ABI rules

- SOABI must be queried from the exact official Android CPython runtime/testbed. It is intentionally not guessed from the archive filename.
- Android wheels must use the Android platform tag and exact CPython ABI.
- Every extension module must explicitly link against the matching version's libpython shared library and use Bionic-compatible dependencies.
- A Linux manylinux wheel or a Termux wheel must never be renamed and treated as an official CPython Android wheel.
- Rust build scripts must use the NDK clang driver for aarch64-linux-android rather than a host linker.

## Verified first C-extension proof

CI run [48675581815](https://github.com/sumengjin/Frostwork/actions/runs/48675581815) completed successfully with all 20 jobs passing. For CPython 3.14.11 and 3.15.3 it compiled the probe with NDK r30, audited the ELF, packaged a PEP 427 Android wheel, installed it through pip in the official Android testbed, and imported the extension. The managed testbed uses x86_64 with ARM64 translation; this is not physical-device certification.

## ELF dependency-symbol audit

The ELF gate now inspects the extension's undefined dynamic imports and resolves required symbols against the exports of the complete `DT_NEEDED` dependency closure. The builder discovers each direct and transitive dependency from the CPython prefix and the NDK's Android API-specific ARM64 sysroot, reads its dynamic symbol table, and fails closed if a required library or symbol is missing. Versioned imports are checked against the provider's symbol version. Weak undefined imports are reported separately because ELF permits them to remain unresolved.

This is a static dependency-closure check, not a replacement for Android's runtime linker. It does not prove every relocation, namespace policy, symbol interposition behavior, or API-level availability on a physical device. Those remain separate device/runtime gates.

## Remaining verification boundary

1. Repeat the install/import/API test on a physical ARM64 device.
2. Verify installation, upgrade, and uninstall through DroidPy's real pip/package-manager flow.
3. Extend the builder from the minimal probe to representative third-party C/C++ packages, then Rust/PyO3 packages, with reproducible dependency recipes.
4. Add full runtime-linker validation and API-level symbol availability checks before claiming broad package compatibility.

The checked-in baselines remain marked not device verified until the physical-device gates pass.
