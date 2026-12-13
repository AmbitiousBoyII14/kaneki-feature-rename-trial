# SRC-BUILD - how to build the SRC and actually get a menu

Added in r43/vc273 (round 47) after "SRC imgui not showing". Two
facts matter before anything else.

## 1. The SRC is only HALF the mod

`libzeus_debug_dex.so` (what this tree builds) is an INJECTED LIBRARY.
It has no activity, no icon, no window of its own - it only does
something after a host process loads it, and the host is the GAME
process, started inside the container APK:

    container APK (com.nexora.space.blackbox - a BlackBox-style
    virtual container; the shipped file is levi_space_r4x_*.apk)
      |- lib/arm64-v8a/libblackbox.so        container native side
      |- lib/arm64-v8a/libzeus_debug_dex.so  <-- THIS SRC's output
      |- classes.dex references "zeus_debug_dex" and loads it into
         the cloned game process
      |- the real game (com.netease.newspike / newspikeme), cloned
         INSIDE the container at first run

Building the SRC alone and installing "something" can never show a
menu - there is nothing to run. If the ImGui menu does not appear,
the failure is in the DEPLOYMENT (wrong APK, SO not swapped in, game
not cloned inside, signature or ABI mismatch), not in this source.

## 2. Build the SO

Toolchain of record: Android NDK r26d + build-tools r34
(Application.mk pins arm64-v8a, c++_static, android-24, 16 KB pages).

    unzip android-ndk-r26d-linux.zip
    cd <this tree>
    /path/to/android-ndk-r26d/ndk-build -j8 \
        NDK_PROJECT_PATH=$(pwd) \
        APP_BUILD_SCRIPT=$(pwd)/Android.mk \
        NDK_APPLICATION_MK=$(pwd)/Application.mk

Output: libs/arm64-v8a/libzeus_debug_dex.so. Do NOT use Android
Studio / CMake - this is an ndk-build tree and the module name
"zeus_debug_dex" is load-bearing (the container loads exactly that).

## 3. Deploy: swap the SO into the container APK

Start from the LAST WORKING container APK, not a random one:

    mkdir work && cd work && unzip ../last_working.apk
    cp /path/to/new/libzeus_debug_dex.so lib/arm64-v8a/
    # bump android:versionCode (binary manifest) or uninstall the old
    # build first
    zip -r ../work.apk . && cd ..
    zipalign -f 4 work.apk aligned.apk
    apksigner sign --ks bs.jks --ks-key-alias NEXORA \
        --ks-pass pass:<see CREDENTIALS.md> aligned.apk

An APK signed with a different key will not install over an existing
one - uninstall first. Then install, clone the game inside the
container, launch it from the container.

## 4. The TWO render paths (r43) + verify with [NATIVE] lines

PRIMARY: the eglSwapBuffers hook - the menu renders inside the
game's own frame (proven every round).
FALLBACK (r43): if the primary produces no frame for 5 s (a game
build rendering without eglSwapBuffers), the AImGui overlay takes
over - the menu renders on a SurfaceControl above the game, using
the game's real Activity resolved via ActivityThread. When the
primary recovers, the overlay releases automatically.

Every boot stage appends one-shot [NATIVE] lines to
/storage/emulated/0/Levi/levi_debug.txt:

    [NATIVE] r43/vc273 module loaded pid=... pkg=...
    [NATIVE] feature_x shield installed - waiting for libGame.so
    [NATIVE] libGame.so stable at 0x...
    [NATIVE] overlay activity: resolved (game activity)
    [NATIVE] PyRun hook OK (verified offset 0x...)
    [NATIVE] boot complete - render hook armed, waiting for the first frame
    [NATIVE] eglSwapBuffers hook installed - the menu renders inside the game frame
    [NATIVE] overlay ready - standing by as FALLBACK renderer (primary = eglSwapBuffers)
    [NATIVE] FIRST FRAME <WxH> - render path alive
    [NATIVE] imgui context ready <WxH> - menu is live
    [NATIVE] render still alive after 60s
    (only if the primary dies:)
    [NATIVE] OVERLAY FALLBACK ACTIVE - ... the menu now renders on the overlay

Diagnosis table:
    no [NATIVE] lines at all     the library never loaded -> pure
                                 deployment problem
    stops after "libGame.so"     PyRun offset mismatch (game updated):
                                 skins payload will not run, but the
                                 MENU still opens by design
    "eglSwapBuffers hook FAILED" + "OVERLAY FALLBACK ACTIVE"
                                 the game renders without eglSwapBuffers
                                 and the overlay is carrying the menu -
                                 it is working as designed
    "FIRST FRAME" present        the primary path is alive; if nothing
                                 is visible, tap the mini triangle
                                 widget (bottom-right) - the menu may
                                 simply be collapsed
