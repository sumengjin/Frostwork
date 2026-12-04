# Roadmap

## Phase 0 — Recover and isolate

- [x] Recover the pure-Python implementation from DroidPy.
- [x] Recover the existing navigation and extraction tests.
- [x] Establish an independent package layout and CI test entry point.
- [x] Create the dedicated GitHub repository and move this standalone tree into it.
- [x] Add a reproducible wheel/sdist build workflow and upload build artifacts.\n- [ ] Publish a GitHub release with the verified artifacts.

## Phase 1 — API contract and correctness

- [x] Compare the exact w3lib 2.6 navigation and encoding call contract against its supported Frostwork surface.
- [x] Add signature and return-shape tests for navigation edge cases.
- [x] Add baseline regression cases for comments, void elements, and entity decoding.
- [ ] Expand malformed HTML, nested elements, and script/style regression coverage.
- [x] Establish cssselect2-backed CSS parsing and baseline tests for structural pseudo-classes, attributes, and invalid syntax.
- [ ] Expand CSS escape and comma-group terminal coverage.
- [x] Establish elementpath-backed XPath 2 parsing and baseline tests for functions, predicates, descendant axes, and empty results.
- [ ] Audit XPath result ordering and the upstream Frostwork compatibility corpus.
- [x] Define stable public exceptions and versioning rules.\n- [x] Add basic item validation, transform error reporting, and required/count checks.

## Phase 2 — Selector coverage

- [ ] Expand CSS support incrementally against upstream Frostwork's compatibility corpus.
- [ ] Expand XPath support only where it can be tested reliably without native dependencies.
- [ ] Add parser behavior tests for common crawler pages and malformed HTML fixtures.
- [ ] Keep unsupported syntax explicit.

## Phase 3 — Android integration

- [x] Build versioned pure-Python wheels / source distributions, including the private Android dependency alias (never publish that alias to PyPI).
- [ ] Validate installation on DroidPy Android 11 and Android 13 devices.
- [x] Replace the duplicated APK-seeded Frostwork source with the pinned 0.3.1+android provider and pip-visible local metadata.\n- [ ] Verify the seeded provider on physical Android 11 and Android 13 devices.
- [ ] Preserve a fallback path for offline installation.
- [x] Verify the w3lib 2.6.0 encoding and navigation integration against the real package in CI.
- [ ] Verify Parsel integration end-to-end, including its lxml dependency and selector backend.

## Non-goals for the Android baseline

- Requiring Rust, Cargo, Maturin, or a native compiler.
- Claiming full parity before the relevant tests exist.
- Breaking DroidPy's known-good `w3lib<2.6` fallback before the new integration is verified.
