# Frostwork

**A pure-Python HTML navigation, encoding, and extraction compatibility layer for DroidPy's Android-first Python runtime.**

Frostwork has been separated from DroidPy into an independently maintained Python project. The first recovered implementation is the DroidPy pure-Python compatibility layer originally added on 2026-11-25 and incrementally fixed through 2026-11-25. This repository preserves that implementation as the starting point; it does **not** claim full feature or performance parity with every upstream Frostwork release.

## Important package-name distinction

The upstream Scrapy project already owns the PyPI distribution named `frostwork` and provides a Rust/PyO3 implementation. This repository is DroidPy's Android compatibility implementation, not a fork or release of that upstream package. Its installable project name is `droidpy-frostwork-compat`, while its Python import namespace remains `frostwork` so DroidPy can provide the API surface consumed by `w3lib 2.6`. Do not publish this project under the `frostwork` distribution name. The repository includes `setup_android_alias.py` to build a **local-only** `frostwork` distribution alias for DroidPy; that wheel is installed only inside DroidPy's isolated environment so pip can satisfy w3lib's declared dependency without downloading the upstream Rust package. Never upload the alias wheel to PyPI.

## Project goals

- Keep the core implementation pure Python and usable on Android ARM64 without Rust, Cargo, or Maturin.
- Provide the `navigation()` result shape and behavior needed by the w3lib 2.6 integration path.
- Provide a reusable extraction API with positional CSS/XPath columns, named Page fields, nested many/one groups, and schema checks.
- Keep unsupported selector behavior explicit instead of silently returning misleading results.
- Maintain a portable test suite that runs outside Android as well as in DroidPy's CI, including real w3lib, Scrapy/Parsel, requests, httpx, and BeautifulSoup smoke tests.
- Evolve the API and compatibility matrix independently from the DroidPy application.

## Current status

**Current version: 0.3.1+android — early compatibility implementation.**

The CI suite tests Python 3.10–3.14 and runs integration checks against the real `w3lib 2.6.0` on Python 3.11–3.14.

Implemented today:

- `navigation()`: browser-oriented first base href and shortest-delay meta-refresh selection (later declaration wins ties).
- UTF-8 / UTF-16 BOM handling, explicit encoding, HTTP content-type charset, meta charset fallback, and browser-oriented URL/TLD-aware autodetection with a pure-Python legacy detector.
- `extract()` and `extract_grouped()` with ordered result columns.
- `Page.field()`, `Page.field_all()`, `Page.field_join()`, `Page.many()`, and `Page.one()`.
- `Page.check()` and `check()` for selector schema audits.
- `Item.get()`, `Item.value()`, `Item.get_all()`, `Item.to_dict()`, `Item.to_json()`, `Item.empty_fields()`, and `Item.validate()`.
- CSS selectors through `cssselect2`, including common structural pseudo-classes and attribute operators; `::text` and `::attr(name)` extensions.
- XPath expressions through `elementpath`'s XPath 2.0 parser, with a pure-Python HTML5 tree built by `html5lib`.
- XPath support through elementpath, including common paths, predicates, text/attribute results, and XPath 2.0 functions.
- Explicit `UnsupportedSelector` errors for unsupported syntax.
- `strict=False` extraction that preserves supported fields and returns empty values for unsupported selectors.

Not yet implemented: full browser/upstream selector parity, upstream chardetng-equivalent encoding detection, full upstream Frostwork validation and web-poet APIs, streaming parsing, or native-parser performance. See [Compatibility](docs/COMPATIBILITY.md) and [Roadmap](docs/ROADMAP.md).

## Installation

For development:

```bash
python -m pip install -e ".[test]"
python -m pytest
```

The default runtime dependencies are `html5lib`, `cssselect2`, `elementpath`, and `charset-normalizer`; all are Python implementations. An optional `parser="lxml"` backend uses the native lxml package when available. On Android, use the Termux `python-lxml` package and install the pure-Python `cssselect` package; the default browser backend remains fully usable without lxml.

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

## Official Android CPython direction

The long-term DroidPy runtime target is the official CPython Android `aarch64-linux-android` distribution, initially pinned to a Python 3.14 maintenance release. The official Android package is an embeddable runtime loaded by the Android app through JNI; it is not a drop-in Termux `python` executable. DroidPy will migrate in stages and keep its Termux shell/PTY separate from the Python engine during the transition.

Frostwork has two distinct responsibilities:
- Maintain this standalone pure-Python HTML navigation, encoding and extraction compatibility package.
- Develop the planned Android ARM64 wheel/shared-library build and compatibility backend for the exact official CPython Android ABI.

DroidPy alone owns the package marketplace, pip/PyPI resolver, install/update/uninstall lifecycle, runtime selection and user-facing storage controls. Frostwork supplies tested compatibility metadata and build artifacts; it does not become a second package manager.

See [Official CPython Android backend](docs/ANDROID_CPYTHON_BACKEND.md) and [Android package scope](docs/ANDROID_PACKAGE_SCOPE.md).

## Android / DroidPy integration

DroidPy originally seeded this module into its embedded Termux Python user path and included distribution metadata so Python package tooling could discover it. The standalone project is now the source of truth for future Frostwork development. DroidPy 2.0 now seeds the pinned 0.3.1+android source and local distribution metadata into its runtime import path. CI verifies that pip recognizes this exact asset seed, installs w3lib 2.6.0 without pulling the upstream Rust package, and successfully exercises the w3lib HTML helpers.

The external Termux Bridge previously used the conservative `w3lib<2.6` installation route. The new CI tests real `w3lib==2.6.0` against a private local distribution alias. The build artifact contains both wheels; install them in this order inside DroidPy's isolated environment:

```bash
python -m pip install droidpy_frostwork_compat-0.3.1+android-py3-none-any.whl
python -m pip install --no-deps frostwork-0.3.1+android-py3-none-any.whl
python -m pip install --no-deps w3lib==2.6.0
python -m pip check
```

The alias must be installed before w3lib so pip does not fetch the upstream Rust distribution. Keep this package and w3lib pinned together; do not publish the alias to PyPI.

## Development principles

1. Keep runtime dependencies pure Python or demonstrably Android-compatible.
2. Do not add Rust/native build requirements to the Android baseline.
3. Add tests before expanding selector or navigation behavior.
4. Document unsupported behavior and compatibility boundaries.
5. Preserve the original recovered implementation and test history when making major rewrites.

## License

Apache-2.0. See [LICENSE](LICENSE).
