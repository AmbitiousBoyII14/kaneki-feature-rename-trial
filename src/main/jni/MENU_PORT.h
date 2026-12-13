#pragma once
// ============================================================================
//  v5.4  -  menu, second pass.
//
//  Changes this round, all from the user's notes on the v5.3 screenshots:
//    * title bar carries the collapse TRIANGLE (click it to fold the menu to
//      a title strip). No version text, no payload text up there.
//    * version + payload status moved into Dashboard.
//    * small corner radius everywhere (was flat 0 by an earlier rule).
//    * font face + size pickers, three faces compiled in.
//    * label/value rows use real columns - no more overlapping text.
//    * Striker list fills from the payload's hero catalog.
// ============================================================================

#include <atomic>
#include <cstdarg>
#include <functional>
#include <string>
#include <set>
#include <vector>
#include <cstring>
#include <cctype>
#include <cmath>
#include <unordered_map>

extern std::atomic<int> g_payloadExecState;
extern std::atomic<int> g_pythonHookState;

// ---------------------------------------------------------------- themes
struct PortTheme {
    const char* name;
    ImVec4 accent;
    ImVec4 accentDim;
    ImVec4 window;
    ImVec4 child;
    ImVec4 text;
    ImVec4 textDim;
};

static const PortTheme kPortThemes[] = {
    { "Levi",      ImVec4(0.90f,0.22f,0.27f,1), ImVec4(0.62f,0.13f,0.16f,1),
      ImVec4(0.070f,0.075f,0.086f,1), ImVec4(0.098f,0.105f,0.122f,1),
      ImVec4(0.95f,0.96f,0.98f,1), ImVec4(0.62f,0.65f,0.72f,1) },
    // v2.122: whole-menu light/dark themes (user: white BG + black txt,
    // cream, black BG + white txt, "and so on").
    { "Light",     ImVec4(0.72f,0.16f,0.20f,1), ImVec4(0.85f,0.45f,0.48f,1),
      ImVec4(0.945f,0.945f,0.952f,1), ImVec4(0.975f,0.975f,0.98f,1),
      ImVec4(0.09f,0.09f,0.11f,1), ImVec4(0.42f,0.44f,0.48f,1) },
    { "Cream",     ImVec4(0.60f,0.42f,0.22f,1), ImVec4(0.78f,0.62f,0.42f,1),
      ImVec4(0.925f,0.902f,0.855f,1), ImVec4(0.955f,0.937f,0.898f,1),
      ImVec4(0.16f,0.14f,0.12f,1), ImVec4(0.48f,0.44f,0.38f,1) },
    { "Void",      ImVec4(0.85f,0.87f,0.90f,1), ImVec4(0.55f,0.57f,0.60f,1),
      ImVec4(0.0f,0.0f,0.0f,1), ImVec4(0.055f,0.055f,0.06f,1),
      ImVec4(1.0f,1.0f,1.0f,1), ImVec4(0.62f,0.62f,0.65f,1) },
    { "Crimson",   ImVec4(0.86f,0.24f,0.29f,1), ImVec4(0.55f,0.14f,0.18f,1),
      ImVec4(0.08f,0.06f,0.07f,1), ImVec4(0.14f,0.09f,0.10f,1),
      ImVec4(0.96f,0.92f,0.92f,1), ImVec4(0.66f,0.55f,0.56f,1) },
    { "Emerald",   ImVec4(0.13f,0.72f,0.48f,1), ImVec4(0.08f,0.45f,0.30f,1),
      ImVec4(0.05f,0.09f,0.08f,1), ImVec4(0.08f,0.14f,0.12f,1),
      ImVec4(0.90f,0.96f,0.93f,1), ImVec4(0.50f,0.66f,0.58f,1) },
    { "Violet",    ImVec4(0.60f,0.38f,0.93f,1), ImVec4(0.38f,0.22f,0.62f,1),
      ImVec4(0.07f,0.06f,0.10f,1), ImVec4(0.11f,0.09f,0.16f,1),
      ImVec4(0.94f,0.92f,0.98f,1), ImVec4(0.60f,0.55f,0.70f,1) },
    { "Amber",     ImVec4(0.96f,0.65f,0.13f,1), ImVec4(0.60f,0.40f,0.08f,1),
      ImVec4(0.09f,0.08f,0.06f,1), ImVec4(0.15f,0.12f,0.08f,1),
      ImVec4(0.98f,0.95f,0.90f,1), ImVec4(0.70f,0.62f,0.48f,1) },
    { "Mono",      ImVec4(0.82f,0.84f,0.88f,1), ImVec4(0.48f,0.50f,0.55f,1),
      ImVec4(0.07f,0.07f,0.08f,1), ImVec4(0.13f,0.13f,0.14f,1),
      ImVec4(0.95f,0.95f,0.96f,1), ImVec4(0.58f,0.58f,0.60f,1) },
    // v8.51: six new themes (round-31 order: "add new menu themes").
    { "Cyber",     ImVec4(0.07f,0.83f,0.89f,1), ImVec4(0.04f,0.52f,0.57f,1),
      ImVec4(0.04f,0.07f,0.09f,1), ImVec4(0.07f,0.10f,0.13f,1),
      ImVec4(0.90f,0.97f,0.98f,1), ImVec4(0.52f,0.65f,0.68f,1) },
    { "Sakura",    ImVec4(0.95f,0.46f,0.66f,1), ImVec4(0.60f,0.26f,0.41f,1),
      ImVec4(0.09f,0.06f,0.08f,1), ImVec4(0.14f,0.09f,0.12f,1),
      ImVec4(0.98f,0.93f,0.95f,1), ImVec4(0.70f,0.56f,0.62f,1) },
    { "Ocean",     ImVec4(0.13f,0.62f,0.90f,1), ImVec4(0.07f,0.38f,0.57f,1),
      ImVec4(0.04f,0.07f,0.10f,1), ImVec4(0.07f,0.11f,0.15f,1),
      ImVec4(0.91f,0.95f,0.98f,1), ImVec4(0.52f,0.62f,0.71f,1) },
    { "Lava",      ImVec4(0.95f,0.44f,0.16f,1), ImVec4(0.60f,0.26f,0.09f,1),
      ImVec4(0.09f,0.06f,0.04f,1), ImVec4(0.14f,0.09f,0.07f,1),
      ImVec4(0.98f,0.94f,0.90f,1), ImVec4(0.71f,0.60f,0.52f,1) },
    { "Royal",     ImVec4(0.88f,0.71f,0.28f,1), ImVec4(0.56f,0.44f,0.16f,1),
      ImVec4(0.08f,0.07f,0.04f,1), ImVec4(0.13f,0.11f,0.07f,1),
      ImVec4(0.98f,0.95f,0.88f,1), ImVec4(0.70f,0.64f,0.50f,1) },
    { "Aurora",    ImVec4(0.24f,0.85f,0.65f,1), ImVec4(0.13f,0.53f,0.40f,1),
      ImVec4(0.04f,0.08f,0.07f,1), ImVec4(0.07f,0.13f,0.11f,1),
      ImVec4(0.91f,0.98f,0.95f,1), ImVec4(0.52f,0.68f,0.62f,1) },
    // v2.126: "Paper" - the default theme (owner spec: clean white main
    // background, soft cream-white surfaces, muted warm-grey accent,
    // subtle light-grey borders, dark-charcoal text. No glow, no art).
    { "Paper",     ImVec4(0.478f,0.459f,0.424f,1), ImVec4(0.769f,0.745f,0.698f,1),
      ImVec4(1.000f,1.000f,1.000f,1), ImVec4(0.965f,0.957f,0.937f,1),
      ImVec4(0.161f,0.157f,0.149f,1), ImVec4(0.486f,0.475f,0.447f,1) },
};
static const int kPortThemeCount = (int)(sizeof(kPortThemes)/sizeof(kPortThemes[0]));
// v2.126: Paper is the default preset (appended last so saved iTheme
// indexes of older configs stay valid).
static const int kPortThemePaper = kPortThemeCount - 1;

static int  g_portTheme = 0;
static bool g_portThemeDirty = true;
static bool g_portCollapsed = false;
static int  g_portWinRound = 0;   // v2.121: window corner radius (seekbar)
static int  g_portBgBlur   = 0;   // v2.121: BG blur amount (seekbar)
static bool g_bgBlurDirty  = true;
static int  g_portBgMode   = 4;   // 0-3 art, 4 solid (v2.126 default: Solid)
static bool g_appearanceRestored = false; // v2.126: load bg/radius/plates once
static bool g_platesFlat   = false; // v2.123: transparent body plates
static GLuint s_emblemTex  = 0;

// user asked for "a little corner radius on all" - one place controls it
static const float kPortRound = 5.f;

static void PortApplyTheme(int idx) {
    if (idx < 0 || idx >= kPortThemeCount) idx = 0;
    g_portTheme = idx;
    const PortTheme& t = kPortThemes[idx];
    ImGuiStyle& st = ImGui::GetStyle();
    ImVec4* c = st.Colors;
    st.WindowRounding = (float)g_portWinRound;   st.ChildRounding  = (float)g_portWinRound;
    st.FrameRounding  = kPortRound;   st.PopupRounding  = kPortRound;
    st.ScrollbarRounding = kPortRound; st.GrabRounding  = kPortRound;
    st.TabRounding    = kPortRound;
    st.WindowPadding  = ImVec2(10, 8);
    st.FramePadding   = ImVec2(8, 5);
    st.ItemSpacing    = ImVec2(8, 6);
    st.ScrollbarSize  = 12.f;
    c[ImGuiCol_Text]              = t.text;
    c[ImGuiCol_TextDisabled]      = t.textDim;
    c[ImGuiCol_WindowBg]          = t.window;
    c[ImGuiCol_ChildBg]           = t.child;
    c[ImGuiCol_PopupBg]           = t.child;
    c[ImGuiCol_Border]            = ImVec4(t.accentDim.x, t.accentDim.y, t.accentDim.z, 0.50f);
    c[ImGuiCol_FrameBg]           = ImVec4(t.child.x + 0.035f, t.child.y + 0.035f, t.child.z + 0.045f, 1.f);
    c[ImGuiCol_FrameBgHovered]    = t.accentDim;
    c[ImGuiCol_FrameBgActive]     = t.accent;
    c[ImGuiCol_TitleBg]           = t.window;
    c[ImGuiCol_TitleBgActive]     = t.accentDim;
    c[ImGuiCol_Button]            = t.accentDim;
    c[ImGuiCol_ButtonHovered]     = t.accent;
    c[ImGuiCol_ButtonActive]      = t.accent;
    c[ImGuiCol_Header]            = t.accentDim;
    c[ImGuiCol_HeaderHovered]     = t.accent;
    c[ImGuiCol_HeaderActive]      = t.accent;
    c[ImGuiCol_Tab]               = t.child;
    c[ImGuiCol_TabHovered]        = t.accent;
    c[ImGuiCol_TabActive]         = t.accentDim;
    c[ImGuiCol_SliderGrab]        = t.accent;
    c[ImGuiCol_SliderGrabActive]  = t.accent;
    c[ImGuiCol_CheckMark]         = t.accent;
    c[ImGuiCol_ScrollbarBg]       = t.window;
    c[ImGuiCol_ScrollbarGrab]     = t.accentDim;
    c[ImGuiCol_Separator]         = ImVec4(t.accentDim.x, t.accentDim.y, t.accentDim.z, 0.55f);
    // v2.126: the preset is the source of truth. The custom palette (the
    // menu color picker) rides over it ONLY once the user has actually
    // edited colours (bMenuColorsCustom) - before this gate the static
    // dark palette silently overrode every light preset, which is why
    // feature panels kept dark colours under light themes.
    if (sync_bool.count("bMenuColorsCustom") && sync_bool["bMenuColorsCustom"]) {
        ImVec4 acc((float)((g_uiPal.accent >> 0) & 0xFF) / 255.f,
                   (float)((g_uiPal.accent >> 8) & 0xFF) / 255.f,
                   (float)((g_uiPal.accent >> 16) & 0xFF) / 255.f, 1.f);
        ImVec4 txt((float)((g_uiPal.textMain >> 0) & 0xFF) / 255.f,
                   (float)((g_uiPal.textMain >> 8) & 0xFF) / 255.f,
                   (float)((g_uiPal.textMain >> 16) & 0xFF) / 255.f, 1.f);
        ImVec4 win((float)((g_uiPal.bgDark >> 0) & 0xFF) / 255.f,
                   (float)((g_uiPal.bgDark >> 8) & 0xFF) / 255.f,
                   (float)((g_uiPal.bgDark >> 16) & 0xFF) / 255.f, 1.f);
        ImVec4 chd((float)((g_uiPal.bgCard >> 0) & 0xFF) / 255.f,
                   (float)((g_uiPal.bgCard >> 8) & 0xFF) / 255.f,
                   (float)((g_uiPal.bgCard >> 16) & 0xFF) / 255.f, 1.f);
        c[ImGuiCol_Text]           = txt;
        c[ImGuiCol_WindowBg]       = win;
        c[ImGuiCol_ChildBg]        = chd;
        c[ImGuiCol_PopupBg]        = chd;
        c[ImGuiCol_Button]         = acc;
        c[ImGuiCol_ButtonHovered]  = ImVec4(acc.x, acc.y, acc.z, 0.85f);
        c[ImGuiCol_CheckMark]      = acc;
        c[ImGuiCol_SliderGrab]     = acc;
        c[ImGuiCol_Header]         = ImVec4(acc.x, acc.y, acc.z, 0.55f);
        c[ImGuiCol_FrameBgActive]  = ImVec4(acc.x, acc.y, acc.z, 0.35f);
    } else {
        // derive the C_* helper palette from the preset so every panel,
        // tab and control reads one coherent scheme
        auto toU32 = [](const ImVec4& v) -> ImU32 {
            return IM_COL32((int)(v.x * 255.f), (int)(v.y * 255.f),
                            (int)(v.z * 255.f), (int)(v.w * 255.f));
        };
        g_uiPal.textMain  = toU32(t.text);
        g_uiPal.textSec   = toU32(t.textDim);
        g_uiPal.textDim   = toU32(t.textDim);
        g_uiPal.bgDark    = toU32(t.window);
        g_uiPal.bgCard    = toU32(t.child);
        g_uiPal.accent    = toU32(t.accent);
        float lum = t.window.x * 0.299f + t.window.y * 0.587f + t.window.z * 0.114f;
        if (lum > 0.5f) {   // light preset: subtle warm greys
            g_uiPal.bgSidebar    = IM_COL32(242, 239, 233, 255);
            g_uiPal.bgInput      = IM_COL32(251, 250, 247, 255);
            g_uiPal.border       = IM_COL32(227, 224, 217, 255);
            g_uiPal.borderLight  = IM_COL32(239, 237, 231, 255);
        } else {            // dark preset: lighten from the panel tone
            g_uiPal.bgSidebar    = UIPalLighten(g_uiPal.bgDark, 6);
            g_uiPal.bgInput      = UIPalLighten(g_uiPal.bgDark, 12);
            g_uiPal.border       = UIPalLighten(g_uiPal.bgDark, 21);
            g_uiPal.borderLight  = UIPalLighten(g_uiPal.bgDark, 34);
        }
        g_uiPal.bgCardHov    = UIPalLighten(g_uiPal.bgCard, 9);
        g_uiPal.accentBright = UIPalLighten(g_uiPal.accent, 43);
        g_uiPal.accentDim    = UIPalAlpha(g_uiPal.accent, 46);
        g_uiPal.accentSoft   = UIPalAlpha(g_uiPal.accent, 26);
    }
    g_portThemeDirty = false;
}

static inline ImVec4 PortAccent() { return kPortThemes[g_portTheme].accent; }

// v2.126: menu outline colour that reads on both light and dark presets
// (a fixed white outline disappears against the Paper white background).
static inline ImU32 PortOutlineCol() {
    const ImVec4& w = kPortThemes[g_portTheme].window;
    float lum = w.x * 0.299f + w.y * 0.587f + w.z * 0.114f;
    return (lum > 0.5f) ? IM_COL32(214, 211, 204, 235)   // subtle light grey
                        : IM_COL32(255, 255, 255, 235);  // classic white
}

// v8.51: hand-drawn vector icons for the vertical rail (round-31
// order: "vertical tabs + icons"). No icon font - every glyph is a
// few ImDrawList primitives in a 2s x 2s box around the center.
static void PortDrawIcon(ImDrawList* dl, int id, ImVec2 c, float s, ImU32 col) {
    if (!dl) return;
    switch (id) {
    case 0: { // dashboard: 2x2 rounded tiles
        float g = s * 0.18f, q = (s * 2.f - g) * 0.5f;
        dl->AddRectFilled(ImVec2(c.x - s, c.y - s), ImVec2(c.x - s + q, c.y - s + q), col, 3.f);
        dl->AddRectFilled(ImVec2(c.x + s - q, c.y - s), ImVec2(c.x + s, c.y - s + q), col, 3.f);
        dl->AddRectFilled(ImVec2(c.x - s, c.y + s - q), ImVec2(c.x - s + q, c.y + s), col, 3.f);
        dl->AddRectFilled(ImVec2(c.x + s - q, c.y + s - q), ImVec2(c.x + s, c.y + s), col, 3.f);
        break; }
    case 1: { // skins: faceted diamond + sparkle
        dl->AddQuadFilled(ImVec2(c.x - s, c.y), ImVec2(c.x, c.y - s),
                          ImVec2(c.x + s, c.y), ImVec2(c.x, c.y + s), col);
        dl->AddRectFilled(ImVec2(c.x + s * 0.45f, c.y - s * 1.15f),
                          ImVec2(c.x + s * 0.75f, c.y - s * 0.85f), col, 1.f);
        break; }
    case 2: { // unlock: open padlock (shackle + body + keyhole)
        dl->AddBezierCubic(ImVec2(c.x - s * 0.52f, c.y - s * 0.18f),
                           ImVec2(c.x - s * 0.52f, c.y - s * 1.15f),
                           ImVec2(c.x + s * 0.52f, c.y - s * 1.15f),
                           ImVec2(c.x + s * 0.52f, c.y - s * 0.18f), col, 2.f);
        dl->AddRectFilled(ImVec2(c.x - s * 0.78f, c.y - s * 0.18f),
                          ImVec2(c.x + s * 0.78f, c.y + s * 1.02f), col, 3.f);
        dl->AddCircleFilled(ImVec2(c.x, c.y + s * 0.22f), s * 0.17f,
                            IM_COL32(18, 20, 29, 255), 12);
        break; }
    case 3: { // ESP: eye with pupil
        dl->AddBezierCubic(ImVec2(c.x - s, c.y), ImVec2(c.x - s * 0.4f, c.y - s * 0.85f),
                           ImVec2(c.x + s * 0.4f, c.y - s * 0.85f), ImVec2(c.x + s, c.y), col, 2.f);
        dl->AddBezierCubic(ImVec2(c.x - s, c.y), ImVec2(c.x - s * 0.4f, c.y + s * 0.85f),
                           ImVec2(c.x + s * 0.4f, c.y + s * 0.85f), ImVec2(c.x + s, c.y), col, 2.f);
        dl->AddCircleFilled(ImVec2(c.x, c.y), s * 0.30f, col, 12);
        break; }
    case 4: { // aimbot: range circle + ticks + dot
        dl->AddCircle(c, s * 0.82f, col, 28, 2.f);
        dl->AddLine(ImVec2(c.x, c.y - s * 1.15f), ImVec2(c.x, c.y - s * 0.55f), col, 2.f);
        dl->AddLine(ImVec2(c.x, c.y + s * 0.55f), ImVec2(c.x, c.y + s * 1.15f), col, 2.f);
        dl->AddLine(ImVec2(c.x - s * 1.15f, c.y), ImVec2(c.x - s * 0.55f, c.y), col, 2.f);
        dl->AddLine(ImVec2(c.x + s * 0.55f, c.y), ImVec2(c.x + s * 1.15f, c.y), col, 2.f);
        dl->AddCircleFilled(c, s * 0.14f, col, 8);
        break; }
    case 5: { // crosshair: four stems + dot
        float k = s * 0.30f;
        dl->AddLine(ImVec2(c.x - k, c.y), ImVec2(c.x - s, c.y), col, 2.f);
        dl->AddLine(ImVec2(c.x + k, c.y), ImVec2(c.x + s, c.y), col, 2.f);
        dl->AddLine(ImVec2(c.x, c.y - k), ImVec2(c.x, c.y - s), col, 2.f);
        dl->AddLine(ImVec2(c.x, c.y + k), ImVec2(c.x, c.y + s), col, 2.f);
        dl->AddCircleFilled(c, s * 0.12f, col, 8);
        break; }
    default: { // settings: three sliders with staggered knobs
        for (int r = -1; r <= 1; r++)
            dl->AddLine(ImVec2(c.x - s, c.y + r * s * 0.55f),
                        ImVec2(c.x + s, c.y + r * s * 0.55f), col, 2.f);
        dl->AddCircleFilled(ImVec2(c.x - s * 0.35f, c.y - s * 0.55f), s * 0.22f, col, 10);
        dl->AddCircleFilled(ImVec2(c.x + s * 0.30f, c.y), s * 0.22f, col, 10);
        dl->AddCircleFilled(ImVec2(c.x - s * 0.10f, c.y + s * 0.55f), s * 0.22f, col, 10);
        break; }
    }
}

// ---------------------------------------------------------------- state helpers
static bool  GetB(const char* k, bool d) { auto i = sync_bool.find(k);  return i == sync_bool.end()  ? d : i->second; }
static float GetF(const char* k, float d){ auto i = sync_float.find(k); return i == sync_float.end() ? d : i->second; }
static int   GetI(const char* k, int d)  { auto i = sync_int.find(k);   return i == sync_int.end()   ? d : i->second; }

// ---------------------------------------------------------------- widgets
static void PortAccentText(const char* fmt, ...) {
    va_list a; va_start(a, fmt); char b[256]; vsnprintf(b, sizeof(b), fmt, a); va_end(a);
    ImGui::TextColored(PortAccent(), "%s", b);
}
static void PortOkText(const char* fmt, ...) {
    va_list a; va_start(a, fmt); char b[256]; vsnprintf(b, sizeof(b), fmt, a); va_end(a);
    ImGui::TextColored(ImVec4(0.35f,0.83f,0.60f,1), "%s", b);
}
static void PortWarnText(const char* fmt, ...) {
    va_list a; va_start(a, fmt); char b[256]; vsnprintf(b, sizeof(b), fmt, a); va_end(a);
    ImGui::TextColored(PortAccent(), "%s", b);   // v2.124: match UI, not orange
}

// triangle collapser header
#include "fonts_shared.h"
#include "bg_pack.h"
#include "levi_emblem.h"
static bool PortSection(const char* label, bool defaultOpen = true) {
    ImGui::Spacing();
    // v2.122: NO collapsers (user wants to see the BG art) - leaf node,
    // never closes, transparent; bold header + accent hairline.
    char up[64]; int i = 0;
    for (; label[i] && i < 62; i++) {
        char ch = label[i];
        up[i] = (ch >= 'a' && ch <= 'z') ? (char)(ch - 32) : ch;
    }
    up[i] = 0;
    ImGuiTreeNodeFlags f = ImGuiTreeNodeFlags_SpanAvailWidth |
                           ImGuiTreeNodeFlags_Leaf |
                           ImGuiTreeNodeFlags_DefaultOpen;
    if (g_fontBold) ImGui::PushFont(g_fontBold);
    ImGui::PushStyleColor(ImGuiCol_Text, PortAccent());
    ImGui::TreeNodeEx(up, f);
    ImGui::PopStyleColor();
    if (g_fontBold) ImGui::PopFont();
    {
        ImVec2 a = ImGui::GetCursorScreenPos();
        float w = ImGui::GetContentRegionAvail().x;
        ImGui::GetWindowDrawList()->AddLine(
            a, ImVec2(a.x + w, a.y), C_AccentSoft(), 1.f);
        ImGui::Dummy(ImVec2(0, 3));
    }
    ImGui::Spacing();
    return true;
}

// label / value row - the old build drew both at the same x and they collided
static float PortLabelCol() { return 132.f; }
static void PortRowLabel(const char* label) {
    ImGui::AlignTextToFramePadding();
    ImGui::TextDisabled("%s", label);
    ImGui::SameLine(PortLabelCol());
}

// v2.121: outlined row text (white stroke) + hairline row separator.
static void PortTextOut(const char* s, const ImVec2& pos, ImU32 col) {
    ImGui::GetWindowDrawList()->AddText(pos, col, s);
}
static void PortRowSep() {
    ImVec2 a = ImGui::GetCursorScreenPos();
    ImGui::GetWindowDrawList()->AddLine(
        ImVec2(a.x, a.y + 1.f),
        ImVec2(a.x + ImGui::GetContentRegionAvail().x, a.y + 1.f),
        C_Border(), 1.f);
    ImGui::Dummy(ImVec2(0, 5.f));
}
static void PortCheck(const char* label, const char* key, bool dflt, bool& needSync) {
    bool v = GetB(key, dflt);
    std::string id = std::string("##chk_") + key;
    if (ImGui::Checkbox(id.c_str(), &v)) { sync_bool[key] = v; SaveConfig(); needSync = true; }
    ImVec2 p = ImGui::GetItemRectMin();
    PortTextOut(label, ImVec2(p.x + ImGui::GetFrameHeight() + 8.f, p.y + 3.f),
                g_uiPal.textMain);
    PortRowSep();
}

// v5.7: the striker payload code is verbatim from the original SRC and reads
// bHeroSkinHack. Mirror the menu key onto it so both stay in step.
static void PortCheckAlias(const char* label, const char* key, const char* alias,
                           bool dflt, bool& needSync) {
    bool v = GetB(key, dflt);
    // v5.8: keep the alias in step on every frame, not only on the frame the
    // box is clicked. v5.7 wrote it inside the click handler only, so a config
    // that already had bStrikerHack=true was loaded with bHeroSkinHack=false
    // and the payload's original hero block stayed gated off.
    if (GetB(alias, !v) != v) { sync_bool[alias] = v; needSync = true; }
    std::string idA = std::string("##chk_") + key;
    if (ImGui::Checkbox(idA.c_str(), &v)) {
        sync_bool[key] = v;
        sync_bool[alias] = v;
        SaveConfig(); needSync = true;
    }
    ImVec2 pA = ImGui::GetItemRectMin();
    PortTextOut(label, ImVec2(pA.x + ImGui::GetFrameHeight() + 8.f, pA.y + 3.f),
                g_uiPal.textMain);
    PortRowSep();
}

// v7.27: the striker skin is permanently active. Fake checkbox:
// rendered checked and disabled - it can never be unchecked, and the
// flag is pushed true once so every side (config, UDP, payload) agrees.
static void PortCombo(const char* label, const char* key, const char* const* items, int n,
                      int dflt, bool& needSync) {
    int v = GetI(key, dflt);
    if (v < 0 || v >= n) v = dflt;
    ImGui::TextUnformatted(label);
    ImGui::SetNextItemWidth(-1.f);
    if (ImGui::Combo(("##" + std::string(key)).c_str(), &v, items, n)) {
        sync_int[key] = v; SaveConfig(); needSync = true;
    }
}

// ---------------------------------------------------------------- sliders
// v6.2: every slider in the menu gets "-" and "+" buttons that step the value
// by one notch of its own step size. Fine adjustment with the mouse is fiddly
// on a phone; a tap is not. The keyboard arrow keys keep working too.
static float PortSliderStep(float lo, float hi) {
    float span = hi - lo;
    if (span <= 8.f)    return 0.1f;
    if (span <= 40.f)   return 1.f;
    if (span <= 200.f)  return 1.f;
    return 5.f;
}

static void PortStepButton(const char* id, const char* key, float delta,
                           float lo, float hi, bool& needSync) {
    if (!ImGui::Button(id, ImVec2(28.f, 0))) return;
    float v = GetF(key, 0.f) + delta;
    if (v < lo) v = lo;
    if (v > hi) v = hi;
    sync_float[key] = v;
    needSync = true;
}

static void PortSlider(const char* label, const char* key, float lo, float hi, float dflt,
                       const char* fmt, bool& needSync) {
    float v = GetF(key, dflt);
    if (v < lo) v = lo;
    if (v > hi) v = hi;
    ImGui::TextUnformatted(label);
    float step = PortSliderStep(lo, hi);
    ImGui::PushID(key);
    PortStepButton("-", key, -step, lo, hi, needSync);
    ImGui::SameLine(0.f, 6.f);
    ImGui::SetNextItemWidth(ImGui::GetContentRegionAvail().x - 34.f);
    if (ImGui::SliderFloat("##v", &v, lo, hi, fmt)) {
        sync_float[key] = v; needSync = true;
    }
    ImGui::SameLine(0.f, 6.f);
    PortStepButton("+", key, step, lo, hi, needSync);
    ImGui::PopID();
}

// ---------------------------------------------------------------- recents
// v6.6: "put the last equipped on top" means a PINNED BLOCK, not one row that
// gets replaced. Up to six items stay at the top of the list in the order you
// pinned them, and equipping something else only adds to that block - it never
// removes what is already there, so the thing you keep going back to is always
// one tap away.
// Persisted as iRecent_<name>_1..6 so it survives a restart.
#define PORT_RECENT_MAX 6

struct PortRecentList {
    int  ids[PORT_RECENT_MAX] = {0, 0, 0, 0, 0, 0};
    int  n = 0;
    bool loaded = false;
};

static const char* PortRecentKey(const char* listName, int slot, char* buf, size_t n) {
    snprintf(buf, n, "iRecent_%s_%d", listName, slot);
    return buf;
}

static PortRecentList& PortRecent(const char* listName) {
    static std::unordered_map<std::string, PortRecentList> map;
    // v8.42 (Eclipse): a config reload invalidates the cached lists.
    static int recentGeneration = -1;
    if (recentGeneration != g_configGeneration) {
        map.clear();
        recentGeneration = g_configGeneration;
    }
    PortRecentList& r = map[listName];
    if (!r.loaded) {
        r.loaded = true;
        r.n = 0;
        char kb[64];
        for (int i = 1; i <= PORT_RECENT_MAX; i++) {
            int v = GetI(PortRecentKey(listName, i, kb, sizeof(kb)), 0);
            if (v > 0) r.ids[r.n++] = v;
        }
        // older builds only saved the single most recent index
        if (r.n == 0) {
            int v = GetI((std::string("iRecent_") + listName).c_str(), 0);
            if (v > 0) r.ids[r.n++] = v;
        }
    }
    return r;
}

static void PortRecentSave(const char* listName, PortRecentList& r) {
    char kb[64];
    for (int i = 0; i < PORT_RECENT_MAX; i++) {
        int v = (i < r.n) ? r.ids[i] : 0;
        sync_int[PortRecentKey(listName, i + 1, kb, sizeof(kb))] = v;
    }
    sync_int[(std::string("iRecent_") + listName).c_str()] = r.n ? r.ids[0] : 0;
}

static void PortRecentPush(const char* listName, int idx) {
    if (idx <= 0) return;
    PortRecentList& r = PortRecent(listName);
    int out[PORT_RECENT_MAX];
    int n = 0;
    out[n++] = idx;                      // newest first
    for (int i = 0; i < r.n && n < PORT_RECENT_MAX; i++) {
        if (r.ids[i] == idx) continue;   // the one we just pinned
        out[n++] = r.ids[i];             // everything else keeps its place
    }
    for (int i = 0; i < n; i++) r.ids[i] = out[i];
    r.n = n;
    PortRecentSave(listName, r);
}

static std::vector<int> PortRecentOrder(const char* listName, int count) {
    std::vector<int> out;
    PortRecentList& r = PortRecent(listName);
    for (int i = 0; i < r.n; i++) {
        int v = r.ids[i];
        // v8.41: v >= 1000000 is an encoded skin id pick - keep it
        if (v < 1 || (v > count && v < 1000000)) continue;
        bool dup = false;
        for (int x : out) if (x == v) { dup = true; break; }
        if (!dup) out.push_back(v);
    }
    return out;
}

static int PortRecentFirst(const char* listName) {
    PortRecentList& r = PortRecent(listName);
    return r.n ? r.ids[0] : 0;
}

// ---------------------------------------------------------------- search box
// v6.6: ImGui's InputText needs an IME; this overlay never had one, which is
// why tapping "Search" did nothing and no keyboard appeared. The field is now a
// plain button that opens a small keyboard drawn by the menu itself - it works
// in the lobby, in a match, with the game's own IME suppressed.
struct PortKbdState {
    bool  open = false;
    char* buf  = nullptr;
    size_t cap = 0;
};
static PortKbdState g_portKbd;

// v6.8: the first keyboard drew each character over a button whose real ImGui
// label was "k0_1". What you tapped and what you saw were not the same thing,
// which is why it typed nonsense. Now every key IS its character:
// Button("a##k01") shows "a" and keeps a unique ID after "##".
static void PortKbdAppend(char c) {
    if (!g_portKbd.open || !g_portKbd.buf || g_portKbd.cap == 0) return;
    size_t len = strlen(g_portKbd.buf);
    if (len + 1 >= g_portKbd.cap) return;
    g_portKbd.buf[len] = c;
    g_portKbd.buf[len + 1] = 0;
}

static void PortKbdBackspace() {
    if (!g_portKbd.open || !g_portKbd.buf) return;
    size_t len = strlen(g_portKbd.buf);
    if (len) g_portKbd.buf[len - 1] = 0;
}

static void PortSoftKeyboard(const char* id) {
    if (!g_portKbd.open || !g_portKbd.buf) return;
    static const char* rows[] = { "1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm" };
    ImGui::PushID(id);
    for (int r = 0; r < 4; r++) {
        const char* row = rows[r];
        int n = (int)strlen(row);
        float avail = ImGui::GetContentRegionAvail().x;
        float gap = 2.f;
        float w = (avail - gap * (n - 1)) / n;
        for (int i = 0; i < n; i++) {
            char label[16];
            snprintf(label, sizeof(label), "%c##k%02d", row[i], r * 10 + i);
            if (i) ImGui::SameLine(0.f, gap);
            if (ImGui::Button(label, ImVec2(w, 0)))
                PortKbdAppend(row[i]);
        }
    }
    float avail = ImGui::GetContentRegionAvail().x;
    float w3 = (avail - 8.f) / 3.f;
    if (ImGui::Button("Space##spc", ImVec2(w3, 0))) PortKbdAppend(' ');
    ImGui::SameLine(0.f, 4.f);
    if (ImGui::Button("Del##del", ImVec2(w3, 0))) PortKbdBackspace();
    ImGui::SameLine(0.f, 4.f);
    if (ImGui::Button("Done##done", ImVec2(w3, 0))) g_portKbd.open = false;
    ImGui::PopID();
}

static void PortSearchField(const char* id, const char* hint, char* buf, size_t cap) {
    ImGui::PushID(id);
    bool active = (g_portKbd.open && g_portKbd.buf == buf);
    float avail = ImGui::GetContentRegionAvail().x;
    std::string label = buf[0] ? std::string(buf) : std::string(hint);
    if (buf[0]) label += "  |";
    else label += "   ...";
    if (ImGui::Button(label.c_str(), ImVec2(avail - 34.f, 0))) {
        if (active) {
            g_portKbd.open = false;
        } else {
            g_portKbd.open = true;
            g_portKbd.buf = buf;
            g_portKbd.cap = cap;
        }
    }
    if (ImGui::IsItemHovered() && !buf[0])
        ImGui::SetTooltip("%s", hint);
    ImGui::SameLine(0.f, 4.f);
    if (ImGui::Button("C", ImVec2(30.f, 0)) && buf[0]) {
        buf[0] = 0;
    }
    if (active) PortSoftKeyboard(id);
    ImGui::PopID();
}

// duplicates: the client's data holds the same striker/emote name several
// times, which is why the list repeated entries. The FIRST one is kept - the
// rest are dropped - so the row you tap is always the first one that popped up.
static bool PortListUnique(std::set<std::string>& seen, const std::string& name) {
    std::string key = name;
    for (auto& c : key) c = (char)tolower((unsigned char)c);
    return seen.insert(key).second;
}

static std::string PortSkinRowName(std::set<std::string>& seen,
                                   const std::string& name, int index) {
    // v8.42 (Eclipse): duplicate display names get a  [#N] tag
    // instead of being hidden - every row stays clickable.
    std::string key = name;
    for (auto& c : key) c = (char)tolower((unsigned char)c);
    if (seen.insert(key).second) return name;
    char suffix[32];
    snprintf(suffix, sizeof(suffix), "  [#%d]", index);
    std::string unique = name + suffix;
    key = unique;
    for (auto& c : key) c = (char)tolower((unsigned char)c);
    seen.insert(key);
    return unique;
}

// two panes, a vertical accent rule between them
static void PortTwoCol(const char* id, float height, float leftRatio,
                       const std::function<void()>& left,
                       const std::function<void()>& right) {
    float total = ImGui::GetContentRegionAvail().x;
    float gap   = 16.f;
    float lw    = (total - gap) * leftRatio;
    float rw    = total - gap - lw;

    ImGui::BeginChild((std::string("##L") + id).c_str(), ImVec2(lw, height), false,
                      ImGuiWindowFlags_AlwaysVerticalScrollbar);
    left();
    ImGui::EndChild();

    ImGui::SameLine(0.f, 0.f);
    {
        ImVec2 p = ImGui::GetCursorScreenPos();
        float h = height > 0.f ? height : ImGui::GetContentRegionAvail().y;
        ImDrawList* dl = ImGui::GetWindowDrawList();
        dl->AddRectFilled(ImVec2(p.x + gap * 0.5f, p.y + 3.f),
                          ImVec2(p.x + gap * 0.5f + 1.5f, p.y + h - 3.f),
                          ImGui::GetColorU32(PortAccent()), 1.f);
        ImGui::Dummy(ImVec2(gap, 0.f));
    }
    ImGui::SameLine(0.f, 0.f);

    ImGui::BeginChild((std::string("##R") + id).c_str(), ImVec2(rw, height), false,
                      ImGuiWindowFlags_AlwaysVerticalScrollbar);
    right();
    ImGui::EndChild();
}

// v6.1: one full-width column, same look as PortTwoCol's left pane.
static void PortOneCol(const char* id, float height, const std::function<void()>& body) {
    float total = ImGui::GetContentRegionAvail().x;
    ImGui::BeginChild((std::string("##C") + id).c_str(), ImVec2(total, height), false,
                      ImGuiWindowFlags_AlwaysVerticalScrollbar);
    body();
    ImGui::EndChild();
}

// ---------------------------------------------------------------- the shell
// =====================================================================
// rev 18 (vc248) - THEIR dashboard/pickers/ESP menu is REPLACED by the
// imgui+key SRC's UI, themes and key system (user directive: "take UI,
// themes and the key system exactly"). The theme machinery above stays -
// draw.h's notifications and mini-FPS use it. Feature toggles write the
// same sync_* maps their chassis already ships to the payload (UDP 50000).
// =====================================================================
#include <jni.h>
#include <fstream>

#ifndef OBFUSCATE
#define OBFUSCATE(s) (s)   // key.cpp's obfuscator is not in this tree
#endif

// ---- imgui internals (GImGui / GetCurrentWindow for the VKB) ----------
#include "imgui/imgui_internal.h"

// ---- globals key.cpp expects ------------------------------------------
static ImGuiWindow *g_window     = NULL;
static ImGuiWindow *g_vkb_window = NULL;
JavaVM  *g_javaVM    = nullptr;
jobject  g_appContext = nullptr;
jclass   g_cls_URL    = nullptr;
jclass   g_cls_Http   = nullptr;
jclass   g_cls_IS     = nullptr;

//------------------------KEY SYSTEM (imgui+key SRC, verbatim)------------
#include "key.cpp"

//---- sync helpers onto draw.h's config seam ----
static bool  SyncGetB(const char* k, bool d)  { auto it = sync_bool.find(k);  return it != sync_bool.end()  ? it->second : d; }
static void  SyncSetB(const char* k, bool v)  { sync_bool[k]  = v; }
static int   SyncGetI(const char* k, int d)   { auto it = sync_int.find(k);   return it != sync_int.end()   ? it->second : d; }
static void  SyncSetI(const char* k, int v)   { sync_int[k]   = v; }
static float SyncGetF(const char* k, float d) { auto it = sync_float.find(k); return it != sync_float.end() ? it->second : d; }
static void  SyncSetF(const char* k, float v) { sync_float[k] = v; }

static const char *kTriggerNames[] = {"Fire", "ADS", "Both", "Always"};
// IDs 0..4 match core_session_stamp.py::_AIM_BONE_MAP exactly; 5 selects
// the payload's random pool, which is built from those same five mappings.
static const char *kBoneNames[] = {
    "Head (biped Head)", "Neck (biped Neck)", "Spine 1 (biped Spine1)",
    "Spine (biped Spine)", "Pelvis (biped Pelvis)", "Random (mapped bones)"
};
static const char *kPriorityNames[] = {"Closest", "Nearest crosshair", "Lowest health", "Farthest"};

static bool PortFloatChoice(const char* label, const char* key, float dflt,
                            const float* choices, int count, const char* fmt,
                            bool& needSync) {
    const float current = SyncGetF(key, dflt);
    int selected = -1;
    std::vector<std::string> names;
    names.reserve((size_t)count + 1);
    for (int i = 0; i < count; ++i) {
        char text[48];
        snprintf(text, sizeof(text), fmt, choices[i]);
        names.emplace_back(text);
        if (std::fabs(current - choices[i]) < 0.001f) selected = i;
    }
    const bool hasCurrent = selected >= 0;
    if (!hasCurrent) {
        char text[64];
        snprintf(text, sizeof(text), "Current: ");
        size_t prefix = strlen(text);
        snprintf(text + prefix, sizeof(text) - prefix, fmt, current);
        names.emplace_back(text);
        selected = count;
    }
    const char* preview = names[(size_t)selected].c_str();
    ImGui::TextUnformatted(label);
    ImGui::SetNextItemWidth(-1.f);
    bool changed = false;
    if (ImGui::BeginCombo((std::string("##") + key).c_str(), preview)) {
        for (int i = 0; i < (int)names.size(); ++i) {
            const bool isSelected = i == selected;
            if (ImGui::Selectable(names[(size_t)i].c_str(), isSelected) && i < count) {
                SyncSetF(key, choices[i]);
                SaveConfig();
                needSync = changed = true;
            }
            if (isSelected) ImGui::SetItemDefaultFocus();
        }
        ImGui::EndCombo();
    }
    return changed;
}

//---- JNI preload for the key validator (the SRC did this in its init) ----
static void KS_InitJni() {
    if (!jvm || g_cls_URL) return;
    JNIEnv *env = nullptr;
    bool attached = false;
    if (jvm->GetEnv((void **) &env, JNI_VERSION_1_6) != JNI_OK) {
        if (jvm->AttachCurrentThread(&env, nullptr) == JNI_OK) attached = true;
        else return;
    }
    g_javaVM = jvm;
    jclass atCls = env->FindClass("android/app/ActivityThread");
    if (atCls && !env->ExceptionCheck()) {
        jmethodID curAt = env->GetStaticMethodID(atCls, "currentActivityThread", "()Landroid/app/ActivityThread;");
        if (curAt && !env->ExceptionCheck()) {
            jobject atObj = env->CallStaticObjectMethod(atCls, curAt);
            if (atObj && !env->ExceptionCheck()) {
                jmethodID getApp = env->GetMethodID(atCls, "getApplication", "()Landroid/app/Application;");
                if (getApp && !env->ExceptionCheck()) {
                    jobject app = env->CallObjectMethod(atObj, getApp);
                    if (app && !env->ExceptionCheck()) g_appContext = env->NewGlobalRef(app);
                }
            }
        }
        env->ExceptionClear();
    }
    jclass tmp;
    tmp = env->FindClass("java/net/URL");
    if (tmp && !env->ExceptionCheck()) g_cls_URL = (jclass) env->NewGlobalRef(tmp);
    env->ExceptionClear();
    tmp = env->FindClass("java/net/HttpURLConnection");
    if (tmp && !env->ExceptionCheck()) g_cls_Http = (jclass) env->NewGlobalRef(tmp);
    env->ExceptionClear();
    tmp = env->FindClass("java/io/InputStream");
    if (tmp && !env->ExceptionCheck()) g_cls_IS = (jclass) env->NewGlobalRef(tmp);
    env->ExceptionClear();
    if (attached) jvm->DetachCurrentThread();
}

//------------------------STYLE (imgui+key SRC, verbatim)-----------------
void SetWhiteTheme1() {
    ImVec4* c = ImGui::GetStyle().Colors;
    c[ImGuiCol_Text]                   = ImVec4(0.00f, 0.00f, 0.00f, 1.00f);
    c[ImGuiCol_TextDisabled]           = ImVec4(0.60f, 0.60f, 0.60f, 1.00f);
    c[ImGuiCol_WindowBg]               = ImVec4(0.94f, 0.94f, 0.94f, 1.00f);
    c[ImGuiCol_ChildBg]                = ImVec4(0.00f, 0.00f, 0.00f, 0.00f);
    c[ImGuiCol_PopupBg]                = ImVec4(1.00f, 1.00f, 1.00f, 0.98f);
    c[ImGuiCol_Border]                 = ImVec4(0.00f, 0.00f, 0.00f, 0.30f);
    c[ImGuiCol_BorderShadow]           = ImVec4(0.00f, 0.00f, 0.00f, 0.00f);
    c[ImGuiCol_FrameBg]                = ImVec4(1.00f, 1.00f, 1.00f, 1.00f);
    c[ImGuiCol_FrameBgHovered]         = ImVec4(0.26f, 0.59f, 0.98f, 0.40f);
    c[ImGuiCol_FrameBgActive]          = ImVec4(0.26f, 0.59f, 0.98f, 0.67f);
    c[ImGuiCol_TitleBg]                = ImVec4(0.96f, 0.96f, 0.96f, 1.00f);
    c[ImGuiCol_TitleBgActive]          = ImVec4(0.82f, 0.82f, 0.82f, 1.00f);
    c[ImGuiCol_TitleBgCollapsed]       = ImVec4(1.00f, 1.00f, 1.00f, 0.51f);
    c[ImGuiCol_MenuBarBg]              = ImVec4(0.86f, 0.86f, 0.86f, 1.00f);
    c[ImGuiCol_ScrollbarBg]            = ImVec4(0.98f, 0.98f, 0.98f, 0.53f);
    c[ImGuiCol_ScrollbarGrab]          = ImVec4(0.69f, 0.69f, 0.69f, 0.80f);
    c[ImGuiCol_ScrollbarGrabHovered]   = ImVec4(0.49f, 0.49f, 0.49f, 0.80f);
    c[ImGuiCol_ScrollbarGrabActive]    = ImVec4(0.49f, 0.49f, 0.49f, 1.00f);
    c[ImGuiCol_CheckMark]              = ImVec4(0.26f, 0.59f, 0.98f, 1.00f);
    c[ImGuiCol_SliderGrab]             = ImVec4(0.26f, 0.59f, 0.98f, 0.78f);
    c[ImGuiCol_SliderGrabActive]       = ImVec4(0.46f, 0.54f, 0.80f, 0.60f);
    c[ImGuiCol_Button]                 = ImVec4(0.82f, 0.82f, 0.82f, 1.00f);
    c[ImGuiCol_ButtonHovered]          = ImVec4(0.26f, 0.59f, 0.98f, 1.00f);
    c[ImGuiCol_ButtonActive]           = ImVec4(0.06f, 0.53f, 0.98f, 1.00f);
    c[ImGuiCol_Header]                 = ImVec4(0.26f, 0.59f, 0.98f, 0.31f);
    c[ImGuiCol_HeaderHovered]          = ImVec4(0.26f, 0.59f, 0.98f, 0.80f);
    c[ImGuiCol_HeaderActive]           = ImVec4(0.26f, 0.59f, 0.98f, 1.00f);
    c[ImGuiCol_Separator]              = ImVec4(0.39f, 0.39f, 0.39f, 0.62f);
    c[ImGuiCol_SeparatorHovered]       = ImVec4(0.14f, 0.44f, 0.80f, 0.78f);
    c[ImGuiCol_SeparatorActive]        = ImVec4(0.14f, 0.44f, 0.80f, 1.00f);
    c[ImGuiCol_ResizeGrip]             = ImVec4(0.35f, 0.35f, 0.35f, 0.17f);
    c[ImGuiCol_ResizeGripHovered]      = ImVec4(0.26f, 0.59f, 0.98f, 0.67f);
    c[ImGuiCol_ResizeGripActive]       = ImVec4(0.26f, 0.59f, 0.98f, 0.95f);
    c[ImGuiCol_Tab]                    = ImVec4(0.82f, 0.82f, 0.82f, 1.00f);
    c[ImGuiCol_TabHovered]             = c[ImGuiCol_HeaderHovered];
    c[ImGuiCol_TabActive]              = ImVec4(0.26f, 0.59f, 0.98f, 0.60f);
    c[ImGuiCol_TabUnfocused]           = ImVec4(0.80f, 0.80f, 0.80f, 0.80f);
    c[ImGuiCol_TabUnfocusedActive]     = ImVec4(0.90f, 0.90f, 0.90f, 0.40f);
    c[ImGuiCol_PlotLines]              = ImVec4(0.39f, 0.39f, 0.39f, 1.00f);
    c[ImGuiCol_PlotLinesHovered]       = ImVec4(1.00f, 0.43f, 0.35f, 1.00f);
    c[ImGuiCol_PlotHistogram]          = ImVec4(0.90f, 0.70f, 0.00f, 1.00f);
    c[ImGuiCol_PlotHistogramHovered]   = ImVec4(1.00f, 0.45f, 0.00f, 1.00f);
    c[ImGuiCol_TableHeaderBg]          = ImVec4(0.78f, 0.87f, 0.98f, 1.00f);
    c[ImGuiCol_TableBorderStrong]      = ImVec4(0.57f, 0.57f, 0.64f, 1.00f);
    c[ImGuiCol_TableBorderLight]       = ImVec4(0.68f, 0.68f, 0.74f, 1.00f);
    c[ImGuiCol_TableRowBg]             = ImVec4(0.00f, 0.00f, 0.00f, 0.00f);
    c[ImGuiCol_TableRowBgAlt]          = ImVec4(0.30f, 0.30f, 0.30f, 0.09f);
    c[ImGuiCol_TextSelectedBg]         = ImVec4(0.26f, 0.59f, 0.98f, 0.35f);
    c[ImGuiCol_DragDropTarget]         = ImVec4(0.26f, 0.59f, 0.98f, 0.95f);
    c[ImGuiCol_NavHighlight]           = c[ImGuiCol_HeaderHovered];
    c[ImGuiCol_NavWindowingHighlight]  = ImVec4(0.70f, 0.70f, 0.70f, 0.70f);
    c[ImGuiCol_NavWindowingDimBg]      = ImVec4(0.20f, 0.20f, 0.20f, 0.20f);
    c[ImGuiCol_ModalWindowDimBg]       = ImVec4(0.20f, 0.20f, 0.20f, 0.35f);
}

void SetupModernStyle() {
    SetWhiteTheme1();
    ImGuiStyle& s = ImGui::GetStyle();

    // A calm, high-contrast light surface with a single blue accent. Keep
    // sizing deliberately generous for touch without changing any widgets.
    s.WindowRounding    = 10.f;
    s.ChildRounding     = 8.f;
    s.FrameRounding     = 7.f;
    s.GrabRounding      = 7.f;
    s.TabRounding       = 7.f;
    s.PopupRounding     = 8.f;
    s.ScrollbarRounding = 7.f;
    s.WindowPadding     = ImVec2(14.f, 12.f);
    s.FramePadding      = ImVec2(12.f, 8.f);
    s.ItemSpacing       = ImVec2(10.f, 9.f);
    s.ItemInnerSpacing  = ImVec2(8.f, 7.f);
    s.CellPadding       = ImVec2(8.f, 6.f);
    s.WindowBorderSize  = 1.f;
    s.FrameBorderSize   = 0.f;
    s.PopupBorderSize   = 1.f;
    s.TabBorderSize     = 0.f;
    s.WindowTitleAlign  = ImVec2(0.f, 0.5f);
    s.ScrollbarSize     = 16.f;
    s.GrabMinSize       = 20.f;

    ImVec4* c = s.Colors;
    c[ImGuiCol_Text]                 = ImVec4(0.13f, 0.16f, 0.21f, 1.f);
    c[ImGuiCol_TextDisabled]         = ImVec4(0.43f, 0.48f, 0.56f, 1.f);
    c[ImGuiCol_WindowBg]             = ImVec4(0.96f, 0.97f, 0.985f, 0.98f);
    c[ImGuiCol_ChildBg]              = ImVec4(0.99f, 0.992f, 0.998f, 1.f);
    c[ImGuiCol_PopupBg]              = ImVec4(1.f, 1.f, 1.f, 0.99f);
    c[ImGuiCol_Border]               = ImVec4(0.72f, 0.77f, 0.84f, 0.65f);
    c[ImGuiCol_BorderShadow]         = ImVec4(0.f, 0.f, 0.f, 0.f);
    c[ImGuiCol_FrameBg]              = ImVec4(0.91f, 0.93f, 0.96f, 1.f);
    c[ImGuiCol_FrameBgHovered]       = ImVec4(0.83f, 0.89f, 0.96f, 1.f);
    c[ImGuiCol_FrameBgActive]        = ImVec4(0.75f, 0.85f, 0.95f, 1.f);
    c[ImGuiCol_TitleBg]              = ImVec4(0.93f, 0.95f, 0.975f, 1.f);
    c[ImGuiCol_TitleBgActive]        = ImVec4(0.88f, 0.92f, 0.965f, 1.f);
    c[ImGuiCol_TitleBgCollapsed]     = ImVec4(0.93f, 0.95f, 0.975f, 0.75f);
    // The shared text color is dark, so keep button backgrounds light enough
    // for readable labels in normal, hovered and pressed states.
    c[ImGuiCol_Button]               = ImVec4(0.82f, 0.89f, 0.97f, 1.f);
    c[ImGuiCol_ButtonHovered]        = ImVec4(0.74f, 0.84f, 0.95f, 1.f);
    c[ImGuiCol_ButtonActive]         = ImVec4(0.68f, 0.79f, 0.91f, 1.f);
    c[ImGuiCol_Header]               = ImVec4(0.20f, 0.38f, 0.60f, 0.16f);
    c[ImGuiCol_HeaderHovered]        = ImVec4(0.20f, 0.38f, 0.60f, 0.28f);
    c[ImGuiCol_HeaderActive]         = ImVec4(0.20f, 0.38f, 0.60f, 0.40f);
    c[ImGuiCol_CheckMark]            = ImVec4(0.16f, 0.38f, 0.63f, 1.f);
    c[ImGuiCol_SliderGrab]           = ImVec4(0.18f, 0.42f, 0.68f, 0.9f);
    c[ImGuiCol_SliderGrabActive]     = ImVec4(0.12f, 0.32f, 0.55f, 1.f);
    c[ImGuiCol_Tab]                  = ImVec4(0.91f, 0.93f, 0.96f, 1.f);
    c[ImGuiCol_TabHovered]           = ImVec4(0.20f, 0.38f, 0.60f, 0.28f);
    c[ImGuiCol_TabActive]            = ImVec4(0.83f, 0.89f, 0.96f, 1.f);
    c[ImGuiCol_TabUnfocused]         = ImVec4(0.93f, 0.95f, 0.975f, 1.f);
    c[ImGuiCol_TabUnfocusedActive]   = ImVec4(0.88f, 0.92f, 0.965f, 1.f);
    c[ImGuiCol_Separator]            = ImVec4(0.72f, 0.77f, 0.84f, 0.65f);
    c[ImGuiCol_ScrollbarBg]          = ImVec4(0.90f, 0.92f, 0.95f, 0.6f);
    c[ImGuiCol_ScrollbarGrab]        = ImVec4(0.57f, 0.64f, 0.74f, 0.65f);
    c[ImGuiCol_ScrollbarGrabHovered] = ImVec4(0.43f, 0.53f, 0.67f, 0.8f);
    c[ImGuiCol_ScrollbarGrabActive]  = ImVec4(0.30f, 0.43f, 0.60f, 1.f);
}


//------------------------AUTO SAVE / LOAD (imgui+key SRC, verbatim)------
void AutoSave() {
    std::ofstream file("/sdcard/mod_config.txt");
    if (file.is_open()) { file.close(); }
}
void AutoLoad() {
    std::ifstream file("/sdcard/mod_config.txt");
    if (file.is_open()) { file.close(); }
}

// ========== REUSABLE VKB INPUT TEXT FUNCTION ==========
// Use this function for ANY InputText that needs VKB support
// Just call VKB_InputText() instead of ImGui::InputText()
static bool VKB_InputText(const char* label, char* buf, size_t buf_size, ImGuiInputTextFlags flags = 0) {
    // Save current style colors
    ImVec4 oldFrameBg = ImGui::GetStyleColorVec4(ImGuiCol_FrameBg);
    ImVec4 oldFrameBgHovered = ImGui::GetStyleColorVec4(ImGuiCol_FrameBgHovered);
    ImVec4 oldFrameBgActive = ImGui::GetStyleColorVec4(ImGuiCol_FrameBgActive);
    ImVec4 oldText = ImGui::GetStyleColorVec4(ImGuiCol_Text);
    
    // Force white background with black text
    ImGui::PushStyleColor(ImGuiCol_FrameBg, ImVec4(1.0f, 1.0f, 1.0f, 1.0f));
    ImGui::PushStyleColor(ImGuiCol_FrameBgHovered, ImVec4(1.0f, 1.0f, 1.0f, 1.0f));
    ImGui::PushStyleColor(ImGuiCol_FrameBgActive, ImVec4(1.0f, 1.0f, 1.0f, 1.0f));
    ImGui::PushStyleColor(ImGuiCol_Text, ImVec4(0.0f, 0.0f, 0.0f, 1.0f));
    
    // Draw the input text
    bool result = ImGui::InputText(label, buf, buf_size, flags);
    
    // Auto-handle VKB - if this field is activated, set it as VKB target
    if (!s_vkb_open && ImGui::IsItemActivated()) {
        VKB_SetTarget(buf, (int)buf_size);
        s_vkb_open = true;
    }
    
    // Restore colors
    ImGui::PopStyleColor(4);
    
    return result;
}

// Optional: Same for password field
static bool VKB_InputTextPassword(const char* label, char* buf, size_t buf_size) {
    return VKB_InputText(label, buf, buf_size, ImGuiInputTextFlags_Password);
}

// rev 19: native feature X shield status (include/cpp/feature_x_hooks.cpp)
//
// rev 46: every one of these is defined `extern "C"` in feature_x_hooks.cpp, so
// the declarations MUST be C-linkage too.  Without it the caller emits a
// mangled reference (_Z18FeatureXStatusNamesv) while the object exports the
// plain C name, and ld.lld reports
//   undefined symbol: FeatureXStatusNames()
// even though the object is on the link line and defines it.  Only
// FeatureXShieldActive() used to link, because that one is C++ on both sides.
extern "C" {
bool FeatureXShieldActive();
// rev 45: per-hook truth from the shield, not a single boolean.
uint32_t     FeatureXStatusGet();      // bitmask, bit order = "open,openat,opendir,dlopen"
const char*  FeatureXStatusNames();    // "open,openat,opendir,dlopen" or "none"
void         FeatureXSetFlags(int master, int qsec, int move, int antiplug,
                             int acsm, int salog, int callserv);
}   // extern "C"

//======================== PREMIUM MOBILE SHELL ==============================
// A restrained graphite / sea-glass palette is scoped to the active menu so
// the legacy configuration helpers and saved settings remain untouched.
static void PortPushPremiumStyle() {
    ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding, 12.f);
    ImGui::PushStyleVar(ImGuiStyleVar_ChildRounding, 10.f);
    ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding, 7.f);
    ImGui::PushStyleVar(ImGuiStyleVar_PopupRounding, 8.f);
    ImGui::PushStyleVar(ImGuiStyleVar_TabRounding, 8.f);
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(16.f, 14.f));
    ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(11.f, 8.f));
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(9.f, 8.f));
    ImGui::PushStyleVar(ImGuiStyleVar_InnerItemSpacing, ImVec2(7.f, 6.f));
    ImGui::PushStyleColor(ImGuiCol_Text, ImVec4(.91f,.94f,.96f,1.f));
    ImGui::PushStyleColor(ImGuiCol_TextDisabled, ImVec4(.52f,.59f,.65f,1.f));
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(.035f,.047f,.062f,1.f));
    ImGui::PushStyleColor(ImGuiCol_ChildBg, ImVec4(.052f,.068f,.086f,1.f));
    ImGui::PushStyleColor(ImGuiCol_PopupBg, ImVec4(.065f,.082f,.102f,1.f));
    ImGui::PushStyleColor(ImGuiCol_Border, ImVec4(.15f,.20f,.24f,.92f));
    ImGui::PushStyleColor(ImGuiCol_FrameBg, ImVec4(.075f,.096f,.12f,1.f));
    ImGui::PushStyleColor(ImGuiCol_FrameBgHovered, ImVec4(.10f,.18f,.19f,1.f));
    ImGui::PushStyleColor(ImGuiCol_FrameBgActive, ImVec4(.10f,.25f,.25f,1.f));
    ImGui::PushStyleColor(ImGuiCol_TitleBg, ImVec4(.028f,.038f,.052f,1.f));
    ImGui::PushStyleColor(ImGuiCol_TitleBgActive, ImVec4(.045f,.065f,.078f,1.f));
    ImGui::PushStyleColor(ImGuiCol_Button, ImVec4(.075f,.14f,.15f,1.f));
    ImGui::PushStyleColor(ImGuiCol_ButtonHovered, ImVec4(.10f,.24f,.23f,1.f));
    ImGui::PushStyleColor(ImGuiCol_ButtonActive, ImVec4(.12f,.30f,.28f,1.f));
    ImGui::PushStyleColor(ImGuiCol_Header, ImVec4(.08f,.16f,.17f,1.f));
    ImGui::PushStyleColor(ImGuiCol_HeaderHovered, ImVec4(.11f,.23f,.22f,1.f));
    ImGui::PushStyleColor(ImGuiCol_HeaderActive, ImVec4(.13f,.28f,.26f,1.f));
    ImGui::PushStyleColor(ImGuiCol_Tab, ImVec4(.06f,.09f,.11f,1.f));
    ImGui::PushStyleColor(ImGuiCol_TabHovered, ImVec4(.11f,.25f,.24f,1.f));
    ImGui::PushStyleColor(ImGuiCol_TabActive, ImVec4(.09f,.18f,.18f,1.f));
    ImGui::PushStyleColor(ImGuiCol_CheckMark, ImVec4(.32f,.80f,.70f,1.f));
    ImGui::PushStyleColor(ImGuiCol_SliderGrab, ImVec4(.32f,.80f,.70f,1.f));
    ImGui::PushStyleColor(ImGuiCol_ScrollbarBg, ImVec4(.035f,.047f,.062f,1.f));
    ImGui::PushStyleColor(ImGuiCol_ScrollbarGrab, ImVec4(.19f,.29f,.32f,1.f));
    ImGui::PushStyleColor(ImGuiCol_Separator, ImVec4(.16f,.23f,.25f,1.f));
}

static void PortPopPremiumStyle() {
    ImGui::PopStyleColor(25);
    ImGui::PopStyleVar(9);
}

static void PortDrawBrandHeader() {
    const ImVec2 p = ImGui::GetCursorScreenPos();
    const float w = ImGui::GetContentRegionAvail().x;
    const float h = 66.f;
    ImDrawList* dl = ImGui::GetWindowDrawList();
    const ImVec2 q(p.x + w, p.y + h);
    dl->AddRectFilled(p, q, IM_COL32(14, 23, 30, 255), 10.f);
    dl->AddRect(p, q, IM_COL32(38, 58, 64, 255), 10.f, 0, 1.f);
    dl->AddRectFilled(p, ImVec2(p.x + 3.f, q.y), IM_COL32(82, 196, 174, 255), 2.f);
    dl->AddCircleFilled(ImVec2(p.x + 24.f, p.y + 24.f), 5.f, IM_COL32(102, 220, 192, 255));
    dl->AddText(ImVec2(p.x + 39.f, p.y + 12.f), IM_COL32(236, 243, 245, 255), "CONTROL / CENTER");
    const char* subline = w > 390.f ? "LOCAL CONFIGURATION  /  MOBILE CONSOLE" : "MOBILE CONSOLE";
    dl->AddText(ImVec2(p.x + 39.f, p.y + 35.f), IM_COL32(137, 158, 165, 255), subline);
    const char* badge = "MENU";
    const float badgeW = ImGui::CalcTextSize(badge).x + 18.f;
    const ImVec2 bmin(q.x - badgeW - 12.f, p.y + 19.f);
    const ImVec2 bmax(q.x - 12.f, p.y + 43.f);
    dl->AddRectFilled(bmin, bmax, IM_COL32(22, 54, 48, 255), 12.f);
    dl->AddText(ImVec2(bmin.x + 9.f, bmin.y + 5.f), IM_COL32(137, 226, 199, 255), badge);
    ImGui::Dummy(ImVec2(w, h));
}

// Fixed nominal footprint on regular displays; shrink to the safe viewport on
// compact displays. The content region remains scrollable on every screen.
void DrawMenu(ImGuiIO& io) {
    static bool s_init = false;
    if (!s_init) {
        s_init = true;
        SetupModernStyle();
        KS_InitJni();
        KS_LoadSavedKey();
        AutoLoad();          // rev 23: saved config (aimbot/unlocks) loads at boot
    }

    // ── AIM FOV CIRCLE (rev 21, r47) ──────────────────────────────────────
    // fAIM_Fov is in screen pixels (AIMUpdate gates on pixel distance from
    // the crosshair), so the circle IS the gate: centre of the screen,
    // radius = fAIM_Fov.  Drawn even when the menu is hidden, because the
    // whole point is seeing the field while playing.
    //
    // r47: the CENTRE DOT is removed (user request) - the ring stays.  The
    // dot was the small 2.5 px marker at the crosshair; the ring itself is
    // untouched.
    if (SyncGetB("bAIM", false) && SyncGetB("bAIM_ShowFov", false)) {
        ImVec2 ds = io.DisplaySize;
        if (ds.x > 0.0f && ds.y > 0.0f) {
            ImVec2 ctr(ds.x * 0.5f, ds.y * 0.5f);
            float r = SyncGetF("fAIM_Fov", 120.0f);
            if (r < 5.0f) r = 5.0f;
            if (r > ds.x + ds.y) r = ds.x + ds.y;
            ImDrawList *fdl2 = ImGui::GetForegroundDrawList();
            fdl2->AddCircle(ctr, r, IM_COL32(90, 160, 255, 170), 96, 1.5f);
        }
    }

    // ── GLOBAL HIDE (imgui+key SRC, verbatim) ─────────────────────────────
    if (g_imguiHidden) {
        ImGui::GetStyle().Alpha = 0.0f;
        if (io.MouseClicked[0]) { g_imguiHidden = false; ImGui::GetStyle().Alpha = 1.0f; }
        return;
    }
    ImGui::GetStyle().Alpha = 1.0f;

    // KEY SCREEN — shown until the key is authenticated (imgui+key SRC)
    if (!g_keyAuthenticated) {
        KS_DrawScreen();
        if (s_vkb_open) DrawVirtualKeyboard();
        return;
    }

    const ImGuiViewport *vp = ImGui::GetMainViewport();
    float baseX = vp ? vp->WorkPos.x : 0.0f;
    float baseY = vp ? vp->WorkPos.y : 0.0f;
    float workW = vp ? vp->WorkSize.x : io.DisplaySize.x;
    float workH = vp ? vp->WorkSize.y : io.DisplaySize.y;
    const float menuW = ImMax(180.f, ImMin(560.f, workW - 20.f));
    const float menuH = ImMax(180.f, ImMin(580.f, workH - 20.f));
    PortPushPremiumStyle();

    // Center on first use and after viewport changes, but leave the window
    // draggable between resizes (re-centering it every frame breaks dragging).
    static float s_lastWorkW = -1.f, s_lastWorkH = -1.f;
    static float s_lastBaseX = -1.f, s_lastBaseY = -1.f;
    if (s_lastWorkW != workW || s_lastWorkH != workH ||
        s_lastBaseX != baseX || s_lastBaseY != baseY) {
        ImGui::SetNextWindowPos(ImVec2(baseX + (workW - menuW) * 0.5f,
                                       baseY + (workH - menuH) * 0.5f), ImGuiCond_Always);
        s_lastWorkW = workW; s_lastWorkH = workH;
        s_lastBaseX = baseX; s_lastBaseY = baseY;
    }
    ImGui::SetNextWindowSize(ImVec2(menuW, menuH), ImGuiCond_Always);
    ImGui::SetNextWindowBgAlpha(1.0f);

    if (!ImGui::Begin("CONTROL CENTER  /  MOBILE", nullptr, ImGuiWindowFlags_NoResize))
    { ImGui::End(); PortPopPremiumStyle(); return; }
    g_window = ImGui::GetCurrentWindow();

    // ── HIDE BUTTON (title bar, imgui+key SRC, verbatim) ──────────────────
    {
        ImVec2 wp  = ImGui::GetWindowPos();
        float  ww  = ImGui::GetWindowWidth();
        float  tbh = ImGui::GetCurrentWindow()->TitleBarHeight();
        ImVec2 bSz  = ImVec2(52.0f, 22.0f);
        ImVec2 bMin = ImVec2(wp.x + ww - bSz.x - 14.0f, wp.y + (tbh - bSz.y) * 0.5f);
        ImVec2 bMax = ImVec2(bMin.x + bSz.x, bMin.y + bSz.y);
        bool   hov  = ImGui::IsMouseHoveringRect(bMin, bMax, false);
        ImDrawList *fdl = ImGui::GetForegroundDrawList();
        if (hov) fdl->AddRectFilled(bMin, bMax, ImGui::GetColorU32(ImGuiCol_ButtonHovered), 5.0f);
        fdl->AddRect(bMin, bMax,
            hov ? ImGui::GetColorU32(ImGuiCol_ButtonHovered) : ImGui::GetColorU32(ImGuiCol_Border),
            0.0f, 0, 1.2f);
        const char *htxt = "HIDE";
        ImVec2 ts = ImGui::CalcTextSize(htxt);
        fdl->AddText(ImVec2(bMin.x + (bSz.x - ts.x) * 0.5f, bMin.y + (bSz.y - ts.y) * 0.5f - 1.0f),
            ImGui::GetColorU32(ImGuiCol_Text), htxt);
        if (hov && io.MouseReleased[0]) g_imguiHidden = true;
    }

    PortDrawBrandHeader();
    ImGui::Spacing();
    ImGui::BeginChild("##menu_scroll_region", ImVec2(0.f, 0.f), false,
                       ImGuiWindowFlags_AlwaysVerticalScrollbar);
    if (ImGui::BeginTabBar("MainTabBar", ImGuiTabBarFlags_FittingPolicyScroll)) {

        if (ImGui::BeginTabItem("Dashboard")) {
            ImGui::Spacing();
            ImGui::TextUnformatted("Runtime status");
            ImGui::Separator();
            ImGui::Spacing();
            const int hookState = g_pythonHookState.load(std::memory_order_acquire);
            if (hookState == 1) {
                ImGui::TextColored(ImVec4(0.18f, 0.68f, 0.38f, 1.f),
                                   "Python hook installed");
            } else if (hookState < 0) {
                ImGui::TextColored(ImVec4(0.82f, 0.20f, 0.22f, 1.f),
                                   "Python hook unavailable; payload cannot run");
            } else {
                ImGui::TextDisabled("Checking Python hook setup...");
            }
            const int payloadState = g_payloadExecState.load(std::memory_order_acquire);
            if (payloadState == 1) {
                ImGui::TextColored(ImVec4(0.82f, 0.48f, 0.12f, 1.f),
                                   "Payload script: executing");
            } else if (payloadState == 2) {
                ImGui::TextColored(ImVec4(0.18f, 0.68f, 0.38f, 1.f),
                                   "Payload Python entry call returned a result");
            } else if (payloadState < 0) {
                ImGui::TextColored(ImVec4(0.82f, 0.20f, 0.22f, 1.f),
                                   "Payload script: Python returned null (error)");
            } else if (hookState < 0) {
                ImGui::TextDisabled("Payload script: not started (hook unavailable)");
            } else if (hookState == 1) {
                ImGui::TextDisabled("Payload script: waiting for eligible Python call");
            } else {
                ImGui::TextDisabled("Payload script: status not yet known");
            }
            ImGui::Spacing();
            ImGui::TextDisabled("Payload initialization stages: unverified in this UI.");
            ImGui::TextDisabled("A returned Python result is not proof every feature initialized.");
            ImGui::EndTabItem();
        }

        // Keep the existing master switch and saved settings intact.
        if (ImGui::BeginTabItem("Nigga")) {
            ImGui::Spacing();
            bool master = SyncGetB("bFeatureMaster", true);
            if (ImGui::Checkbox("Nigga", &master)) {
                SyncSetB("bFeatureMaster", master);
                SaveConfig();
            }
                FeatureXSetFlags(
                    SyncGetB("bFeatureMaster", true)             ? 1 : 0,
                    SyncGetB("bFeatureQSec", true)         ? 1 : 0,
                    SyncGetB("bFeatureMoveTelemetry", true)? 1 : 0,
                    SyncGetB("bFeatureAntiPlugin", true)   ? 1 : 0,
                    SyncGetB("bFeatureACSM", true)         ? 1 : 0,
                    SyncGetB("bFeatureSALog", true)        ? 1 : 0,
                    SyncGetB("bFeatureCallServer", true)   ? 1 : 0);
            ImGui::EndTabItem();
        }
        // Only the two requested cosmetic unlock families remain.
        if (ImGui::BeginTabItem("Unlocks")) {
            ImGui::Spacing();
            ImGui::TextColored(ImVec4(0.4f, 0.65f, 1.0f, 1.0f), "Weapon Skins");
            ImGui::Separator();
            ImGui::Spacing();
            // rev 21: drives the V2132/V2133 weapon VAULT category - every
            // weapon skin shows owned in the vault and equips (melee model).
            { bool v = SyncGetB("bUnlockWeapons", true);
              if (ImGui::Checkbox("Weapon Skins Unlocker", &v)) {
                  SyncSetB("bUnlockWeapons", v); SyncSetB("bSkinHack", v);
                  SaveConfig(); } }
            ImGui::TextDisabled("every weapon skin unlocks in the vault and equips on any gun");

            ImGui::Spacing();
            ImGui::TextColored(ImVec4(0.4f, 0.65f, 1.0f, 1.0f), "Striker Skins");
            ImGui::Separator();
            ImGui::Spacing();
            // rev 21: drives the striker vault category (V2109 own layer:
            // equip pick -> OWNED record -> max features) + the masters.
            { bool v = SyncGetB("bCosmeticUnlockStriker", true);
              if (ImGui::Checkbox("Unlock Striker Skins", &v)) {
                  SyncSetB("bCosmeticUnlockStriker", v);
                  SyncSetB("bStrikerHack", v); SyncSetB("bHeroSkinHack", v);
                  SyncSetB("bStrikerLobby", v); SyncSetB("bStrikerEmote", v);
                  SyncSetB("bStrikerMatch", v); SaveConfig(); } }
            ImGui::TextDisabled("all striker skins unlock and your equip applies everywhere");

            ImGui::Spacing();
            ImGui::TextColored(ImVec4(0.4f, 0.65f, 1.0f, 1.0f), "Melee Skins");
            ImGui::Separator();
            ImGui::Spacing();
            // v8.30: drives the melee vault category (melee catalog,
            // GetAllMeleeSkinItemList, ApplyMelee equip path).
            { bool v = SyncGetB("bUnlockMelee", true);
              if (ImGui::Checkbox("Melee Unlocker", &v)) {
                  SyncSetB("bUnlockMelee", v); SaveConfig(); } }
            ImGui::TextDisabled("melee skins unlock in the vault and equip with ApplyMelee");

            ImGui::Spacing();
            ImGui::TextColored(ImVec4(0.4f, 0.65f, 1.0f, 1.0f), "Emotes");
            ImGui::Separator();
            ImGui::Spacing();
            // v8.30: emote ownership unlock - the vault/wheel list the
            // whole catalog and accept it as owned.
            { bool v = SyncGetB("bUnlockEmotes", true);
              if (ImGui::Checkbox("Emotes Unlocker", &v)) {
                  SyncSetB("bUnlockEmotes", v); SaveConfig(); } }
            ImGui::TextDisabled("all catalog emotes list as owned in the vault/wheel");

            ImGui::EndTabItem();
        }
        // Aim settings use collapsed groups and choices, not seekbars.
        if (ImGui::BeginTabItem("Aimbot")) {
            bool on = SyncGetB("bAIM", false);
            if (ImGui::Checkbox("Enable Aimbot", &on)) {
                SyncSetB("bAIM", on);
                SaveConfig();
            }
            ImGui::Spacing();
            if (!on) {
                ImGui::TextDisabled("Enable the feature to view its settings.");
            } else {
                bool needSync = false;
                if (ImGui::CollapsingHeader("Target selection", ImGuiTreeNodeFlags_DefaultOpen)) {
                    PortCombo("Trigger", "iAIM_Trigger", kTriggerNames, 4, 2, needSync);
                    PortCombo("Aim bone", "iAIM_TargetBone", kBoneNames, 6, 5, needSync);
                    ImGui::TextDisabled("Sniper mode may use only Head/Neck.");
                    PortCombo("Target priority", "iAIM_Priority", kPriorityNames, 4, 0, needSync);
                }
                if (ImGui::CollapsingHeader("Aim tuning", ImGuiTreeNodeFlags_DefaultOpen)) {
                    static const float snapChoices[] = {0.5f, 1.f, 2.f, 3.f, 4.f, 5.f, 7.5f, 10.f, 15.f, 20.f};
                    static const float fovChoices[] = {10.f, 25.f, 50.f, 75.f, 100.f, 120.f, 150.f, 200.f, 250.f, 300.f, 400.f};
                    static const float distChoices[] = {20.f, 50.f, 100.f, 150.f, 200.f, 300.f, 400.f, 500.f, 600.f};
                    PortFloatChoice("Snap strength", "fAIM_SnapStrength", 3.f,
                                    snapChoices, (int)(sizeof(snapChoices)/sizeof(snapChoices[0])), "%.1f", needSync);
                    PortFloatChoice("FOV radius", "fAIM_Fov", 120.f,
                                    fovChoices, (int)(sizeof(fovChoices)/sizeof(fovChoices[0])), "%.0f", needSync);
                    PortFloatChoice("Maximum distance", "fAIM_MaxDist", 400.f,
                                    distChoices, (int)(sizeof(distChoices)/sizeof(distChoices[0])), "%.0f", needSync);
                    bool v = SyncGetB("bAIM_Prediction", true);
                    if (ImGui::Checkbox("Prediction", &v)) { SyncSetB("bAIM_Prediction", v); SaveConfig(); needSync = true; }
                    v = SyncGetB("bAIM_Hold", false);
                    if (ImGui::Checkbox("Aim only while held", &v)) { SyncSetB("bAIM_Hold", v); SaveConfig(); needSync = true; }
                }
                if (ImGui::CollapsingHeader("Recoil", ImGuiTreeNodeFlags_DefaultOpen)) {
                    bool v = SyncGetB("bAIM_Recoil", false);
                    if (ImGui::Checkbox("Recoil control", &v)) { SyncSetB("bAIM_Recoil", v); SaveConfig(); needSync = true; }
                    if (v) {
                        static const float recoilChoices[] = {0.f, 0.25f, 0.5f, 0.75f, 1.f, 1.25f, 1.5f, 2.f, 3.f, 4.f};
                        PortFloatChoice("Strength", "fAIM_RecoilStrength", 1.f,
                                        recoilChoices, (int)(sizeof(recoilChoices)/sizeof(recoilChoices[0])), "%.2f", needSync);
                    }
                }
                if (ImGui::CollapsingHeader("Filters & display", ImGuiTreeNodeFlags_DefaultOpen)) {
                    struct AimFlag { const char* key; const char* label; bool dflt; };
                    static const AimFlag flags[] = {
                        {"bAIM_ShowFov", "Show FOV ring", false},
                        {"bAIM_CheckVisibility", "Visibility check", false},
                        {"bAIM_IgnoreBots", "Ignore bots", false},
                        {"bAIM_IgnoreKnocked", "Ignore knocked", true},
                        {"bAIM_IgnoreDowned", "Ignore downed", false},
                        {"bAIM_SafeMode", "Safe Mode", true},
                        {"bAIM_AutoTune", "Auto Tune", false}
                    };
                    for (const AimFlag& flag : flags) {
                        bool v = SyncGetB(flag.key, flag.dflt);
                        if (ImGui::Checkbox(flag.label, &v)) {
                            SyncSetB(flag.key, v); SaveConfig(); needSync = true;
                        }
                    }
                }
                (void)needSync;
            }
            ImGui::EndTabItem();
        }

            ImGui::EndTabBar();
    }
    ImGui::EndChild();

    ImGui::End();
    PortPopPremiumStyle();

    // The active Aimbot tab stays inside the main responsive scroll region.

    // VKB last so it renders on top of the menu / login windows
    DrawVirtualKeyboard();

    // rev 23: auto-save the config (aimbot sliders, unlocker toggles, FOV
    // circle...) every ~10 s of menu time so nothing is ever lost.
    {
        static int s_cfg_tick = 0;
        if (++s_cfg_tick >= 600) { s_cfg_tick = 0; AutoSave(); }
    }

    // ship the toggles to the payload (draw.h's UDP 50000 seam)
    sync_with_py();
}
