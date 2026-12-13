#pragma once
// ============================================================================
//  NXUI - TREACKY BS design system (v4)
//  Dark glass shell, pill toggles, inline sliders with value boxes,
//  vector icons drawn from primitives (no font/icon dependency).
//  Every widget is ImGui 1.85-safe: InvisibleButton + ImDrawList only.
// ============================================================================
#include "imgui/imgui.h"
#include "Colors.h"
#include <string>
#include <unordered_map>
#include <cmath>
#include <cstdio>
#include <cstring>

namespace NX {

// ------------------------------------------------------------------ metrics
static constexpr float ROW_H   = 44.f;
static constexpr float ROW_R   = 8.f;   // v4.2: matches the reference card radius
static constexpr float CARD_R  = 8.f;
static constexpr float PAD     = 16.f;
static constexpr float GAP     = 7.f;

inline ImVec2 V2(float x, float y) { return ImVec2(x, y); }

// ------------------------------------------------------------------ colour
inline ImU32 Mix(ImU32 a, ImU32 b, float t) {
    t = t < 0.f ? 0.f : (t > 1.f ? 1.f : t);
    int ar = (int)(a & 0xFF), ag = (int)((a >> 8) & 0xFF), ab = (int)((a >> 16) & 0xFF), aa = (int)((a >> 24) & 0xFF);
    int br = (int)(b & 0xFF), bg = (int)((b >> 8) & 0xFF), bb = (int)((b >> 16) & 0xFF), ba = (int)((b >> 24) & 0xFF);
    return IM_COL32((int)(ar + (br - ar) * t), (int)(ag + (bg - ag) * t),
                    (int)(ab + (bb - ab) * t), (int)(aa + (ba - aa) * t));
}
inline ImU32 WithA(ImU32 c, int alpha) {
    if (alpha < 0) alpha = 0;
    if (alpha > 255) alpha = 255;
    return (c & 0x00FFFFFFu) | ((ImU32)alpha << 24);
}

// ------------------------------------------------------------------ animation
inline std::unordered_map<std::string, float>& _animMap() {
    static std::unordered_map<std::string, float> m;
    return m;
}
inline float Anim(const char* id, float target, float speed = 18.f) {
    float& v = _animMap()[id];
    float dt = ImGui::GetIO().DeltaTime;
    if (!(dt > 0.f) || dt > 0.25f) dt = 1.f / 60.f;
    v += (target - v) * (1.f - expf(-speed * dt));
    if (fabsf(v - target) < 0.0015f) v = target;
    return v;
}

// ------------------------------------------------------------------ text
inline void Txt(ImDrawList* dl, ImVec2 p, ImU32 col, const char* s) {
    dl->AddText(p, col, s);
}
inline void TxtS(ImDrawList* dl, float size, ImVec2 p, ImU32 col, const char* s) {
    dl->AddText(ImGui::GetFont(), size, p, col, s);
}
inline float TxtW(const char* s) { return ImGui::CalcTextSize(s).x; }
inline float TxtH() { return ImGui::GetTextLineHeight(); }

// ------------------------------------------------------------------ icons
// Drawn with primitives so they work with any font / any DPI.
enum IconKind {
    IC_DASH = 0, IC_GUN, IC_EYE, IC_TARGET, IC_CROSS, IC_GEAR, IC_CLOSE, IC_CHEV
};

inline void Icon(ImDrawList* dl, int kind, ImVec2 c, float s, ImU32 col) {
    const float h = s * 0.5f;
    switch (kind) {
    case IC_DASH: {
        float q = h * 0.78f, r = 1.6f;
        dl->AddRectFilled(V2(c.x - q, c.y - q), V2(c.x - q * 0.22f, c.y - q * 0.22f), col, r);
        dl->AddRectFilled(V2(c.x + q * 0.22f, c.y - q), V2(c.x + q, c.y - q * 0.22f), col, r);
        dl->AddRectFilled(V2(c.x - q, c.y + q * 0.22f), V2(c.x - q * 0.22f, c.y + q), col, r);
        dl->AddRectFilled(V2(c.x + q * 0.22f, c.y + q * 0.22f), V2(c.x + q, c.y + q), col, r);
        break; }
    case IC_GUN: {
        dl->AddRectFilled(V2(c.x - h, c.y - h * 0.30f), V2(c.x + h * 0.55f, c.y + h * 0.18f), col, 1.5f);
        dl->AddRectFilled(V2(c.x - h * 0.55f, c.y + h * 0.18f), V2(c.x - h * 0.18f, c.y + h * 0.62f), col, 1.2f);
        dl->AddLine(V2(c.x + h * 0.55f, c.y - h * 0.30f), V2(c.x + h, c.y - h * 0.30f), col, 1.4f);
        break; }
    case IC_EYE: {
        dl->AddCircleFilled(c, h * 0.92f, WithA(col, 38), 20);
        dl->PathClear();
        dl->PathArcTo(c, h, 0.35f, 2.79f, 16);
        dl->PathStroke(col, false, 1.4f);
        dl->AddCircleFilled(c, h * 0.34f, col, 14);
        break; }
    case IC_TARGET: {
        dl->AddCircle(c, h * 0.86f, col, 20, 1.4f);
        dl->AddCircleFilled(c, h * 0.20f, col, 10);
        dl->AddLine(V2(c.x, c.y - h), V2(c.x, c.y - h * 0.52f), col, 1.4f);
        dl->AddLine(V2(c.x, c.y + h * 0.52f), V2(c.x, c.y + h), col, 1.4f);
        dl->AddLine(V2(c.x - h, c.y), V2(c.x - h * 0.52f, c.y), col, 1.4f);
        dl->AddLine(V2(c.x + h * 0.52f, c.y), V2(c.x + h, c.y), col, 1.4f);
        break; }
    case IC_CROSS: {
        float q = h * 0.72f;
        dl->AddLine(V2(c.x - q, c.y - q), V2(c.x + q, c.y + q), col, 1.5f);
        dl->AddLine(V2(c.x - q, c.y + q), V2(c.x + q, c.y - q), col, 1.5f);
        break; }
    case IC_GEAR: {
        dl->AddCircle(c, h * 0.52f, col, 18, 1.5f);
        for (int i = 0; i < 6; i++) {
            float a = (float)i * 3.14159265f / 3.f;
            dl->AddLine(V2(c.x + cosf(a) * h * 0.72f, c.y + sinf(a) * h * 0.72f),
                        V2(c.x + cosf(a) * h * 1.02f, c.y + sinf(a) * h * 1.02f), col, 1.7f);
        }
        break; }
    case IC_CLOSE: {
        float q = h * 0.52f;
        dl->AddLine(V2(c.x - q, c.y - q), V2(c.x + q, c.y + q), col, 1.7f);
        dl->AddLine(V2(c.x - q, c.y + q), V2(c.x + q, c.y - q), col, 1.7f);
        break; }
    case IC_CHEV: {
        dl->AddLine(V2(c.x - h * 0.45f, c.y - h * 0.22f), V2(c.x, c.y + h * 0.30f), col, 1.6f);
        dl->AddLine(V2(c.x + h * 0.45f, c.y - h * 0.22f), V2(c.x, c.y + h * 0.30f), col, 1.6f);
        break; }
    }
}

// ------------------------------------------------------------------ surfaces
inline void Glass(ImDrawList* dl, ImVec2 a, ImVec2 b, float r = CARD_R,
                  ImU32 fill = 0, ImU32 border = 0) {
    if (fill == 0)   fill   = C_BgCard();
    if (border == 0) border = C_Border();
    // soft outer shadow, then the panel, then a 1px border
    dl->AddRectFilled(V2(a.x - 1, a.y - 1), V2(b.x + 1, b.y + 1), WithA(IM_COL32(0, 0, 0, 255), 60), r + 1.f);
    dl->AddRectFilled(a, b, fill, r);
    dl->AddRect(a, b, border, r);
}

// A section caption: small caps, dim, with an accent tick.
// ------------------------------------------------- inset grouped list (iOS)
// One continuous panel per section with hairline dividers, instead of one
// floating card per row. Square corners throughout (v4.1).
inline int& GroupRow() { static int n = 0; return n; }

// Last row drawn, so we can round its bottom corners once the group closes.
struct GroupTail { ImVec2 p; float w, h; bool valid; };
inline GroupTail& Tail() { static GroupTail t{ImVec2(0, 0), 0.f, 0.f, false}; return t; }

// Paint away the square corner of a rect, leaving a rounded edge.
// `cx,cy` is the circle centre, `corner` the rect corner, angles in radians.
inline void CornerCut(ImDrawList* dl, ImVec2 c, float r, float a0, float a1,
                      ImVec2 corner, ImU32 bg) {
    ImVec2 pts[12];
    int n = 0;
    pts[n++] = V2(c.x + cosf(a0) * r, c.y + sinf(a0) * r);
    for (int i = 1; i <= 8; i++) {
        float a = a0 + (a1 - a0) * (float)i / 8.f;
        pts[n++] = V2(c.x + cosf(a) * r, c.y + sinf(a) * r);
    }
    pts[n++] = corner;
    dl->AddConvexPolyFilled(pts, n, bg);
}

inline void RowPanel(ImVec2 p, float w, float h, bool hov) {
    ImDrawList* dl = ImGui::GetWindowDrawList();
    const float sp = ImGui::GetStyle().ItemSpacing.y;
    const bool  first = (GroupRow() == 0);
    float y0 = p.y - (first ? 0.f : sp * 0.5f);
    float y1 = p.y + h + sp * 0.5f;
    const ImU32 card = C_BgCard();

    dl->AddRectFilled(V2(p.x, y0), V2(p.x + w, y1), card, first ? ROW_R : 0.f);
    if (first && ROW_R > 0.f)          // square off the bottom again
        dl->AddRectFilled(V2(p.x, p.y + h), V2(p.x + w, y1), card, 0.f);
    if (hov) dl->AddRectFilled(p, V2(p.x + w, p.y + h), C_BgCardHov(), 0.f);
    if (!first) {
        float dy = p.y - sp * 0.5f;
        dl->AddLine(V2(p.x + PAD, dy), V2(p.x + w - PAD, dy), C_Border(), 1.f);
    }
    Tail() = GroupTail{p, w, h, true};
    GroupRow()++;
}

// Round the bottom of the last row in the group and reset it.
inline void GroupEnd() {
    GroupTail t = Tail();
    if (t.valid && ROW_R > 0.f) {
        ImDrawList* dl = ImGui::GetWindowDrawList();
        const float sp = ImGui::GetStyle().ItemSpacing.y;
        const float y = t.p.y + t.h + sp * 0.5f;
        const ImU32 bg = C_BgDark();
        CornerCut(dl, V2(t.p.x + ROW_R, y - ROW_R), ROW_R, 3.14159f, 4.71239f,
                  V2(t.p.x, y), bg);
        CornerCut(dl, V2(t.p.x + t.w - ROW_R, y - ROW_R), ROW_R, 4.71239f, 6.28318f,
                  V2(t.p.x + t.w, y), bg);
    }
    Tail().valid = false;
    GroupRow() = 0;
}

inline void Section(const char* title) {
    GroupEnd();
    ImGui::Dummy(ImVec2(0, 10));
    ImVec2 p = ImGui::GetCursorScreenPos();
    ImDrawList* dl = ImGui::GetWindowDrawList();
    TxtS(dl, 11.f, V2(p.x + 2.f, p.y), C_TextDim(), title);   // already uppercase at call sites
    ImGui::Dummy(ImVec2(0, 15));
}



// ------------------------------------------------------------------ toggle
inline bool Toggle(const char* id, const char* label, bool* v, float h = ROW_H,
                   const char* hint = nullptr) {
    float w = ImGui::GetContentRegionAvail().x;
    if (w < 60.f) w = 60.f;
    ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::PushID(id);
    ImGui::InvisibleButton("##row", V2(w, h));
    bool hov = ImGui::IsItemHovered();
    bool clicked = ImGui::IsItemClicked();
    ImGui::PopID();
    if (clicked) *v = !*v;

    float t = Anim(id, *v ? 1.f : 0.f);
    ImDrawList* dl = ImGui::GetWindowDrawList();
    RowPanel(p, w, h, hov);

    float ty = p.y + (h - TxtH()) * 0.5f;
    Txt(dl, V2(p.x + PAD, ty), C_TextMain(), label);
    if (hint) TxtS(dl, 10.f, V2(p.x + PAD + TxtW(label) + 10.f, ty + 2.f), C_TextDim(), hint);

    const float sw = 40.f, sh = 22.f;
    ImVec2 s0(p.x + w - PAD - sw, p.y + (h - sh) * 0.5f);
    dl->AddRectFilled(s0, V2(s0.x + sw, s0.y + sh), Mix(C_Track(), C_Accent(), t), sh * 0.5f);
    float kx = s0.x + sh * 0.5f + t * (sw - sh);
    dl->AddCircleFilled(V2(kx, s0.y + sh * 0.5f), sh * 0.5f - 2.5f,
                        Mix(C_KnobOff(), IM_COL32(255, 255, 255, 255), t), 22);
    return clicked;
}

// ------------------------------------------------------------------ slider
inline bool SliderF(const char* id, const char* label, float* v, float lo, float hi,
                    const char* fmt = "%.0f", float h = ROW_H, const char* suffix = nullptr) {
    float w = ImGui::GetContentRegionAvail().x;
    if (w < 80.f) w = 80.f;
    ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::PushID(id);
    ImGui::InvisibleButton("##row", V2(w, h));
    bool active = ImGui::IsItemActive();
    bool hov = ImGui::IsItemHovered();
    ImGui::PopID();

    const float boxW = 58.f;
    float track0 = p.x + PAD;
    float labelW = TxtW(label);
    track0 = p.x + PAD + labelW + 18.f;
    float track1 = p.x + w - PAD - boxW - 14.f;
    if (track1 - track0 < 46.f) { track0 = p.x + PAD; track1 = p.x + w - PAD - boxW - 14.f; }

    bool changed = false;
    if (active && track1 > track0) {
        float t = (ImGui::GetIO().MousePos.x - track0) / (track1 - track0);
        t = t < 0.f ? 0.f : (t > 1.f ? 1.f : t);
        float nv = lo + t * (hi - lo);
        if (fabsf(nv - *v) > (hi - lo) * 0.0004f) { *v = nv; changed = true; }
    }
    float t = (hi - lo) <= 0.f ? 0.f : (*v - lo) / (hi - lo);
    t = t < 0.f ? 0.f : (t > 1.f ? 1.f : t);

    ImDrawList* dl = ImGui::GetWindowDrawList();
    RowPanel(p, w, h, hov);

    float cy = p.y + h * 0.5f;
    Txt(dl, V2(p.x + PAD, cy - TxtH() * 0.5f), C_TextMain(), label);

    float ty = cy - 2.f;
    dl->AddRectFilled(V2(track0, ty), V2(track1, ty + 3.f), C_Track(), 1.5f);
    float kx = track0 + t * (track1 - track0);
    dl->AddRectFilled(V2(track0, ty), V2(kx, ty + 3.f), C_Accent(), 1.5f);
    dl->AddCircleFilled(V2(kx, cy), 6.5f, IM_COL32(255, 255, 255, 255), 20);

    ImVec2 b0(p.x + w - PAD - boxW, cy - 13.f), b1(p.x + w - PAD, cy + 13.f);
    dl->AddRectFilled(b0, b1, C_BgInput(), 5.f);
    char buf[40];
    snprintf(buf, sizeof(buf), fmt, *v);
    if (suffix && suffix[0]) {
        char tmp[48];
        snprintf(tmp, sizeof(tmp), "%s%s", buf, suffix);
        snprintf(buf, sizeof(buf), "%s", tmp);
    }
    float tw = TxtW(buf);
    Txt(dl, V2((b0.x + b1.x - tw) * 0.5f, cy - TxtH() * 0.5f), C_TextMain(), buf);
    return changed;
}

// ------------------------------------------------------------------ combo
inline bool ComboRow(const char* id, const char* label, int* v, const char** items, int n,
                     float h = ROW_H) {
    float w = ImGui::GetContentRegionAvail().x;
    if (w < 80.f) w = 80.f;
    ImVec2 p = ImGui::GetCursorScreenPos();
    bool changed = false;

    ImGui::PushID(id);
    ImGui::InvisibleButton("##row", V2(w, h));
    bool hov = ImGui::IsItemHovered();
    if (ImGui::IsItemClicked()) ImGui::OpenPopup("##items");
    ImGui::PopID();

    ImDrawList* dl = ImGui::GetWindowDrawList();
    RowPanel(p, w, h, hov);
    dl->AddRect(p, V2(p.x + w, p.y + h), C_Border(), ROW_R);

    float cy = p.y + h * 0.5f;
    Txt(dl, V2(p.x + PAD, cy - TxtH() * 0.5f), C_TextMain(), label);

    const char* cur = (v && *v >= 0 && *v < n) ? items[*v] : "-";
    // value chip
    float vw = TxtW(cur) + 26.f;
    ImVec2 c0(p.x + w - PAD - vw, cy - 13.f), c1(p.x + w - PAD, cy + 13.f);
    dl->AddRectFilled(c0, c1, C_BgInput(), 6.f);
    dl->AddRect(c0, c1, C_Border(), 6.f);
    Txt(dl, V2(c0.x + 10.f, cy - TxtH() * 0.5f), C_AccentBright(), cur);
    Icon(dl, IC_CHEV, V2(c1.x - 4.f, cy), 13.f, C_TextDim());

    ImGui::PushID(id);
    if (ImGui::BeginPopup("##items")) {
        ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(6, 6));
        ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, 2));
        for (int i = 0; i < n; i++) {
            bool sel = (v && *v == i);
            if (ImGui::Selectable(items[i], sel, 0, ImVec2(0, 30))) {
                if (v) *v = i;
                changed = true;
            }
        }
        ImGui::PopStyleVar(2);
        ImGui::EndPopup();
    }
    ImGui::PopID();
    return changed;
}

// ------------------------------------------------------------------ buttons
inline bool Button(const char* label, ImVec2 size, bool primary = false, int icon = -1) {
    ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::PushID(label);
    bool pressed = ImGui::InvisibleButton("##btn", size);
    bool hov = ImGui::IsItemHovered();
    ImGui::PopID();

    ImDrawList* dl = ImGui::GetWindowDrawList();
    ImU32 bg = primary ? Mix(C_Accent(), C_AccentBright(), hov ? 1.f : 0.3f)
                       : (hov ? C_GlassHov() : IM_COL32(255, 255, 255, 10));
    dl->AddRectFilled(p, V2(p.x + size.x, p.y + size.y), bg, 6.f);
    if (!primary) dl->AddRect(p, V2(p.x + size.x, p.y + size.y), C_BorderLight(), 6.f);

    float tw = TxtW(label);
    float iconW = (icon >= 0) ? 20.f : 0.f;
    float x = p.x + (size.x - tw - iconW) * 0.5f;
    float cy = p.y + size.y * 0.5f;
    if (icon >= 0) Icon(dl, icon, V2(x + 7.f, cy), 14.f, primary ? IM_COL32(255, 255, 255, 235) : C_TextSec());
    Txt(dl, V2(x + iconW, cy - TxtH() * 0.5f),
        primary ? IM_COL32(255, 255, 255, 255) : C_TextMain(), label);
    return pressed;
}

// ------------------------------------------------------------------ nav item
inline bool NavItem(const char* label, int icon, bool active, float w) {
    const float h = 34.f;
    ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::PushID(label);
    bool pressed = ImGui::InvisibleButton("##nav", V2(w, h));
    bool hov = ImGui::IsItemHovered();
    ImGui::PopID();

    float t = Anim((std::string("nav_") + label).c_str(), active ? 1.f : 0.f);
    ImDrawList* dl = ImGui::GetWindowDrawList();
    if (hov && !active)
        dl->AddRectFilled(p, V2(p.x + w, p.y + h), IM_COL32(255, 255, 255, 12), 6.f);

    ImU32 col = active ? C_Accent() : (hov ? C_TextMain() : C_TextSec());
    Icon(dl, icon, V2(p.x + 14.f, p.y + h * 0.5f), 14.f, col);
    Txt(dl, V2(p.x + 34.f, p.y + (h - TxtH()) * 0.5f), col, label);
    (void)t;
    return pressed;
}

inline void NavLabel(const char* text) {
    ImGui::Dummy(ImVec2(0, 14));
    ImVec2 p = ImGui::GetCursorScreenPos();
    ImDrawList* dl = ImGui::GetWindowDrawList();
    TxtS(dl, 10.f, V2(p.x + 14.f, p.y), C_TextDim(), text);
    ImGui::Dummy(ImVec2(0, 8));
}

// ------------------------------------------------------------------ key/value
inline void KV(const char* k, const char* v, ImU32 vc = 0) {
    if (vc == 0) vc = C_TextMain();
    ImVec2 p = ImGui::GetCursorScreenPos();
    float w = ImGui::GetContentRegionAvail().x;
    ImDrawList* dl = ImGui::GetWindowDrawList();
    const float h = 36.f;
    RowPanel(p, w, h, false);
    Txt(dl, V2(p.x + PAD, p.y + (h - TxtH()) * 0.5f), C_TextSec(), k);
    float vw = TxtW(v);
    Txt(dl, V2(p.x + w - PAD - vw, p.y + (h - TxtH()) * 0.5f), vc, v);
    ImGui::Dummy(V2(w, h + GAP * 0.5f));
}

// ------------------------------------------------------------------ misc
inline void Gap(float px = 10.f) { ImGui::Dummy(ImVec2(0, px)); }

// A large, obvious resize handle (v4.1). ImGui's built-in grip is a few
// pixels and impossible to catch with a thumb, so we draw and drive our own.
inline void ResizeGrip(ImVec2 winPos, ImVec2 winSize, float size = 26.f) {
    ImVec2 a(winPos.x + winSize.x - size, winPos.y + winSize.y - size);
    ImVec2 b(winPos.x + winSize.x, winPos.y + winSize.y);
    ImGui::SetCursorScreenPos(a);
    ImGui::InvisibleButton("##nx_resize", ImVec2(size, size));
    bool active = ImGui::IsItemActive();
    bool hov = ImGui::IsItemHovered();
    if (active) {
        ImVec2 d = ImGui::GetIO().MouseDelta;
        if (d.x != 0.f || d.y != 0.f)
            ImGui::SetWindowSize(ImVec2(winSize.x + d.x, winSize.y + d.y));
    }
    ImDrawList* dl = ImGui::GetWindowDrawList();
    ImU32 c = active ? C_Accent() : (hov ? C_TextSec() : C_BorderLight());
    dl->AddRectFilled(a, b, WithA(C_BgSidebar(), hov || active ? 255 : 0), 0.f);
    for (int i = 0; i < 3; i++) {
        float o = 6.f + i * 5.f;
        dl->AddLine(V2(b.x - size + o, b.y - 4),
                    V2(b.x - 4, b.y - size + o), c, 1.6f);
    }
}

inline void Badge(ImVec2 pos, const char* text, ImU32 col) {
    ImDrawList* dl = ImGui::GetWindowDrawList();
    float tw = TxtW(text);
    ImVec2 a = pos, b = V2(pos.x + tw + 18.f, pos.y + 20.f);
    dl->AddRectFilled(a, b, WithA(col, 34), 5.f);
    dl->AddRect(a, b, WithA(col, 90), 5.f);
    TxtS(dl, 11.f, V2(a.x + 9.f, a.y + 4.f), col, text);
}

inline void StatusDot(ImVec2 c, bool ok, const char* label) {
    ImDrawList* dl = ImGui::GetWindowDrawList();
    ImU32 col = ok ? C_Success() : C_Warning();
    dl->AddCircleFilled(c, 4.f, col, 12);
    dl->AddCircle(c, 7.f, WithA(col, 60), 12, 1.f);
    TxtS(dl, 11.f, V2(c.x + 13.f, c.y - 6.f), C_TextDim(), label);
}

} // namespace NX
