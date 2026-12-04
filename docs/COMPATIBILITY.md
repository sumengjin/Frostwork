# Compatibility matrix

This document describes the recovered 0.2.4+android baseline. It is intentionally conservative: passing the listed tests does not imply standards-complete browser parsing.

## Navigation

| Capability | Status | Notes |
|---|---|---|
| `navigation(html, url, encoding=None, content_type=None, base_url=True, meta_refresh=True, scripting=True)` | Implemented subset | Returns `Navigation(base_url, meta_refresh)`. |
| First `<base href>` element | Implemented subset | First href attribute freezes the base, including empty values; resolved with `urllib.parse.urljoin`. |
| Meta refresh | Implemented subset | Selects the shortest delay; ties resolve to the later declaration. Template and script contents are ignored, and noscript behavior follows the scripting flag. |
| Ignore refresh inside `noscript` when scripting is enabled | Implemented | Uses ancestor inspection. |
| UTF-8 / UTF-16 BOM | Implemented | Decodes with replacement for invalid sequences. |
| Explicit encoding / HTTP charset / basic meta charset | Implemented | Valid UTF-8 is preferred; invalid streams use a conservative region fallback, not a full browser detector. |

## Extraction

| API / syntax | Status |
|---|---|
| `Page.field(name, selector, syntax="css", map=None)` | Implemented |
| `Page.field_all(...)` | Implemented |
| `Page.field_join(..., separator=" ")` | Implemented |
| `Item.get()`, `value()`, `get_all()`, `to_dict()` | Implemented |
| `extract(html, {name: selector}, strict=True)` | Implemented helper; `strict=False` returns empty values for unsupported fields |
| CSS tag, `*`, `#id`, `.class` | Implemented subset |
| CSS attribute presence and exact equality | Implemented subset |
| CSS descendant and child combinators | Implemented subset |
| CSS `::text` and `::attr(name)` | Implemented extension |
| XPath child / descendant paths | Implemented subset |
| XPath simple `[@attr]` and `[@attr='value']` predicates | Implemented subset |
| XPath terminal `/text()` and `/@attr` | Implemented subset |

## Explicitly unsupported / not promised

- Full CSS selector grammar, pseudo-classes, pseudo-elements, sibling combinators, selector groups, and all escaping rules.
- Full XPath 1.0 / 2.0, arbitrary axes, functions, unions, positional predicates, and namespace handling.
- Browser-equivalent HTML5 tree construction and malformed-markup recovery.
- Complete WHATWG character encoding detection.
- Streaming extraction, parser performance parity, and full upstream Frostwork API parity.

Unsupported syntax should raise `UnsupportedSelector` where detected. If a construct is not recognized correctly, add a regression test before claiming support.


## Real w3lib integration

The CI workflow installs the actual `w3lib==2.6.0` package on Python 3.11–3.14 and exercises its public encoding and HTML-navigation call paths against this implementation. The project also builds a local-only distribution alias named `frostwork` so pip can satisfy w3lib's declared dependency inside DroidPy. This alias is not a public PyPI release and must never be published there.


## Runtime dependencies

The core remains free of Rust, Cargo, Maturin, C extensions, and platform-specific wheels. The only runtime dependency is `charset-normalizer`, used as a pure-Python best-effort substitute for upstream chardetng when a document is neither declared nor valid UTF-8. The detector is explicitly approximate and is tested against common legacy encodings.
