# Android ARM64 CPython source-build matrix

This is the source-build plan for extending Frostwork's Android runtime coverage below Python 3.14. It is deliberately separate from the verified python.org Android embeddable runtime locks.

## Pinned CPython source releases

| Runtime | Source archive | Build route | Lifecycle |
|---|---|---|---|
| 3.10.22 | Python-3.10.22.tgz | Frostwork legacy NDK cross-build driver (not implemented yet) | End of life |
| 3.11.18 | Python-3.11.18.tgz | Frostwork legacy NDK cross-build driver (not implemented yet) | Security fixes only |
| 3.12.16 | Python-3.12.16.tgz | Frostwork legacy NDK cross-build driver (not implemented yet) | Security fixes only |
| 3.13.18 | Python-3.13.18.tgz | CPython official Android/android.py build entrypoint | Security fixes only |

Every source archive URL and SHA-256 is recorded in toolchains/android-arm64-cpython-source-matrix.json. These are source inputs, not evidence that the Android runtime has already been built or tested. Python 3.10 is retained only because the compatibility matrix explicitly requires it; it is end-of-life and must not be presented as receiving security updates.

## Native build dependencies

The planned AArch64 runtime dependency set is bzip2, libffi, OpenSSL, SQLite, and XZ. The current source-dependency artifacts are version-pinned in the matrix. GitHub release metadata exposes SHA-256 digests for three artifacts, but not for libffi and XZ. Those two digests must be independently established and checked in before any source-build job is considered reproducible or release-grade.

The upstream Chaquopy build scripts are a technical reference for the legacy CPython branches only. Frostwork will own its build driver, environment validation, toolchain selection, dependency graph, artifact layout, ABI probing, and test gates. No Chaquopy runtime binary or wheel is silently substituted for a Frostwork-built runtime.

## Build and verification gates

1. Verify every CPython source archive SHA-256 before extraction.
2. Verify every native dependency artifact SHA-256 before extraction.
3. Build the ARM64 runtime with NDK r30 and the pinned Android API target.
4. Probe the resulting runtime for sys.platform, machine/target ABI, SOABI, EXT_SUFFIX, MULTIARCH, sysconfig paths, compiler, and linker.
5. Produce the runtime package and run the Android testbed.
6. Build a CPython-version-matched native probe wheel.
7. Install it using pip inside that Android runtime, import the extension, and compare its compiled ABI with the runtime.
8. Repeat on a physical ARM64 device before marking device compatibility.

Until the Frostwork build drivers and dependency digests are complete, this matrix is planning-only. The verified 3.14/3.15 wheel pipeline remains the active baseline.
