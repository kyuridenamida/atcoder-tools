"""Explicit input records used only by the built-in generators."""
from dataclasses import dataclass
import keyword
import re
from typing import Optional

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.models.format import Format, Pattern
from atcodertools.fmtprediction.models.index import Index
from atcodertools.fmtprediction.models.type import Type
from atcodertools.fmtprediction.models.variable import Variable
from atcodertools.fmtprediction.multi_case_layout import _is_ellipsis_line
from atcodertools.fmtprediction.predict_types import _convert_to_proper_type

_SCALAR = re.compile(r"([A-Za-z]+)_([A-Za-z0-9]+)")
_VALUES = re.compile(r"([A-Za-z]+)_\{([A-Za-z0-9]+),([A-Za-z0-9_]+)\}")
# These identifiers occur as syntax or helpers in at least one supported reader.
_RESERVED = {'int', 'float', 'string', 'var', 'let', 'type', 'proc', 'main', 'solve',
             'tokens', 'stdin', 'stdout', 'stderr', 'std', 'discard', 'end', 'bool',
             'char', 'using', 'auto', 'template', 'vector', 'scanf', 'cin', 'echo'}


@dataclass(frozen=True)
class Repeat:
    length: str
    values: str
    separate_line: bool = False


class RecordPattern(Pattern[Variable]):
    def __init__(self, count, variables, body):
        self.count = count
        self.variables = variables
        self.body = body

    def all_vars(self):
        return self.variables

    def with_replaced_vars(self, name_to_var):
        return RecordPattern(self.count, [name_to_var[v.name] for v in self.variables], self.body)


def _ragged_example(scalars, values):
    fields = [_SCALAR.fullmatch(word) for word in scalars.split()]
    words = values.split()
    if not fields or not all(fields) or len(words) < 3:
        return None
    if words[-2] != r'\ldots' and not _is_ellipsis_line(words[-2]):
        return None
    end = _VALUES.fullmatch(words[-1])
    if not end or not _VALUES.fullmatch(words[0]):
        return None
    index = fields[0][2]
    if end[2] != index or any(field[2] != index for field in fields):
        return None
    if any(not (ref := _VALUES.fullmatch(word)) or ref[1] != end[1] or ref[2] != index
           or ref[3] != str(position)
           for position, word in enumerate(words[:-2], 1)):
        return None
    names = [field[1] for field in fields]
    lengths = [name for name in names if name + '_' + index == end[3]]
    if len(lengths) != 1:
        return None
    return index, names, Repeat(lengths[0], end[1])


def _ragged_window(lines):
    def example(i, width):
        if width == 2:
            return _ragged_example(lines[i], lines[i + 1])
        words = lines[i].split()
        split = next(
            (j for j, word in enumerate(words) if ',' in word), len(words)
        )
        return _ragged_example(' '.join(words[:split]), ' '.join(words[split:]))

    separator = next(
        (i for i in range(len(lines) - 2, 0, -1)
         if _is_ellipsis_line(lines[i])),
        None,
    )
    if separator is None:
        return None
    width = len(lines) - 1 - separator
    if width not in {1, 2}:
        return None
    final = example(separator + 1, width)
    if not final:
        return None
    count, names, body = final
    index, first = 1, separator - width
    while first > 0:
        previous = example(first, width)
        if not previous or previous[1:] != final[1:]:
            break
        first -= width
        index += 1
    if index == 1:
        return None
    for i in range(1, index):
        if example(first + i * width, width)[0] != str(i):
            return None
    return first + width, count, [*names, body.values], Repeat(body.length, body.values, width == 2)


def _sample_fields(rows, names, body):
    """Read explicit fields from the physical records, keeping empty value rows."""
    prefix = names[:-1]
    stride = 2 if body.separate_line else 1
    for i in range(0, len(rows), stride):
        words = rows[i].split()
        if len(words) < len(prefix):
            raise ValueError('short record')
        fields = dict(zip(prefix, words))
        count = int(fields[body.length])
        values = (
            rows[i + 1].split() if stride == 2 else words[len(prefix):]
        )
        if len(values) != count or (stride == 2 and len(words) != len(prefix)):
            raise ValueError('wrong record length')
        yield from fields.items()
        yield from ((body.values, value) for value in values)


def _index(start, end):
    index = Index()
    index.update(start)
    index.update(end)
    return index


def predict_records(content: ProblemContent) -> Optional[Format[Variable]]:
    """Return a built-in reader plan if the declared record window is explicit."""
    from atcodertools.fmtprediction.predict_format import (
        MultiplePredictionResultsError, NoPredictionResultError,
        _normalize_layout_tex_commands, _predict_single_case,
    )

    blocks = [_normalize_layout_tex_commands(block).strip()
              for block in content.get_input_format_blocks()]
    if len(blocks) != 1 or not content.get_samples():
        return None
    lines = [line.strip() for line in blocks[0].splitlines() if line.strip()]
    if not lines:
        return None
    recognized = _ragged_window(lines)
    if not recognized:
        return None
    first, count, names, body = recognized
    header = lines[0].split()
    if not first or header.count(count) != 1:
        return None
    pos = header.index(count)
    stride = 2 if body.separate_line else 1
    observed = {}
    prefix = []
    try:
        for sample in content.get_samples():
            rows = sample.get_input().splitlines()
            size = int(rows[0].split()[pos]) * stride
            if size < 0 or size >= len(rows):
                return None
            boundary = len(rows) - size
            for name, word in _sample_fields(rows[boundary:], names, body):
                kind = Type.from_py_type(type(_convert_to_proper_type(word)))
                observed[name] = (
                    observed[name].intersect(kind)
                    if name in observed
                    else kind
                )
            prefix.append(Sample('\n'.join(rows[:boundary]) + '\n', ''))
        prefix_format = _predict_single_case(
            ProblemContent('\n'.join(lines[:first]), prefix)
        ).format
    except (IndexError, KeyError, ValueError, NoPredictionResultError, MultiplePredictionResultsError):
        return None
    existing = {v.name.casefold() for v in prefix_format.all_vars()}
    added = {name.casefold() for name in names}
    count_vars = [
        v for v in prefix_format.all_vars()
        if v.name == count and v.dim_num() == 0 and v.type == Type.int
    ]
    if (len(count_vars) != 1 or set(observed) != set(names) or existing & added or len(added) != len(names)
            or added & _RESERVED or any(map(keyword.iskeyword, names))):
        return None
    if observed[body.length] != Type.int:
        return None
    variables = [Variable(name, _index('1', count), _index('1', '0')
                          if name == body.values else None, observed[name])
                 for name in names]
    prefix_format.push_back(RecordPattern(count, variables, body))
    return prefix_format
