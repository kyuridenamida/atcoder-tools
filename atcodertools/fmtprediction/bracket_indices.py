import re

_REFERENCE = re.compile(
    r"(?<![A-Za-z0-9_\\])([A-Za-z]+)(?:_\{([A-Za-z0-9+ -]+)\})?"
    r"((?:\[[A-Za-z0-9+ -]+\])+)(?!\[)"
)
_COORDINATE = re.compile(r"\[([^]]+)\]")


def normalize_bracket_indices(layout: str) -> str:
    """Put bracket coordinates in the usual subscript token."""
    def replace(match):
        coordinates = _COORDINATE.findall(match[3])
        if match[2] is not None:
            coordinates.insert(0, match[2])
        coordinates = ["".join(value.split()) for value in coordinates]
        if len(coordinates) > 3 or not all(coordinates):
            return match[0]
        return match[1] + "_{" + ",".join(coordinates) + "} "

    return _REFERENCE.sub(replace, layout)
