import re

_HTML_UTILITY_RE = re.compile(
    r"(?<![a-zA-Z0-9_-])((?:(?:sm|md|lg|xl|2xl|hover|focus|disabled):)*tw-[a-z0-9./-]+)"
)
_CSS_SELECTOR_RE = re.compile(
    r"\.((?:(?:sm|md|lg|xl|2xl|hover|focus|disabled)\\:)*tw-[a-z0-9\\./-]+)"
)
_PSEUDO_CLASS_RE = re.compile(r":(?:hover|focus|disabled|active)\b")


def extract_used_utility_classes(html: str) -> set[str]:
    return set(_HTML_UTILITY_RE.findall(html))


def extract_defined_utility_classes(css: str) -> set[str]:
    defined: set[str] = set()
    for raw_selector in _CSS_SELECTOR_RE.findall(css):
        cleaned = _PSEUDO_CLASS_RE.sub("", raw_selector)
        normalized = cleaned.replace("\\:", ":").replace("\\.", ".")
        defined.add(normalized)
    return defined


def find_undefined_utility_classes(html: str, css: str) -> set[str]:
    return extract_used_utility_classes(html) - extract_defined_utility_classes(css)
