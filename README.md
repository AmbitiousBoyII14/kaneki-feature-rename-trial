# Kaneki UI and camera trial

Experimental source based on the supplied Kaneki AIDE project. This is not a finished overhaul or a verified fix.

## Changes
- Disables two mod-added automatic camera repair routines by default for A/B testing; the game's normal camera and respawn paths are not intentionally disabled.
- Refreshes the ImGui light theme and first-use mobile window size while preserving existing controls.
- Adds camera-trial tests using mocked objects.

## Limits
No APK or native library has been built from this trial and no device gameplay test has been performed. The camera fault and lag are not confirmed fixed. The repair routines ran only in matches, so their removal does not by itself explain a fault originating in the lobby.

The build documentation names differing NDK versions. No Android toolchain was available to verify the build path. Read `AIDE_README.txt`, `src/main/jni/SRC-BUILD.md`, `CAMERA_TRIAL_README.txt`, and `UI_NOTES.txt` before building.

Run source-only tests with `python3 -m unittest discover -s tests -v`. Run `python3 tools/assemble_payload.py` after changing payload parts.
