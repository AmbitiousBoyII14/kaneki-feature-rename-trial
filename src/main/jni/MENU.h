#pragma once
#include "AImGui/AImGui.hpp"
#include "imgui/backends/imgui_impl_opengl3.h"
#include <string>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <unordered_map>
#include <ctime>
#include <chrono>
#include "Notify.h"
#include "Language.h"
#include "SkinInfoSync.h"
#include "Colors.h"
#include "NXUI/NXUI.h"

#ifndef TR
#define TR(key) Language::get(key).c_str()
#endif

extern void AddNotification(const char* msg, int r, int g, int b, float dur);

// v8.62: one-shot actions ride a counter, not a toggle - the payload
// only reacts to a CHANGE, so every press does the job again.
static void BumpI(const char* key) {
    sync_int[key] = sync_int.count(key) ? sync_int[key] + 1 : 1;
}

extern float global_anim_time;
extern GLuint g_logo_tex;
extern int Width, Height;
extern std::unordered_map<std::string, bool>  sync_bool;
extern std::unordered_map<std::string, float> sync_float;
extern std::unordered_map<std::string, int>   sync_int;
extern void sync_with_py();
extern void SetDefaultConfig();
extern bool SaveConfig();
extern bool LoadConfig();
extern bool LoadMandarinFontOnDemand();
extern std::atomic<bool> menu_visible;
extern ImVec2 windowPos;
extern int g_lang;
extern bool g_pending_cjk_reload;
extern bool g_cjkLoaded;

#define APP_VERSION "LEVI SPACE v2.121"
#define APP_MAKER   "@TreackyModz"
#define APP_CHANNEL "@TreackyModz"

static int g_themeIdx = 0;

struct WeaponInfo { int id; const char* cat; };
// v8.20: the table now lists EVERY real gun in the game - the two
// runtime ID dumps (R6 BS_IDs + the v8.16 live scan) both say the
// full roster is exactly 50 weapons. 130/127 were phantoms (no such
// equips exist in the game data - their rows rendered raw numbers).
// Dual Blades (97), Scythe (107) and Artifact (141) are real slots
// again: their SKINS still apply through the Dagger equip (33), but
// each gun gets its own visible row per the v8.20 report. G36 (150)
// and Scorpion (148) keep arriving through the C| append below.
static const WeaponInfo WEAPONS[] = {
    {1,"AR"},{40,"AR"},{88,"AR"},{72,"AR"},{91,"AR"},{93,"AR"},{98,"AR"},{101,"AR"},
    {102,"AR"},{114,"AR"},{115,"AR"},{121,"AR"},{146,"AR"},{142,"AR"},
    {77,"SNI"},{103,"SNI"},{71,"SNI"},{122,"SNI"},{83,"SNI"},
    {34,"SHT"},{79,"SHT"},{126,"SHT"},{139,"SHT"},
    {2,"SMG"},{129,"SMG"},{38,"SMG"},{75,"SMG"},{76,"SMG"},{90,"SMG"},
    {110,"SMG"},{140,"SMG"},{144,"SMG"},
    {15,"PST"},{74,"PST"},{100,"PST"},
    {108,TR("lmg")},{82,TR("lmg")},{94,TR("lmg")},{125,TR("lmg")},
    {138,"SMG"},{133,"SNI"},
};
static const int WEAPON_COUNT = sizeof(WEAPONS)/sizeof(WEAPONS[0]);

// v8.16: DYNAMIC weapon list. The payload sends every catalog weapon
// plus its category (W|id|name + C|id|cat on 50002); the static table
// above is the fallback until that lands. G36, Scorpion, new melees
// and every future gun appear without a rebuild.
static const char* WepCatEn(const char* cat) {
    if (!cat) return "AR";
    if (strcmp(cat, TR("lmg")) == 0) return "LMG";
    return cat;
}
struct DynWepEntry { int id; std::string cat; };
static std::vector<DynWepEntry> BuildWeaponList() {
    // v8.17: the STATIC table first, in its original order - that is
    // the layout the user knows and expects. The v8.16 payload-driven
    // rebuild re-guessed every category and put the Spear in AR; the
    // payload's C| categories now only ADD weapons the table lacks
    // (G36 150, Scorpion 148, and future guns) at the end of the
    // list. If the payload has not sent anything yet the list is
    // exactly the pre-catalog one.
    std::vector<DynWepEntry> list;
    for (int i = 0; i < WEAPON_COUNT; i++)
        list.push_back({WEAPONS[i].id,
                        std::string(WepCatEn(WEAPONS[i].cat))});
    std::vector<int> ids = SkinInfoSync::GetWeaponIds();
    for (int id : ids) {
        if (!id) continue;
        bool known = false;
        for (int i = 0; i < WEAPON_COUNT; i++)
            if (WEAPONS[i].id == id) { known = true; break; }
        if (known) continue;
        std::string cat = SkinInfoSync::GetWeaponCat(id);
        if (cat.empty()) cat = "AR";
        list.push_back({id, cat});
    }
    return list;
}
// selWep stays an INDEX into the list; on catalog updates the index
// is remapped so the same weapon stays selected. One state per call
// site (each menu keeps its own selection).
static std::vector<DynWepEntry>& WeaponListDyn(int& selWep, void* caller) {
    struct PerCall { int ver; int lastId;
                     std::vector<DynWepEntry> list; };
    static std::unordered_map<void*, PerCall> st;
    PerCall& pc = st[caller];
    int ver = SkinInfoSync::CatalogVersion();
    if (ver != pc.ver || pc.list.empty()) {
        int keepId = pc.lastId;
        if (keepId <= 0 && selWep >= 0
                && selWep < (int)pc.list.size() && !pc.list.empty())
            keepId = pc.list[selWep].id;
        pc.ver = ver;
        pc.list = BuildWeaponList();
        int ns = 0;
        if (keepId > 0)
            for (size_t i = 0; i < pc.list.size(); i++)
                if (pc.list[i].id == keepId) { ns = (int)i; break; }
        selWep = ns;
    }
    if (selWep < 0 || selWep >= (int)pc.list.size()) selWep = 0;
    if (!pc.list.empty()) pc.lastId = pc.list[selWep].id;
    return pc.list;
}

static std::unordered_map<std::string, float> g_nsAnim;
static inline float NS_Anim(const std::string& key, float target, float speed = 14.f) {
    float dt = ImGui::GetIO().DeltaTime; if (dt <= 0.f) dt = 1.f/60.f;
    auto it = g_nsAnim.find(key);
    if (it == g_nsAnim.end()) { g_nsAnim[key] = target; return target; }
    float cur = it->second;
    float t = 1.f - std::exp(-speed * dt);
    cur = cur + (target - cur) * t;
    if (std::fabs(cur - target) < 0.001f) cur = target;
    it->second = cur; return cur;
}
static inline ImU32 NS_Lerp(ImU32 a, ImU32 b, float t) {
    t = std::clamp(t, 0.f, 1.f);
    int ar=(a>>16)&0xFF, ag=(a>>8)&0xFF, ab=a&0xFF, aa=(a>>24)&0xFF;
    int br=(b>>16)&0xFF, bg=(b>>8)&0xFF, bb=b&0xFF, ba=(b>>24)&0xFF;
    return IM_COL32((int)(ar+(br-ar)*t),(int)(ag+(bg-ag)*t),(int)(ab+(bb-ab)*t),(int)(aa+(ba-aa)*t));
}

static void NS_Panel(ImDrawList* dl, ImVec2 a, ImVec2 b, float rounding = 2.f) {
    (void)rounding;
    dl->AddRectFilled(a, b, C_BgCard(), 2.f);
    dl->AddRect(a, b, C_Border(), 2.f, 0, 1.f);
}

static bool NS_Toggle(const char* id, const char* label, bool* value) {
    ImGui::PushID(id);
    float avail = ImGui::GetContentRegionAvail().x;
    ImVec2 pos = ImGui::GetCursorScreenPos();
    const float h = 34.f;
    ImGui::InvisibleButton("chk", ImVec2(std::max(avail, 34.f), h));
    bool clicked = ImGui::IsItemClicked();
    if (clicked) *value = !*value;
    bool hover = ImGui::IsItemHovered();
    ImDrawList* dl = ImGui::GetWindowDrawList();
    if (dl) {
        ImVec2 boxMin(pos.x + 1.f, pos.y + 5.f);
        ImVec2 boxMax(pos.x + 25.f, pos.y + 29.f);
        dl->AddRectFilled(boxMin, boxMax, *value ? C_Accent() : C_BgInput(), 2.f);
        dl->AddRect(boxMin, boxMax, hover ? C_AccentBright() : C_BorderLight(), 2.f, 0, 1.f);
        if (*value) {
            dl->AddLine(ImVec2(boxMin.x + 4.f, boxMin.y + 12.f),
                        ImVec2(boxMin.x + 9.5f, boxMin.y + 17.5f),
                        IM_COL32(255,255,255,255), 2.6f);
            dl->AddLine(ImVec2(boxMin.x + 9.5f, boxMin.y + 17.5f),
                        ImVec2(boxMin.x + 19.f, boxMin.y + 6.f),
                        IM_COL32(255,255,255,255), 2.6f);
        }
        dl->AddText(ImGui::GetFont(), 16.f, ImVec2(pos.x + 34.f, pos.y + 7.f),
                    hover ? C_TextMain() : C_TextSec(), label);
    }
    ImGui::PopID();
    ImGui::Dummy(ImVec2(0, 4));
    return clicked;
}
static bool NS_Toggle(const char* id, const char* label, std::atomic<bool>* value) {
    bool v = value->load(); bool c = NS_Toggle(id, label, &v); if (c) value->store(v); return c;
}

static bool NS_Slider(const char* id, const char* label, float* value, float minV, float maxV, const char* suffix = "") {
    ImGui::PushID(id);
    float avail = ImGui::GetContentRegionAvail().x;
    float startX = ImGui::GetCursorPosX();
    ImGui::TextColored(ImGui::ColorConvertU32ToFloat4(C_TextSec()), "%s", label);
    char valStr[40];
    snprintf(valStr, sizeof(valStr), "%.1f%s", *value, suffix ? suffix : "");
    float vw = ImGui::CalcTextSize(valStr).x;
    ImGui::SameLine(startX + std::max(0.f, avail - vw));
    ImGui::TextColored(ImGui::ColorConvertU32ToFloat4(C_TextMain()), "%s", valStr);
    ImGui::SetNextItemWidth(avail);
    ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(8, 9));
    ImGui::PushStyleVar(ImGuiStyleVar_GrabMinSize, 28.f);
    bool changed = ImGui::SliderFloat("##s", value, minV, maxV, "");
    ImGui::PopStyleVar(2);
    ImGui::Dummy(ImVec2(0, 6));
    ImGui::PopID();
    return changed;
}

static void NS_Header(const char* title) {
    ImGui::Dummy(ImVec2(0, 5));
    ImGui::SetWindowFontScale(1.28f);
    ImGui::TextColored(ImGui::ColorConvertU32ToFloat4(C_TextMain()), "%s", title);
    ImGui::SetWindowFontScale(1.14f);
    ImGui::Separator();
    ImGui::Dummy(ImVec2(0, 3));
}

static bool NS_Button(const char* id, const char* label, ImVec2 size, bool accent = true) {
    ImGui::PushID(id);
    if (accent) {
        ImGui::PushStyleColor(ImGuiCol_Button, C_Accent());
        ImGui::PushStyleColor(ImGuiCol_ButtonHovered, C_AccentBright());
        ImGui::PushStyleColor(ImGuiCol_ButtonActive, C_Accent());
        ImGui::PushStyleColor(ImGuiCol_Text, IM_COL32(255,255,255,255));
    } else {
        ImGui::PushStyleColor(ImGuiCol_Button, C_BgCard());
        ImGui::PushStyleColor(ImGuiCol_ButtonHovered, C_BgCardHov());
        ImGui::PushStyleColor(ImGuiCol_ButtonActive, C_AccentDim());
        ImGui::PushStyleColor(ImGuiCol_Text, C_TextMain());
    }
    bool clicked = ImGui::Button(label, size);
    ImGui::PopStyleColor(4);
    ImGui::PopID();
    return clicked;
}

static void NS_InfoRow(const char* label, const char* value, ImU32 valueColor = 0) {
    float avail = ImGui::GetContentRegionAvail().x;
    float startX = ImGui::GetCursorPosX();
    ImGui::TextColored(ImGui::ColorConvertU32ToFloat4(C_TextDim()), "%s", label);
    float vw = ImGui::CalcTextSize(value).x;
    ImGui::SameLine(startX + std::max(0.f, avail - vw));
    ImU32 fc = valueColor ? valueColor : C_TextMain();
    ImGui::TextColored(ImGui::ColorConvertU32ToFloat4(fc), "%s", value);
    ImGui::Dummy(ImVec2(0, 2));
}

static bool NS_ComboRow(const char* id, const char* label, int* value, const char** items, int itemCount) {
    ImGui::PushID(id);
    float avail = ImGui::GetContentRegionAvail().x;
    ImGui::TextColored(ImGui::ColorConvertU32ToFloat4(C_TextSec()), "%s", label);
    ImGui::SetNextItemWidth(avail);
    ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(8, 8));
    bool changed = ImGui::Combo("##combo", value, items, itemCount);
    ImGui::PopStyleVar();
    ImGui::Dummy(ImVec2(0, 6));
    ImGui::PopID();
    return changed;
}

static std::string GetSkinNameWithLoading(int wid, int skinIdx) {
    char nameBuf[128];
    if (SkinInfoSync::GetSkinName(wid, skinIdx, nameBuf, sizeof(nameBuf))) return std::string(nameBuf);
    if (SkinInfoSync::IsWeaponDataReady()) {
        char fallback[48];
        snprintf(fallback, sizeof(fallback), "Skin %d", skinIdx);
        return std::string(fallback);
    }
    return TR("loading_dots");
}
static std::string GetWeaponNameWithLoading(int wid) {
    char nameBuf[128];
    if (SkinInfoSync::GetWeaponName(wid, nameBuf, sizeof(nameBuf))) return std::string(nameBuf);
    if (SkinInfoSync::IsWeaponDataReady()) {
        char fallback[48];
        snprintf(fallback, sizeof(fallback), "Weapon %d", wid);
        return std::string(fallback);
    }
    return TR("loading_dots");
}
static std::string ToLowerAscii(std::string v) {
    for (char& c : v) if (c >= 'A' && c <= 'Z') c = char(c - 'A' + 'a');
    return v;
}

static bool NS_SkinList(const char* id, int* cur, int max, float w, int wid,
                        int applied = -1, const char* filter = "", bool* doubleClicked = nullptr) {
    if (max<=0) return false;
    if (*cur<0) *cur=0; if (*cur>max) *cur=max;
    if (doubleClicked) *doubleClicked = false;
    bool changed=false;
    const float rowH = 44.f, gap = 2.f;
    const float listH = 240.f;

    static int cacheWid = -1;
    static int cacheMax = -1;
    static std::string cacheFilter;
    static std::vector<int> filtered;
    std::string filterText = filter ? filter : "";
    if (cacheWid != wid || cacheMax != max || cacheFilter != filterText) {
        cacheWid = wid; cacheMax = max; cacheFilter = filterText;
        filtered.clear();
        std::string needle = ToLowerAscii(filterText);
        for (int idx = 1; idx <= max; idx++) {
            if (needle.empty()) { filtered.push_back(idx); continue; }
            std::string hay = ToLowerAscii(GetSkinNameWithLoading(wid, idx));
            if (hay.find(needle) != std::string::npos || std::to_string(idx) == needle)
                filtered.push_back(idx);
        }
    }

    ImGui::PushStyleVar(ImGuiStyleVar_ScrollbarSize, 16.f);
    ImGui::PushStyleVar(ImGuiStyleVar_ScrollbarRounding, 0.f);
    ImGui::BeginChild(id, ImVec2(w, listH), false, ImGuiWindowFlags_AlwaysVerticalScrollbar);
    ImDrawList* gdl = ImGui::GetWindowDrawList();
    ImGuiListClipper clipper;
    clipper.Begin((int)filtered.size(), rowH + gap);
    while (clipper.Step()) {
        for (int row = clipper.DisplayStart; row < clipper.DisplayEnd; row++) {
            int sidx = filtered[row];
            std::string skinName = GetSkinNameWithLoading(wid, sidx);
            bool preview = (*cur == sidx);
            bool isApplied = (applied == sidx);
            ImVec2 p = ImGui::GetCursorScreenPos();
            bool hov = ImGui::IsMouseHoveringRect(p, ImVec2(p.x+w, p.y+rowH));
            if (gdl) {
                ImU32 bg = preview ? NX::WithA(C_Accent(), 40) : hov ? C_BgCardHov() : C_BgCard();
                gdl->AddRectFilled(p, ImVec2(p.x+w, p.y+rowH), bg, 0.f);
                if (preview) gdl->AddRectFilled(ImVec2(p.x, p.y), ImVec2(p.x+2, p.y+rowH), C_Accent(), 0.f);
                if (isApplied) gdl->AddRectFilled(ImVec2(p.x+2, p.y), ImVec2(p.x+4, p.y+rowH), C_Success(), 0.f);
                float th = ImGui::GetTextLineHeight();
                float maxTextW = w - 58.f;
                std::string disp = skinName;
                ImVec2 tsize = ImGui::CalcTextSize(disp.c_str());
                while (tsize.x > maxTextW && disp.size() > 1) { disp.pop_back(); tsize = ImGui::CalcTextSize((disp+"...").c_str()); }
                if (disp.size() < skinName.size()) disp += "...";
                ImU32 tc = preview ? C_Accent() : (hov ? C_TextMain() : C_TextSec());
                if (skinName == TR("loading_dots")) tc = C_TextDim();
                gdl->AddText(ImGui::GetFont(), 15.f, ImVec2(p.x+12, p.y+(rowH-th)*0.5f), tc, disp.c_str());
                if (isApplied) {
                    const char* eq = "EQ";
                    float ew = ImGui::CalcTextSize(eq).x;
                    gdl->AddText(ImGui::GetFont(), 12.f, ImVec2(p.x+w-ew-10, p.y+(rowH-th)*0.5f),
                                 C_Success(), eq);
                }
            }
            ImGui::PushID(sidx + 90000);
            ImGui::InvisibleButton("skrow", ImVec2(w, rowH));
            if (ImGui::IsItemClicked()) { *cur = sidx; changed = true; }
            if (ImGui::IsItemHovered() && ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) {
                *cur = sidx; changed = true;
                if (doubleClicked) *doubleClicked = true;
            }
            ImGui::PopID();
            ImGui::Dummy(ImVec2(0, gap));
        }
    }
    clipper.End();
    ImGui::EndChild();
    ImGui::PopStyleVar(2);
    return changed;
}

static void NS_WeaponSkinSection(int selWep, float w, bool& needSync) {
    std::vector<DynWepEntry>& WL16 =
        WeaponListDyn(selWep, (void*)NS_WeaponSkinSection);
    if (WL16.empty() || selWep<0 || selWep>=(int)WL16.size()) return;
    if (!g_cjkLoaded) g_pending_cjk_reload = true;
    int wid = WL16[selWep].id; if (wid==0) wid = selWep+1;
    std::string weaponName = GetWeaponNameWithLoading(wid);
    int maxS = SkinInfoSync::GetSkinCount(wid);
    char key[32]; snprintf(key,sizeof(key),"iSkin_%d",wid);
    if (!sync_int.count(key)) sync_int[key]=0;
    // v8.43: the stored pick is the skin's ITEM ID (the v8.41 id
    // protocol, finally in the CLASSIC tab too - it was still sending
    // the raw list position, which the payload's id translation
    // rightly ignores, so classic-tab equips did nothing since v8.41).
    int applied = std::clamp(
        SkinInfoSync::SkinIdxFromEncoded841(wid, sync_int[key]), 0, maxS);

    static std::unordered_map<int,int> previewByWid;
    static int previewGeneration = -1;
    if (previewGeneration != g_configGeneration) {
        previewByWid.clear(); previewGeneration = g_configGeneration;
    }
    static int lastWid = -1;
    static char searchBuf[64] = {};
    if (!previewByWid.count(wid)) previewByWid[wid] = applied;
    int& preview = previewByWid[wid];
    preview = std::clamp(preview, 0, maxS);
    if (lastWid != wid) { lastWid = wid; searchBuf[0] = '\0'; }

    ImDrawList* sdl = ImGui::GetWindowDrawList();
    {
        ImVec2 hp = ImGui::GetCursorScreenPos();
        NS_Panel(sdl, hp, ImVec2(hp.x+w, hp.y+74));
        bool isLoading = (weaponName == TR("loading_dots"));
        sdl->AddText(ImGui::GetFont(), 16.f, ImVec2(hp.x+10, hp.y+7), isLoading ? C_TextDim() : C_TextMain(), weaponName.c_str());
        std::string appliedName = applied > 0 ? GetSkinNameWithLoading(wid, applied) : std::string(TR("default_skin"));
        std::string previewName = preview > 0 ? GetSkinNameWithLoading(wid, preview) : std::string(TR("default_skin"));
        char line1[192]; snprintf(line1, sizeof(line1), "%s: %s", TR("equipped_label"), appliedName.c_str());
        char line2[192]; snprintf(line2, sizeof(line2), "%s: %s", TR("preview_label"), previewName.c_str());
        sdl->AddText(ImGui::GetFont(), 12.f, ImVec2(hp.x+10, hp.y+29), C_Success(), line1);
        sdl->AddText(ImGui::GetFont(), 12.f, ImVec2(hp.x+10, hp.y+48), preview == applied ? C_TextDim() : C_Accent(), line2);
        // v8.17 UI: total-skins chip, top-right of the header.
        {
            char chip[48]; snprintf(chip,sizeof(chip),"%d %s", maxS, TR("skins_label"));
            ImVec2 cs = ImGui::CalcTextSize(chip);
            sdl->AddText(ImGui::GetFont(), 12.f,
                ImVec2(hp.x+w-cs.x-10, hp.y+7), C_TextDim(), chip);
        }
        ImGui::Dummy(ImVec2(0, 82));
    }

    ImGui::SetNextItemWidth(w);
    ImGui::InputTextWithHint("##skin_search", TR("search"), searchBuf, sizeof(searchBuf));
    ImGui::Dummy(ImVec2(0, 4));

    auto equipPreview = [&](int value, const char* notice) {
        preview = std::clamp(value, 0, maxS);
        long long sid843 = SkinInfoSync::GetSkinId(wid, preview);
        int enc843 = SkinInfoSync::PickEncode841(sid843, preview);
        sync_int[key] = enc843;
        // v8.43 (Eclipse): tag which melee row the pick came from -
        // the merged rows (97/107/141) apply through the Dagger (33).
        if (wid == 33 || wid == 97 || wid == 107 || wid == 141)
            sync_int["iSkinMeleeSource"] = wid;
        sync_bool["bSkinHack"] = true;
        sync_int["iSkinEquipNonce"] = sync_int["iSkinEquipNonce"] + 1;
        needSync = true;
        SaveConfig();
        applied = preview;
        std::string skinName = preview > 0 ? GetSkinNameWithLoading(wid, preview) : std::string(TR("default_skin"));
        char msg[192]; snprintf(msg, sizeof(msg), "%s: %s", notice, skinName.c_str());
        AddNotification(msg, 82, 190, 90, 1.8f);
    };

    float bw1 = (w - 16.f) * 0.44f;
    float bw2 = (w - 16.f) * 0.28f;
    if (NS_Button("equip_skin", TR("equip_btn"), ImVec2(bw1, 42), true)) equipPreview(preview, TR("equip_btn"));
    ImGui::SameLine(0, 8);
    if (NS_Button("random_skin", TR("random_bone"), ImVec2(bw2, 42), false) && maxS > 0) {
        int rnd = 1 + (int)(ImGui::GetTime() * 1000.0) % maxS;
        equipPreview(rnd, TR("equip_btn"));
    }
    ImGui::SameLine(0, 8);
    if (NS_Button("def_skin", TR("default_reset_icon"), ImVec2(bw2, 42), false)) equipPreview(0, TR("equip_btn"));
    ImGui::Dummy(ImVec2(0, 6));

    if (maxS > 0) {
        bool doubleClicked = false;
        NS_SkinList("wg", &preview, maxS, w, wid, applied, searchBuf, &doubleClicked);
        if (doubleClicked) equipPreview(preview, TR("equip_btn"));
    } else {
        ImVec2 p = ImGui::GetCursorScreenPos();
        NS_Panel(sdl, p, ImVec2(p.x+w, p.y+42));
        sdl->AddText(ImGui::GetFont(), 13.f, ImVec2(p.x+10, p.y+12), C_TextDim(), TR("no_skins_for_weapon"));
        ImGui::Dummy(ImVec2(0, 50));
    }
}

static void NS_WeaponList(int activeCat, int& selWep, float w) {
    // v8.16: matching uses the ENGLISH codes (the localized TR("lmg")
    // never matches the payload's "LMG")
    const char* cm[]={"AR","SMG","SNI","SHT","PST","MEL","LMG"};
    const char* cat=cm[activeCat];
    std::vector<DynWepEntry>& WL16 =
        WeaponListDyn(selWep, (void*)NS_WeaponList);
    ImGui::BeginChild("weapon_list", ImVec2(w, 340), false);
    ImDrawList* dl = ImGui::GetWindowDrawList();
    for (int i=0;i<(int)WL16.size();i++) {
        if (WL16[i].cat!=cat) continue;
        bool sel=(selWep==i);
        ImVec2 p=ImGui::GetCursorScreenPos();
        float aw=ImGui::GetContentRegionAvail().x;
        float rowH = 48.f;
        if (dl) {
            bool hov=ImGui::IsMouseHoveringRect(p,ImVec2(p.x+aw,p.y+rowH));
            ImU32 bg = sel ? NX::WithA(C_Accent(), 40) : (hov ? C_BgCardHov() : C_BgCard());
            dl->AddRectFilled(p, ImVec2(p.x+aw,p.y+rowH), bg, 0.f);
            if (sel) dl->AddRectFilled(ImVec2(p.x,p.y),ImVec2(p.x+2,p.y+rowH), C_Accent(), 0.f);
            std::string weaponName = GetWeaponNameWithLoading(WL16[i].id);
            dl->AddText(ImGui::GetFont(), 15.f, ImVec2(p.x+12, p.y+(rowH-ImGui::GetTextLineHeight())*0.5f),
                sel ? C_Accent() : (hov ? C_TextMain() : C_TextSec()), weaponName.c_str());
            // v8.17 UI: skin count badge on the right of each row.
            int skinN = SkinInfoSync::GetSkinCount(WL16[i].id);
            if (skinN > 0) {
                char badge[24]; snprintf(badge,sizeof(badge),"x%d",skinN);
                ImVec2 bs = ImGui::CalcTextSize(badge);
                dl->AddText(ImGui::GetFont(), 13.f,
                    ImVec2(p.x+aw-bs.x-12, p.y+(rowH-bs.y)*0.5f),
                    sel ? NX::WithA(C_Accent(),150) : C_TextDim(), badge);
            }
        }
        ImGui::PushID(i); ImGui::InvisibleButton("w",ImVec2(aw,rowH));
        if (ImGui::IsItemClicked()) selWep=i;
        ImGui::PopID(); ImGui::Dummy(ImVec2(0,2));
    }
    ImGui::EndChild();
}

static void NS_WeaponCategories(int& activeCat, int& selWep) {
    const char* cats[]={"AR","SMG",TR("sniper"),TR("shotgun"),TR("pistol"),TR("melee"),TR("lmg")};
    // v8.17 UI: each tab shows how many weapons it holds.
    static const char* catEn[]={"AR","SMG","SNI","SHT","PST","MEL","LMG"};
    std::vector<DynWepEntry>& WLtab =
        WeaponListDyn(selWep, (void*)NS_WeaponCategories);
    int catN[7]={0,0,0,0,0,0,0};
    for (size_t w=0;w<WLtab.size();w++)
        for (int c=0;c<7;c++)
            if (WLtab[w].cat==catEn[c]) { catN[c]++; break; }
    float av=ImGui::GetContentRegionAvail().x;
    float bw=(av-(6*4.f))/7.f; if (bw<45) bw=45;
    for (int i=0;i<7;i++) {
        if (i>0) ImGui::SameLine(0,4);
        bool act=(activeCat==i);
        // v8.17 UI: compact code + live count per tab (the localized
        // names did not fit once the count landed)
        char lbl[48]; snprintf(lbl,sizeof(lbl),"%s %d",catEn[i],catN[i]);
        ImGui::PushStyleColor(ImGuiCol_Button, act ? NX::WithA(C_Accent(), 34) : C_BgCard());
        ImGui::PushStyleColor(ImGuiCol_ButtonHovered, act ? NX::WithA(C_Accent(), 52) : C_BgCardHov());
        ImGui::PushStyleColor(ImGuiCol_Text, act ? C_Accent() : C_TextSec());
        ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding, 6.f);
        ImGui::PushID(i);
        if (ImGui::Button(lbl, ImVec2(bw,32)) && catN[i] > 0) {
            activeCat=i;
            static const char* tcEn[]={"AR","SMG","SNI","SHT","PST","MEL","LMG"};
            const char* tc=tcEn[i];
            std::vector<DynWepEntry>& WLc =
                WeaponListDyn(selWep, (void*)NS_WeaponCategories);
            for (int w=0;w<(int)WLc.size();w++)
                if (WLc[w].cat==tc){selWep=w;break;}
        }
        ImGui::PopID(); ImGui::PopStyleVar(); ImGui::PopStyleColor(3);
    }
}

// ============================================================================
//  v4 UI  -  full rebuild of DrawMenu
//  Layout: dark glass shell -> left rail (brand / grouped nav / status)
//          -> header (title, subtitle, actions) -> body (card grid, 2 columns)
//  All state variables and sync_* writes from the previous menu are kept.
// ============================================================================
void DrawMenuLegacyVNX(ImGuiIO& io) {
    static bool autoDone = false;
    if (!autoDone) { autoDone = true; Language::loadLanguage(); }

    ImGui::SetNextWindowSize(ImVec2(1080, 700), ImGuiCond_FirstUseEver);
    ImGui::SetNextWindowSizeConstraints(ImVec2(880, 560), ImVec2(1800, 1200));

    ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding,        0.f);
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding,         ImVec2(0, 0));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowBorderSize,      0.f);
    ImGui::PushStyleVar(ImGuiStyleVar_ChildRounding,         0.f);
    ImGui::PushStyleVar(ImGuiStyleVar_ChildBorderSize,       0.f);
    ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding,         0.f);
    ImGui::PushStyleVar(ImGuiStyleVar_FramePadding,          ImVec2(10, 8));
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing,           ImVec2(0, NX::GAP));
    ImGui::PushStyleVar(ImGuiStyleVar_GrabMinSize,           40.f);
    ImGui::PushStyleVar(ImGuiStyleVar_ScrollbarSize,         14.f);
    ImGui::PushStyleVar(ImGuiStyleVar_ScrollbarRounding,     7.f);
    ImGui::PushStyleVar(ImGuiStyleVar_PopupRounding,         0.f);
    ImGui::PushStyleVar(ImGuiStyleVar_PopupBorderSize,       1.f);

    ImGui::PushStyleColor(ImGuiCol_WindowBg,        C_BgDark());
    ImGui::PushStyleColor(ImGuiCol_ChildBg,         ImVec4(0, 0, 0, 0));
    ImGui::PushStyleColor(ImGuiCol_Border,          C_Border());
    ImGui::PushStyleColor(ImGuiCol_Text,            CV_TextMain());
    ImGui::PushStyleColor(ImGuiCol_TextDisabled,    CV_TextDim());
    ImGui::PushStyleColor(ImGuiCol_FrameBg,         C_BgInput());
    ImGui::PushStyleColor(ImGuiCol_FrameBgHovered,  C_BgCardHov());
    ImGui::PushStyleColor(ImGuiCol_FrameBgActive,   C_BgCardHov());
    ImGui::PushStyleColor(ImGuiCol_Button,          C_BgCard());
    ImGui::PushStyleColor(ImGuiCol_ButtonHovered,   C_BgCardHov());
    ImGui::PushStyleColor(ImGuiCol_ButtonActive,    C_Accent());
    ImGui::PushStyleColor(ImGuiCol_Header,          NX::WithA(C_Accent(), 46));
    ImGui::PushStyleColor(ImGuiCol_HeaderHovered,   NX::WithA(C_Accent(), 70));
    ImGui::PushStyleColor(ImGuiCol_HeaderActive,    C_Accent());
    ImGui::PushStyleColor(ImGuiCol_Separator,       C_Border());
    ImGui::PushStyleColor(ImGuiCol_ScrollbarBg,     ImVec4(0, 0, 0, 0));
    ImGui::PushStyleColor(ImGuiCol_ScrollbarGrab,   NX::WithA(C_TextDim(), 190));
    ImGui::PushStyleColor(ImGuiCol_ScrollbarGrabHovered, C_TextSec());
    ImGui::PushStyleColor(ImGuiCol_PopupBg,         C_BgSidebar());
    ImGui::PushStyleColor(ImGuiCol_CheckMark,       C_Accent());

    bool open = true;
    ImGui::Begin("##nx_shell", &open,
                 ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoScrollbar |
                 ImGuiWindowFlags_NoScrollWithMouse | ImGuiWindowFlags_NoCollapse);
    if (!open) menu_visible = false;

    ImDrawList* wdl = ImGui::GetWindowDrawList();
    const ImVec2 wp = ImGui::GetWindowPos();
    const ImVec2 ws = ImGui::GetWindowSize();
    const float RAIL_W = 228.f;

    // shell: 1px border + accent hairline along the top
    wdl->AddRect(wp, NX::V2(wp.x + ws.x, wp.y + ws.y), C_Border(), 0.f);
    wdl->AddRectFilled(NX::V2(wp.x + 18, wp.y + 1), NX::V2(wp.x + ws.x - 18, wp.y + 2),
                       NX::WithA(C_Accent(), 110), 1.f);

    bool needSync = false;
    static int activeTab = 0;
    if (activeTab < 0 || activeTab > 7) activeTab = 0;

    // ==================================================================
    //  LEFT RAIL
    // ==================================================================
    ImGui::PushStyleColor(ImGuiCol_ChildBg, C_BgSidebar());
    ImGui::SetCursorPos(ImVec2(0, 0));
    ImGui::BeginChild("##rail", NX::V2(RAIL_W, ws.y), false, ImGuiWindowFlags_NoScrollbar);
    {
        ImDrawList* rdl = ImGui::GetWindowDrawList();
        ImGui::SetCursorPos(NX::V2(20, 26));
        ImVec2 lp = ImGui::GetCursorScreenPos();

        // wordmark, KILLARK-style: name on top, letterspaced strapline under it
        NX::TxtS(rdl, 17.f, NX::V2(lp.x, lp.y), C_TextMain(), "TREACKY");
        NX::TxtS(rdl, 9.5f, NX::V2(lp.x + 1, lp.y + 22), C_TextDim(), "LEVI   BY TREACKY");

        ImGui::SetCursorPos(NX::V2(0, 76));
        NX::NavLabel("MAIN");
        ImGui::SetCursorPosX(6);
        if (NX::NavItem(TR("nav_dashboard"), NX::IC_DASH, activeTab == 0, RAIL_W - 12)) activeTab = 0;
        ImGui::SetCursorPosX(6);
        if (NX::NavItem(TR("nav_skins"), NX::IC_GUN, activeTab == 1, RAIL_W - 12)) activeTab = 1;

        NX::NavLabel("VISUALS");
        ImGui::SetCursorPosX(6);
        ImGui::SetCursorPosX(6);
        if (NX::NavItem("Aimbot", NX::IC_TARGET, activeTab == 3, RAIL_W - 12)) activeTab = 3;
        ImGui::SetCursorPosX(6);
        if (NX::NavItem("Crosshair", NX::IC_CROSS, activeTab == 4, RAIL_W - 12)) activeTab = 4;

        NX::NavLabel("SYSTEM");
        ImGui::SetCursorPosX(6);
        if (NX::NavItem("Unlocks", NX::IC_GEAR, activeTab == 7, RAIL_W - 12)) activeTab = 7;
        ImGui::SetCursorPosX(6);
        if (NX::NavItem("Nexus", NX::IC_GEAR, activeTab == 6, RAIL_W - 12)) activeTab = 6;
        ImGui::SetCursorPosX(6);
        if (NX::NavItem(TR("nav_settings"), NX::IC_GEAR, activeTab == 5, RAIL_W - 12)) activeTab = 5;

        // ---- footer: reference-style account card ----
        const bool connected = SkinInfoSync::IsWeaponDataReady();
        const float footY = ws.y - 92.f;
        ImGui::SetCursorPos(NX::V2(0, footY - 1));
        rdl->AddLine(NX::V2(wp.x + 14, wp.y + footY - 1),
                     NX::V2(wp.x + RAIL_W - 14, wp.y + footY - 1), NX::WithA(C_BorderLight(), 150), 1.f);
        ImGui::SetCursorPos(NX::V2(16, footY + 18));
        ImVec2 ap = ImGui::GetCursorScreenPos();
        rdl->AddCircleFilled(NX::V2(ap.x + 15, ap.y + 15), 15.f, IM_COL32(255, 255, 255, 22), 24);
        rdl->AddCircle(NX::V2(ap.x + 15, ap.y + 15), 15.f, NX::WithA(C_BorderLight(), 160), 24, 1.f);
        rdl->AddCircleFilled(NX::V2(ap.x + 15, ap.y + 11), 5.f, C_TextSec(), 18);
        rdl->AddCircleFilled(NX::V2(ap.x + 15, ap.y + 27), 9.f, C_TextSec(), 18);
        NX::TxtS(rdl, 13.f, NX::V2(ap.x + 40, ap.y + 3), C_TextMain(), "treacky");
        NX::TxtS(rdl, 10.f, NX::V2(ap.x + 40, ap.y + 20), C_TextDim(),
                 connected ? "payload connected" : "waiting for game");
        rdl->AddCircleFilled(NX::V2(ap.x + RAIL_W - 42, ap.y + 8), 2.5f,
                             connected ? C_Success() : C_Warning(), 10);
        ImGui::SetCursorPos(NX::V2(6, footY + 56));
        if (NX::NavItem("Hide menu", NX::IC_CLOSE, false, RAIL_W - 12)) menu_visible = false;
    }
    ImGui::EndChild();
    ImGui::PopStyleColor();

    // ==================================================================
    //  CONTENT
    // ==================================================================
    ImGui::SameLine(RAIL_W);
    ImGui::BeginChild("##content", NX::V2(ws.x - RAIL_W, ws.y), false, ImGuiWindowFlags_NoScrollbar);
    {
        ImDrawList* cdl = ImGui::GetWindowDrawList();
        const float cw = ws.x - RAIL_W;

        // drag handle sits under the header, behind everything interactive
        ImGui::SetCursorPos(NX::V2(0, 0));
        ImGui::InvisibleButton("##drag", NX::V2(cw - 300.f, 84.f));
        if (ImGui::IsItemActive())
            ImGui::SetWindowPos(NX::V2(wp.x + io.MouseDelta.x, wp.y + io.MouseDelta.y));

        static const char* kTitles[6] = {
            "Dashboard", "Weapon Skins", "ESP", "Aimbot", "Crosshair", "Settings"
        };
        static const char* kSubs[6] = {
            "Live status of the payload and the skin catalog",
            "Browse weapons, preview a skin, apply it to your loadout",
            "Player boxes, bars, names and range",
            "Bone selection, trigger behaviour and tuning",
            "Shape, geometry and colour, with a live preview",
            "Language, config files and diagnostics"
        };
        ImGui::SetCursorPos(NX::V2(26, 22));
        ImVec2 hp = ImGui::GetCursorScreenPos();
        NX::TxtS(cdl, 20.f, NX::V2(hp.x, hp.y - 2), C_TextMain(), kTitles[activeTab]);
        NX::TxtS(cdl, 11.f, NX::V2(hp.x + 1, hp.y + 27), C_TextDim(), kSubs[activeTab]);

        // header actions - v7.27: a labeled HIDE button on the title
        // bar, as requested ("hide button on mid tittle or something").
        ImGui::SetCursorPos(NX::V2(cw - 352, 22));
        if (NX::Button("Save", NX::V2(70, 30)))  { SaveConfig(); AddNotification("Config saved", 52, 211, 153, 2.f); }
        ImGui::SameLine(0, 8);
        if (NX::Button("Load", NX::V2(70, 30)))  { LoadConfig(); AddNotification("Config loaded", 81, 124, 253, 2.f); }
        ImGui::SameLine(0, 8);
        if (NX::Button("Reset", NX::V2(70, 30))) { SetDefaultConfig(); AddNotification("Defaults restored", 245, 179, 1, 2.f); }
        ImGui::SameLine(0, 8);
        if (NX::Button("Hide", NX::V2(70, 30)))  menu_visible = false;
        ImGui::SameLine(0, 12);
        if (NX::Button("", NX::V2(30, 30), false, NX::IC_CLOSE)) menu_visible = false;

        // divider
        cdl->AddLine(NX::V2(wp.x + RAIL_W, wp.y + 76),
                     NX::V2(wp.x + ws.x, wp.y + 76), C_Border(), 1.f);

        // ---- body ----
        ImGui::SetCursorPos(NX::V2(24, 92));
        ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
        ImGui::BeginChild("##body", NX::V2(cw - 48, ws.y - 92 - 18), false);
        {
            const float bodyW = ImGui::GetContentRegionAvail().x;
            const float colW  = (bodyW - 18.f) * 0.5f;

            auto SyncB = [&](const char* key, const char* label, bool def) {
                bool v = sync_bool.count(key) ? sync_bool[key] : def;
                if (NX::Toggle(key, label, &v)) { sync_bool[key] = v; SaveConfig(); needSync = true; }
            };
            auto SyncF = [&](const char* key, const char* label, float lo, float hi,
                             float def, const char* fmt, const char* suffix = nullptr) {
                float v = sync_float.count(key) ? sync_float[key] : def;
                if (NX::SliderF(key, label, &v, lo, hi, fmt, NX::ROW_H, suffix)) {
                    sync_float[key] = v; SaveConfig(); needSync = true;
                }
            };
            auto GetB = [&](const char* key, bool def) -> bool {
                auto it = sync_bool.find(key); return it != sync_bool.end() ? it->second : def; };
            auto GetF = [&](const char* key, float def) -> float {
                auto it = sync_float.find(key); return it != sync_float.end() ? it->second : def; };
            auto GetI = [&](const char* key, int def) -> int {
                auto it = sync_int.find(key); return it != sync_int.end() ? it->second : def; };

            // ==========================================================
            if (activeTab == 0) {   // ---------------- DASHBOARD ----
                ImGui::BeginChild("##dashL", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("MASTER SWITCHES");
                SyncB("bSkinHack", TR("weapon_skin_hack"), false);
                SyncB("bForceFX", TR("original_fx"), false);
                SyncB("bAIM", "Aimbot", false);
                NX::Section("STATUS");
                {
                    char buf[64];
                    snprintf(buf, sizeof(buf), "%d", (int)SkinInfoSync::GetAllWeaponIds().size());
                    NX::KV("Weapons in catalog", buf,
                           SkinInfoSync::IsWeaponDataReady() ? C_Success() : C_Warning());
                    snprintf(buf, sizeof(buf), "%.0f", io.Framerate);
                    NX::KV("Framerate", buf,
                           io.Framerate > 55 ? C_Success() : (io.Framerate > 30 ? C_Warning() : C_Danger()));
                }
                ImGui::EndChild();

                ImGui::SameLine(0, 18);
                ImGui::BeginChild("##dashR", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("ABOUT");
                NX::KV("Version", APP_VERSION, C_AccentBright());
                NX::KV("Developer", APP_MAKER);
                NX::KV("Engine", "Messiah + CPython");
                NX::KV("Channel", APP_CHANNEL);
                NX::Section("NOTES");
                NX::TxtS(ImGui::GetWindowDrawList(), 11.f, ImGui::GetCursorScreenPos(),
                         C_TextDim(), "Forced skins render on this device only.");
                ImGui::Dummy(NX::V2(0, 14));
                NX::TxtS(ImGui::GetWindowDrawList(), 11.f, ImGui::GetCursorScreenPos(),
                         C_TextDim(), "Nothing here grants server-side ownership.");
                ImGui::Dummy(NX::V2(0, 20));
                ImGui::EndChild();
            }

            // ==========================================================
            else if (activeTab == 1) {  // ---------------- WEAPONS ----
                SyncB("bSkinHack", TR("weapon_skin_hack"), false);
                SyncB("bForceFX", TR("original_fx"), false);
                if (!GetB("bSkinHack", false)) {
                    ImGui::Dummy(NX::V2(0, 6));
                    ImVec2 p = ImGui::GetCursorScreenPos();
                    ImDrawList* dl = ImGui::GetWindowDrawList();
                    dl->AddRectFilled(p, NX::V2(p.x + bodyW, p.y + 54), NX::WithA(C_Accent(), 20), 10.f);
                    dl->AddRect(p, NX::V2(p.x + bodyW, p.y + 54), NX::WithA(C_Accent(), 70), 10.f);
                    NX::Txt(dl, NX::V2(p.x + 16, p.y + 18), C_TextSec(),
                            "Enable the weapon skin hack above to browse and apply skins.");
                    ImGui::Dummy(NX::V2(bodyW, 54));
                } else {
                    static int cat = 0, sel = 0;
                    // category pills
                    static const char* cats[] = { "AR", "SMG", TR("sniper"), TR("shotgun"),
                                                  TR("pistol"), TR("melee"), TR("lmg") };
                    ImGui::Dummy(NX::V2(0, 4));
                    for (int i = 0; i < 7; i++) {
                        if (i > 0) ImGui::SameLine(0, 6);
                        bool act = (cat == i);
                        float bw = (bodyW - 6 * 6.f) / 7.f;
                        if (act) {
                            ImGui::PushStyleColor(ImGuiCol_Button, C_Accent());
                            ImGui::PushStyleColor(ImGuiCol_Text, ImVec4(1, 1, 1, 1));
                        } else {
                            ImGui::PushStyleColor(ImGuiCol_Button, C_BgCard());
                            ImGui::PushStyleColor(ImGuiCol_Text, CV_TextSec());
                        }
                        ImGui::PushID(900 + i);
                        if (ImGui::Button(cats[i], NX::V2(bw, 34))) cat = i;
                        ImGui::PopID();
                        ImGui::PopStyleColor(2);
                    }

                    ImGui::BeginChild("##wepL", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                    NX::Section("WEAPON");
                    NS_WeaponList(cat, sel, colW - 4);
                    ImGui::EndChild();

                    ImGui::SameLine(0, 18);
                    ImGui::BeginChild("##wepR", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                    NX::Section("SKIN");
                    NS_WeaponSkinSection(sel, colW - 4, needSync);
                    ImGui::EndChild();
                }
            }

            // ==========================================================
            // rev 39 (vc269): the ESP tab is REMOVED COMPLETELY (the
            // panel below wrote the bESP_*/fESP_* keys every time it was
            // used - that is where the config kept getting them from).

            // ==========================================================
            else if (activeTab == 3) {  // ---------------- AIMBOT ----
                ImGui::BeginChild("##aimL", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("AIMBOT");
                SyncB("bAIM", "Enable aimbot", false);
                NX::Section("TARGET BONE");
                {
                    static const char* kBones[] = { "Head", "Neck", "Spine 1", "Spine", "Pelvis", "Random" };
                    int bone = GetI("iAIM_TargetBone", 1);
                    if (bone < 0 || bone > 5) bone = 1;
                    if (NX::ComboRow("##aim_bone", "Aim at", &bone, kBones, 6)) {
                        sync_int["iAIM_TargetBone"] = bone; SaveConfig(); needSync = true;
                    }
                }
                NX::Section("TRIGGER");
                {
                    static const char* kTrig[] = { "Firing", "ADS", "Both", "Always" };
                    int t = GetI("iAIM_Trigger", 2);
                    if (t < 0 || t > 3) t = 2;
                    if (NX::ComboRow("##aim_trig", "Engage when", &t, kTrig, 4)) {
                        sync_int["iAIM_Trigger"] = t; SaveConfig(); needSync = true;
                    }
                }
                NX::Section("FILTERS");
                SyncB("bAIM_SafeMode",        "Only aim while ADS/firing", true);
                SyncB("bAIM_Prediction",      "Target prediction",         true);
                SyncB("bAIM_CheckVisibility", "Require visibility",        false);
                ImGui::EndChild();

                ImGui::SameLine(0, 18);
                ImGui::BeginChild("##aimR", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("FILTERS");
                SyncB("bAIM_IgnoreBots",    "Ignore bots",    false);
                SyncB("bAIM_IgnoreKnocked", "Ignore knocked", true);
                SyncB("bAIM_AutoTune",      "Auto tune",      false);
                NX::Section("TUNING");
                SyncF("fAIM_Fov",            "Field of view",  10.f, 120.f, 90.f,  "%.0f", " deg");
                SyncF("fAIM_MaxDist",        "Max distance",   20.f, 300.f, 400.f, "%.0f", " m");
                SyncF("fAIM_SnapStrength",   "Snap strength",  0.5f, 5.f,   3.f,   "%.1f", "");
                SyncF("fAIM_BulletSpeed",    "Bullet speed",   200.f, 1200.f, 650.f, "%.0f", " m/s");
                NX::Section("VISUALS");
                SyncB("bAIM_Lane", "Aim lines", true);
                SyncB("bAIM_Dot",  "Aim dot",   true);
                SyncF("fAIM_DotSize", "Dot size", 1.f, 12.f, 4.f, "%.1f", " px");
                ImGui::EndChild();
            }

            // ==========================================================
            else if (activeTab == 4) {  // ---------------- CROSSHAIR ----
                ImGui::BeginChild("##chL", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("CROSSHAIR");
                SyncB("bCrosshair", "Enable crosshair", true);
                NX::Section("STYLE");
                {
                    static const char* kStyle[] = {
                        "Hidden", "Cross +", "Cross + dot", "Circle",
                        "Circle + dot", "X", "X + dot"
                    };
                    int st = GetI("iCrosshairStyle", 5);
                    if (st < 0 || st > 6) st = 5;
                    if (NX::ComboRow("##ch_style", "Shape", &st, kStyle, 7)) {
                        sync_int["iCrosshairStyle"] = st; SaveConfig(); needSync = true;
                    }
                }
                NX::Section("GEOMETRY");
                if (GetI("iCrosshairStyle", 5) != 0) {
                    SyncF("fCrosshairSize",      "Size",      2.f, 40.f, 11.f, "%.1f", " px");
                    SyncF("fCrosshairGap",       "Gap",       0.f, 30.f, 5.f,  "%.1f", " px");
                    SyncF("fCrosshairThickness", "Thickness", 0.5f, 8.f, 2.2f, "%.1f", " px");
                    int st2 = GetI("iCrosshairStyle", 5);
                    if (st2 == 2 || st2 == 4 || st2 == 6)
                        SyncF("fCrosshairDotSize", "Dot size", 1.f, 8.f, 2.5f, "%.1f", " px");
                }
                ImGui::EndChild();

                ImGui::SameLine(0, 18);
                ImGui::BeginChild("##chR", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("PREVIEW");
                {
                    const float box = 150.f;
                    ImVec2 origin = ImGui::GetCursorScreenPos();
                    ImGui::InvisibleButton("##ch_preview", NX::V2(box, box));
                    ImDrawList* dl = ImGui::GetWindowDrawList();
                    dl->AddRectFilled(origin, NX::V2(origin.x + box, origin.y + box),
                                      IM_COL32(9, 12, 20, 255), 10.f);
                    // grid
                    for (int g = 1; g < 4; g++) {
                        float o = box * g / 4.f;
                        dl->AddRectFilled(NX::V2(origin.x + o, origin.y), NX::V2(origin.x + o + 1, origin.y + box),
                                          IM_COL32(255, 255, 255, 8), 0.f);
                        dl->AddRectFilled(NX::V2(origin.x, origin.y + o), NX::V2(origin.x + box, origin.y + o + 1),
                                          IM_COL32(255, 255, 255, 8), 0.f);
                    }
                    dl->AddRect(origin, NX::V2(origin.x + box, origin.y + box), C_Border(), 10.f);

                    int st = GetI("iCrosshairStyle", 5);
                    if (st != 0) {
                        static const ImU32 kCol[7] = {
                            IM_COL32(255, 45, 45, 255),   IM_COL32(45, 255, 90, 255),
                            IM_COL32(0, 230, 255, 255),   IM_COL32(82, 132, 230, 255),
                            IM_COL32(255, 255, 255, 255), IM_COL32(255, 220, 40, 255),
                            IM_COL32(255, 60, 220, 255)
                        };
                        int ci = GetI("iCrosshairColor", 1);
                        if (ci < 0 || ci > 6) ci = 1;
                        ImU32 col = kCol[ci];
                        ImVec2 c(origin.x + box * 0.5f, origin.y + box * 0.5f);
                        float sz = GetF("fCrosshairSize", 11.f);
                        float gp = GetF("fCrosshairGap", 5.f);
                        float th = GetF("fCrosshairThickness", 2.2f);
                        float need = (gp + sz) * 1.45f;
                        float fit = (need > box * 0.44f) ? (box * 0.44f) / need : 1.f;
                        sz *= fit; gp *= fit;
                        auto L = [&](ImVec2 a, ImVec2 b) { dl->AddLine(a, b, col, th); };
                        if (st == 1 || st == 2) {
                            L(NX::V2(c.x - gp - sz, c.y), NX::V2(c.x - gp, c.y));
                            L(NX::V2(c.x + gp, c.y), NX::V2(c.x + gp + sz, c.y));
                            L(NX::V2(c.x, c.y - gp - sz), NX::V2(c.x, c.y - gp));
                            L(NX::V2(c.x, c.y + gp), NX::V2(c.x, c.y + gp + sz));
                        } else if (st == 3 || st == 4) {
                            dl->AddCircle(c, gp + sz * 0.65f, col, 48, th);
                        } else {
                            float d0 = gp * 0.7071f, d1 = (gp + sz) * 0.7071f;
                            L(NX::V2(c.x - d1, c.y - d1), NX::V2(c.x - d0, c.y - d0));
                            L(NX::V2(c.x + d0, c.y + d0), NX::V2(c.x + d1, c.y + d1));
                            L(NX::V2(c.x - d1, c.y + d1), NX::V2(c.x - d0, c.y + d0));
                            L(NX::V2(c.x + d0, c.y - d0), NX::V2(c.x + d1, c.y - d1));
                        }
                        if (st == 2 || st == 4 || st == 6)
                            dl->AddCircleFilled(c, GetF("fCrosshairDotSize", 2.5f) * fit, col, 20);
                    } else {
                        NX::TxtS(dl, 11.f, NX::V2(origin.x + 18, origin.y + box * 0.5f - 6),
                                 C_TextDim(), "Hidden - nothing is drawn");
                    }
                }
                NX::Section("COLOUR");
                {
                    static const char* kCols[] = { "Red", "Green", "Cyan", "Blue", "White", "Yellow", "Magenta" };
                    int c = GetI("iCrosshairColor", 1);
                    if (c < 0 || c > 6) c = 1;
                    if (NX::ComboRow("##ch_color", "Colour", &c, kCols, 7)) {
                        sync_int["iCrosshairColor"] = c; SaveConfig(); needSync = true;
                    }
                }
                SyncB("bCrosshairOutline", "Outline", true);
                ImGui::EndChild();
            }

            // ==========================================================
            // ==========================================================
            else if (activeTab == 6) {   // ---------------- NEXUS --------
                ImGui::BeginChild("##nexL", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("WHAT THIS BUILD DOES");
                NX::KV("HUD icons", "vendor canonical call", C_TextMain());
                NX::KV("Melee", "template from game item", C_TextMain());
                NX::KV("Unlocks", "separate tab", C_TextMain());
                NX::KV("SDK dumper", "Settings > Debug", C_TextMain());
                ImGui::EndChild();

                ImGui::SameLine(0, 18);
                ImGui::BeginChild("##nexR", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("STATUS");
                NX::KV("Emote picks restored", std::to_string(GetI("iNexoraRestored", 0)).c_str(), C_TextMain());
                NX::KV("HUD icons rewritten",  std::to_string(GetI("iNexoraIcons", 0)).c_str(), C_TextMain());
                NX::KV("Melee selects logged",  std::to_string(GetI("iNexoraMelee", 0)).c_str(), C_TextMain());
                NX::KV("Unlock hooks",          std::to_string(GetI("iNexoraUnlocks", 0)).c_str(), C_TextMain());
                NX::KV("SDK dumps",             std::to_string(GetI("iNexoraSdk", 0)).c_str(), C_TextMain());
                NX::Section("WHERE FILES LAND");
                NX::KV("Log",        "/Levi/levi_debug.txt", C_TextDim());
                NX::KV("SDK dump",   "/Levi/sdk/",             C_TextDim());
                NX::KV("Snapshot",   "/Nexora/fail/",            C_TextDim());
                NX::KV("Emote picks","/Nexora/emote_picks.json", C_TextDim());
                ImGui::Dummy(NX::V2(0, 6));
                NX::TxtS(ImGui::GetWindowDrawList(), 11.f, ImGui::GetCursorScreenPos(),
                         C_TextDim(), "Unlock ticks only open their own family.");
                ImGui::Dummy(NX::V2(0, 15));
                NX::TxtS(ImGui::GetWindowDrawList(), 11.f, ImGui::GetCursorScreenPos(),
                         C_TextDim(), "Items the server owns still lose at relaunch.");
                ImGui::Dummy(NX::V2(0, 20));
                ImGui::EndChild();
            }
            else if (activeTab == 7) {   // ---------------- UNLOCKS ----
                ImGui::BeginChild("##unlL", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("MASTER");
                SyncB("bUnlockAllVault", "Unlock everything", false);
                ImGui::Dummy(NX::V2(0, 2));
                ImGui::TextWrapped("Each family below only opens its own items.");
                ImGui::Dummy(NX::V2(0, 6));
                NX::Section("EMOTES");
                SyncB("bUnlockEmote", "Unlock emotes", false);
                NX::Section("OTHER UNLOCKS");
                SyncB("bUnlockLootCrate", "Loot crates", false);
                SyncB("bUnlockExecution", "Executions",  false);
                SyncB("bUnlockPlaypal",   "Playpals",    false);
                SyncB("bUnlockParachute", "Parachutes",  false);
                SyncB("bUnlockSkybox",    "Skyboxes",    false);
                SyncB("bUnlockBanner",    "Banners",     false);
                SyncB("bUnlockTrail",     "Trails",      false);
                SyncB("bUnlockMusic",     "Hall music",  false);
                ImGui::EndChild();

                ImGui::SameLine(0, 18);
                ImGui::BeginChild("##unlR", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("HOW IT WORKS");
                ImGui::TextWrapped("Ticked families report their items as owned in the vault, so the picker shows them and Equip uses them.");
                ImGui::Dummy(NX::V2(0, 8));
                ImGui::TextWrapped("Nothing is written to the account: the vault answers locally, the server keeps the truth on relaunch.");
                ImGui::Dummy(NX::V2(0, 8));
                if (NX::Button("Re-apply unlocks", NX::V2(colW - 8.f, 38)))
                    { BumpI("iUnlockNonce"); needSync = true; AddNotification("Unlock hooks re-armed", 52, 211, 153, 3.f); }
                ImGui::Dummy(NX::V2(0, 8));
                NX::KV("Hook count", std::to_string(GetI("iNexoraUnlocks", 0)).c_str(), C_TextMain());
                ImGui::EndChild();
            }
            else {   // ---------------- SETTINGS ----
                ImGui::BeginChild("##setL", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("LANGUAGE");
                ImGui::Dummy(NX::V2(0, 2));
                for (int i = 0; i < 3; i++) {
                    if (i > 0) ImGui::SameLine(0, 8);
                    bool act = (g_lang == i);
                    if (act) {
                        ImGui::PushStyleColor(ImGuiCol_Button, C_Accent());
                        ImGui::PushStyleColor(ImGuiCol_Text, ImVec4(1, 1, 1, 1));
                    } else {
                        ImGui::PushStyleColor(ImGuiCol_Button, C_BgCard());
                        ImGui::PushStyleColor(ImGuiCol_Text, CV_TextSec());
                    }
                    ImGui::PushID(300 + i);
                    float bw = (colW - 16.f) / 3.f;
                    if (ImGui::Button(Language::getName(i), NX::V2(bw, 36))) {
                        if (i == 1) g_pending_cjk_reload = true;
                        g_lang = i;
                        Language::saveLanguage();
                        AddNotification("Language set", 79, 123, 255, 2.f);
                    }
                    ImGui::PopID();
                    ImGui::PopStyleColor(2);
                }
                NX::Section("VAULT UNLOCKS");
                ImGui::Dummy(NX::V2(0, 2));
                SyncB("bUnlockAllVault", "Unlock everything", false);
                if (GetB("bUnlockAllVault", false)) {
                    NX::TxtS(ImGui::GetWindowDrawList(), 11.f,
                             ImGui::GetCursorScreenPos(), C_TextDim(),
                             "Master is on - the families below are ignored.");
                    ImGui::Dummy(NX::V2(0, 14));
                }
                SyncB("bUnlockLootCrate",  "Loot crates",  false);
                SyncB("bUnlockExecution",  "Executions",   false);
                SyncB("bUnlockPlaypal",    "Playpals",     false);
                SyncB("bUnlockEmote",      "Emotes",       false);
                SyncB("bUnlockParachute",  "Parachutes",   false);
                SyncB("bUnlockSkybox",     "Skyboxes",     false);
                SyncB("bUnlockBanner",     "Banners",      false);
                SyncB("bUnlockTrail",      "Trails",       false);
                SyncB("bUnlockMusic",      "Hall music",   false);
                NX::Section("CONFIG");
                ImGui::Dummy(NX::V2(0, 2));
                {
                    float bw = (colW - 16.f) / 3.f;
                    if (NX::Button("Save", NX::V2(bw, 36), true))  { SaveConfig(); AddNotification("Config saved", 52, 211, 153, 2.f); }
                    ImGui::SameLine(0, 8);
                    if (NX::Button("Load", NX::V2(bw, 36)))        { LoadConfig(); AddNotification("Config loaded", 79, 123, 255, 2.f); }
                    ImGui::SameLine(0, 8);
                    if (NX::Button("Reset", NX::V2(bw, 36)))       { SetDefaultConfig(); AddNotification("Defaults restored", 245, 179, 1, 2.f); }
                }
                NX::Section("DEBUG");
                ImGui::Dummy(NX::V2(0, 2));
                {
                    float bw = (colW - 16.f) / 2.f;
                    if (NX::Button("Dump SDK", NX::V2(bw, 36)))
                        { BumpI("iSdkDumpNonce"); needSync = true; AddNotification("SDK dump -> /Nexora/sdk", 79, 123, 255, 3.f); }
                    ImGui::SameLine(0, 8);
                    if (NX::Button("Snapshot", NX::V2(bw, 36)))
                        { BumpI("iFailSnapNonce"); needSync = true; AddNotification("Snapshot -> /Nexora/fail", 245, 179, 1, 3.f); }
                }
                ImGui::Dummy(NX::V2(0, 2));
                NX::KV("Dumps written", std::to_string(GetI("iNexoraSdk", 0)).c_str(), C_TextDim());
                NX::Section("DIAGNOSTICS");
                NX::KV("Log folder", "/Nexora", C_TextDim());
                NX::KV("Name overrides", "name_overrides.json", C_TextDim());
                ImGui::Dummy(NX::V2(0, 2));
                {
                    float bw = (colW - 16.f) / 2.f;
                    if (NX::Button("Dump SDK", NX::V2(bw, 36)))
                        { BumpI("iSdkDumpNonce"); needSync = true; AddNotification("SDK dump -> /Nexora/sdk", 79, 123, 255, 3.f); }
                    ImGui::SameLine(0, 8);
                    if (NX::Button("Failure snapshot", NX::V2(bw, 36)))
                        { BumpI("iFailSnapNonce"); needSync = true; AddNotification("Snapshot -> /Nexora/fail", 245, 179, 1, 3.f); }
                }
                ImGui::Dummy(NX::V2(0, 2));
                {
                    float bw = (colW - 16.f) / 2.f;
                    if (NX::Button("Re-arm unlocks", NX::V2(bw, 36)))
                        { BumpI("iUnlockNonce"); needSync = true; AddNotification("Unlock hooks re-armed", 52, 211, 153, 3.f); }
                    ImGui::SameLine(0, 8);
                    if (NX::Button("Keep full log", NX::V2(bw, 36)))
                        { AddNotification("Create /Nexora/keep_logs.txt", 245, 179, 1, 4.f); }
                }
                ImGui::Dummy(NX::V2(0, 2));
                NX::TxtS(ImGui::GetWindowDrawList(), 11.f,
                         ImGui::GetCursorScreenPos(), C_TextDim(),
                         "SDK dump writes /Nexora/sdk/, snapshot /Nexora/fail/.");
                ImGui::Dummy(NX::V2(0, 15));
                ImGui::EndChild();

                ImGui::SameLine(0, 18);
                ImGui::BeginChild("##setR", NX::V2(colW, 0), false, ImGuiWindowFlags_NoScrollbar);
                NX::Section("BUILD");
                NX::KV("Version", APP_VERSION, C_AccentBright());
                NX::KV("ABI", "arm64-v8a");
                NX::KV("Script", "CPython / Messiah");
                NX::Section("WEAPON NAMES");
                NX::KV("Still in CJK", "weapon_names_cjk.txt", C_TextDim());
                ImGui::Dummy(NX::V2(0, 6));
                NX::TxtS(ImGui::GetWindowDrawList(), 11.f, ImGui::GetCursorScreenPos(),
                         C_TextDim(), "Names resolve from the game tables first,");
                ImGui::Dummy(NX::V2(0, 15));
                NX::TxtS(ImGui::GetWindowDrawList(), 11.f, ImGui::GetCursorScreenPos(),
                         C_TextDim(), "your override file wins over everything.");
                ImGui::Dummy(NX::V2(0, 20));
                ImGui::EndChild();
            }

            NX::GroupEnd();          // round the last card of the tab
            if (needSync) sync_with_py();
        }
        ImGui::EndChild();
        ImGui::PopStyleVar();
    }
    ImGui::EndChild();

    // big resize handle in the bottom-right corner
    NX::ResizeGrip(wp, ImGui::GetWindowSize());

    ImGui::End();
    ImGui::PopStyleColor(20);
    ImGui::PopStyleVar(13);
}
