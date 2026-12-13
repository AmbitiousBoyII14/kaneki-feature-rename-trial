#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include <android/log.h>
#include <sys/stat.h>
#include <sys/system_properties.h>
#include <dlfcn.h>
#include <android_native_app_glue.h>
#include <atomic>
#include <errno.h>
#include <GLES3/gl3.h>
#include "imgui/imgui.h"
#define LOGD(...)
#define LOGE(...)
#define LOGI(...)
#include "include/obfuscate.h"

static const char* PACKAGE_NAME = [] {
static char buf[128]={};
FILE* f=fopen("/proc/self/cmdline","rb");
if(f){fread(buf,1,127,f);fclose(f);}
for(int i=0;i<127;i++) if(buf[i]=='\0') buf[i]=' ';
return strstr(buf,"newspikeme") ? "com.netease.newspikeme" : "com.netease.newspike";
}();

#include "include/includes.h"
#include "And64InlineHook/And64InlineHook.hpp"
#include "KittyMemory/KittyMemory.h"
#include "KittyMemory/MemoryPatch.h"
#include "KittyMemory/KittyScanner.h"
#include "KittyMemory/KittyUtils.h"
#include "include/hpp/srcpy.h"
#include "SkinInfoSync.h"
#include "MessiahOffsets.h"

// rev 18: native feature X shield (include/cpp/feature_x_hooks.cpp)
//
// rev 46: these are `extern "C"` in the shield (they are also exported to the
// Java side as JNI entry points), so the declarations must match.  Declaring
// them without linkage gave mangled references that no object provided.
extern "C" {
void InitFeatureXHooks();
void FeatureXProbeLibc();
const char* FeatureXStatusNames();
}

// ----------------------------------------------------------------------
// rev 43 (vc272's r42 breadcrumbs, ported onto the user's tree): one-shot
// [NATIVE] lines in /storage/emulated/0/Levi/levi_debug.txt - every LOGI
// in this file compiles out, so these are the only native trace. A build
// where the menu never opens now says exactly which stage died.
// ----------------------------------------------------------------------
#include <cstdarg>
#include <ctime>
static void nb43(const char* fmt, ...) {
    static std::mutex nb43mtx;
    std::lock_guard<std::mutex> lk(nb43mtx);
    mkdir("/storage/emulated/0/Levi", 0777);
    FILE* f = fopen("/storage/emulated/0/Levi/levi_debug.txt", "a");
    if (!f) return;
    char t43[24];
    time_t tt43 = time(nullptr);
    struct tm tm43;
    localtime_r(&tt43, &tm43);
    strftime(t43, sizeof(t43), "%Y-%m-%d %H:%M:%S", &tm43);
    fputs("[NATIVE] ", f);
    va_list ap;
    va_start(ap, fmt);
    vfprintf(f, fmt, ap);
    va_end(ap);
    fprintf(f, " utc=%s\n", t43);
    fclose(f);
}

char FIFO_PATH[256] = {0};
JavaVM* jvm = nullptr;

// (license system removed in v2 - menu opens directly)

int g_lang = 0;
bool g_pending_cjk_reload = false;
bool g_cjkLoaded = false;
float global_anim_time = 0.f;
GLuint g_logo_tex = 0;
ANativeActivity* g_activity = nullptr;
int Width = 0, Height = 0;
int screenWidth = -1, screenHeight = -1;
std::atomic<bool> aimgui_thread_ready{false};
bool g_use_aimgui_skip = false;
bool windowOpen = true;
std::unordered_map<std::string, bool> sync_bool;
std::unordered_map<std::string, float> sync_float;
std::unordered_map<std::string, int> sync_int;
ImVec2 windowPos = {80, 120};
std::atomic<bool> menu_visible{true};
// Native loader truth for Dashboard. 0 = hook setup pending / no execution yet,
// 1 = payload script call in progress, 2 = PyRun returned a result, -1 = PyRun
// returned null. Hook status: 0 = setup pending, 1 = installed, -1 = unavailable.
std::atomic<int> g_payloadExecState{0};
std::atomic<int> g_pythonHookState{0};

extern void AddNotification(const char* msg, int r, int g, int b, float dur);

JNIEXPORT jint JNI_OnLoad(JavaVM* vm, void* reserved) {
    jvm = vm;
    JNIEnv* env = nullptr;
    if (vm->GetEnv((void**)&env, JNI_VERSION_1_6) == JNI_OK) {
        jclass atClass = env->FindClass("android/app/ActivityThread");
        if (atClass && !env->ExceptionCheck()) {
            jmethodID currentActivityThread = env->GetStaticMethodID(atClass,
                "currentActivityThread", "()Landroid/app/ActivityThread;");
            if (currentActivityThread && !env->ExceptionCheck()) {
                jobject thread = env->CallStaticObjectMethod(atClass, currentActivityThread);
                if (thread && !env->ExceptionCheck()) {
                    jmethodID getApp = env->GetMethodID(atClass,
                        "getApplication", "()Landroid/app/Application;");
                    if (getApp && !env->ExceptionCheck()) {
                        jobject app = env->CallObjectMethod(thread, getApp);
                        if (app && !env->ExceptionCheck()) env->DeleteLocalRef(app);
                    }
                    env->DeleteLocalRef(thread);
                }
            }
            env->DeleteLocalRef(atClass);
        }
        if (env->ExceptionCheck()) env->ExceptionClear();
    }
    return JNI_VERSION_1_6;
}

extern "C" void ANativeActivity_onCreate(ANativeActivity* activity, void* savedState, size_t savedStateSize) {
    g_activity = activity;
    if (activity && activity->vm) jvm = activity->vm;
    LOGI("✅ Activity created, waiting for bypass thread...");
}


static bool (*_hook_bypass)(void*) = nullptr;
static bool hook_bypass(void*) { return false; }

// The single game-native hook: libGame.so Python-exec entry (see MessiahOffsets.h).
static int iLoaded = 0;
DEFINES(void*, iMissMyWife, const char* v0, int v1, void* v2, void* v3, void* v4) {
    static bool loaded = false;
    if (v1 == MessiahOffsets::kExecMode) {
        iLoaded++;
        if (iLoaded >= MessiahOffsets::kExecOnCall && !loaded) {
            loaded = true;
            g_payloadExecState.store(1, std::memory_order_release);
            void* payloadResult = _iMissMyWife(srcpy, MessiahOffsets::kExecMode, v2, v2, NULL);
            // PyRun_StringFlags returns a result object on successful execution
            // and null on error. Keep this separate from hook installation.
            g_payloadExecState.store(payloadResult ? 2 : -1, std::memory_order_release);
        }
    }
    return _iMissMyWife(v0, v1, v2, v3, v4);
}

#include "draw.h"
#include "include/input.h"

static void nexora_mkdir_recursive(const char* path) {
    char tmp[256]; char* p = NULL; size_t len;
    snprintf(tmp, sizeof(tmp), "%s", path); len = strlen(tmp);
    if (len == 0) return;
    if (tmp[len - 1] == '/') tmp[len - 1] = 0;
    for (p = tmp + 1; *p; p++) {
        if (*p == '/') { *p = 0; mkdir(tmp, 0777); *p = '/'; }
    }
    mkdir(tmp, 0777);
}

void* bypass_thread(void*) {
    // rev 18: native feature X shield FIRST. At this moment the process is
    // quiet (the .so just loaded, the game engine has not spawned its
    // threads yet) - exactly the window the shield's JNI_OnLoad design
    // assumed. Installing it late (post-menu) raced live threads and
    // crashed instantly (native_diag-8). libGame is not mapped yet, so the
    // game-symbol blocks no-op; the libc stealth hooks install safely.
    InitFeatureXHooks();
    nb43("feature_x shield installed - waiting for libGame.so");
    ProcMap gameLib;
    do { sleep(1); gameLib = KittyMemory::getLibraryBaseMap("libGame.so"); } while (!gameLib.isValid());
    uintptr_t stableBase = (uintptr_t)gameLib.startAddress;
    int stableCount = 0;
    while (stableCount < 3) {
        usleep(500000);
        ProcMap recheck = KittyMemory::getLibraryBaseMap("libGame.so");
        if (recheck.isValid() && (uintptr_t)recheck.startAddress == stableBase) {
            stableCount++;
        } else if (recheck.isValid()) {
            stableBase = (uintptr_t)recheck.startAddress;
            stableCount = 0;
        }
    }
    sleep(1);
    uintptr_t libGameBase = stableBase;
    nb43("libGame.so stable at %p", (void*)libGameBase);

    // rev 45: libc.so is linked by now, so the interposers can be proven
    // on the call path. This is a probe only - it never blocks anything
    // the game reads (see feature_x_hooks.cpp).
    FeatureXProbeLibc();
    nb43("feature_x native: %s", FeatureXStatusNames());
    
    char _pkg_dir[128];
    snprintf(_pkg_dir, sizeof(_pkg_dir), "/data/data/%s/imgui", PACKAGE_NAME);
    nexora_mkdir_recursive(_pkg_dir);

    SkinInfoSync::Init();
    // Resolve PyRun_StringFlags in order:
    //  1) verified hardcoded offset (prologue must match, vc163)
    //  2) runtime auto-finder (pattern scan, see MessiahOffsets.h)
    //  3) give up WITHOUT hooking - menu still opens. Never hook a
    //     stale offset (old 0x471E320 corrupted an unrelated function).
    {
        uintptr_t pyTarget = libGameBase + MessiahOffsets::kPythonExecOffset;
        const uint32_t* code = reinterpret_cast<const uint32_t*>(pyTarget);
        FILE* df = fopen("/storage/emulated/0/Levi/skin_diag.txt", "a");
        if (code[0] == MessiahOffsets::kPrologue0 && code[1] == MessiahOffsets::kPrologue1) {
            HOOKI((ptr)pyTarget, iMissMyWife);
            g_pythonHookState.store(_iMissMyWife ? 1 : -1, std::memory_order_release);
            nb43("PyRun hook OK (verified offset 0x%lx)",
                 (unsigned long)MessiahOffsets::kPythonExecOffset);
            if (df) { fprintf(df, "[NATIVE] PyRun hook: verified offset 0x%lx\n",
                              (unsigned long)MessiahOffsets::kPythonExecOffset); fclose(df); }
        } else {
            MessiahOffsets::FindDiag diag;
            uintptr_t found = MessiahOffsets::FindPyRunStringFlags(libGameBase, &diag);
            if (found) {
                HOOKI((ptr)found, iMissMyWife);
                g_pythonHookState.store(_iMissMyWife ? 1 : -1, std::memory_order_release);
                nb43("PyRun hook OK (auto-found at libGame+0x%lx)",
                     (unsigned long)(found - libGameBase));
                AddNotification("PyRun auto-found (new game build)", 140, 89, 242, 3.f);
                if (df) { fprintf(df, "[NATIVE] PyRun hook: AUTO-FOUND at libGame+0x%lx "
                                       "(movSites=%d tally=%d saves=%d score=%d) - hardcoded "
                                       "0x%lx prologue was %08x %08x\n",
                                  (unsigned long)(found - libGameBase),
                                  diag.movSites, diag.bestTally, diag.bestSaves, diag.bestScore,
                                  (unsigned long)MessiahOffsets::kPythonExecOffset, code[0], code[1]);
                          fclose(df); }
            } else {
                g_pythonHookState.store(-1, std::memory_order_release);
                AddNotification("Offset mismatch: game build differs - skins payload NOT injected", 255, 80, 80, 4.f);
                nb43("PyRun NOT hooked - game build differs, payload will not run (menu still opens)");
                if (df) { fprintf(df, "[NATIVE] PyRun NOT hooked: prologue mismatch at "
                                       "libGame+0x%lx (got %08x %08x want %08x %08x) and "
                                       "auto-finder found nothing valid "
                                       "(movSites=%d bestTally=%d bestSaves=%d bestScore=%d)\n",
                                  (unsigned long)MessiahOffsets::kPythonExecOffset, code[0], code[1],
                                  MessiahOffsets::kPrologue0, MessiahOffsets::kPrologue1,
                                  diag.movSites, diag.bestTally, diag.bestSaves, diag.bestScore);
                          fclose(df); }
            }
        }
    }

    menu_visible = true;
    AddNotification("TREACKY BS v4.6 ready", 82, 132, 230, 2.f);

    IMGUI();
    __INPUT__();
    nb43("boot complete - render hook armed, waiting for the first frame");
    return nullptr;
}

__attribute__((constructor))
void __0__() {
    nb43("r43/vc273 module loaded pid=%d pkg=%s (container injected the lib)",
         (int)getpid(), PACKAGE_NAME);
    pthread_t thread;
    pthread_create(&thread, nullptr, bypass_thread, nullptr);
    pthread_detach(thread);
}
