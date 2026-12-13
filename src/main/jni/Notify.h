#pragma once
// Notify.h - extracted from the old Jni_Stuff.h (license/server chain removed).
// Toast notifications + UI scale only. Included by draw.h in the main TU.
#include <string>
#include <vector>
#include <mutex>
#include "imgui/imgui.h"

static float g_ui_scale = 1.0f;

struct Notification {
    std::string message;
    ImU32 color;
    float time;
    float duration;
};

static std::vector<Notification> g_notifications;
static std::mutex g_notification_mutex;

inline void AddNotification(const char* msg, int r, int g, int b, float dur) {
    std::lock_guard<std::mutex> lock(g_notification_mutex);
    Notification notif;
    notif.message = msg;
    notif.color = IM_COL32(r, g, b, 255);
    notif.time = 0.0f;
    // v6.2: Settings > HUD > Notification time scales every toast
    notif.duration = dur;
    g_notifications.push_back(notif);
    
    if (g_notifications.size() > 10) {
        g_notifications.erase(g_notifications.begin());
    }
}

inline void ClearNotifications() {
    std::lock_guard<std::mutex> lock(g_notification_mutex);
    g_notifications.clear();
}


inline void DrawNotifications() {
    using namespace ImGui;
    
    float scale = (g_ui_scale > 0.f) ? g_ui_scale : 1.f;
    float sw = GetIO().DisplaySize.x;
    float sh = GetIO().DisplaySize.y;
    
    float y_offset = 60 * scale;
    float x_offset = sw - 340 * scale;
    
    ImDrawList* dl = GetForegroundDrawList();
    
    for (auto it = g_notifications.begin(); it != g_notifications.end();) {
        it->time += GetIO().DeltaTime;
        
        float alpha = 1.0f;
        if (it->time > it->duration - 0.5f) {
            alpha = (it->duration - it->time) / 0.5f;
        }
        if (it->time > it->duration) {
            it = g_notifications.erase(it);
            continue;
        }
        
        ImU32 color = it->color;
        ImU32 bgColor = IM_COL32(15, 18, 22, (int)(200 * alpha));
        ImU32 borderColor = IM_COL32(
            (color >> 16) & 0xFF,
            (color >> 8) & 0xFF,
            color & 0xFF,
            (int)(150 * alpha)
        );
        
        ImVec2 textSize = CalcTextSize(it->message.c_str());
        float notif_w = textSize.x + 40 * scale;
        float notif_h = textSize.y + 20 * scale;
        float notif_x = sw - notif_w - 20 * scale;
        float notif_y = y_offset;
        
        dl->AddRectFilled(
            {notif_x, notif_y},
            {notif_x + notif_w, notif_y + notif_h},
            bgColor, 10 * scale
        );
        
        dl->AddRect(
            {notif_x, notif_y},
            {notif_x + notif_w, notif_y + notif_h},
            borderColor, 10 * scale, 0, 1.5f * scale
        );
        
        dl->AddText(
            ImGui::GetFont(), 14 * scale,
            {notif_x + 20 * scale, notif_y + 10 * scale},
            IM_COL32(255, 255, 255, (int)(255 * alpha)),
            it->message.c_str()
        );
        
        y_offset += notif_h + 8 * scale;
        ++it;
    }
}
