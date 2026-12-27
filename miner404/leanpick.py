"""Lean pick: a Sol-high choice of how far the shipped object leans toward the cameras, made after the mid-height
tilt step from leftover credits only (nothing is reserved for it during the run, so every round runs exactly as before).

Candidates, all on the module's own tilt lines: the low-object line at 15, 22 or 30 degrees (only at or above the angle it
ships with), and for a tall object (height >= 0.65 x its width or depth, not thin) an added 8-degree line. Each candidate is
rendered once from the judge's four cameras at 512 px; a candidate whose sheet is pixel-identical to the shipped one is
dropped (its line does not fire for this object). With at least one other sheet left, one Sol-high call sees the photo and
the sheets (in an order fixed by the module's hash), scores every view, and names the best sheet; the module changes only
when the reply names another sheet than the shipped one, and that module renders. A low-object line also needs the reply to be sure;
the 8-degree line of a tall object does not. A lean that draws the object smaller
(mean area over the four views under MIN_DRAWN x the shipped sheet's) is not taken. Any doubt or failure ships the
module as it was; transport errors pass through. Renders and one call; no other model call.
"""
from __future__ import annotations

import hashlib
import io
import json
import random
import re

import numpy as np
from PIL import Image

LOW_LINE = re.compile(r"  if \(__low\.y < 0\.5 \* Math\.max\(__low\.x, __low\.z\)[^\n]*\) root\.rotation\.x = (\d+) \* Math\.PI / 180;\n")
TALL_LINE = ("  else if (__low.y >= 0.65 * Math.max(__low.x, __low.z) && Math.min(__low.x, __low.z) >= 0.25 * Math.max(__low.x, __low.z))"
             " root.rotation.x = 8 * Math.PI / 180;\n")
ANGLES = (15, 22, 30)
LETTERS = "ABCD"
TALL = "tall8"  # the 8-degree candidate: taken also from a reply that is not sure
MIN_DRAWN = 0.95  # the least drawn area, against the shipped sheet, a chosen lean may have
SYSTEM = "You compare renders of one 3D model with a photo of the object and answer in the JSON format asked for."
USER = ("The first image is the photo. Each next image is a 2x2 sheet of the SAME 3D model from four fixed cameras: top left 30 degrees"
        " to one side, top right 30 degrees to the other side, bottom left from the front and slightly below, bottom right from the"
        " front and above. The sheets differ only in how far the model leans toward the viewer. For every view of every sheet give a"
        " penalty from 0 (shows the object the way the photo does) to 10, counting only what the lean changes: a top, opening, face"
        " or underside that the photo shows and the view hides, or the other way round; an outline of other proportions; an object"
        " that looks tipped over where the photo shows it standing. Ignore materials, colours and modelling faults, which are the"
        " same on every sheet. Then name the sheet with the lowest total, and set sure to false when two sheets are about equally good.")


def variants(source: str) -> dict[str, str]:
    """name -> module text for every candidate lean, the shipped module first under its own name; {} without one low line."""
    m = LOW_LINE.search(source)
    if m is None or LOW_LINE.search(source, m.end()) is not None:
        return {}
    shipped = int(m.group(1))
    out = {f"low{shipped}": source}
    for angle in ANGLES:
        if angle > shipped:
            out[f"low{angle}"] = source[:m.start(1)] + str(angle) + source[m.end(1):]
    if "__low.y >= 0.65 * Math.max" not in source:
        out[TALL] = source[:m.end()] + TALL_LINE + source[m.end():]
    return out


def schema(count: int) -> dict:
    letters = list(LETTERS[:count])
    return {"format": {"type": "json_schema", "name": "lean_choice", "strict": True, "schema": {
        "type": "object", "additionalProperties": False, "required": ["sheets", "best", "sure"],
        "properties": {"sheets": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                                              "required": ["sheet", "penalties"],
                                                              "properties": {"sheet": {"type": "string", "enum": letters},
                                                                             "penalties": {"type": "array", "items": {"type": "integer"}}}}},
                       "best": {"type": "string", "enum": letters}, "sure": {"type": "boolean"}}}}}


def order(source: str, names: list[str]) -> list[str]:
    out = list(names)
    random.Random(hashlib.sha256(source.encode()).hexdigest()).shuffle(out)
    return out


def choice(reply_text: str, names: list[str]) -> str | None:
    """The chosen candidate name, or None when the reply is not readable or, for any candidate but TALL, not sure."""
    answer = json.loads(reply_text)
    index = LETTERS.find(str(answer.get("best", "")))
    name = names[index] if 0 <= index < len(names) else None
    return name if answer.get("sure") or name == TALL else None


def drawn_share(chosen: bytes, shipped: bytes) -> float:
    """Mean over the four judge views of the object's pixels in `chosen` over those in `shipped` (2x2 sheets on white)."""
    def areas(sheet: bytes) -> list[int]:
        rgb = np.asarray(Image.open(io.BytesIO(sheet)).convert("RGB"))
        h, w = rgb.shape[0] // 2, rgb.shape[1] // 2
        return [int((rgb[y:y + h, x:x + w] < 245).any(-1).sum()) for y, x in ((0, 0), (0, w), (h, 0), (h, w))]
    return float(np.mean([a / max(b, 1) for a, b in zip(areas(chosen), areas(shipped))]))
