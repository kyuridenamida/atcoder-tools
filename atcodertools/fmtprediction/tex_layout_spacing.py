import copy
import re
from typing import Optional

from atcodertools.client.models.problem_content import ProblemContent


_ALIGNED_BLOCK = re.compile(
    r"\\\(\s*\\begin\{array\}\{[lcr]+\}(.*?)\\end\{array\}\s*\\\)",
    re.DOTALL,
)


def tex_layout_spacing_view(content: ProblemContent) -> Optional[ProblemContent]:
    blocks = content.get_input_format_blocks()
    if len(blocks) != 1:
        return None
    raw = blocks[0].strip()
    aligned = _ALIGNED_BLOCK.fullmatch(raw)
    if aligned:
        layout = aligned[1].replace("&", " ")
        if r"\begin" in layout or r"\end" in layout:
            return None
    elif "&" in raw or r"\begin" in raw or r"\end" in raw:
        return None
    else:
        layout = raw

    if "~" in layout and any("~" in sample.get_input() for sample in content.samples):
        return None
    # A doubled backslash at a physical row end is the TeX line break.
    layout = re.sub(r"\\\\[ \t]*(?=\n|$)", "", layout)
    layout = re.sub(r"\\[ \t]", " ", layout)
    layout = re.sub(r"(?<=\s)~(?=\s)", " ", layout)
    if "~" in layout or layout == raw:
        return None

    normalized = copy.copy(content)
    normalized.input_format_text = layout
    normalized.input_format_blocks = [layout]
    return normalized
