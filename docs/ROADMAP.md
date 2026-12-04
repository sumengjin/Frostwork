# Roadmap

## Phase 0 — Recover and isolate

- [x] Recover the pure-Python implementation from DroidPy.
- [x] Recover the existing navigation and extraction tests.
- [x] Establish an independent package layout and CI test entry point.
- [ ] Create the dedicated GitHub repository and move this standalone tree into it.
- [ ] Add a reproducible release workflow and publish the recovered baseline.

## Phase 1 — API contract and correctness

- [x] Compare the exact w3lib 2.6 navigation and encoding call contract against its supported Frostwork surface.
- [x] Add signature and return-shape tests for navigation edge cases.
- [x] Add baseline regression cases for comments, void elements, and entity decoding.\n- [ ] Expand malformed HTML, nested elements, and script/style regression coverage.
- [ ] Add CSS parser tests for whitespace, quoted attributes, escaping, and invalid syntax.
- [ ] Add XPath tests for absolute vs relative paths, descendant axes, predicates, and empty results.
- [ ] Define stable public exceptions and versioning rules.

## Phase 2 — Selector coverage

- [ ] Expand CSS support incrementally with a documented compatibility matrix.
- [ ] Expand XPath support only where it can be tested reliably without native dependencies.
- [ ] Add parser behavior tests for common crawler pages.
- [ ] Keep unsupported syntax explicit.

## Phase 3 — Android integration

- [ ] Build versioned pure-Python wheels / source distributions, including the private Android dependency alias (never publish that alias to PyPI).
- [ ] Validate installation on DroidPy Android 11 and Android 13 devices.
- [ ] Replace the duplicated APK-seeded source with a pinned package release.
- [ ] Preserve a fallback path for offline installation.
- [x] Verify the w3lib 2.6.0 encoding and navigation integration against the real package in CI.\n- [ ] Verify Parsel integration end-to-end, including its lxml dependency and selector backend.

## Non-goals for the Android baseline

- Requiring Rust, Cargo, Maturin, or a native compiler.
- Claiming full parity before the relevant tests exist.
- Breaking DroidPy's known-good `w3lib<2.6` fallback before the new integration is verified.
