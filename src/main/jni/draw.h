#pragma once
#ifndef CONFIG_DIR
#define CONFIG_DIR "/storage/emulated/0/Levi/"
#endif
#define INL_PATH "/storage/emulated/0/Levi/imgui.ini"

#include "AImGui/AImGui.hpp"
#include "AImGui/NativeActivityHelper.hpp"

#include <string>
#include <vector>
#include <unordered_map>
#include <chrono>
#include <ctime>
#include <algorithm>
#include <cmath>
#include <mutex>
#include <shared_mutex>
#include <dlfcn.h>
#include <string.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/system_properties.h>
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <fcntl.h>
#include <android/input.h>
#include <android/keycodes.h>
#include <thread>
#include <atomic>
#include <fstream>
#include <sstream>
#include <sys/mman.h>
#include <android/log.h>
#include <errno.h>
#include "android_native_app_glue.h"

#include "include/hpp/imgui/persistence.h"
#include "imgui/imgui.h"
#include "imgui/backends/imgui_impl_android.h"
#include "imgui/backends/imgui_impl_opengl3.h"
#include "Includes.h"
#include "StrEnc.h"
#include "XorStr.hpp"
#include "fake_dlfcn.h"
#include "Dobby/dobby.h"
#include "ConfigStore.h"   // v8.43 (Eclipse): atomic config store
#include "include/hpp/dlfcn.hpp"
#include "include/hpp/imgui/touch.h"
#include "include/sync_with_py.h"
#include "logo_image.h"
#include "bg_pack.h"
#include "FontRajdhaniBold.h"
#include "fonts_shared.h"
#include "obfuscate.h"

static void protectFunc(void* addr) {
    if (!addr) return;
    long pageSize = sysconf(_SC_PAGESIZE);
    uintptr_t pageStart = (uintptr_t)addr & ~(pageSize - 1);
    mprotect((void*)pageStart, pageSize, PROT_READ | PROT_WRITE | PROT_EXEC);
}

void ProcessTouchEvents() {
}

extern int g_lang;
extern bool g_pending_cjk_reload;
extern bool g_cjkLoaded;
extern float global_anim_time;
extern GLuint g_logo_tex;
extern ANativeActivity* g_activity;
extern int Width, Height;
extern int screenWidth, screenHeight;
extern std::atomic<bool> aimgui_thread_ready;
extern bool g_use_aimgui_skip;
extern bool windowOpen;
extern std::unordered_map<std::string, bool> sync_bool;
extern std::unordered_map<std::string, float> sync_float;
extern std::unordered_map<std::string, int> sync_int;
extern ImVec2 windowPos;
extern char FIFO_PATH[256];
extern JavaVM* jvm;
extern std::atomic<bool> menu_visible;

static uint8_t g_logo_rgba[logo_width * logo_height * 4];
static bool setup = false;
static ImVec2 g_menu_size = {700.f, 500.f};
static ANativeActivity* g_nativeAct = nullptr;
static std::mutex g_touch_mutex;
static std::recursive_mutex g_ImGuiMutex;
static bool isDragging = false;
static ImVec2 dragOffset = {0, 0};
static bool touchDown = false;
static ImVec2 lastTouchPos = {0, 0};
static ImVec2 g_miniFpsPos = {-1.f, -1.f};
static bool isDraggingFps = false;
static bool fpsPotentialDrag = false;
static ImVec2 fpsDragOffset = {0, 0};
static ImVec2 fpsDownPos = {0, 0};
static const float FPS_DRAG_THRESHOLD = 10.f;
static std::mutex g_font_mutex;
// v8.42 (Eclipse): bumped by SaveConfig - cached previews and
// recents never survive a config reload with stale row numbers.
int g_configGeneration = 0;

// ============================================================
// 🔥 AImGui GLOBAL POINTER
// ============================================================
static android::AImGui* g_aimgui = nullptr;
static std::mutex g_aimgui_mutex;
static ImGuiContext* g_aimgui_imgui_ctx = nullptr;
// rev 43: render-path ownership. g_last_game_frame is stamped on EVERY
// eglSwapBuffers call (the primary renderer); the overlay thread takes
// over only when it goes stale, and hands back when it recovers.
static std::chrono::steady_clock::time_point g_last_game_frame{};
static std::atomic<bool> g_overlay_owns_render{false};

using namespace ImGui;
using namespace std;

#include "Colors.h"

static void iOS_GlassPanel(ImDrawList* dl, ImVec2 a, ImVec2 b, float rounding = 16.f, float alpha = 0.2f) {
    ImU32 blurColor = IM_COL32(255, 255, 255, (int)(std::max(alpha, 0.15f) * 255));
    dl->AddRectFilled(a, b, blurColor, rounding);
    dl->AddRect(a, b, IM_COL32(255, 255, 255, 20), rounding, 0, 0.5f);
    dl->AddRectFilledMultiColor(
        ImVec2(a.x + 4, a.y + 2), ImVec2(b.x - 4, a.y + rounding * 0.5f),
        IM_COL32(255, 255, 255, 30), IM_COL32(255, 255, 255, 30),
        IM_COL32(255, 255, 255, 0), IM_COL32(255, 255, 255, 0)
    );
}

bool SaveConfig();
bool LoadConfig();
const char* ConfigStatusText();

static void AImGuiSetup();
static void noMore(ImDrawList* dl);
static void DrawMiniFps(ImDrawList* draw, float fps);
static void ClearNexoraImGuiWindowTracking();

#include "Language.h"
#include "Roboto-Regular.h"
#include "FontRajdhani.h"   // v5.4: display face
#include "FontMono.h"       // v5.4: numeric/mono face
#include "Notify.h"
#define NXUI_MENU_LEGACY 0
// v5.4: the menu calls this; defined below with the other font code
static void ApplyUiFont(int idx, float size);
#include "MENU_PORT.h"

#include "font_cjk.h" // CJK font (identifiers renamed to ASCII in v2)

bool LoadMandarinFontOnDemand() {
    ImGuiIO& io = ImGui::GetIO();
    if (g_cjkLoaded) return true;
    std::lock_guard<std::mutex> lock(g_font_mutex);
    if (g_cjkLoaded) return true;
    static bool s_loading = false;
    if (s_loading) return false;
    s_loading = true;
    bool success = false;
    
    if (!CJKFont_data || CJKFont_size == 0) {
        s_loading = false;
        g_cjkLoaded = true;
        return false;
    }
    
    const unsigned char* fontBytes = reinterpret_cast<const unsigned char*>(CJKFont_data);
    
    ImFontConfig cjkCfg;
    cjkCfg.SizePixels = 20.0f;
    cjkCfg.OversampleH = 2;
    cjkCfg.OversampleV = 2;
    cjkCfg.PixelSnapH = true;
    cjkCfg.MergeMode = true;
    cjkCfg.FontDataOwnedByAtlas = false;
    
    ImFontGlyphRangesBuilder builder;
    builder.AddRanges(io.Fonts->GetGlyphRangesChineseFull());
    std::string chineseText = Language::getAllChineseText();
    if (!chineseText.empty()) {
        builder.AddText(chineseText.c_str());
    }
    ImVector<ImWchar> ranges;
    builder.BuildRanges(&ranges);
    
    if (ranges.Size > 0) {
        ImFont* cjkFont = io.Fonts->AddFontFromMemoryTTF(
            (void*)fontBytes,
            (int)CJKFont_size,
            18.0f,
            &cjkCfg,
            ranges.Data
        );
        if (cjkFont) {
            success = true;
            g_cjkLoaded = true;
            io.Fonts->Build();
            ImGui_ImplOpenGL3_CreateFontsTexture();
        }
    }
    s_loading = false;
    if (!success) {
        if (io.Fonts->Fonts.empty()) {
            ImFontConfig defCfg;
            defCfg.SizePixels = 18.0f;
            defCfg.FontDataOwnedByAtlas = true;
            io.Fonts->AddFontDefault(&defCfg);
        }
        g_cjkLoaded = true;
    }
    return success;
}

// v8.43 (Eclipse): private app storage first (no Android storage
// permission is required), then the scoped-storage-safe Android/data
// fallback via the RUNTIME package name (works inside the dual-space
// clone too), then the legacy public location for read/migration.
static std::vector<std::string> GetConfigDirs() {
    std::vector<std::string> dirs;
    auto add = [&](const std::string& dir) {
        if (dir.empty()) return;
        for (const auto& old : dirs) if (old == dir) return;
        dirs.push_back(dir);
    };
    if (g_activity && g_activity->internalDataPath)
        add(std::string(g_activity->internalDataPath) + "/Nexora");
    if (g_activity && g_activity->externalDataPath)
        add(std::string(g_activity->externalDataPath) + "/Nexora");
    // ANativeActivity has no packageName field - the game's two real
    // package ids are known (STEPS_SPACE: com.netease.newspike and
    // newspikeme, main process only).
    add("/storage/emulated/0/Android/data/com.netease.newspike/files/Nexora");
    add("/storage/emulated/0/Android/data/com.netease.newspikeme/files/Nexora");
    add(CONFIG_DIR);
    return dirs;
}

static inline std::string GetConfigDir() {
    std::vector<std::string> dirs = GetConfigDirs();
    return dirs.empty() ? std::string(CONFIG_DIR) : dirs.front();
}

static std::mutex g_configMutex;
static std::string g_configStatus;
static std::string g_configPath;

// rev 39 (vc269): ESP REMOVED COMPLETELY - stop seeding, loading AND
// saving its keys. The purge runs at the top of every SaveConfig and
// at the end of every LoadConfig, so a config from any older build
// self-cleans the moment it is loaded and the next save writes a file
// with no ESP keys at all. Also drops iSDKDumpPulse: it is a one-shot
// action counter, and r38's periodic AutoSave captured it - a fresh
// boot would then have auto-fired a dump (pulse != first sample).
static void PurgeDeadConfigKeys() {
    auto dead = [](const std::string& k) -> bool {
        return k.rfind("bESP", 0) == 0
            || k.rfind("fESP", 0) == 0
            || k.rfind("bLootESP", 0) == 0
            || k.rfind("fLootESP", 0) == 0
            || k.rfind("iEspRx", 0) == 0
            || k == "bVisCheck" || k == "bR19Migrated"
            || k == "iSDKDumpPulse";
    };
    for (auto it = sync_bool.begin(); it != sync_bool.end(); ) {
        if (dead(it->first)) it = sync_bool.erase(it);
        else ++it;
    }
    for (auto it = sync_float.begin(); it != sync_float.end(); ) {
        if (dead(it->first)) it = sync_float.erase(it);
        else ++it;
    }
    for (auto it = sync_int.begin(); it != sync_int.end(); ) {
        if (dead(it->first)) it = sync_int.erase(it);
        else ++it;
    }
}

// Migrate the persisted legacy bool family to the renamed feature keys.
// Saved canonical values take precedence over saved aliases; checking map
// membership (rather than truthiness) preserves explicit false values.
static void MigrateFeatureConfigAliases(
        const std::unordered_map<std::string, bool>& savedBool) {
    struct Alias { const char* legacy; const char* canonical; };
    static const Alias aliases[] = {
        {"bAntiBan", "bFeatureMaster"},
        {"bAntiBanQSec", "bFeatureQSec"},
        {"bAntiBanMoveTelemetry", "bFeatureMoveTelemetry"},
        {"bAntiBanAntiPlugin", "bFeatureAntiPlugin"},
        {"bAntiBanACSM", "bFeatureACSM"},
        {"bAntiBanSALog", "bFeatureSALog"},
        {"bAntiBanCallServer", "bFeatureCallServer"},
        {"bAntiBanHitCheck", "bFeatureHitCheck"},
        {"bAntiBanScreenShot", "bFeatureScreenShot"},
        {"bAntiBanHouseDetect", "bFeatureHouseDetect"},
        {"bAntiBanPenetrateDraw", "bFeaturePenetrateDraw"},
        {"bAntiBanDeviceMark", "bFeatureDeviceMark"},
        {"bAntiBanPharos", "bFeaturePharos"},
    };
    for (const Alias& alias : aliases) {
        auto savedCanonical = savedBool.find(alias.canonical);
        auto savedLegacy = savedBool.find(alias.legacy);
        auto currentCanonical = sync_bool.find(alias.canonical);
        if (savedCanonical != savedBool.end()) {
            sync_bool[alias.canonical] = savedCanonical->second;
        } else if (savedLegacy != savedBool.end()) {
            sync_bool[alias.canonical] = savedLegacy->second;
        } else if (currentCanonical == sync_bool.end()) {
            // Preserve this pre-rename source's current default if neither
            // key was saved; legacy defaults still exist in SetDefaultConfig.
            auto defaultLegacy = sync_bool.find(alias.legacy);
            if (defaultLegacy != sync_bool.end())
                sync_bool[alias.canonical] = defaultLegacy->second;
        }
        sync_bool.erase(alias.legacy);
    }
}

// v8.60 slim-build guard: features outside the weapon/Striker/aim UI are
// forced off even when a legacy config (or a later SaveConfig caller) asks
// for them. Prefix matching also fails closed for newly added unlock families.
// The explicit keys seed current aliases so absent legacy fields cannot fall
// through to a true getter default. Do not match bStrikerEmote / Striker keys.
static void ApplySlimFeatureConfigGuard() {
    static const char* const disabledKeys[] = {
        "bEmoteHack", "bUnlockEmote", "bUnlockHeroes",
        "bCosmeticUnlockProfile", "bCosmeticUnlockOther",
        "bUnlockPlayPal", "bUnlockPlaypal", "bUnlockVehicles",
        "bUnlockParachute", "bUnlockGlide", "bUnlockLoadoutDrop",
        "bUnlockSkydive", "bUnlockGrenades", "bUnlockMeds",
        "bUnlockAvatar", "bUnlockProfile", "bUnlockAllVault",
        "bUnlockLootCrate", "bUnlockExecution", "bUnlockSkybox",
        "bUnlockBanner", "bUnlockTrail", "bUnlockMusic"
    };
    for (const char* key : disabledKeys) sync_bool[key] = false;
    for (auto& [key, value] : sync_bool) {
        const bool unlockFamily = key.rfind("bUnlock", 0) == 0
            && key != "bUnlockWeapons"
            && key != "bUnlockMelee"
            && key != "bUnlockEmotes";
        const bool emoteFamily = key.rfind("bEmote", 0) == 0;
        const bool meleeFamily = key.rfind("bMelee", 0) == 0;
        const bool otherCosmeticFamily = key.rfind("bCosmeticUnlock", 0) == 0
            && key != "bCosmeticUnlockStriker";
        if (unlockFamily || emoteFamily || meleeFamily || otherCosmeticFamily)
            value = false;
    }
}

bool SaveConfig() {
    // v8.43 (Eclipse): atomic - temp file + fsync + rename, first
    // writable directory wins, honest error text in the status.
    std::lock_guard<std::mutex> configLock(g_configMutex);
    PurgeDeadConfigKeys();
    ApplySlimFeatureConfigGuard();
    bool ok843 = false;
    try {
        nlohmann::json j;
        UIPalPack();
        for (auto& [k, v] : sync_bool)  j["bool"][k]  = v;
        for (auto& [k, v] : sync_float) j["float"][k] = v;
        for (auto& [k, v] : sync_int)   j["int"][k]   = v;
        NexoraConfig::Result r =
            NexoraConfig::SaveText(GetConfigDirs(), j.dump(2));
        if (r.ok) {
            g_configPath = r.path;
            g_configStatus = "Saved -> " + r.path;
            ok843 = true;
        } else {
            g_configStatus = "SAVE FAILED: " + r.error;
        }
    } catch (const std::exception& e843) {
        g_configStatus = std::string("SAVE FAILED: ") + e843.what();
    } catch (...) {
        g_configStatus = "SAVE FAILED: unknown serialization error";
    }
    LOGI("[LEVI-CONFIG] %s", g_configStatus.c_str());
    g_configGeneration++;
    return ok843;
}

void SetDefaultConfig() {
    // v2.7 test build: weapon skins + Striker (hero) skins only.
    // Dynamic per-item keys (iSkin_<equip_id>, iHeroSkin_<hero_id>) are created by the pickers.
    sync_bool["bSkinHack"]        = false;
    // v4.1: false = ORIGINAL 14MB behaviour (effects come from the
    // skin the game itself spawned). true = v3.1 forced-FX hooks.
    sync_bool["bForceFX"]         = false;
    sync_bool["bStrikerHack"]     = true;    // master striker switch, default on
    sync_bool["bHeroSkinHack"]    = true;    // untick = fully off
    sync_bool["bStrikerLobby"]    = true;    // v7.30R19: per-scene striker buttons
    sync_bool["bStrikerEmote"]    = true;    // (all on = the single original switch)
    sync_bool["bStrikerMatch"]    = true;
    sync_int["iHeroEquipNonce"]   = 0;
    sync_int["iSkinEquipNonce"]   = 0;
    sync_int["iTheme"]            = 15;   // v2.126 default: Paper (white solid)
    sync_int["iBgMode"]           = 4;    // v2.126: 0-3 art, 4 solid (default)
    sync_int["iBgBlur"]           = 0;
    sync_int["iWinRound"]         = 0;
    sync_bool["bPlatesFlat"]      = false;
    sync_bool["bMenuColorsCustom"] = false; // v2.126: theme drives the palette
                                            // until the user edits colours
    sync_int["iFont"]             = 1;    // v5.6 default: Rajdhani
    sync_float["fFontSize"]       = 20.f;  // v5.6 size
    // Hidden/non-slim unlock families are intentionally default-off.
    sync_bool["bEmoteHack"]       = false;
    sync_bool["bUnlockEmotes"]    = true;
    sync_bool["bUnlockMelee"]     = true;
    sync_bool["bUnlockHeroes"]    = false;
    sync_bool["bCosmeticUnlockProfile"] = false;
    sync_bool["bCosmeticUnlockOther"]   = false;
    sync_bool["bUnlockPlayPal"]     = false;
    sync_bool["bUnlockVehicles"]    = false;
    sync_bool["bUnlockParachute"]   = false;
    sync_bool["bUnlockGlide"]       = false;
    sync_bool["bUnlockLoadoutDrop"] = false;
    sync_bool["bUnlockSkydive"]     = false;
    sync_bool["bUnlockGrenades"]    = false;
    sync_bool["bUnlockMeds"]        = false;
    sync_bool["bUnlockAvatar"]      = false;
    sync_bool["bUnlockProfile"]     = false;
    UIPalPack();
    sync_int["iLanguage"]         = 0;

    // ---- AIMBOT / CROSSHAIR defaults ----------------------------------
    // rev 39 (vc269): the ESP defaults block is REMOVED COMPLETELY
    // (bESP, bESP_*, bLootESP, fESP_*, fLootESP_*, bVisCheck). The
    // renderer has been dead since rev 19; nothing reads these keys.
    // PurgeDeadConfigKeys() drops them from old configs on load/save.
    sync_bool["bAIM"]              = false;
    sync_bool["bAIM_Lane"]         = true;
    sync_bool["bAIM_Dot"]          = true;
    sync_bool["bAIM_AutoFire"]     = false;
    sync_int["iAIM_TargetBone"]    = 1;    // 0 Head 1 Neck 2 Spine1 3 Spine 4 Pelvis 5 Random
                                           // 1 = the payload default; Head on a stale config is what pinned the view
    sync_int["iAIM_Trigger"]       = 2;    // payload default, exposed in the Aimbot tab
    sync_bool["bAIM_Prediction"]   = true;
    sync_bool["bAIM_CheckVisibility"] = false;
    sync_bool["bAIM_IgnoreBots"]   = false;
    sync_bool["bAIM_IgnoreKnocked"] = true;
    sync_bool["bAIM_AutoTune"]     = false;
    sync_bool["bAIM_SafeMode"]     = true;  // only aim while ADS/firing -> camera always yours otherwise
    sync_float["fAIM_Fov"]         = 90.f;
    sync_float["fFovColR"]         = 0.318f; // v8.51 FOV ring color
    sync_float["fFovColG"]         = 0.486f;
    sync_float["fFovColB"]         = 0.992f;
    sync_float["fAIM_MaxDist"]     = 400.f;
    sync_float["fAIM_DotSize"]     = 4.f;
    sync_float["fAIM_SnapStrength"] = 3.0f; // payload: smoothing = 0.00021 * this
    sync_float["fAIM_BulletSpeed"]  = 650.0f; // payload: prediction lead
    sync_float["fAIMSpeed"]         = 1.0f; // kept for older builds reading it

    sync_bool["bHeroReassert"]     = true;  // keep the Striker skin applied
    sync_float["fHeroReassertSec"] = 2.5f;  // re-assert period
    sync_bool["bCrosshair"]        = true;
    sync_int["iCrosshairStyle"]    = 5;    // 0 Hidden | 1 + | 2 +dot | 3 O | 4 O+dot | 5 X | 6 X+dot
    sync_float["fCrosshairSize"]   = 11.f;
    sync_float["fCrosshairGap"]    = 5.f;
    sync_float["fCrosshairThickness"] = 2.2f;
    sync_float["fCrosshairDotSize"]   = 2.5f;
    sync_bool["bCrosshairOutline"] = true;
    sync_int["iCrosshairColor"]    = 1;

    // ---- rev 45: feature X shield, 6 sub-blocks + master ----------------
    // Defaults ON. The payload's install_feature_x() reads exactly these
    // names from the 50000 config seam, so a checkbox here is the same
    // switch the Python shield honours at boot and on live config.
    // r54: + 4 more (screenshot evidence, house/cover report, penetrate
    // debug draw, device marker guard) - 11 blocks total, all ON.
    sync_bool["bFeatureMaster"]               = true;
    sync_bool["bFeatureQSec"]           = true;
    sync_bool["bFeatureMoveTelemetry"]  = true;
    sync_bool["bFeatureAntiPlugin"]     = true;
    sync_bool["bFeatureACSM"]           = true;
    sync_bool["bFeatureSALog"]          = true;
    sync_bool["bFeatureCallServer"]     = true;
    sync_bool["bFeatureHitCheck"]       = true;
    sync_bool["bFeatureScreenShot"]     = true;
    sync_bool["bFeatureHouseDetect"]    = true;
    sync_bool["bFeaturePenetrateDraw"]  = true;
    sync_bool["bFeatureDeviceMark"]     = true;
    ApplySlimFeatureConfigGuard();
}

bool LoadConfig() {
    // v8.43 (Eclipse): transactional - parse into temporaries first,
    // a failed read/parse can never wipe the live config.
    std::lock_guard<std::mutex> configLock(g_configMutex);
    bool ok843 = false;
    try {
        std::string text843;
        NexoraConfig::Result r =
            NexoraConfig::LoadText(GetConfigDirs(), text843);
        if (!r.ok) {
            g_configStatus = "LOAD FAILED: " + r.error;
            if (sync_bool.empty() && sync_float.empty()
                && sync_int.empty()) SetDefaultConfig();
            MigrateFeatureConfigAliases({});
            ApplySlimFeatureConfigGuard();
            Language::loadLanguage();
            return false;
        }
        g_configPath = r.path;
        nlohmann::json j = nlohmann::json::parse(text843);
        if (!j.is_object())
            throw std::runtime_error("config root is not an object");
        std::unordered_map<std::string, bool> loadedBool;
        std::unordered_map<std::string, float> loadedFloat;
        std::unordered_map<std::string, int> loadedInt;
        if (j.contains("bool") && j["bool"].is_object())
            for (auto& [k, v] : j["bool"].items())
                if (v.is_boolean()) loadedBool[k] = v.get<bool>();
        if (j.contains("float") && j["float"].is_object())
            for (auto& [k, v] : j["float"].items())
                if (v.is_number()) loadedFloat[k] = v.get<float>();
        if (j.contains("int") && j["int"].is_object())
            for (auto& [k, v] : j["int"].items())
                if (v.is_number()) loadedInt[k] = v.get<int>();
        // rev 26 (vc256): iSkin_<equip> keys are remnants of the removed
        // vc24x menu pickers. Restoring them re-armed skins the user never
        // picked this session (log 11: stale applies on equip 1/77/126 and
        // an apply war with the game's own skin - the mid-game lags). The
        // payload honors an iSkin key only when a vault create-pick armed
        // it THIS SESSION; the menu stops resurrecting them, and the next
        // SaveConfig writes a clean file.
        for (auto it26 = loadedInt.begin(); it26 != loadedInt.end(); ) {
            if (it26->first.rfind("iSkin_", 0) == 0)
                it26 = loadedInt.erase(it26);
            else
                ++it26;
        }
        SetDefaultConfig();
        for (const auto& [k, v] : loadedBool)  sync_bool[k] = v;
        for (const auto& [k, v] : loadedFloat) sync_float[k] = v;
        for (const auto& [k, v] : loadedInt)   sync_int[k] = v;
        UIPalUnpack();
        // v4.7: restore EVERY saved key, not a hand-written subset.
        // The old whitelist kept only bSkinHack/bForceFX/the three
        // bullet-track bools plus five int keys, and never read j["float"]
        // at all - so ESP, aimbot, crosshair and every slider silently
        // reverted to defaults on each launch. That is the "other stuff
        // stopped working" symptom: it was never applied to begin with.
        if (j.contains("bool") && j["bool"].is_object())
            for (auto& [k,v] : j["bool"].items())
                if (v.is_boolean()) sync_bool[k] = v.get<bool>();
        if (j.contains("float") && j["float"].is_object())
            for (auto& [k,v] : j["float"].items())
                if (v.is_number()) sync_float[k] = v.get<float>();
        if (j.contains("int") && j["int"].is_object())
            for (auto& [k,v] : j["int"].items()) {
                if (!v.is_number()) continue;
                // rev 26 (vc256): dead vc24x picker keys stay dead.
                if (k.rfind("iSkin_", 0) == 0) continue;
                sync_int[k] = v.get<int>();
            }
        // v5.8: a config written by v5.6/v5.7 carries bStrikerHack=true and
        // bHeroSkinHack=false - the payload's original hero block tests the
        // second name only, so it never ran. Mirror it on load.
        sync_bool["bHeroSkinHack"] =
            sync_bool.count("bStrikerHack") ? sync_bool["bStrikerHack"] : false;
        // rev 39 (vc269): the v7.30R19 ESP-visibility migration is REMOVED
        // with the rest of ESP (bVisCheck drove the dead "[W]" tag).
        // Do not run the former emote migration: it re-enabled an unrelated
        // feature after old configs were restored. The slim guard below is
        // deliberately applied after all legacy-key migrations.
        MigrateFeatureConfigAliases(loadedBool);
        ApplySlimFeatureConfigGuard();
        g_configStatus = "Loaded <- " + g_configPath;
        ok843 = true;
    } catch (const std::exception& e843) {
        g_configStatus = std::string("LOAD FAILED: ") + e843.what();
        SetDefaultConfig();
        MigrateFeatureConfigAliases({});
    } catch (...) {
        g_configStatus = "LOAD FAILED: unknown parse error";
        SetDefaultConfig();
        MigrateFeatureConfigAliases({});
    }
    // rev 39 (vc269): old configs self-clean - drop the removed ESP keys
    // (and the one-shot dump pulse) after every load, so the next
    // SaveConfig writes a file with none of them.
    PurgeDeadConfigKeys();
    LOGI("[LEVI-CONFIG] %s", g_configStatus.c_str());
    Language::loadLanguage();
    return ok843;
}

const char* ConfigStatusText() {
    std::lock_guard<std::mutex> lk(g_configMutex);
    return g_configStatus.c_str();
}

static void SetupRenderOptimization() {
    EGLDisplay dpy = eglGetCurrentDisplay();
    if (dpy != EGL_NO_DISPLAY) eglSwapInterval(dpy, 1);
    glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glDisable(GL_SCISSOR_TEST);
    glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
}

static void CleanupGL() {
    if (g_logo_tex) { glDeleteTextures(1, &g_logo_tex); g_logo_tex = 0; }
    
    if (g_aimgui) {
        delete g_aimgui;
        g_aimgui = nullptr;
    }
    
    ImGui_ImplOpenGL3_Shutdown(); ImGui_ImplAndroid_Shutdown(); ImGui::DestroyContext();
}

// ============================================================
// 🔥 AImGui RENDER THREAD
// (rev 43: moved below - the fallback driver needs ApplyUiFont /
// LoadConfig / DrawMiniFps, which are defined later in this file)
// ============================================================

static void PremiumStyleSetup() {
    ImGuiStyle& s = ImGui::GetStyle();
    s.WindowRounding = 20.f; s.ChildRounding = 12.f; s.FrameRounding = 10.f;
    s.GrabRounding = 8.f; s.PopupRounding = 16.f; s.ScrollbarRounding = 10.f;
    s.WindowPadding = ImVec2(16,16); s.FramePadding = ImVec2(10,8);
    s.ItemSpacing = ImVec2(12,10); s.ItemInnerSpacing = ImVec2(8,6);
    s.IndentSpacing = 22.f; s.ScrollbarSize = 18.f; s.GrabMinSize = 20.f;
    s.WindowBorderSize = s.ChildBorderSize = s.PopupBorderSize = s.FrameBorderSize = 0.f;
    s.Colors[ImGuiCol_Text] = ImVec4(0.07f,0.075f,0.09f,1.f);
    s.Colors[ImGuiCol_WindowBg] = ImVec4(0.85f,0.86f,0.87f,0.98f);
}

static void NxPtclDraw(ImDrawList* dl, float w, float h, float dt) {
    if (!dl || w <= 0 || h <= 0) return;
    static float t = 0.f; t += dt;
    for (int i = 0; i < 12; i++)
        dl->AddCircleFilled({w*(0.1f+sinf(t*1.3f+i)*0.08f), h*(0.85f+cosf(t*1.7f+i*2.f)*0.05f)},
            2.f, IM_COL32(82,132,230,(int)(90+sinf(t*3.f+i)*45)));
}

// ---------------------------------------------------------------- v5.4 fonts
// Three faces compiled in. The size is a menu setting too - the old build
// hard-coded Roboto at 30 px, which is why every label looked oversized.
static int   g_uiFontIdx  = 1;      // v5.6 default: Rajdhani (0 Roboto, 2 Mono)
static float g_uiFontSize = 20.0f;  // px

static const unsigned char* UiFontData(int idx) {
    if (idx == 1) return &Rajdhani_Medium[0];
    if (idx == 2) return &JetBrainsMono_Regular[0];
    return &Roboto_Regular[0];
}
static int UiFontBytes(int idx) {
    if (idx == 1) return (int)sizeof(Rajdhani_Medium);
    if (idx == 2) return (int)sizeof(JetBrainsMono_Regular);
    return (int)sizeof(Roboto_Regular);
}
static const char* UiFontName(int idx) {
    if (idx == 1) return "Rajdhani";
    if (idx == 2) return "JetBrains Mono";
    return "Roboto";
}

// Rebuilds the atlas in place. Used at init and whenever the user changes
// the face or the size from the menu.
static void ApplyUiFont(int idx, float size) {
    if (idx < 0 || idx > 2) idx = 0;
    if (size < 13.f) size = 13.f;
    if (size > 28.f) size = 28.f;
    g_uiFontIdx = idx;
    g_uiFontSize = size;

    ImGuiIO& io = ImGui::GetIO();
    io.Fonts->Clear();

    ImFontConfig uiCfg;
    uiCfg.OversampleH = 2;
    uiCfg.OversampleV = 2;
    uiCfg.PixelSnapH = true;
    uiCfg.FontDataOwnedByAtlas = false;
    ImFont* font = io.Fonts->AddFontFromMemoryTTF(
        (void*)UiFontData(idx), UiFontBytes(idx), size, &uiCfg);
    if (!font) {
        ImFontConfig defCfg;
        defCfg.SizePixels = size;
        io.Fonts->AddFontDefault(&defCfg);
    }
    // v2.122: bold + mono companion fonts (user: "add multiple fonts")
    g_fontBold = io.Fonts->AddFontFromMemoryTTF(
        (void*)Rajdhani_Bold, (int)Rajdhani_Bold_len, size, &uiCfg);
    if (!g_fontBold) g_fontBold = font;
    g_fontMono = io.Fonts->AddFontFromMemoryTTF(
        (void*)UiFontData(1), UiFontBytes(1), size, &uiCfg);
    if (!g_fontMono) g_fontMono = font;

    // the CJK face merges in at the same size so Chinese skin names stay
    // readable and never tower over the Latin text
    if (CJKFont_data && CJKFont_size > 0) {
        ImFontConfig cjkCfg;
        cjkCfg.SizePixels = size;
        cjkCfg.OversampleH = 2;
        cjkCfg.OversampleV = 2;
        cjkCfg.PixelSnapH = true;
        cjkCfg.MergeMode = true;
        cjkCfg.FontDataOwnedByAtlas = false;
        io.Fonts->AddFontFromMemoryTTF((void*)CJKFont_data, (int)CJKFont_size,
                                       size, &cjkCfg,
                                       io.Fonts->GetGlyphRangesChineseFull());
    }

    io.Fonts->Build();
    ImGui_ImplOpenGL3_DestroyFontsTexture();
    ImGui_ImplOpenGL3_CreateFontsTexture();
}


static ImVec2 GetMiniFpsRect(float* outW = nullptr, float* outH = nullptr) {
    float w = 52.f, h = 52.f;   // v5.4: compact triangle launcher
    if (outW) *outW = w; if (outH) *outH = h;
    if (g_miniFpsPos.x < 0.f || g_miniFpsPos.y < 0.f) {
        g_miniFpsPos.x = (float)Width - w - 25.f;
        g_miniFpsPos.y = (float)Height - h - 25.f;
    }
    if (Width > 0) g_miniFpsPos.x = std::max(0.f, std::min(g_miniFpsPos.x, (float)Width - w));
    if (Height > 0) g_miniFpsPos.y = std::max(0.f, std::min(g_miniFpsPos.y, (float)Height - h));
    return g_miniFpsPos;
}

// v5.4: the launcher is a collapse TRIANGLE - no "T" badge, no FPS pill.
// It is the same triangle shape used on the menu title bar, so the whole
// thing reads as one collapsible panel.
static void DrawMiniFps(ImDrawList* draw, float fps) {
    (void)fps;
    if (!draw || Width <= 0 || Height <= 0) return;
    float w, h; ImVec2 pos = GetMiniFpsRect(&w, &h);
    const float pad = 5.f;
    ImVec2 p0(pos.x + pad, pos.y + pad), p1(pos.x + w - pad, pos.y + h - pad);
    ImVec4 acc = kPortThemes[g_portTheme].accent;
    ImU32 accent = ImGui::GetColorU32(acc);
    ImU32 basis  = ImGui::GetColorU32(ImVec4(acc.x * 0.34f, acc.y * 0.34f, acc.z * 0.34f, 0.96f));

    draw->AddRectFilled(ImVec2(p0.x + 1.f, p0.y + 2.f), ImVec2(p1.x + 1.f, p1.y + 2.f),
                        IM_COL32(0, 0, 0, 90), 6.f);
    draw->AddRectFilled(p0, p1, basis, 6.f);
    draw->AddRect(p0, p1, isDraggingFps ? IM_COL32(255, 255, 255, 210) : accent, 6.f, 0, 1.4f);

    ImVec2 c((p0.x + p1.x) * 0.5f, (p0.y + p1.y) * 0.5f);
    float t = (p1.x - p0.x) * 0.22f;
    draw->AddTriangleFilled(ImVec2(c.x - t * 0.7f, c.y - t),
                            ImVec2(c.x - t * 0.7f, c.y + t),
                            ImVec2(c.x + t * 1.0f, c.y),
                            IM_COL32(255, 255, 255, 242));

    // The compact triangle remains as the menu launcher; no FPS or ping
    // telemetry is drawn while the menu is hidden.
}

int32_t (*orig_ANativeWindow_getWidth)(ANativeWindow *window);
int32_t _ANativeWindow_getWidth(ANativeWindow *window) {
    screenWidth = orig_ANativeWindow_getWidth(window);
    return orig_ANativeWindow_getWidth(window);
}
int32_t (*orig_ANativeWindow_getHeight)(ANativeWindow *window);
int32_t _ANativeWindow_getHeight(ANativeWindow *window) {
    screenHeight = orig_ANativeWindow_getHeight(window);
    return orig_ANativeWindow_getHeight(window);
}

ImVec2 SmoothMove(ImVec2 start, ImVec2 end, float speed) {
    return ImVec2(start.x + (end.x - start.x) * speed, start.y + (end.y - start.y) * speed);
}

int32_t (*orig_AInputQueue_getEvent)(AInputQueue *queue, AInputEvent **outEvent);
int32_t hooked_AInputQueue_getEvent(AInputQueue *queue, AInputEvent **outEvent) {
    int32_t res = orig_AInputQueue_getEvent(queue, outEvent);
    if (res >= 0 && setup && outEvent && *outEvent) {
        int eventType = AInputEvent_getType(*outEvent);
        if (eventType == AINPUT_EVENT_TYPE_MOTION) {
            int action = AMotionEvent_getAction(*outEvent) & AMOTION_EVENT_ACTION_MASK;
            float x = AMotionEvent_getX(*outEvent, 0);
            float y = AMotionEvent_getY(*outEvent, 0);
            float normX = (screenWidth  > 0) ? (x / (float)screenWidth)  * Width  : x;
            float normY = (screenHeight > 0) ? (y / (float)screenHeight) * Height : y;
            
            ImGuiIO & io = ImGui::GetIO();
            io.MousePos = ImVec2(normX, normY);
            
            switch (action) {
                case AMOTION_EVENT_ACTION_DOWN:
                    io.MouseDown[0] = true;
                    touchDown = true;
                    lastTouchPos = ImVec2(normX, normY);
                    if (menu_visible.load() &&
                        normX >= windowPos.x && normX <= windowPos.x + 820 &&
                        normY >= windowPos.y && normY <= windowPos.y + 68) {
                        isDragging = true;
                        dragOffset = ImVec2(normX - windowPos.x, normY - windowPos.y);
                    }
                    if (!menu_visible.load() && Width > 0 && Height > 0) {
                        float fw, fh;
                        ImVec2 fpsPos = GetMiniFpsRect(&fw, &fh);
                        if (normX >= fpsPos.x && normX <= fpsPos.x + fw &&
                            normY >= fpsPos.y && normY <= fpsPos.y + fh) {
                            fpsPotentialDrag = true;
                            fpsDownPos = ImVec2(normX, normY);
                            fpsDragOffset = ImVec2(normX - fpsPos.x, normY - fpsPos.y);
                            return 1;
                        }
                    }
                    break;
                case AMOTION_EVENT_ACTION_MOVE:
                    if (isDragging && menu_visible.load()) {
                        ImVec2 targetPos = ImVec2(normX - dragOffset.x, normY - dragOffset.y);
                        targetPos.x = std::max(0.f, std::min(targetPos.x, (float)Width - 820.f));
                        targetPos.y = std::max(0.f, std::min(targetPos.y, (float)Height - 620.f));
                        windowPos = SmoothMove(windowPos, targetPos, 0.25f);
                    }
                    if (fpsPotentialDrag && !menu_visible.load()) {
                        float dx = normX - fpsDownPos.x, dy = normY - fpsDownPos.y;
                        if (isDraggingFps || (dx*dx + dy*dy) > (FPS_DRAG_THRESHOLD * FPS_DRAG_THRESHOLD)) {
                            isDraggingFps = true;
                            float fw, fh;
                            GetMiniFpsRect(&fw, &fh);
                            ImVec2 targetPos = ImVec2(normX - fpsDragOffset.x, normY - fpsDragOffset.y);
                            targetPos.x = std::max(0.f, std::min(targetPos.x, (float)Width  - fw));
                            targetPos.y = std::max(0.f, std::min(targetPos.y, (float)Height - fh));
                            g_miniFpsPos = targetPos;
                        }
                    }
                    break;
                case AMOTION_EVENT_ACTION_UP:
                case AMOTION_EVENT_ACTION_CANCEL:
                    io.MouseDown[0] = false;
                    touchDown = false;
                    isDragging = false;
                    if (fpsPotentialDrag && !isDraggingFps) {
                        bool newState = !menu_visible.load();
                        menu_visible = newState;
                        if (newState) {
                            AddNotification("Menu Shown", 82, 132, 230, 1.5f);
                        } else {
                            AddNotification("Menu Hidden", 255, 180, 40, 1.5f);
                        }
                    }
                    fpsPotentialDrag = false;
                    isDraggingFps = false;
                    break;
            }
            return 1;
        }
    }
    return res;
}

DEFINES(EGLBoolean, Draw, EGLDisplay dpy, EGLSurface surface) {
    // rev 43: the primary renderer is alive - stamp it (the overlay
    // fallback only takes over when this goes stale for 5 s)
    g_last_game_frame = std::chrono::steady_clock::now();
    eglQuerySurface(dpy, surface, EGL_WIDTH, &Width);
    eglQuerySurface(dpy, surface, EGL_HEIGHT, &Height);
    if (Width <= 0 || Height <= 0) return _Draw(dpy, surface);

    // rev 43: first-frame breadcrumb - the one line that proves the
    // render hook actually fires on this device/build.
    static bool s_nb43_first = false;
    static bool s_nb43_minute = false;
    static std::chrono::steady_clock::time_point s_nb43_t0{};
    if (!s_nb43_first) {
        s_nb43_first = true;
        s_nb43_t0 = std::chrono::steady_clock::now();
        nb43("FIRST FRAME %dx%d - render path alive", (int)Width, (int)Height);
    } else if (!s_nb43_minute &&
               std::chrono::duration_cast<std::chrono::seconds>(
                   std::chrono::steady_clock::now() - s_nb43_t0)
                       .count() >= 60) {
        s_nb43_minute = true;
        nb43("render still alive after 60s");
    }

    // ESP projection + Aimbot FOV are computed in Python against the
    // real EGL surface size.
    sync_float["fWidth"] = (float)Width;
    sync_float["fHeight"] = (float)Height;
    sync_with_py(); // change-gated + keepalive (v2)


    // ============================================================
    // 🔥 UPDATE AImGui DISPLAY SIZE
    // ============================================================
    if (g_aimgui && !g_overlay_owns_render.load()) {
        static int lastW = 0, lastH = 0;
        if (lastW != Width || lastH != Height) {
            std::lock_guard<std::mutex> lk(g_aimgui_mutex);
            if (g_aimgui) g_aimgui->SetDisplaySize(Width, Height);
            lastW = Width;
            lastH = Height;
        }
    }

    static bool imgui_context_ready = false;
    if (!imgui_context_ready) {
        imgui_context_ready = true;
        setup = true;
        ImGui::CreateContext();
        ImGui_ImplOpenGL3_Init("#version 300 es");

        if (!g_logo_tex) {
            glGenTextures(1, &g_logo_tex);
            glBindTexture(GL_TEXTURE_2D, g_logo_tex);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, logo_width, logo_height, 0,
                         GL_RGBA, GL_UNSIGNED_BYTE, logo_data);
            glBindTexture(GL_TEXTURE_2D, 0);
        }

        ImGuiIO& io = ImGui::GetIO();
        io.ConfigFlags |= ImGuiConfigFlags_IsTouchScreen;

        // v5.4: face + size come from the config now
        ApplyUiFont(g_uiFontIdx, g_uiFontSize);

        
        g_cjkLoaded = false;
        g_pending_cjk_reload = false;
        
        LoadConfig();

        // v5.6: Mono + Rajdhani are the requested defaults. A config written
        // by an earlier build still carries the old values and loading it
        // would silently undo them - so apply the new look exactly once.
        if (!sync_bool.count("bDefaultsV56") || !sync_bool["bDefaultsV56"]) {
            sync_bool["bDefaultsV56"] = true;
            sync_int["iTheme"] = 5;      // Mono
            sync_int["iFont"]  = 1;      // Rajdhani
            if (!sync_float.count("fFontSize") || sync_float["fFontSize"] <= 0.f)
                sync_float["fFontSize"] = 20.f;
            SaveConfig();
            ApplyUiFont(sync_int["iFont"], sync_float["fFontSize"]);
        }
        // v2.126: one-shot upgrade to the Paper theme + Solid background
        // (owner: no anime background by default, clean white UI). A user
        // who edited menu colours before keeps them (bMenuColorsCustom).
        if (!sync_bool.count("bDefaultsV126") || !sync_bool["bDefaultsV126"]) {
            sync_bool["bDefaultsV126"] = true;
            // legacy colour-picker users: cMenu* keys differing from the old
            // dark defaults mean the palette was hand-edited
            if (!sync_bool.count("bMenuColorsCustom")) {
                bool custom = false;
                auto ci = sync_int.find("cMenuPanel");
                if (ci != sync_int.end() && ci->second != (int)IM_COL32(14, 18, 32, 252))
                    custom = true;
                auto ti = sync_int.find("cMenuText");
                if (ti != sync_int.end() && ti->second != (int)IM_COL32(233, 234, 238, 255))
                    custom = true;
                sync_bool["bMenuColorsCustom"] = custom;
            }
            if (!sync_bool["bMenuColorsCustom"]) {
                sync_int["iTheme"]  = kPortThemePaper;   // Paper (white)
                sync_int["iBgMode"] = 4;                 // Solid
                g_portBgMode = 4;
                g_bgBlurDirty = true;
            }
            SaveConfig();
        }
        g_portThemeDirty = true;

        Language::loadLanguage();
        
        sync_with_py_force();
        aimgui_thread_ready = true;
        AddNotification("TREACKY BS Loaded", 82, 132, 230, 3.0f);
        nb43("imgui context ready %dx%d - menu is live",
             (int)Width, (int)Height);
    }

    if (g_pending_cjk_reload && !g_cjkLoaded) {
        g_pending_cjk_reload = false;
        LoadMandarinFontOnDemand();
    }


    ImGuiIO& io = ImGui::GetIO();
    ImGui_ImplOpenGL3_NewFrame();
    ImGui_ImplAndroid_NewFrame(Width, Height);
    ImGui::NewFrame();
    ImDrawList* draw = ImGui::GetBackgroundDrawList();
    if (!draw) { ImGui::Render(); return _Draw(dpy, surface); }

    static auto ptlast = std::chrono::steady_clock::now();
    auto  ptnow = std::chrono::steady_clock::now();
    float dt    = std::chrono::duration_cast<std::chrono::milliseconds>(ptnow-ptlast).count()/1000.f;
    ptlast = ptnow;
    if (dt > 0.05f) dt = 0.05f;
    global_anim_time += dt;

    // License removed in v2: the menu opens directly.
    // v2.5 DZZ-style UI: no particle flourish behind the menu.

    DrawNotifications();

    if (g_overlay_owns_render.load()) {
        // rev 43: the overlay fallback owns the menu right now - do
        // not double-render (cross-context fonts would crash anyway)
    } else if (menu_visible.load()) {
        DrawMenu(ImGui::GetIO());   // v4.6: MENU_PORT.h defines DrawMenu (rev 18: imgui+key UI, own positioning)
    } else {
        DrawMiniFps(draw, io.Framerate);
    }

    ImGui::Render();
    ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
    return _Draw(dpy, surface);
}

static EGLBoolean (*orig_eglSwapInterval)(EGLDisplay dpy, EGLint interval) = nullptr;
static EGLBoolean hooked_eglSwapInterval(EGLDisplay dpy, EGLint interval) {
    return orig_eglSwapInterval(dpy, 0);
}

// ============================================================
// 🔥 IMGUI() - INISIALISASI AImGui
// ============================================================
// ============================================================
// 🔥 AImGui FALLBACK RENDER THREAD (rev 43 - the friend's design,
// made to actually work)
//
// The eglSwapBuffers hook (Draw) is the PRIMARY renderer and stays
// primary. This thread watches it: if no game frame arrives for 5 s
// (a game build rendering without eglSwapBuffers - the exact "imgui
// not showing" scenario), the overlay takes over: it (re)creates the
// AImGui surface with the game's real activity, applies the UI fonts
// on the OVERLAY context (DrawMenu pushes g_fontBold/g_fontMono,
// which belong to the main context's atlas - reusing them here would
// crash), loads the config, and renders the menu + mini widget on
// the overlay. When the primary path comes back, the overlay is
// destroyed and ownership returns - single owner at all times.
// ============================================================
static std::atomic<bool> g_aimgui_render_running{false};
static std::thread g_aimgui_render_thread;

static void AImGuiRenderThread() {
    g_aimgui_render_running = true;
    bool fonts_ready = false;
    auto last_create_try = std::chrono::steady_clock::time_point{};
    while (g_aimgui_render_running) {
        const auto now = std::chrono::steady_clock::now();
        const bool primary_alive =
            g_last_game_frame.time_since_epoch().count() != 0 &&
            (now - g_last_game_frame) < std::chrono::seconds(5);

        if (primary_alive) {
            if (g_overlay_owns_render.exchange(false)) {
                // handback: destroy the overlay so its last frame does
                // not sit frozen on top of the game
                {
                    std::lock_guard<std::mutex> lock(g_aimgui_mutex);
                    if (g_aimgui) { delete g_aimgui; g_aimgui = nullptr; }
                }
                g_aimgui_imgui_ctx = nullptr;
                fonts_ready = false;
                nb43("primary renderer recovered - overlay fallback "
                     "released");
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(250));
            continue;
        }

        // primary is stale -> ensure the overlay exists
        {
            std::lock_guard<std::mutex> lock(g_aimgui_mutex);
            if (!g_aimgui && (now - last_create_try) >
                             std::chrono::seconds(2)) {
                last_create_try = now;
                if (!g_activity) g_activity = GetANativeActivity();
                if (g_activity) {
                    android::AImGui::Options opts;
                    opts.activity = g_activity;
                    opts.skipScreenshot = false;
                    g_aimgui = new android::AImGui(opts);
                    if (g_aimgui && *g_aimgui) {
                        g_aimgui->SetDisplaySize(
                            screenWidth > 0 ? screenWidth : Width,
                            screenHeight > 0 ? screenHeight : Height);
                        nb43("overlay created by fallback thread");
                    } else {
                        if (g_aimgui) { delete g_aimgui; g_aimgui = nullptr; }
                    }
                }
            }
            if (g_aimgui && *g_aimgui) {
                if (g_aimgui->BeginFrame()) {
                    if (!g_overlay_owns_render.exchange(true)) {
                        nb43("OVERLAY FALLBACK ACTIVE - primary renderer "
                             "produced no frame for 5s, the menu now "
                             "renders on the overlay");
                    }
                    if (!fonts_ready) {
                        // fonts for the OVERLAY context (its own atlas)
                        ApplyUiFont(g_uiFontIdx, g_uiFontSize);
                        LoadConfig();
                        fonts_ready = true;
                        g_aimgui_imgui_ctx = g_aimgui->GetImGuiContext();
                    }
                    if (menu_visible.load()) {
                        DrawMenu(ImGui::GetIO());
                    } else {
                        ImDrawList* bg = ImGui::GetBackgroundDrawList();
                        if (bg) DrawMiniFps(bg, ImGui::GetIO().Framerate);
                    }
                    g_aimgui->EndFrame();
                }
            }
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(16));
    }
}

static void AImGuiSetup() {
    if (g_aimgui_render_thread.joinable()) {
        g_aimgui_render_running = false;
        g_aimgui_render_thread.join();
    }
    g_aimgui_render_thread = std::thread(AImGuiRenderThread);
    g_aimgui_render_thread.detach();
}

void IMGUI() {

    // ============================================================
    // 🔥 INISIALISASI AImGui OVERLAY
    // ============================================================
    android::AImGui::Options opts;
    // rev 43: THE fix for the dead overlay. g_activity is only set by
    // ANativeActivity_onCreate, which never fires in the game process
    // (the container loads us as an injected library). The helper that
    // was already in the tree - GetANativeActivity() - finds the game's
    // REAL Activity via ActivityThread.mActivities, which is exactly
    // what the overlay needs (ANwCreator parents the surface to the
    // activity's decor view).
    if (!g_activity) g_activity = GetANativeActivity();
    nb43("overlay activity: %s",
         g_activity ? "resolved (game activity)" :
                      "not found yet - fallback thread will retry");
    opts.activity = g_activity;
    opts.skipScreenshot = false;
    opts.onSetup = []() {
        AddNotification("🔒 Secure Overlay Ready", 82, 132, 230, 2.0f);
    };
    
    g_aimgui = new android::AImGui(opts);
    if (g_aimgui && *g_aimgui) {
        g_aimgui->SetDisplaySize(screenWidth, screenHeight);
        // rev 43: g_aimgui_imgui_ctx is set ONLY while the overlay owns
        // rendering (see the fallback thread) - input follows the live
        // renderer, and the eglSwapBuffers path stays the primary.
        AddNotification("✅ Overlay Initialized", 80, 220, 80, 2.0f);
        nb43("overlay ready - standing by as FALLBACK renderer "
             "(primary = eglSwapBuffers)");
        AImGuiSetup();  // Start AImGui fallback render thread
    } else {
        AddNotification("❌ Overlay Failed!", 255, 80, 80, 2.0f);
        if (g_aimgui) {
            delete g_aimgui;
            g_aimgui = nullptr;
        }
        g_aimgui_imgui_ctx = nullptr;
        nb43("overlay unavailable (no activity yet) - the fallback "
             "thread retries; the eglSwapBuffers path is the live "
             "renderer");
    }
    g_last_game_frame = std::chrono::steady_clock::now();

    void *libAndroid = dlopen("libandroid.so", RTLD_NOW);
    if (libAndroid) {
        void *symEvent1 = dlsym(libAndroid, "ANativeWindow_getWidth");
        DobbyHook(symEvent1, (void *)_ANativeWindow_getWidth, (void **)&orig_ANativeWindow_getWidth);
        void *symEvent2 = dlsym(libAndroid, "ANativeWindow_getHeight");  
        DobbyHook(symEvent2, (void *)_ANativeWindow_getHeight, (void **)&orig_ANativeWindow_getHeight);  
        void *symEvent = dlsym(libAndroid, "AInputQueue_getEvent");  
        protectFunc(symEvent);  
        DobbyHook(symEvent, (void *)hooked_AInputQueue_getEvent, (void **)&orig_AInputQueue_getEvent);  
    }
    
    void *libEGL = dlopen("libEGL.so", RTLD_NOW);
    if (libEGL) {
        void *eglSwapIntervalFunc = dlsym(libEGL, "eglSwapInterval");
        if (eglSwapIntervalFunc) {
            DobbyHook(eglSwapIntervalFunc, (void *)hooked_eglSwapInterval, (void **)&orig_eglSwapInterval);
        }
    }
    
    HOOKIT("libEGL.so", "eglSwapBuffers", Draw);
    // rev 43: _Draw is non-null exactly when the hook installed -
    // the make-or-break line for "menu not showing".
    nb43("eglSwapBuffers hook %s", _Draw ?
         "installed - the menu renders inside the game frame" :
         "FAILED - eglSwapBuffers not resolvable, the overlay "
         "fallback will take over in 5s");  
    LOGI("RETURNING FROM __IMGUI__");
}

__attribute__((destructor))
static void OnExit() {
    try { SaveConfig(); CleanupGL(); } catch (...) {}
}
