import re
from typing import Optional

_BAR = r"\|[A-Za-z]+(?:_\{[A-Za-z]+\})?\|"
_LABEL = re.compile(r"(?<!\S)(" + _BAR + r"|(?:∠|\\angle)[A-Za-z]+)(?!\S)")
_BOUND = re.compile(r"_\{(" + _BAR + r")\}")


def _alias(label: str) -> str:
    if label.startswith("|"):
        return "bar" + re.sub(r"[_{}]", "", label[1:-1])
    return "angle" + re.sub(r"^(?:∠|\\angle)", "", label)


def normalize_measurement_labels(layout: str) -> Optional[str]:
    """Replace explicitly declared measurement names, including their references."""
    labels = {match[0] for match in _LABEL.finditer(layout)}
    if not labels:
        return None
    names = {}
    plain_labels = _LABEL.sub("", _BOUND.sub("", layout))
    existing = set()
    for word in re.findall(r"[A-Za-z]+(?:_[A-Za-z]+)*", plain_labels):
        parts = word.casefold().split("_")
        existing.update("".join(parts[:i]) for i in range(1, len(parts) + 1))
    for label in sorted(labels):
        name = _alias(label)
        key = name.casefold()
        if key in existing or (key in names and names[key] != label):
            return None
        names[key] = label

    layout = _LABEL.sub(lambda m: _alias(m[0]), layout)
    return _BOUND.sub(lambda m: "_{" + _alias(m[1]) + "}" if m[1] in labels else m[0], layout)
