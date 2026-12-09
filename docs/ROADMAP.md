# Roadmap

## Phase 0 — Recover and isolate

- [x] Recover the pure-Python implementation from DroidPy.
- [x] Recover the existing navigation and extraction tests.
- [x] Establish an independent package layout and CI test entry point.
- [x] Create the dedicated GitHub repository and move this standalone tree into it.
- [x] Add a reproducible wheel/sdist build workflow and upload build artifacts.
- [ ] Publish a GitHub release with the verified artifacts.

## Phase 1 — API contract and correctness

- [x] Compare the exact w3lib 2.6 navigation and encoding call contract against its supported Frostwork surface.
- [x] Add signature and return-shape tests for navigation edge cases.
- [x] Add baseline regression cases for comments, void elements, and entity decoding.
- [ ] Expand malformed HTML, nested elements, and script/style regression coverage.
- [x] Establish cssselect2-backed CSS parsing and baseline tests for structural pseudo-classes, attributes, and invalid syntax.
- [ ] Expand CSS escape and comma-group terminal coverage.
- [x] Establish elementpath-backed XPath 2 parsing and baseline tests for functions, predicates, descendant axes, and empty results.
- [ ] Audit XPath result ordering and the upstream Frostwork compatibility corpus.
- [x] Define stable public exceptions and versioning rules.
- [x] Add basic item validation, transform error reporting, and required/count checks.

## Phase 2 — Selector coverage

- [ ] Expand CSS support incrementally against upstream Frostwork's compatibility corpus.
- [ ] Expand XPath support only where it can be tested reliably without native dependencies.
- [ ] Add parser behavior tests for common crawler pages and malformed HTML fixtures.
- [ ] Keep unsupported syntax explicit.

## Phase 3 — Android integration

- [x] Build versioned pure-Python wheels / source distributions, including the private Android dependency alias (never publish that alias to PyPI).
- [ ] Validate installation on DroidPy Android 11 and Android 13 devices.
- [x] Replace the duplicated APK-seeded Frostwork source with the pinned 0.3.1+android provider and pip-visible local metadata.
- [ ] Verify the seeded provider on physical Android 11 and Android 13 devices.
- [ ] Preserve a fallback path for offline installation.
- [x] Verify the w3lib 2.6.0 encoding and navigation integration against the real package in CI.
- [ ] Verify Parsel integration end-to-end, including its lxml dependency and selector backend.

## Non-goals for the Android baseline

- Requiring Rust, Cargo, Maturin, or a native compiler.
- Claiming full parity before the relevant tests exist.
- Breaking DroidPy's known-good `w3lib<2.6` fallback before the new integration is verified.


## Phase 4 — DroidPy package marketplace and storage lifecycle

These are runtime/package-manager responsibilities implemented in DroidPy and integrated with Frostwork; Frostwork must expose the compatibility/build metadata needed by the manager.

- [ ] Add an in-app package marketplace connected to the official PyPI package index and PyPI JSON API.
- [ ] Provide package search, project details, release/version selection, Python/Android compatibility indicators, dependency previews, and project links.
- [ ] Support install, upgrade, downgrade, uninstall, and install logs through the same resolver used by pip; do not create a separate incompatible package database.
- [ ] Track installed files, direct dependencies, reverse dependencies, native shared libraries, and ownership so uninstall never removes files still required by another package.
- [ ] Add safe temporary-build cleanup, failed-build cleanup, orphaned-artifact inspection, and separately controlled wheel-cache cleanup.
- [ ] Show storage usage by installed packages, build tools, native libraries, wheel cache, and temporary files; require confirmation before deleting reusable caches or build toolchains.
- [ ] Preserve offline reinstall where cached wheels and dependencies are available.

## Phase 5 — Android native wheel and shared-library build system

**Primary target: official CPython Android `aarch64-linux-android`, not the Termux Python ABI.** The current Termux-backed DroidPy environment remains a transitional compatibility target only. Keep Frostwork's own HTML extraction core pure Python; native compilation is a separate backend capability for packages that need it.

## Phase 5 — Android native wheel and shared-library build system

- [ ] Establish a pinned official CPython Android ARM64 baseline (Python patch version, SOABI, Android API level, NDK and compiler).
- [ ] Build wheels tagged for the Android platform (for example `android_29_arm64_v8a` when the declared minimum API is 29); never rename or repack Linux/Termux wheels as Android wheels.
- [ ] Link CPython extension modules against the matching official `libpython3.x.so` and validate their Bionic dependencies.
- [ ] Test wheels using the official CPython Android testbed/emulator and separately record ARM64 physical-device verification.
- [ ] Preserve a separately labeled Termux compatibility lane until DroidPy completes its runtime migration.

- [ ] Add an Android ARM64 build backend that obtains source distributions when no compatible wheel exists; never attempt to convert an x86_64 binary wheel into ARM64 by renaming or repacking it.
- [ ] Build native extensions from source with the matching Android/Termux toolchain and Python ABI, including C, C++, and Rust projects where their upstream build systems permit it.
- [ ] Build or port compatible native dependencies as Android ARM64 shared libraries; use Bionic/Android APIs or explicit compatibility shims rather than assuming glibc binaries are loadable on Android.
- [ ] Record each build's source hash, compiler/toolchain versions, Android API level, Python ABI, dependency graph, build flags, and resulting wheel/shared-library hashes.
- [ ] Validate produced wheels by installing and exercising their core APIs on Android ARM64; Linux CI success alone must not mark a package Android-compatible.
- [ ] Cache successful wheels and shared libraries by full ABI/toolchain/dependency key; invalidate safely when any key changes.
- [ ] Report unsupported system APIs and missing native dependencies clearly, and fall back to pure-Python alternatives where practical.
