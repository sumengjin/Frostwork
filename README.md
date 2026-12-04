# Frostwork

**A pure-Python HTML navigation, encoding, and extraction compatibility layer for DroidPy's Android-first Python runtime.**

Frostwork is being separated from DroidPy into an independently maintained Python project. The first recovered implementation is the DroidPy pure-Python compatibility layer originally added on 2026-11-25 and incrementally fixed through 2026-11-25. This repository preserves that implementation as the starting point; it does **not** claim full feature or performance parity with every upstream Frostwork release.

## Important package-name distinction

The upstream Scrapy project already owns the PyPI distribution named `frostwork` and provides a Rust/PyO3 implementation. This repository is DroidPy's Android compatibility implementation, not a fork or release of that upstream package. Its installable project name is `droidpy-frostwork-compat`, while its Python import namespace remains `frostwork` so DroidPy can provide the API surface consumed by `w3lib 2.6`. Do not publish this project under the `frostwork` distribution name. The repository includes `setup_android_alias.py` to build a **local-only** `frostwork` distribution alias for DroidPy; that wheel is installed only inside DroidPy's isolated environment so pip can satisfy w3lib's declared dependency without downloading the upstream Rust package. Never upload the alias wheel to PyPI.

## Project goals

- Keep the core implementation pure Python and usable on Android ARM64 without Rust, Cargo, or Maturin.
- Provide the `navigation()` result shape and behavior needed by the w3lib 2.6 integration path.
- Provide a practical, explicit subset of HTML extraction through CSS selectors, XPath selectors, and named fields.
- Keep unsupported selector behavior explicit instead of silently returning misleading results.
- Maintain a portable test suite that runs outside Android as well as in DroidPy's CI.
- Evolve the API and compatibility matrix independently from the DroidPy application.

## Current status

**Current version: 0.2.4+android — early compatibility implementation.**

The CI suite tests Python 3.10–3.14 and runs integration checks against the real `w3lib 2.6.0` on Python 3.11–3.14.

Implemented today:

- `navigation()`: browser-oriented first base href and shortest-delay meta-refresh selection (later declaration wins ties).
- UTF-8 / UTF-16 BOM handling, explicit encoding, HTTP content-type charset, meta charset fallback, and browser-oriented URL/TLD-aware autodetection with a pure-Python legacy detector.
- `Page.field()`, `Page.field_all()`, and `Page.field_join()`.
- `Item.get()`, `Item.value()`, `Item.get_all()`, and `Item.to_dict()`.
- Common CSS tag, id, class, attribute-presence and attribute-equality selectors; descendant and child combinators; `::text` and `::attr(name)`.
- A deliberately limited XPath subset for child/descendant paths, simple attribute predicates, terminal `/text()`, and `/@attribute`.
- Explicit `UnsupportedSelector` errors for unsupported syntax.
- `strict=False` extraction that preserves supported fields and returns empty values for unsupported selectors.

Not yet implemented: complete CSS or XPath standards, HTML5 tree-construction parity, the full WHATWG encoding-sniffing algorithm, streaming parsing, every upstream Frostwork API, or native-parser performance. See [Compatibility](docs/COMPATIBILITY.md) and [Roadmap](docs/ROADMAP.md).

## Installation

For development:

```bash
python -m pip install -e ".[test]"
python -m pytest
```

The implementation is pure Python; `charset-normalizer` is the only runtime dependency and provides a mobile-compatible fallback for legacy text encodings.

## Basic usage

```python
from frostwork import Page, navigation

nav = navigation(
    b'<base href="/shop/"><meta http-equiv="refresh" content="3;url=sale">',
    "https://example.com/products",
)
print(nav.base_url)
print(nav.meta_refresh)

item = (
    Page()
    .field("title", "article h1::text")
    .field_all("images", "img::attr(src)")
    .field_join("description", "//article//p/text()", " ", syntax="xpath")
    .extract(html, url="https://example.com")
)
print(item.to_dict())
```

## Android / DroidPy integration

DroidPy originally seeded this module into its embedded Termux Python user path and included distribution metadata so Python package tooling could discover it. The standalone project is now the source of truth for future Frostwork development. DroidPy should consume a pinned Frostwork release or source revision rather than silently maintaining a second divergent copy.

The external Termux Bridge previously used the conservative `w3lib<2.6` installation route. That workaround remains a separate deployment choice; it does not replace the goal of developing Frostwork independently.

## Development principles

1. Keep the runtime dependency-free unless a dependency is demonstrably Android-compatible.
2. Do not add Rust/native build requirements to the Android baseline.
3. Add tests before expanding selector or navigation behavior.
4. Document unsupported behavior and compatibility boundaries.
5. Preserve the original recovered implementation and test history when making major rewrites.

## License

Apache-2.0. See [LICENSE](LICENSE).
