# Trial editor: add a session level (unit → visit → session)

## Problem
`trial_editor.py` edits a whole visit at once. A visit can hold pre, post and recovery trials, so entering a new phase relabels all of them.

## Files
- `codes/experiment/logger/trial_editor.py`
- `documents/guides/hypothesis_scripts_guide.md` (the editor's description)

No change to the logger, the feature script, or saved data.

## Changes
1. Pick a unit, then a visit, then a session (the `session_id` already in `metadata.json`), by list number.
2. Each session line shows its ID, phase, fault type, and valid/invalid counts. Sessions are listed oldest first. Differing values show as `mixed: ...`. Trials without a `session_id` are listed as `no session ID`.
3. Editing a session asks every field and changes only that session's trials, including its INVALID ones.
4. `a` edits all sessions of the visit, shared fields only (location, set point, room air speed and method). Phase and fault type are not offered.
5. Preview, `Save?` and `pair_id` renumbering stay as they are.

## Done
On a copy of `experiment/data`: editing one session changes only that session (and `pair_id` as previewed); `a` never asks for phase or fault; answering `n` writes nothing.
