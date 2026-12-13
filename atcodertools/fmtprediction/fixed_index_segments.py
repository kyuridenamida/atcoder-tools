"""Lower independent, count-prefixed segments to ordinary parallel arrays."""
import re
from typing import Optional

from atcodertools.fmtprediction.tokenize_format import _normalize_separators

_COUNT = re.compile(r'([A-Za-z]+)_(\d+|\{\d+\})')
_FIELD = re.compile(r'([A-Za-z]+)_\{(\d+),([^{}]+)\}')
_POSITION = re.compile(r'\d+|[a-z]')
_ELLIPSIS = {'…', '...', ':', '⋮', '︙'}
_DIGITS = 'zero one two three four five six seven eight nine'.split()


def _segment_rows(lines, index, count):
    """Accept only rows with matching fields and an explicit final bound."""
    records = []
    ellipsis = False
    for line in lines:
        if line in _ELLIPSIS:
            ellipsis = True
            continue
        row = [_FIELD.fullmatch(token) for token in line.split()]
        if not row or any(field is None or field[2] != index for field in row):
            return None
        records.append(row)
    if not ellipsis or len(records) < 2:
        return None
    names = [field[1] for field in records[0]]
    if len(set(names)) != len(names) or any([field[1] for field in row] != names for row in records):
        return None
    if not all(field[3].isdecimal() for field in records[0]):
        return None
    if any(not _POSITION.fullmatch(field[3]) for row in records[:-1] for field in row):
        return None
    bound = re.compile(re.escape(count) + r'(?:[+-]\d+)?')
    if any(not bound.fullmatch(field[3]) for field in records[-1]):
        return None
    return names


def normalize_fixed_index_segments(text: str) -> Optional[str]:
    lines = [line.strip() for line in _normalize_separators(
        text).splitlines() if line.strip()]
    headers = [(i, match) for i, line in enumerate(
        lines) if (match := _COUNT.fullmatch(line))]
    if len(headers) < 2 or headers[0][0] != 0 or len({match[1] for _, match in headers}) != 1:
        return None
    indices = [match[2].strip('{}') for _, match in headers]
    if len(set(indices)) != len(indices):
        return None

    used = {name.casefold() for name in re.findall(r'[A-Za-z]+', text)}
    ends = [start for start, _ in headers[1:]] + [len(lines)]
    for (start, header), end, index in zip(headers, ends, indices):
        count = header[1] + '_' + index
        names = _segment_rows(lines[start + 1:end], index, count)
        if names is None:
            return None
        suffix = 'fixed' + ''.join(_DIGITS[int(digit)] for digit in index)
        aliases = {name: name + suffix for name in [header[1], *names]}
        new_names = {name.casefold() for name in aliases.values()}
        if len(new_names) != len(names) + 1 or new_names & used:
            return None
        used.update(new_names)
        count_alias = aliases[header[1]]
        lines[start] = count_alias
        for i in range(start + 1, end):
            lines[i] = _FIELD.sub(lambda m: '{}_{{{}}}'.format(
                aliases[m[1]], m[3].replace(count, count_alias)), lines[i])
    return '\n'.join(lines)
