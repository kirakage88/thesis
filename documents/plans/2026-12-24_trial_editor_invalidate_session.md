# Trial editor: make a whole session invalid

## Files
- `codes/experiment/logger/trial_editor.py`
- `documents/guides/hypothesis_scripts_guide.md`

## Changes
1. In the session list, `i <number>` marks that session's valid trials invalid.
2. Ask for a reason (required, Enter cancels), show the count, confirm with `y`.
3. Use the logger's `move_invalid` (moves to the unit's `INVALID/`, records the reason, `invalid_by` = `editor`; nothing is deleted), then renumber `pair_id`.
4. No change to the logger or the feature script. No restore option.

## Done
On a temporary copy: only that session's trials move; answering `n` or a blank reason changes nothing.
