Camera stability trial (not a confirmed fix)

This isolated copy keeps the original game's camera and respawn flow intact, while disabling two mod-added automatic camera repair paths by default. Those paths could interfere with match transitions, but their role in the reported fault has not been proven. Both can be explicitly enabled in source for A/B testing; do not assume that disabling them is safe for every gameplay state until tested.

Trial build stamp: r100-camera-repair-disabled-trial

Diagnostic test: compare the same version, settings and lobby wait with mod fully unloaded, original mod loaded and skins off, and trial mod loaded and skins off. Record the build stamp, times, symptoms and a full log through match entry and respawn. Do not interpret camera behavior without a corresponding test run. These paths are match-gated, so they cannot by themselves explain an initial fault in the lobby.

Validation in this workspace: unit tests use mock Python objects, not the game runtime. Android build and on-device gameplay have not been tested here.

Source assembly: run tools/assemble_payload.py after any payload/parts changes; srcpy.cpp is generated. Original project is separate and was not intentionally modified during this trial.
