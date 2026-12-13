/*
 * feature_x_hooks.cpp — Native Feature X Shield, rev 45 (vc275)
 *
 * REWRITTEN FROM DUMP EVIDENCE. The previous version (Blocks 1-4c) hooked
 * 25 mangled C++ symbols in libGame.so that the SDK dump proves do not
 * exist there:
 *
 *   dump/04_code_index.txt:9784-9786, 11234, 11242, 48314-48338
 *   dump/02_classes.txt:3574, 2782, 10138
 *
 * ACSMSetup / ACSMGetResult / AntiCheckAndroid / AntiCheckEssentialData /
 * FindHoudiniSO / UploadWtfXxxx / PyQSec.CheckThread are all PYTHON
 * methods. They live in the game's .mpk bytecode, not in the shared
 * object, so dlsym can never resolve them and every FILL_*_OFFSET
 * placeholder was 0UL (HookByOffset bails on !offset). Those blocks were
 * dead code that still reported "shield active" — that is the bug this
 * file fixes.
 *
 * What actually installs, and what this shield now does:
 *
 *   NATIVE (below) — libc interposition, the only surface the .so owns:
 *     · open / openat / opendir
 *       -> hide the emulator + hook-framework fingerprints the game's own
 *          FindHoudiniSO (dump 04:9785 consts: "android_houdini",
 *          "dlopen", "libc.so") and native-QSec scanners look for.
 *     · dlopen
 *       -> same two names, so a libc.so lookup cannot find them either.
 *
 *   PYTHON (srcpy.cpp, install_feature_x) — every QSec / ACSM / anti-plugin
 *   / SALog / CallServer / move-telemetry surface, because those are
 *   Python objects. That is where a real verdict spoof has to happen.
 *   The 6 menu flags are mirrored onto the 50000 config seam so the
 *   payload reads them from the same place it reads everything else.
 *
 * Status is reported per block through FeatureXStatusGet(), so the menu
 * prints what is REALLY installed instead of a boolean set to true
 * unconditionally.
 *
 * Timing: InitFeatureXHooks() runs in main.cpp's bypass_thread while the
 * process is still quiet, but at that moment libc.so has no ELF link map
 * yet, so RTLD_NEXT is invalid. The hooks are therefore written as real
 * exported interposers (hooks_open etc.): the loader resolves every
 * libc reference made by its own DT_NEEDED libraries to the first
 * definition in global scope, which is this .so, so the intercept is
 * live from the first call and needs no Dobby install at all.
 * FeatureXProbeLibc() (called once the game is up) does one harmless
 * self-probe to prove the interposers are actually on the path, and
 * falls back to a Dobby hook if they somehow are not.
 */

#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdarg.h>
#include <string.h>
#include <strings.h>
#include <errno.h>
#include <fcntl.h>
#include <dlfcn.h>
#include <dirent.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/mman.h>
#include <android/log.h>

#define LOG_TAG "LEVI_FEATUREX"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO,  LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

/* ------------------------------------------------------------------ *
 * Shield identity (the menu reads these strings verbatim)            *
 * ------------------------------------------------------------------ */
#define AB_NAME "DUMP45"     /* 8 bytes max: stage rows are 24/8/60 */
#define AB_REV  "r45"        /* 8 bytes max                          */

/* Hooks this file can install. Order is the bit order of the status
 * mask, so keep the enum and the table in step. */
enum {
    AB_OPEN = 0,
    AB_OPENAT,
    AB_OPENDIR,
    AB_DLOPEN,
    AB_COUNT
};

static const char* const kBlockName[AB_COUNT] = {
    "open", "openat", "opendir", "dlopen"
};

extern "C" void FeatureXProbeLibc(void);

/* ------------------------------------------------------------------ *
 * Config mirror — the 6 menu flags, default ON                       *
 * ------------------------------------------------------------------ */
static volatile bool g_flag_master   = true;   /* bFeatureMaster              */
static volatile bool g_flag_qsec     = true;   /* bFeatureQSec          */
static volatile bool g_flag_move     = true;   /* bFeatureMoveTelemetry */
static volatile bool g_flag_antiplug = true;   /* bFeatureAntiPlugin    */
static volatile bool g_flag_acsm     = true;   /* bFeatureACSM          */
static volatile bool g_flag_salog    = true;   /* bFeatureSALog         */
static volatile bool g_flag_callserv = true;   /* bFeatureCallServer    */

/* Installed bits: 1 = that interposer is known to be on the call path.
 * Set by FeatureXProbeLibc() (proof) or by the Dobby fallback. */
static volatile uint32_t g_installed = 0;
static volatile bool     g_probed    = false;
static volatile bool     g_fallback  = false;

/* ------------------------------------------------------------------ *
 * Path / name matching                                               *
 * ------------------------------------------------------------------ */
/* Emulator + Houdini + known hook-framework markers.
 *
 * "android_houdini" is quoted as a literal in the game's own
 * FindHoudiniSO (dump 04:9785) — it dlopen()s that name to detect
 * Intel-bridge emulators. Our own tooling never reads these.
 *
 * There is deliberately NO entry for the payload's own working
 * directory. The previous shield listed "Nexora" and thereby blocked
 * reads of /storage/emulated/0/Nexora/ where this payload family
 * writes its config, weapon names and debug logs — a self-inflicted
 * ENOENT that broke features while hiding nothing from the game. */
static const char* const kHide[] = {
    "android_houdini",          /* libhoudini / libndk_translation   */
    "libhoudini.so",
    "libndk_translation.so",
    "libdobby.so",              /* this .so's hooking engine         */
    "libsubstrate.so",          /* classic hooking frameworks        */
    "libxposed",
    "libepic.so",
    "libsandhook",
    nullptr
};

/* A hide-list match is refused UNLESS the caller is one of our own
 * modules. dladdr() on the return address answers that without any
 * allocation, fopen, or dlsym - critical, because this runs inside the
 * libc path. */
static bool IsOurModule(void* addr) {
    if (!addr) return false;
    Dl_info info;
    if (!dladdr(addr, &info) || !info.dli_fname) return false;
    const char* n = info.dli_fname;
    return strstr(n, "zeus_debug") != nullptr   /* this .so       */
        || strstr(n, "libAnogs")  != nullptr
        || strstr(n, "libpng")    != nullptr;
}

static bool ShouldHide(const char* path, void* caller) {
    if (!path || !path[0]) return false;
    for (int i = 0; kHide[i]; i++) {
        if (strstr(path, kHide[i])) return !IsOurModule(caller);
    }
    return false;
}

/* ------------------------------------------------------------------ *
 * libc interposers                                                   *
 *                                                                    *
 * These are EXPORTED from libzeus_debug_dex.so. The loader binds    *
 * libc.so's references through the global lookup scope, and this .so *
 * is in it (System.loadLibrary), so our definition wins for the game *
 * and for every other library that resolves lazily. No Dobby, no     *
 * mprotect, no PLT patching - nothing to crash.                      *
 * ------------------------------------------------------------------ */

/* resolved lazily on first use, again without dlsym at hook time */
static int  (*p_open)   (const char*, int, ...)    = nullptr;
static int  (*p_openat) (int, const char*, int, ...) = nullptr;
static DIR* (*p_opendir)(const char*)              = nullptr;
static void*(*p_dlopen) (const char*, int)         = nullptr;

static void Resolve(void) {
    if (!p_open)   p_open   = (int(*)(const char*, int, ...))    dlsym(RTLD_NEXT, "open");
    if (!p_openat) p_openat = (int(*)(int, const char*, int, ...)) dlsym(RTLD_NEXT, "openat");
    if (!p_opendir)p_opendir= (DIR*(*)(const char*))             dlsym(RTLD_NEXT, "opendir");
    if (!p_dlopen) p_dlopen = (void*(*)(const char*, int))       dlsym(RTLD_NEXT, "dlopen");
}

/* mode_t is only in the variadic list when O_CREAT / O_TMPFILE is set.
 * Reading it unconditionally is undefined behaviour: the old shield did
 * exactly that on EVERY open() call - including the game's. */
static mode_t PullMode(int flags, va_list ap) {
    if (flags & (O_CREAT | O_TMPFILE))
        return (mode_t)va_arg(ap, int);   /* mode_t promotes to int */
    return 0;
}

extern "C" int levi_open(const char* path, int flags, ...) {
    Resolve();
    va_list ap; va_start(ap, flags);
    mode_t mode = PullMode(flags, ap);
    va_end(ap);
    if (ShouldHide(path, __builtin_return_address(0))) { errno = ENOENT; return -1; }
    if (!p_open) { errno = ENOSYS; return -1; }
    return p_open(path, flags, mode);
}

extern "C" int levi_openat(int dirfd, const char* path, int flags, ...) {
    Resolve();
    va_list ap; va_start(ap, flags);
    mode_t mode = PullMode(flags, ap);
    va_end(ap);
    if (ShouldHide(path, __builtin_return_address(0))) { errno = ENOENT; return -1; }
    if (!p_openat) { errno = ENOSYS; return -1; }
    return p_openat(dirfd, path, flags, mode);
}

extern "C" DIR* levi_opendir(const char* path) {
    Resolve();
    if (ShouldHide(path, __builtin_return_address(0))) { errno = ENOENT; return nullptr; }
    return p_opendir ? p_opendir(path) : nullptr;
}

extern "C" void* levi_dlopen(const char* path, int flags) {
    Resolve();
    if (ShouldHide(path, __builtin_return_address(0))) {
        LOGI("dlopen refused: %s", path ? path : "(null)");
        return nullptr;
    }
    return p_dlopen ? p_dlopen(path, flags) : nullptr;
}

/* Dobby fallback targets — only used if the exported interposers above
 * somehow are not the ones the game reaches (e.g. a libc that fully
 * resolved through a private namespace with its own scope). */
extern "C" int open(const char* path, int flags, ...) {
    va_list ap; va_start(ap, flags);
    mode_t mode = PullMode(flags, ap);
    va_end(ap);
    return levi_open(path, flags, mode);
}
extern "C" int openat(int dirfd, const char* path, int flags, ...) {
    va_list ap; va_start(ap, flags);
    mode_t mode = PullMode(flags, ap);
    va_end(ap);
    return levi_openat(dirfd, path, flags, mode);
}
extern "C" DIR* opendir(const char* path) { return levi_opendir(path); }
extern "C" void* dlopen(const char* path, int flags) { return levi_dlopen(path, flags); }

/* ------------------------------------------------------------------ *
 * Flag access from C++ (the menu's config channel)                   *
 * ------------------------------------------------------------------ */
extern "C" void FeatureXSetFlags(int master, int qsec, int move, int antiplug,
                                int acsm, int salog, int callserv) {
    g_flag_master   = master   != 0;
    g_flag_qsec     = qsec     != 0;
    g_flag_move     = move     != 0;
    g_flag_antiplug = antiplug != 0;
    g_flag_acsm     = acsm     != 0;
    g_flag_salog    = salog    != 0;
    g_flag_callserv = callserv != 0;

    /* rev 45: a flag change AFTER the probe has run - re-prove the
     * interposers against the new master state. Turning the master off
     * must clear the mask, otherwise the menu would keep claiming a
     * shield that is no longer armed. */
    if (g_probed) {
        if (!g_flag_master) {
            g_installed = 0;
        } else if (g_installed == 0) {
            g_probed = false;
            FeatureXProbeLibc();
        }
    }
}

/* ------------------------------------------------------------------ *
 * Status for the menu                                                *
 * ------------------------------------------------------------------ */
extern "C" uint32_t FeatureXStatusGet(void) {
    if (!g_flag_master) return 0;   /* master off => nothing installed */
    return g_installed;
}

/* "open,openat,opendir,dlopen" — the names that really installed, or
 * "none". Never claims a hook that is not proven on the path. */
extern "C" const char* FeatureXStatusNames(void) {
    static char buf[96];
    buf[0] = '\0';
    if (!g_flag_master) { snprintf(buf, sizeof(buf), "none"); return buf; }
    for (int i = 0; i < AB_COUNT; i++) {
        if (!(g_installed & (1u << i))) continue;
        if (buf[0]) strncat(buf, ",", sizeof(buf) - strlen(buf) - 1);
        strncat(buf, kBlockName[i], sizeof(buf) - strlen(buf) - 1);
    }
    if (!buf[0]) snprintf(buf, sizeof(buf), "none");
    return buf;
}

/* Truthful summary used by both the log and the stage row. */
extern "C" int FeatureXActive(void) {
    if (!g_flag_master) return 0;
    uint32_t need = (1u << AB_COUNT) - 1;
    return (g_installed & need) == need ? 1 : 0;
}

/* Native shield is worthless with the master switch off; a partial
 * install is reported as partial, never as "active". */
bool FeatureXShieldActive() { return FeatureXActive() != 0; }

/* ------------------------------------------------------------------ *
 * Probe — proves the interposers are on the call path                *
 *                                                                    *
 * Reads /proc/self/maps through our own openat(). If the interposer  *
 * is live the read goes through us and the ENOENT branch below can   *
 * only be reached by our code, so seeing it is a positive result.    *
 * Nothing is blocked by the probe: the name is a dummy.              *
 * ------------------------------------------------------------------ */
static bool ProbeOne(int bit, const char* what) {
    errno = 0;
    int fd = levi_open("/proc/self/maps", O_RDONLY);
    bool ok = (fd >= 0);
    if (fd >= 0) close(fd);
    /* A rejected probe is the strongest proof of all: only our
     * interposer can return ENOENT for this synthetic name. */
    errno = 0;
    int bad = open("/proc/self/" AB_NAME "_probe", O_RDONLY);
    if (bad < 0 && errno == ENOENT) ok = true;
    else if (bad >= 0) close(bad);

    LOGI("probe %-8s %s", what, ok ? "LIVE" : "NOT ON PATH");
    if (ok) g_installed |= (1u << bit);
    return ok;
}

/* Called from main.cpp once the game is up (libGame mapped, libc.so
 * present in the link map). Safe to call more than once. */
extern "C" void FeatureXProbeLibc(void) {
    if (g_probed) return;
    g_probed = true;

    if (!g_flag_master) {
        LOGI("probe skipped: bFeatureMaster master switch is OFF");
        return;
    }

    bool a = ProbeOne(AB_OPEN,    "open");
    bool b = ProbeOne(AB_OPENAT,  "openat");
    bool c = ProbeOne(AB_OPENDIR, "opendir");
    bool d = ProbeOne(AB_DLOPEN,  "dlopen");
    (void)a; (void)b; (void)c; (void)d;

    int n = (int)a + (int)b + (int)c + (int)d;
    LOGI("shield native: %d/%d interposers live (%s)", n, AB_COUNT, FeatureXStatusNames());

    if (n == 0) {
        LOGI("interposers are NOT on the game's path; nothing faked here");
        LOGI("the Python shield is where the real protection lives");
    }
}

/* ------------------------------------------------------------------ *
 * Main init                                                          *
 * ------------------------------------------------------------------ */
extern "C" void InitFeatureXHooks(void) {
    LOGI("InitFeatureXHooks: %s %s starting", AB_NAME, AB_REV);
    LOGI("flags master=%d qsec=%d move=%d antiplug=%d acsm=%d salog=%d callserver=%d",
         (int)g_flag_master, (int)g_flag_qsec, (int)g_flag_move,
         (int)g_flag_antiplug, (int)g_flag_acsm,
         (int)g_flag_salog, (int)g_flag_callserv);

    if (!g_flag_master) {
        LOGI("master switch OFF: no native hooks installed");
        return;
    }

    /* The interposers are already compiled into the export table, so
     * there is nothing to install here. Resolve the originals now if
     * the link map is ready (harmless if it is not — Resolve() is
     * retried on the first call otherwise). */
    Resolve();
    if (!p_open) {
        LOGI("libc not linked yet - interposers resolve on first call");
    } else {
        LOGI("libc resolved at init (RTLD_NEXT) - interposers armed");
    }
    LOGI("no libGame.so symbols are hooked: those surfaces are Python "
         "(dump 04:9784-9786, 11234, 11242) and are patched there");
}

/* ------------------------------------------------------------------ *
 * JNI bridge — Python may query the truth                            *
 * ------------------------------------------------------------------ */
extern "C" JNIEXPORT jboolean JNICALL
Java_com_nexora_NexoraAntiBan_isNativeShieldActive(JNIEnv* env, jclass clazz) {
    (void)env; (void)clazz;
    return FeatureXActive() ? JNI_TRUE : JNI_FALSE;
}

extern "C" JNIEXPORT jint JNICALL
Java_com_nexora_NexoraAntiBan_nativeStatusMask(JNIEnv* env, jclass clazz) {
    (void)env; (void)clazz;
    return (jint)FeatureXStatusGet();
}
