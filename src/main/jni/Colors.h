#pragma once
// ============================================================================
//  TREACKY BS v4.2 palette - matched pixel-for-pixel to the KILLARK reference
//  the user supplied. Same function names as always, so every widget re-skins
//  without touching call sites.
//
//  v2.113: the menu color picker (Settings tab) edits the runtime palette
//  g_uiPal.  UIPalPack()/UIPalUnpack() persist it through sync_int (the
//  config json "int" section) so SaveConfig/LoadConfig keep the theme.
// ============================================================================

#include <string>
#include <unordered_map>
extern std::unordered_map<std::string, int> sync_int;

struct UIPal {
    ImU32 textMain, textSec, textDim;
    ImU32 bgDark, bgSidebar, bgCard, bgCardHov, bgInput, border, borderLight;
    ImU32 accent, accentBright, accentDim, accentSoft;
};
// v2.126: Paper base palette (clean white / cream / warm grey / charcoal).
// PortApplyTheme re-derives these from the active preset unless the user
// has hand-edited colours (bMenuColorsCustom).
static UIPal g_uiPal = {
    IM_COL32(41, 40, 38, 255), IM_COL32(124, 121, 114, 255), IM_COL32(155, 151, 142, 255),
    IM_COL32(255, 255, 255, 255), IM_COL32(242, 239, 233, 255), IM_COL32(246, 244, 239, 255),
    IM_COL32(255, 253, 248, 255), IM_COL32(251, 250, 247, 255), IM_COL32(227, 224, 217, 255),
    IM_COL32(239, 237, 231, 255),
    IM_COL32(122, 117, 108, 255), IM_COL32(165, 160, 151, 255),
    IM_COL32(122, 117, 108, 46), IM_COL32(122, 117, 108, 26),
};

static inline ImU32 UIPalLighten(ImU32 c, int boost) {
    int r = (int)((c >> 0) & 0xFF) + boost;
    int g = (int)((c >> 8) & 0xFF) + boost;
    int b = (int)((c >> 16) & 0xFF) + boost;
    if (r > 255) r = 255;
    if (g > 255) g = 255;
    if (b > 255) b = 255;
    return (ImU32)((c & 0xFF000000u) | (ImU32)(b << 16) | (ImU32)(g << 8) | (ImU32)r);
}
static inline ImU32 UIPalAlpha(ImU32 c, int a) {
    return (c & 0x00FFFFFFu) | ((ImU32)a << 24);
}

// v2.113: config round-trip (called from SaveConfig / LoadConfig in draw.h)
static inline void UIPalPack() {
    sync_int["cMenuAccent"] = (int)g_uiPal.accent;
    sync_int["cMenuPanel"]  = (int)g_uiPal.bgDark;
    sync_int["cMenuRail"]   = (int)g_uiPal.bgSidebar;
    sync_int["cMenuCard"]   = (int)g_uiPal.bgCard;
    sync_int["cMenuText"]   = (int)g_uiPal.textMain;
}
static inline void UIPalUnpack() {
    auto pick = [](const char* k, ImU32 fallback) -> ImU32 {
        auto it = sync_int.find(k);
        return (it != sync_int.end() && it->second) ? (ImU32)it->second : fallback;
    };
    g_uiPal.accent    = pick("cMenuAccent", IM_COL32(122, 117, 108, 255));
    g_uiPal.bgDark    = pick("cMenuPanel",  IM_COL32(255, 255, 255, 255));
    g_uiPal.bgSidebar = pick("cMenuRail",   IM_COL32(242, 239, 233, 255));
    g_uiPal.bgCard    = pick("cMenuCard",   IM_COL32(246, 244, 239, 255));
    g_uiPal.textMain  = pick("cMenuText",   IM_COL32(41, 40, 38, 255));
    g_uiPal.accentBright = UIPalLighten(g_uiPal.accent, 43);
    g_uiPal.accentDim    = UIPalAlpha(g_uiPal.accent, 46);
    g_uiPal.accentSoft   = UIPalAlpha(g_uiPal.accent, 26);
    g_uiPal.bgCardHov    = UIPalLighten(g_uiPal.bgCard, 9);
    g_uiPal.bgInput      = UIPalLighten(g_uiPal.bgDark, 12);
}

// ---- text ----
static inline ImU32 C_TextMain()   { return g_uiPal.textMain; }   // #E9EAEE
static inline ImU32 C_TextSec()    { return IM_COL32(155, 161, 172, 255); } // #9BA1AC
static inline ImU32 C_TextDim()    { return IM_COL32(110, 116, 128, 255); } // #6E7480

// ---- surfaces ----
static inline ImU32 C_BgDark()     { return g_uiPal.bgDark; }     // #171C25 page
static inline ImU32 C_BgSidebar()  { return g_uiPal.bgSidebar; }  // #252C36 rail
static inline ImU32 C_BgCard()     { return g_uiPal.bgCard; }     // #12141D card
static inline ImU32 C_BgCardHov()  { return g_uiPal.bgCardHov; }  // #1B1E29 hover
static inline ImU32 C_BgInput()    { return g_uiPal.bgInput; }    // #23272F value box
static inline ImU32 C_Border()     { return IM_COL32(33, 37, 47, 255); }    // #21252F hairline
static inline ImU32 C_BorderLight(){ return IM_COL32(49, 55, 68, 255); }    // #313744

// ---- accent ----
static inline ImU32 C_Accent()     { return g_uiPal.accent; }      // #517CFD
static inline ImU32 C_AccentBright(){ return g_uiPal.accentBright; } // #7C9CFF
static inline ImU32 C_AccentDim()  { return g_uiPal.accentDim; }
static inline ImU32 C_AccentSoft() { return g_uiPal.accentSoft; }

// ---- controls ----
static inline ImU32 C_Track()      { return IM_COL32(58, 63, 74, 255); }    // #3A3F4A switch off
static inline ImU32 C_KnobOff()    { return IM_COL32(176, 181, 190, 255); } // #B0B5BE

// ---- semantic ----
static inline ImU32 C_Success()    { return IM_COL32(52, 211, 153, 255); }
static inline ImU32 C_Warning()    { return IM_COL32(245, 179, 1, 255); }
static inline ImU32 C_Danger()     { return IM_COL32(239, 68, 68, 255); }

// ---- misc ----
static inline ImU32 C_Glass()      { return IM_COL32(255, 255, 255, 14); }
static inline ImU32 C_GlassHov()   { return IM_COL32(255, 255, 255, 28); }
static inline ImU32 C_Purple()     { return IM_COL32(139, 92, 246, 255); }

// ---- ImVec4 helpers used by TextColored ----
static inline ImVec4 CV_TextMain() { return ImVec4(0.914f, 0.918f, 0.933f, 1.f); }
static inline ImVec4 CV_TextSec()  { return ImVec4(0.608f, 0.631f, 0.675f, 1.f); }
static inline ImVec4 CV_TextDim()  { return ImVec4(0.431f, 0.455f, 0.502f, 1.f); }
static inline ImVec4 CV_Success()  { return ImVec4(0.204f, 0.827f, 0.600f, 1.f); }
static inline ImVec4 CV_Warning()  { return ImVec4(0.961f, 0.702f, 0.004f, 1.f); }
static inline ImVec4 CV_Danger()   { return ImVec4(0.937f, 0.267f, 0.267f, 1.f); }
