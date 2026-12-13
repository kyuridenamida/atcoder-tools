from copy import copy
import keyword
import re
from typing import Optional

from atcodertools.client.models.problem_content import ProblemContent

_GREEK = dict(zip(
    "αβγδεζηθικλμνξοπρστυφχψω",
    "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi "
    "omicron pi rho sigma tau upsilon phi chi psi omega".split(),
))

_LABEL = re.compile(
    r"(?<!\S)(\\(?:{})|[{}]|[A-Za-z]+(?:\\_[A-Za-z]+)+)(?=_|\s|$)"
    .format("|".join(_GREEK.values()), "".join(_GREEK))
)


def _alias(label: str) -> str:
    if label.startswith("\\"):
        return label[1:]
    if label in _GREEK:
        return _GREEK[label]
    head, *tail = label.split(r"\_")
    return head + "".join(word[0].upper() + word[1:] for word in tail)


def formatted_label_view(content: ProblemContent) -> Optional[ProblemContent]:
    blocks = content.get_input_format_blocks()
    source = "\n".join(blocks)
    labels = {m.group() for m in _LABEL.finditer(source)}
    if not labels:
        return None

    # An underscore can belong to an existing name or start its index.
    existing_names = set()
    for word in re.findall(r"[A-Za-z]+(?:_[A-Za-z]+)*", _LABEL.sub("", source)):
        parts = word.casefold().split("_")
        existing_names.update("".join(parts[:i])
                              for i in range(1, len(parts) + 1))
    names = {}
    for label in labels:
        alias = _alias(label).casefold()
        # The named TeX command and the corresponding Unicode letter
        # denote the same label. Other spellings must have distinct aliases.
        original = _alias(label) if label.startswith(
            "\\") or label in _GREEK else label
        if (keyword.iskeyword(alias) or alias in existing_names
                or (alias in names and names[alias] != original)):
            return None
        names[alias] = original

    def normalize(layout: str) -> str:
        return _LABEL.sub(lambda m: _alias(m.group()), layout)

    alternative = copy(content)
    alternative.input_format_text = normalize(content.get_input_format())
    alternative.input_format_blocks = [normalize(block) for block in blocks]
    return alternative
