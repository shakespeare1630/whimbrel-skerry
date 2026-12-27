from .pipeline import Draft, StagePlan, Step

ACTIVE_PLAN = StagePlan(
    drafts=(
        # one plain draft: with a single draft the draft select, the critique and the merge do not run
        Draft(start='plain', model='gpt-6.2-sol', effort='high'),
    ),
    steps=(
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), focus=('materials', 'shape'), fallback=('gpt-6.2-sol', 'high'), info=('gate',)),
        Step(rewrites=(('gpt-6-astra', 'high'),), focus=('materials', 'shape'), fallback=('gpt-6.2-sol', 'xhigh'), info=('gate',)),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), info=('gate',)),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), info=('gate',)),
        Step(rewrites=(('gpt-6-astra', 'high'),), fallback=('gpt-6.2-sol', 'xhigh'), info=('gate',)),
        Step(rewrites=(('gpt-6.2-sol', 'max'),), fallback=('gpt-6.2-sol', 'xhigh'), info=('gate',), nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6-astra', 'high'),), fallback=('gpt-6.2-sol', 'xhigh'), info=('gate',), nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), info=('gate',), nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), info=('gate',), nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), info=('gate',), nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), info=('gate',), nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), patch=True, info=('gate',), nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), patch=True, info=('gate',), nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        # rounds 14-17: four more patch rounds, each kept only if the left front view judges it no worse
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), patch=True, info=('gate',), gate_views=1, nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), patch=True, info=('gate',), gate_views=1, nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), patch=True, info=('gate',), gate_views=1, nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
        Step(rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'), patch=True, info=('gate',), gate_views=1, nudge=' Before anything else, compare the reference photo with the current model for small visible details that the model leaves out or simplifies, and add or sharpen the most visible of them, keeping the overall shape, proportions, pose and colours as they are.'),
    ),
    draft_keep=1,
    fill=0.999,
    render_cap=76,
    keep_dark=True,
)


# rounds 3 and 5: a short guide to which differences from the photo matter most
from dataclasses import replace as _replace
from .prompts import PLAYBOOK as _PLAYBOOK
ACTIVE_PLAN = _replace(ACTIVE_PLAN, steps=tuple(_replace(step, nudge=step.nudge + _PLAYBOOK) if index in (2, 4) else step
                                               for index, step in enumerate(ACTIVE_PLAN.steps)))


# rounds 18-19: two more patch rounds after round 17, as rounds 14-17 (detail nudge, left-only gate); each runs only while its
# rewrite and gate ask fit the budget at their worst case with the end reserve and two calls kept (pipeline.run_tail); the
# planner does not see them, so rounds 1-17 are planned and run as before
ACTIVE_PLAN = _replace(ACTIVE_PLAN, tail=(ACTIVE_PLAN.steps[-1],) * 2)

# rounds 7 and 9 as gpt-6.2-astra high SEARCH/REPLACE detail edits that keep every part; no Sol fallback
_LA_NUDGE = ' This is a careful edit, not a rebuild: never remove, merge or simplify any part the module has now; every part that exists before this edit must still exist after it. Fix the details part by part where the module differs from the photo (small part shapes, edges and rims, holes, joints, trims, text and surface detail), each with a small SEARCH/REPLACE edit.'
_LA = list(ACTIVE_PLAN.steps)
for _i in (6, 8):
    assert _LA[_i].rewrites and _LA[_i].nudge, _i
    _LA[_i] = _replace(_LA[_i], rewrites=(("gpt-6.2-astra", "high"),), fallback=None, patch=True,
                       nudge=_LA_NUDGE + _LA[_i].nudge)
ACTIVE_PLAN = _replace(ACTIVE_PLAN, steps=tuple(_LA))

# plan 14 rounds instead of 17; budget-only tail kept
_P14 = 14
assert len(ACTIVE_PLAN.steps) >= _P14
ACTIVE_PLAN = _replace(ACTIVE_PLAN, steps=ACTIVE_PLAN.steps[:_P14])

# Rounds 2 and 5 fixed at Sol xhigh, not gpt-6-astra
_R25 = list(ACTIVE_PLAN.steps)
for _i in (1, 4):
    assert _R25[_i].rewrites[0][0] == 'gpt-6-astra', _i
    _R25[_i] = _replace(_R25[_i], rewrites=(('gpt-6.2-sol', 'xhigh'),), fallback=('gpt-6.2-sol', 'high'))
ACTIVE_PLAN = _replace(ACTIVE_PLAN, steps=tuple(_R25))

# round 1 focus 'shapekc' instead of 'materials'; round 2 unchanged
_SKC = list(ACTIVE_PLAN.steps)
assert _SKC[0].focus and _SKC[0].focus[0] == 'materials', _SKC[0].focus
_SKC[0] = _replace(_SKC[0], focus=('shapekc',))
ACTIVE_PLAN = _replace(ACTIVE_PLAN, steps=tuple(_SKC))

# the raised-decoration line appended to round 9's nudge.
_RL = (" Also make every raised decoration the photo shows (sculpted figures, reliefs, embossing, carved patterns, feathers"
       " and other attached pieces) as real 3D geometry, not a texture, with its size and height as in the photo.")
_FS = list(ACTIVE_PLAN.steps)
assert "small visible details" in _FS[8].nudge and "raised decoration" not in _FS[8].nudge
_FS[8] = _replace(_FS[8], nudge=_FS[8].nudge + _RL)
ACTIVE_PLAN = _replace(ACTIVE_PLAN, steps=tuple(_FS))


# verified-part rule on the round-6 whole rewrite
_VP = "\n\n" + "The current module is checked work, not a draft. Change a part only when you can name what is wrong with it against the photo. Copy every other part as it is, with its code, numbers, colours and textures unchanged: do not re-estimate, re-tune or re-write it on the way. A part the judge's notes say both versions capture, or name as better in the current module, counts as right unless the same notes or the photo show a fault in it. This limits nothing you fix: any part the photo or the notes show wrong, simplified or missing you may change, rebuild or add as boldly as the fix needs."
_VPS = list(ACTIVE_PLAN.steps)
assert _VPS[5].rewrites and not _VPS[5].patch and _VPS[5].rewrites[0][1] == 'max' and _VP not in _VPS[5].nudge
_VPS[5] = _replace(_VPS[5], nudge=_VPS[5].nudge + _VP)
ACTIVE_PLAN = _replace(ACTIVE_PLAN, steps=tuple(_VPS))


# scene photos (pipeline.run): rounds 7 and 9 (the keep-every-part edits) on gpt-6.3-astra high; ACTIVE_PLAN_BASE keeps gpt-6.2-astra
ACTIVE_PLAN_BASE = ACTIVE_PLAN
_G63 = list(ACTIVE_PLAN.steps)
for _i in (6, 8):
    assert _G63[_i].rewrites == (("gpt-6.2-astra", "high"),), _G63[_i].rewrites
    _G63[_i] = _replace(_G63[_i], rewrites=(("gpt-6.3-astra", "high"),))
ACTIVE_PLAN = _replace(ACTIVE_PLAN, steps=tuple(_G63))


# late 6.3 phase: rounds 1-5 as before, then up to nine gpt-6.3-astra high SEARCH/REPLACE edits on every photo, each planned on
# its own at the credits left (pipeline.fit_late); no tail rounds.
_LATE_FIRST = (" First compare the photo with the current model part by part and pick the two or three differences a viewer"
             " would notice first: a part the photo shows that is missing or only a stub or plain block, a part whose colour"
             " or material is clearly different, a part with the wrong shape, size or place, a plain surface where the photo"
             " shows a pattern, print or relief. Fix those completely, with real geometry where the photo shows depth, rather"
             " than making many small touches. Add nothing the photo does not show; keep the pose, the overall proportions and"
             " every part that already matches.")
_LATE_PARTS = (" Go over the photo from top to bottom and make a list of every part it shows, the small ones too (knobs, buttons,"
             " screws, straps, handles, feet, trims, seams, leaves, stones and the like). Check the current model against that"
             " list and fix all of it in this one reply: each missing part built as real geometry at its place, size and colour;"
             " each part that is plainly too large or too small; each part whose colour or material differs from the photo; each"
             " plain surface where the photo shows a pattern, print or texture. Many small missing parts are as visible as one"
             " big one, so do not stop after the first few; write repeated parts with short loops and shared helpers. Add nothing"
             " the photo does not show; keep the pose, the overall proportions and every part that already matches.")

LATE_BIGGEST = True  # True: every late edit asks for the two or three biggest differences (_LATE_FIRST); False: only the first one does


def _late63(plan):
    steps = list(plan.steps)
    assert len(steps) == 14 and steps[9].gate_views == 2
    late = tuple(_replace(steps[9], rewrites=(("gpt-6.3-astra", "high"),), fallback=None, patch=True, nudge=nudge)
                 for nudge in (_LATE_FIRST,) + (_LATE_FIRST if LATE_BIGGEST else _LATE_PARTS,) * 8)
    return _replace(plan, steps=tuple(steps[:5]) + late, tail=())


FULL_STEPS = {True: ACTIVE_PLAN.steps, False: ACTIVE_PLAN_BASE.steps}  # the full schedules (scene photo or not), which plan rounds 1-5
# (pipeline.fit_rest)
ACTIVE_PLAN = _late63(ACTIVE_PLAN)
ACTIVE_PLAN_BASE = _late63(ACTIVE_PLAN_BASE)


# gpt-6.3 from the first line: it writes the first draft, and every round is one of its late edits
FIRST_LINE = True  # False: Sol's draft and the plans above
DRAFT_EFFORT = {True: "high", False: "high"}  # its effort by kind of photo; True = at least 1,200 pixels wide (Pipeline.scene_photo)
FIRST_CAP = {"medium": 26000, "high": 32000}  # output cap of its draft: a whole module, thinking included
_FIRST_LOOK = ('This is the first look at a first draft. Correct the outline, the pose and the proportions of the whole object first.'
               ' Where a part is wrong as a whole, replace all of its lines instead of adjusting numbers.')
_LARGEST = (" Change the largest surfaces first: what covers most of the picture and differs from the photo comes before every"
            " detail.")


def first_line(plan, wide: bool):
    """The same plan with gpt-6.3's draft and its edits from round 1 on. The first edit also gets what rounds 1 to 5 settle otherwise: outline, pose
    and proportions, and the short guide for long objects that slant across the photo (_PLAYBOOK; run_stages takes it out for every other photo)."""
    late, kept = plan.steps[5], "keep the pose, the overall proportions and every part that already matches."
    assert _LATE_FIRST.endswith(kept)  # the first edit may change pose and proportions
    first = _LATE_FIRST.removesuffix(kept) + "keep every part that already matches. " + _FIRST_LOOK + _LARGEST + _PLAYBOOK
    steps = tuple(_replace(late, nudge=_LATE_FIRST + _LARGEST if k else first) for k in range(14))
    return _replace(plan, drafts=tuple(_replace(draft, model="gpt-6.3-astra", effort=DRAFT_EFFORT[wide]) for draft in plan.drafts), steps=steps)
