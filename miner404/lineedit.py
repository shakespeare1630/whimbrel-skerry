"""Edits by line number. The request shows the module with a number and a two-letter check code before every line; the reply
names the lines it changes (#EDIT 120kf-134pq ... #END, #ADD 57cd ... #END) and does not quote them. The check code comes from
the line and the line before it, so a miscounted number is noticed: the edit moves to the nearby lines that carry the codes,
but only when the whole reply agrees on how far the numbers are off (_shifts); otherwise the edit is skipped. All numbers refer
to the module as shown, whatever the other blocks do."""
from __future__ import annotations

import re
import zlib
from dataclasses import dataclass, field

from . import patch
from .codefix import _partners
from .powfix import _tokens

_NEAR = 6  # how far from the written numbers the lines with the written check codes are looked for
_AGREE = 3  # check codes that must agree on one shift before any block is moved by it; also at least half of those that do not fit
_ENDPOINT = r"(\d{1,6})[ \t]*([a-z]{2})?"
_HEAD = re.compile(r"^[ \t]*#(EDIT|ADD)\b[ \t]*(?:LINES?[ \t]+|AFTER[ \t]+)*" + _ENDPOINT
                   + r"(?:[ \t]*(?:-|–|—|\.\.+|to)[ \t]*" + _ENDPOINT + r")?[ \t]*[:|]?[ \t]*$", re.I)
_END = re.compile(r"^[ \t]*#END\b[ \t]*(?:EDIT|ADD)?[ \t]*$", re.I)
_FENCE = re.compile(r"^[ \t]*```\w*[ \t]*$")
_LABEL = re.compile(r"^[ \t]*(\d{1,6})([a-z]{2})\|")  # "120kf|": never the start of a JavaScript line
_PLAIN = re.compile(r"^[ \t]*(\d{1,6})\|(?!\|)")  # "120|": a label whose code was left out


@dataclass
class Edit:
    first: int  # 1-based, as written
    first_code: str
    last: int
    last_code: str
    add: bool
    lines: list[str]


def codes(lines: list[str]) -> list[str]:
    """The check code of every line: two letters from the line and the one before it, without their outer spaces."""
    out, before = [], ""
    for line in lines:
        text = line.strip()
        number = zlib.crc32(f"{before}\n{text}".encode("utf-8", "replace")) % 676
        out.append(chr(97 + number // 26) + chr(97 + number % 26))
        before = text
    return out


def numbered(source: str) -> str:
    lines = source.split("\n")
    return "\n".join(f"{i}{code}|{line}" for i, (code, line) in enumerate(zip(codes(lines), lines, strict=True), 1))


def unlabelled(lines: list[str]) -> list[str]:
    """The lines without line labels a reply copied into its code."""
    out = [_LABEL.sub("", line, count=1) for line in lines]
    filled = [line for line in out if line.strip()]
    if filled and sum(bool(_PLAIN.match(line)) for line in filled) * 3 >= len(filled) * 2:
        out = [_PLAIN.sub("", line, count=1) for line in out]
    return out


def edits(reply: str) -> tuple[list[Edit], int]:
    """The reply's edit blocks in order, and the number of blocks left open at its end (not used)."""
    found: list[Edit] = []
    current: Edit | None = None
    for line in (reply or "").replace("\r\n", "\n").split("\n"):
        head = _HEAD.match(line)
        if head or _END.match(line):
            if current is not None:  # the next header closes a block whose #END was left out
                found.append(current)
                current = None
            if head:
                kind, first, first_code, last, last_code = head.groups()
                code = (first_code or "").lower()
                current = Edit(int(first), code, int(last or first), (last_code or "").lower() if last else code,
                               kind.upper() == "ADD", [])
        elif current is not None:
            current.lines.append(line)
    for edit in found:
        body = edit.lines
        while body and _FENCE.match(body[0]):
            body = body[1:]
        while body and _FENCE.match(body[-1]):
            body = body[:-1]
        edit.lines = unlabelled(body)
    return found, int(current is not None)


@dataclass
class LineResult(patch.PatchResult):
    blocks: int = 0  # blocks by line number found in the reply
    moved: list[tuple[int, int, int]] = field(default_factory=list)  # (first, last, shift) of the blocks moved to nearby lines


def _ends(edit: Edit, shift: int = 0) -> set[tuple[int, str]]:
    """The lines a block names, `shift` away from its numbers, with the check codes written for them."""
    return {(number + shift, code) for number, code in ((edit.first, edit.first_code), (edit.last, edit.last_code)) if code}


def _fits(edit: Edit, shift: int, known: list[str]) -> int:
    """How many check codes of a block agree with the lines `shift` away from its numbers; 0 when one does not."""
    if not 1 <= edit.first + shift <= edit.last + shift <= len(known):
        return 0
    ends = _ends(edit, shift)
    return len(ends) if all(known[number - 1] == code for number, code in ends) else 0


def _shifts(found: list[Edit], known: list[str]) -> list[int | None]:
    """For every block, how far its lines are from the written numbers; None: not used. A block whose codes agree with its
    numbers stays. The others move only together: both ends by the same amount, and all of them by one common amount, or each
    by the lines the blocks before it added or removed (numbers of the module as edited so far), whichever more codes agree
    with: at least _AGREE, and at least half of the codes of all these blocks. No such shift, or two that agree equally well:
    they are skipped. A block without codes is always skipped: nothing would show that its numbers are wrong."""
    exact = [bool(_fits(edit, 0, known)) for edit in found]
    bare = [not edit.first_code and not edit.last_code for edit in found]
    off = [k for k in range(len(found)) if not exact[k] and not bare[k]]
    base: list[int | None] = [0 if stays else None for stays in exact]
    if not off:
        return base
    ways: list[tuple[int, list[int | None]]] = []
    for shift in (d for d in range(-_NEAR, _NEAR + 1) if d):
        agreed = {k: _fits(found[k], shift, known) for k in off}
        ways.append((sum(agreed.values()), [shift if agreed.get(k) else base[k] for k in range(len(found))]))
    agreed_codes, way, done = 0, list(base), []
    for k, edit in enumerate(found):  # each block numbered as if the blocks before it had been made
        if k in off:
            for shift in {-sum(grown for _, grown in done[:n]) for n in range(1, len(done) + 1)}:
                fits = _fits(edit, shift, known) if shift else 0
                if fits and shift == -sum(grown for stop, grown in done if stop < edit.first + shift):
                    agreed_codes, way[k] = agreed_codes + fits, shift
                    break
        if way[k] is not None:
            replaced = 0 if edit.add else edit.last - edit.first + 1
            done.append((edit.last + way[k], len(edit.lines) - replaced))
            done.sort()
    ways.append((agreed_codes, way))
    most = max(count for count, _ in ways)
    best = [way for count, way in ways if count == most]
    enough = most >= _AGREE and 2 * most >= sum(len(_ends(found[k])) for k in off)
    return best[0] if enough and all(way == best[0] for way in best) else base


def _balanced(source: str) -> bool:
    tokens = _tokens(source)
    return tokens is not None and _partners(source, tokens) is not None


def _build(lines: list[str], placed: list[tuple[int, int, list[str]]]) -> str:
    """`lines` with every placed change made; a change is (lines before it, lines up to its end, the new lines)."""
    out, position = [], 0
    for start, stop, new in sorted(placed, key=lambda change: (change[0], change[1])):
        out += lines[position:start] + new
        position = stop
    return "\n".join(out + lines[position:])


def _echoes(lines: list[str], change: tuple[int, int, list[str]]) -> list[list[str]]:
    """The shorter forms of a change whose new lines also repeat the kept line just before or after it."""
    start, stop, new = change
    out = []
    if new and stop < len(lines) and new[-1].strip() and new[-1].strip() == lines[stop].strip():
        out.append(new[:-1])
    if new and start > 0 and new[0].strip() and new[0].strip() == lines[start - 1].strip():
        out.append(new[1:])
    return out


def _without_echoes(lines: list[str], placed: list[tuple[int, int, list[str]]]) -> str:
    """The edited module. When its brackets do not balance and the module's own did, a kept line that one block repeats
    at its edge is taken out, if that alone restores the balance."""
    code = _build(lines, placed)
    if _balanced(code) or not _balanced("\n".join(lines)):
        return code
    for k, change in enumerate(placed):
        for shorter in _echoes(lines, change):
            trial = _build(lines, [*placed[:k], (change[0], change[1], shorter), *placed[k + 1:]])
            if _balanced(trial):
                return trial
    return code


def apply(source: str, reply: str, extract_full) -> patch.PatchResult:
    """The module after the reply's edits. A block that names no line, or lines another block already changed, is skipped.
    A reply without such blocks is read as a SEARCH/REPLACE reply or a complete module (patch.apply)."""
    found, left_open = edits(reply)
    if not found:
        text = "\n".join(unlabelled((reply or "").split("\n")))
        result = patch.apply(source, text, extract_full)
        if left_open and result.code is None:
            result.skipped.append("unfinished block")
        return result
    lines = source.split("\n")
    known = codes(lines)
    result = LineResult(code=None, skipped=["unfinished block"] * left_open, blocks=len(found) + left_open)
    placed: list[tuple[int, int, list[str]]] = []
    for edit, shift in zip(found, _shifts(found, known), strict=True):
        if shift is None:
            result.skipped.append(f"lines {edit.first}-{edit.last} not found")
            continue
        first, last = edit.first + shift, edit.last + shift
        start, stop = (last, last) if edit.add else (first - 1, last)
        if edit.add and not edit.lines:
            result.skipped.append("nothing to add")
            continue
        if any(start < b and a < stop for a, b, _ in placed):
            result.skipped.append(f"lines {edit.first}-{edit.last} already changed")
            continue
        if shift:
            result.moved.append((edit.first, edit.last, shift))
        placed.append((start, stop, edit.lines))
        result.applied += 1
    if result.applied:
        result.code = _without_echoes(lines, placed)
    return result
