AIDE CMODS BUILD — FIXED (v2, the real fix)
============================================

WHAT WAS WRONG BEFORE
---------------------

The previous fix only changed compiler flags. The REAL problem was the
PROJECT STRUCTURE: it used a multi-module Gradle layout (app/ subfolder
+ settings.gradle + root build.gradle with buildscript), which AIDE
cmods does NOT understand. AIDE needs a FLAT single-module project.

This v2 fix restructures to match the exact layout of a known-working
AIDE ImGui project:

  THIS PROJECT (fixed)          WORKING AIDE PROJECT
  -------------------------     -------------------------
  build.gradle                  build.gradle
  src/main/                     src/main/
    AndroidManifest.xml           AndroidManifest.xml
    jni/Android.mk                jni/Android.mk
    jni/...sources...             jni/...sources...
    jniLibs/arm64-v8a/            jniLibs/arm64-v8a/
    res/values/                   res/values/
    java/...                       java/...

  NO settings.gradle            NO settings.gradle
  NO app/ folder                NO app/ folder
  NO root buildscript           NO root buildscript

HOW TO BUILD
------------

1. Open THIS folder (the one containing build.gradle + src/) in AIDE.
2. AIDE indexes it as a single app module.
3. Press Build.
4. AIDE runs ndk-build on src/main/jni/Android.mk (arm64-v8a).
5. The .so appears at:
     src/main/obj/local/arm64-v8a/libzeus_debug_dex.so
   and gets packaged into the APK at:
     lib/arm64-v8a/libzeus_debug_dex.so
6. The signed APK appears at:
     build/bin/<project>.apk

NDK VERSION
-----------

build.gradle pins ndkVersion '22.0.7026061' (NDK r22, what AIDE cmods
typically bundles). If AIDE says "NDK version not found", either:
  - Check AIDE -> Settings -> Build -> NDK for the exact version string
  - Or comment out the ndkVersion line to let AIDE auto-detect

COMPILER FLAGS (memory fix, kept from v1)
-----------------------------------------

Android.mk uses -O1 + -fconstexpr-steps=2000000 instead of the Termux
build's -O2 + 8000000. The ~15 MB of font/image headers (font_cjk.h,
bg_pack.h, etc.) + -O2 + 8M constexpr steps OOM-kills AIDE's clang.
-O1 + 2M steps compiles cleanly on-device.

TROUBLESHOOTING
---------------

  "No module to build" / C++ not compiled
    → You opened the wrong folder. Open the one with build.gradle +
      src/ at the TOP level, NOT a subfolder.

  "NDK version 22.0.7026061 not found"
    → Comment out the ndkVersion line, or set it to your AIDE's NDK
      version (AIDE -> Settings -> Build -> NDK).

  clang OOM (signal 9)
    → Lower -fconstexpr-steps to 1000000 in Android.mk, or use -O0.

  "Could not resolve" dependencies
    → This project has NO external dependencies (fileTree only), so
      this should not happen. If it does, check your internet / AIDE
      cache.

FILES CHANGED FROM THE ORIGINAL
-------------------------------

  build.gradle              → NEW, flat single-module (was app/build.gradle)
  src/main/AndroidManifest.xml → targetSdk 30 (was 34)
  src/main/jni/Android.mk   → -O1, constexpr 2M (was -O2, 8M)
  src/main/jni/Application.mk → clean, no behavior change
  src/main/res/values/      → NEW, minimal resources for AIDE
  src/main/java/            → moved from app/src/main/java/
  NO settings.gradle        → removed (AIDE doesn't support multi-module)
  NO app/ folder            → flattened to src/main/
  NO local.properties       → AIDE fills sdk.dir/ndk.dir automatically
  NO gradle.properties      → not needed
