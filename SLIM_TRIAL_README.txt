SLIM REWRITE TRIAL

This is an experimental source trial, not a verified fix for the black screen / TPS issue.

Menu: Feature X, weapon skins, Striker skins, and Aimbot. The SDK dump and its tab are removed. Menu size is 560 x 580, matching the login menu.

The generated C++ payload is included and no preparation step is required before building. Payload fragments still share state, and some legacy helper definitions remain for compatibility. Unrelated automatic runtime paths were removed or disabled where identified; this is not proof that every unrelated legacy path has been removed.

After editing payload parts, run: python3 tools/assemble_payload.py
To check the generated payload without changing it: python3 tools/assemble_payload.py --check
To run source tests: python3 -m unittest discover -s tests -q

Runtime build stamp: slim-rewrite-trial-20261208
Android compilation, retained feature behavior, and in-game stability have not been verified in this environment. Test at match start and after a kill replay and capture the full log if the issue recurs.

Camera and lag candidate (slim-camera-lag-candidate-20261208):
- Do not treat this as a proven fix. The submitted log excerpt ends before
  the reported match failure and does not identify its root cause.
- Aim updates require a camera explicitly reporting an FPS placer, and arm
  rebuilds fail closed on unreadable safety checks. If the FPS property is
  not a Python bool on a device, aiming may be suppressed.
- Catalog feed scans/inserts run in smaller, less frequent batches. Catalog
  completion can take longer, and one slow native call can exceed the budget.
- Source checks are not an Android build or device acceptance. Test match
  start, kill replay and respawn; capture the complete log through the failure.
