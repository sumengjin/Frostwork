# Changelog

## 0.2.2+android — recovered baseline

- Preserves DroidPy's pure-Python navigation and common extraction implementation.
- Carries forward the original selector and navigation edge-case fixes.
- Separates package metadata, tests, compatibility notes, and roadmap from the DroidPy app.
- No claim of complete upstream API or standards parity.


## 0.2.3+android — non-strict extraction correctness

- Fixes `strict=False` so unsupported selectors produce empty field values instead of being raised later during extraction.
- Keeps supported fields available when another field uses an unsupported selector.
- Adds regression coverage for non-strict field modes, HTML comments, void elements, and entity decoding.
