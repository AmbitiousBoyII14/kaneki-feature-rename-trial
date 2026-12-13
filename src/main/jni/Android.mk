LOCAL_PATH := $(call my-dir)

# Prebuilt Dobby
include $(CLEAR_VARS)
LOCAL_MODULE    := libdobby
LOCAL_SRC_FILES := Dobby/libraries/$(TARGET_ARCH_ABI)/libdobby.a
include $(PREBUILT_STATIC_LIBRARY)

# Main library
include $(CLEAR_VARS)
LOCAL_MODULE := zeus_debug_dex

# ---- AIDE-FIX flags --------------------------------------------------
# The Termux build used -O2 + -fconstexpr-steps=8000000.  On-device AIDE
# runs clang inside a memory-limited process; the combination of -O2,
# 8 M constexpr steps, and the ~15 MB of font/image headers pulled by
# draw.h (font_cjk.h 6.8 MB, bg_pack.h 3.4 MB, etc.) reliably OOM-kills
# AIDE's clang.  Two changes make it fit:
#   * -O1 instead of -O2  — halves peak compiler memory, negligible SO
#     size/perf difference for a menu overlay.
#   * -fconstexpr-steps=2000000  — 2 M is still above the default; the
#     8 M value was set for the NDK r26d sandbox build.
LOCAL_CFLAGS := -w -Wno-error=format-security -fvisibility=hidden -fpermissive -fexceptions -O1
LOCAL_CFLAGS += -fstack-protector-strong -fdata-sections -ffunction-sections
LOCAL_CFLAGS += -Wno-error=deprecated-declarations -Wno-deprecated-declarations
LOCAL_CPPFLAGS := -w -Wno-error=format-security -fvisibility=hidden -std=c++17 -fpermissive -fexceptions -O1
LOCAL_CPPFLAGS += -Wno-error=c++11-narrowing -fstack-protector-strong -frtti
LOCAL_CPPFLAGS += -fdata-sections -ffunction-sections -fvisibility-inlines-hidden
LOCAL_CPPFLAGS += -fconstexpr-steps=2000000

LOCAL_CFLAGS   += -DIMGUI_IMPL_OPENGL_ES3
LOCAL_CPPFLAGS += -DIMGUI_IMPL_OPENGL_ES3

LOCAL_CFLAGS   += -include $(LOCAL_PATH)/include/levi_libcxx_compat.h
LOCAL_CPPFLAGS += -include $(LOCAL_PATH)/include/levi_libcxx_compat.h

LOCAL_LDFLAGS += -Wl,--gc-sections,--strip-all
LOCAL_LDLIBS  := -llog -landroid -lEGL -lGLESv3 -lz -ldl -latomic

LOCAL_SRC_FILES := \
    main.cpp \
    AImGui/AImGui.cpp \
    AImGui/NativeActivityHelper.cpp \
    And64InlineHook/And64InlineHook.cpp \
    KittyMemory/KittyMemory.cpp \
    KittyMemory/MemoryPatch.cpp \
    KittyMemory/MemoryBackup.cpp \
    KittyMemory/KittyUtils.cpp \
    KittyMemory/KittyScanner.cpp \
    KittyMemory/KittyArm64.cpp \
    include/cpp/imgui.cpp \
    include/cpp/dlfcn.cpp \
    include/cpp/srcpy.cpp \
    include/cpp/imgui/custom_theme.cpp \
    include/cpp/feature_x_hooks.cpp

LOCAL_C_INCLUDES := \
    $(LOCAL_PATH) \
    $(LOCAL_PATH)/AImGui \
    $(LOCAL_PATH)/include \
    $(LOCAL_PATH)/include/cpp \
    $(LOCAL_PATH)/include/cpp/imgui \
    $(LOCAL_PATH)/imgui \
    $(LOCAL_PATH)/imgui/backends \
    $(LOCAL_PATH)/KittyMemory \
    $(LOCAL_PATH)/And64InlineHook

LOCAL_STATIC_LIBRARIES := libdobby

include $(BUILD_SHARED_LIBRARY)
