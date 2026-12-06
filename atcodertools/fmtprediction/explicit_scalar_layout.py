import re
from typing import Optional

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.fmtprediction.models.format import Format, SingularPattern
from atcodertools.fmtprediction.models.format_prediction_result import FormatPredictionResult
from atcodertools.fmtprediction.models.variable import SimpleVariable
from atcodertools.fmtprediction.predict_types import TypePredictionFailedError, predict_types


_FIELD = re.compile(
    r"([A-Za-z][A-Za-z0-9]*)(?:_([A-Za-z0-9]+)|_\{([A-Za-z0-9]+)\}"
    r"|_\{\\frac\{([A-Za-z]+|[0-9]+)\}\{([1-9][0-9]*)\}\})?"
)


def predict_explicit_scalar_layout(content: ProblemContent) -> Optional[FormatPredictionResult]:
    blocks = content.get_input_format_blocks()
    if len(blocks) != 1 or not content.samples:
        return None
    rows = [line.split() for line in blocks[0].splitlines() if line.strip()]
    fields = [_FIELD.fullmatch(word) for row in rows for word in row]
    if not fields or not all(fields) or not any(field[0] != field[1] for field in fields):
        return None

    # Only individually enumerated fields qualify. The formal rows must
    # match every sample, so this cannot flatten a variable-length row.
    widths = [len(row) for row in rows]
    if any([len(line.split()) for line in sample.get_input().splitlines() if line.strip()] != widths
           for sample in content.samples):
        return None

    names = []
    for field in fields:
        base, bare, braced, numerator, denominator = field.groups()
        subscript = bare or braced
        if numerator:
            subscript = numerator + "_div_" + denominator
        names.append(base + "_" + subscript if subscript else base)
    if len({name.casefold() for name in names}) != len(names):
        return None

    simple = Format()
    for name in names:
        simple.push_back(SingularPattern(SimpleVariable.create(name, 0)))
    try:
        types = predict_types(simple, content.samples)
    except TypePredictionFailedError:
        return None
    return FormatPredictionResult.create_typed_format(simple, types)
