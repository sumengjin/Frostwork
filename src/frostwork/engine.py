"""Pure-Python selector backend for Frostwork.

The backend uses html5lib for browser-style HTML tree construction, cssselect2
for CSS selectors, and elementpath for XPath. All are Python implementations;
no Rust, Cargo, Maturin, lxml, or platform-specific wheel is required.
"""
from __future__ import annotations

import re
from xml.etree import ElementTree as ET

from . import UnsupportedSelector


def parse_document(source: str):
    import html5lib

    tree = html5lib.parse(
        source,
        treebuilder="etree",
        namespaceHTMLElements=False,
    )
    return tree.getroot() if hasattr(tree, "getroot") else tree


def _split_extension(selector: str):
    value = selector.strip()
    attr = re.search(r"::attr\(([A-Za-z_][\w:.-]*)\)$", value)
    if attr:
        prefix = value[:attr.start()]
        descendant = bool(prefix and prefix[-1].isspace())
        return prefix.strip(), ("attr", attr.group(1)), descendant
    if value.endswith("::text"):
        prefix = value[:-6]
        descendant = bool(prefix and prefix[-1].isspace())
        return prefix.strip(), ("text", None), descendant
    if "::" in value:
        raise UnsupportedSelector(f"Unsupported CSS pseudo-element: {value}")
    return value, None, False


def _css_elements(root, selector: str):
    from cssselect2 import ElementWrapper, compile_selector_list
    from cssselect2.parser import SelectorError

    if re.search(r":(?:hover|active|focus|visited|link|target|focus-within|focus-visible)\b", selector):
        raise UnsupportedSelector("Dynamic browser-state pseudo-classes are unsupported")
    try:
        compiled = compile_selector_list(selector)
    except SelectorError as exc:
        raise UnsupportedSelector(str(exc)) from exc
    if any(item.pseudo_element is not None for item in compiled):
        raise UnsupportedSelector("CSS pseudo-elements other than ::text and ::attr(name) are unsupported")
    wrapper = ElementWrapper.from_html_root(root)
    return [
        node.etree_element
        for node in wrapper.iter_subtree()
        if any(item.test(node) for item in compiled)
    ]


def _text_nodes(element, descendants: bool):
    if element.text:
        yield element.text
    for child in element:
        if descendants:
            yield from _text_nodes(child, True)
        if child.tail:
            yield child.tail


def _attribute_values(element, name: str, descendants: bool):
    nodes = element.iter() if descendants else (element,)
    for node in nodes:
        if name in node.attrib:
            yield node.attrib[name]


def _outer_html(element) -> str:
    return ET.tostring(element, encoding="unicode", method="html")


def _css_values(root, selector: str):
    expression, pseudo, descendants = _split_extension(selector)
    if not expression:
        raise UnsupportedSelector("CSS selector is empty")
    elements = _css_elements(root, expression)
    if pseudo is None:
        return [_outer_html(node) for node in elements]
    if pseudo[0] == "text":
        return [value for node in elements for value in _text_nodes(node, descendants)]
    return [
        value
        for node in elements
        for value in _attribute_values(node, pseudo[1], descendants)
    ]


def _xpath_values(root, selector: str):
    import elementpath
    from elementpath import XPath2Parser

    expression = selector.strip()
    if not expression.startswith(("/", "./", "../", "normalize-space(")):
        raise UnsupportedSelector("XPath must be an absolute or explicit relative path")

    def evaluate(path):
        return elementpath.select(root, path, parser=XPath2Parser)

    def document_order(nodes):
        positions = {id(node): index for index, node in enumerate(root.iter())}
        return sorted(nodes, key=lambda node: positions.get(id(node), 1 << 60))

    try:
        # XPath engines may yield reverse-axis intermediate results first. Text
        # and attribute node sets have no parent pointer in ElementPath's public
        # result, so resolve their owner elements and restore document order.
        if expression.endswith("/text()"):
            parent_path = expression[:-7]
            owners = [node for node in evaluate(parent_path) if isinstance(node, ET.Element)]
            values = []
            for owner in document_order(owners):
                if owner.text:
                    values.append(owner.text)
                for child in owner:
                    if child.tail:
                        values.append(child.tail)
            return values

        attr = re.search(r"/@([A-Za-z_][\\w:.-]*)$", expression)
        if attr:
            parent_path, name = expression[:attr.start()], attr.group(1)
            if parent_path == "//":
                parent_path = "//*"
            owners = [node for node in evaluate(parent_path) if isinstance(node, ET.Element)]
            return [
                node.attrib[name]
                for node in document_order(owners)
                if name in node.attrib
            ]

        results = evaluate(expression)
    except Exception as exc:
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise
        raise UnsupportedSelector(str(exc)) from exc

    if isinstance(results, (str, bytes)) or not hasattr(results, "__iter__"):
        results = [results]
    if results and all(isinstance(result, ET.Element) for result in results):
        results = document_order(results)
    values = []
    for result in results:
        if isinstance(result, ET.Element):
            values.append(_outer_html(result))
        elif result is not None:
            values.append(str(result))
    return values


def _syntax_for(selector, syntax=None):
    if isinstance(selector, tuple) and len(selector) == 2:
        selector, syntax = selector
    if not isinstance(selector, str):
        raise TypeError(f"selector must be str, got {type(selector).__name__}")
    if syntax not in (None, "css", "xpath"):
        raise ValueError("syntax must be 'css', 'xpath' or None")
    if syntax is None:
        syntax = "xpath" if selector.lstrip().startswith(("/", "./", "../", "normalize-space(")) else "css"
    return selector, syntax


def validate_selector(selector, syntax=None):
    value, mode = _syntax_for(selector, syntax)
    if mode == "css":
        expression, _, _ = _split_extension(value)
        if not expression:
            raise UnsupportedSelector("CSS selector is empty")
        _css_elements(parse_document("<html></html>"), expression)
    else:
        import elementpath
        from elementpath import XPath2Parser

        try:
            XPath2Parser().parse(value)
        except Exception as exc:
            raise UnsupportedSelector(str(exc)) from exc
    return value, mode


def select_values(root, selector, syntax=None):
    value, mode = _syntax_for(selector, syntax)
    if mode == "css":
        return _css_values(root, value)
    return _xpath_values(root, value)


def extract_columns(root, selectors, *, strict=True, syntax=None):
    columns = []
    for selector in selectors:
        try:
            value, mode = validate_selector(selector, syntax)
            columns.append(select_values(root, value, mode))
        except UnsupportedSelector:
            if strict:
                raise
            columns.append([])
    return columns



def select_nodes(root, selector, syntax=None):
    value, mode = validate_selector(selector, syntax)
    if mode == "css":
        expression, pseudo, _ = _split_extension(value)
        if pseudo is not None:
            raise UnsupportedSelector("A container selector must select elements, not values")
        return _css_elements(root, expression)
    import elementpath
    from elementpath import XPath2Parser

    try:
        results = elementpath.select(root, value, parser=XPath2Parser)
    except Exception as exc:
        raise UnsupportedSelector(str(exc)) from exc
    return [result for result in results if isinstance(result, ET.Element)]
