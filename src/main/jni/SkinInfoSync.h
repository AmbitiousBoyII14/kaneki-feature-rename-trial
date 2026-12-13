#pragma once
#include <string>
#include <unordered_map>
#include <cstdlib>
extern std::unordered_map<std::string, int> sync_int;
bool SaveConfig();
// SkinInfoSync.h — Terima skin & hero info dari Python via UDP
// Port 50002 = skin info, Port 50003 = hero info

#include <string>
#include <vector>
#include <unordered_map>
#include <mutex>
#include <thread>
#include <atomic>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <cerrno>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <algorithm>
#include <sstream>
#include <chrono>

namespace SkinInfoSync {

static std::mutex g_mutex;
static std::unordered_map<int, std::string>              g_weaponNames;
static std::unordered_map<int, std::vector<std::string>> g_skinNames;
// v8.41: skin item ids per row (the S line's 4th field) - the
// menu's Equip sends the id, not the drifting list position.
static std::unordered_map<int, std::vector<long long>>   g_skinIds;
// v8.42 (Eclipse weapon catalog): a train is STAGED off to the
// side - BEGIN opens the pending tables, END commits them
// atomically with the melee rows preserved. The live picker can
// never sit on a half-delivered catalog.
static std::unordered_map<int, std::string>              g_pendingWeaponNames;
static std::unordered_map<int, std::vector<std::string>> g_pendingSkinNames;
static std::unordered_map<int, std::vector<long long>>   g_pendingSkinIds;
static std::unordered_map<int, std::string>              g_pendingWeaponCats;
static std::vector<int>                                  g_pendingWeaponOrder;
static bool                                              g_catalogReceiving = false;
// v8.16: weapon categories from the payload (C|id|cat lines) + the
// receive order. The menu weapon list is DYNAMIC now - the hardcoded
// table missed G36 (150), Scorpion (148), misfiled SKS, and would
// have missed every future gun.
static std::mutex g_catMutex;
static std::unordered_map<int, std::string> g_weaponCats;
static std::vector<int>                     g_weaponOrder;
static std::atomic<int>                     g_catalogVersion{0};
static std::vector<std::pair<int, std::string>> g_optics;  // v7.21 scopes;
static std::atomic<bool> g_dataUpdated{false};

static std::mutex g_heroMutex;
static std::unordered_map<int, std::string>              g_heroNames;
static std::unordered_map<int, std::vector<std::string>> g_heroSkinNames;
static std::unordered_map<int, std::vector<int>>         g_heroSkinLevels;
// v8.40: skin item ids per idx (K 5th field) + transactional train
// buffers - BEGIN opens a buffer, END commits atomically, a dropped
// UDP chunk discards the whole train instead of leaving holes.
static std::unordered_map<int, std::vector<long long>>   g_heroSkinIds;
static std::unordered_map<int, std::string>              g_heroTrainNames;
static std::unordered_map<int, std::vector<std::string>> g_heroTrainSkinNames;
static std::unordered_map<int, std::vector<int>>         g_heroTrainSkinLevels;
static std::unordered_map<int, std::vector<long long>>   g_heroTrainSkinIds;
static bool g_heroTrainActive = false;
static std::atomic<bool> g_heroDataUpdated{false};

// v4.8: emote catalog (port 50004)
// v5.x: weapon FX donor report on 50004
static std::mutex g_fxMutex;
static std::unordered_map<std::string,int>         g_fxCount;
static std::unordered_map<std::string,std::string> g_fxSummary;
static std::atomic<bool> g_fxUpdated{false};

// v5.6+: emote catalog (port 50005)
static std::mutex g_emoteMutex;
static std::vector<std::pair<int,std::string>> g_emotes;   // (item_id, name)
static std::atomic<bool> g_emoteUpdated{false};

// v8.24: execution catalog (port 50007) - per-hero finishers
static std::mutex g_execMutex;
static std::vector<int>                     g_execHeroes;      // receive order
static std::unordered_map<int, std::string> g_execHeroNames;
static std::unordered_map<int, std::vector<std::string>> g_execNames;
static std::unordered_map<int, std::vector<int>>         g_execIds;
static std::atomic<bool>      g_execUpdated{false};
static std::atomic<long long> g_execPackets{0};
static std::atomic<long long> g_execBytes{0};
static std::atomic<bool>      g_execBound{false};
static std::atomic<int>       g_execBindErr{0};

static std::atomic<bool> g_started{false};

// v5.8: receive telemetry. The hero reader used to fail its bind (or never get
// a datagram) and return silently, so the Striker tab showed "scanning" with
// no way to tell "payload never sent" from "port never opened". These counters
// are surfaced in Settings > Status and in the Striker tab.
static std::atomic<long long> g_rxPackets{0};
static std::atomic<long long> g_rxBytes{0};
static std::atomic<int>       g_rxBindErr{0};
static std::atomic<int>       g_rxPort{0};
static std::atomic<bool>      g_rxBound{false};

// v5.9: same counters for the emote feed on 50005
static std::atomic<long long> g_emotePackets{0};
static std::atomic<long long> g_emoteBytes{0};
static std::atomic<bool>      g_emoteBound{false};
static std::atomic<int>       g_emoteBindErr{0};

// v7.30R6: live ID-scan status (port 50006). The payload pushes the
// scan counters every pass so the menu can show them in real time
// instead of making the user exit and read the log.
static std::atomic<long long> g_idsNames{-1};
static std::atomic<long long> g_idsMods{0};
static std::atomic<long long> g_idsClasses{0};
static std::atomic<long long> g_idsMethods{0};
static std::atomic<long long> g_idsFuncs{0};
static std::atomic<long long> g_idsLive{0};
static std::atomic<long long> g_idsSaves{0};
static std::atomic<long long> g_idsKb{0};
static std::atomic<long long> g_idsLastRxMs{-1};

static inline long long _idsNowMs() {
    return (long long)std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}

// ─── v8.16 dynamic weapon list ────────────────────────────────────────────────
static inline std::vector<int> GetWeaponIds() {
    std::lock_guard<std::mutex> lk(g_catMutex);
    return g_weaponOrder;
}
static inline std::string GetWeaponCat(int id) {
    std::lock_guard<std::mutex> lk(g_catMutex);
    auto it = g_weaponCats.find(id);
    return it == g_weaponCats.end() ? std::string() : it->second;
}
static inline int CatalogVersion() { return g_catalogVersion.load(); }

// ─── Line parsers ─────────────────────────────────────────────────────────────
static void _parseIdsLine(const std::string& line) {
    // I|names|mods|classes|methods|funcs|live|saves|kB
    if (line.size() < 2 || line[0] != 'I' || line[1] != '|') return;
    long long v[8] = {0,0,0,0,0,0,0,0};
    size_t pos = 2; int i = 0;
    while (i < 8) {
        size_t p = line.find('|', pos);
        std::string tok = (p == std::string::npos)
            ? line.substr(pos) : line.substr(pos, p - pos);
        v[i++] = atoll(tok.c_str());
        if (p == std::string::npos) break;
        pos = p + 1;
    }
    if (i < 8) return;
    g_idsNames.store(v[0]);   g_idsMods.store(v[1]);
    g_idsClasses.store(v[2]); g_idsMethods.store(v[3]);
    g_idsFuncs.store(v[4]);   g_idsLive.store(v[5]);
    g_idsSaves.store(v[6]);   g_idsKb.store(v[7]);
    g_idsLastRxMs.store(_idsNowMs());
}

// v8.42 (Eclipse): UDP is a local transport, but a truncated or
// invalid row must never become a vector[-1] or an unbounded
// allocation on a detached reader thread. 65535 is far above any
// per-weapon/hero/emote catalog while still bounding memory.
static constexpr int kMaxCatalogIndex = 65535;
static inline bool _catalogIndex(const std::string& token, int& out) {
    if (token.empty()) return false;
    char* end = nullptr;
    errno = 0;
    long value = std::strtol(token.c_str(), &end, 10);
    if (errno == ERANGE || end == token.c_str() || !end || *end != '\0'
        || value < 1 || value > kMaxCatalogIndex) return false;
    out = static_cast<int>(value);
    return true;
}

static void _parseLine(const std::string& line) {
    if (line.empty()) return;
    // v8.42 (Eclipse): BEGIN stages a replacement catalog off to
    // the side - the last complete catalog stays live until END.
    if (line == "BEGIN") {
        std::unique_lock<std::mutex> lk(g_mutex);
        std::unique_lock<std::mutex> lk2(g_catMutex);
        g_pendingWeaponNames.clear(); g_pendingSkinNames.clear();
        g_pendingSkinIds.clear(); g_pendingWeaponCats.clear();
        g_pendingWeaponOrder.clear();
        g_catalogReceiving = true;
        return;
    }
    if (line[0] == 'C') {
        // v8.16: "C|equip_id|category" (AR/SMG/SNI/SHT/PST/LMG/MEL)
        size_t p1=line.find('|'), p2=line.find('|',p1+1);
        if (p1==std::string::npos||p2==std::string::npos) return;
        int id = atoi(line.substr(p1+1, p2-p1-1).c_str());
        std::string cat = line.substr(p2+1);
        std::lock_guard<std::mutex> lk(g_catMutex);
        if (g_catalogReceiving) g_pendingWeaponCats[id] = cat;
        else                    g_weaponCats[id] = cat;
    } else if (line[0] == 'W') {
        size_t p1 = line.find('|'), p2 = line.find('|', p1+1);
        if (p1==std::string::npos||p2==std::string::npos) return;
        int id = atoi(line.substr(p1+1, p2-p1-1).c_str());
        std::unique_lock<std::mutex> lk(g_mutex);
        if (g_catalogReceiving) {
            g_pendingWeaponNames[id] = line.substr(p2+1);
            if (g_pendingSkinNames.find(id)==g_pendingSkinNames.end())
                g_pendingSkinNames[id]={};
            if (g_pendingSkinIds.find(id)==g_pendingSkinIds.end())
                g_pendingSkinIds[id]={};
        } else {
            g_weaponNames[id] = line.substr(p2+1);
            if (g_skinNames.find(id)==g_skinNames.end()) g_skinNames[id]={};
            if (g_skinIds.find(id)==g_skinIds.end()) g_skinIds[id]={};
        }
        std::lock_guard<std::mutex> lk2(g_catMutex);
        auto& order = g_catalogReceiving ? g_pendingWeaponOrder
                                         : g_weaponOrder;
        if (std::find(order.begin(), order.end(), id) == order.end())
            order.push_back(id);
    } else if (line[0] == 'S') {
        // v8.41: "S|equip|idx|name|skin_id" - the 4th field is the
        // skin ITEM id (older 3-field trains still parse: name = the
        // whole rest, no id row).
        size_t p1=line.find('|'), p2=line.find('|',p1+1), p3=line.find('|',p2+1);
        if (p1==std::string::npos||p2==std::string::npos||p3==std::string::npos) return;
        int id  = atoi(line.substr(p1+1, p2-p1-1).c_str());
        int idx = 0;
        if (!_catalogIndex(line.substr(p2+1, p3-p2-1), idx)) return;
        size_t p4 = line.find('|', p3+1);
        std::string name = (p4==std::string::npos) ? line.substr(p3+1)
                                                   : line.substr(p3+1, p4-p3-1);
        std::lock_guard<std::mutex> lk(g_mutex);
        auto& vec = g_catalogReceiving ? g_pendingSkinNames[id]
                                       : g_skinNames[id];
        if ((int)vec.size() < idx) vec.resize(idx);
        vec[idx-1] = name;
        if (p4 != std::string::npos) {
            long long sid841 = atoll(line.substr(p4+1).c_str());
            auto& ivec841 = g_catalogReceiving ? g_pendingSkinIds[id]
                                               : g_skinIds[id];
            if ((int)ivec841.size() < idx) ivec841.resize(idx);
            ivec841[idx-1] = sid841;
        }
    } else if (line[0] == 'N' && line.size() > 3 && line[1] == 'P'
               && line[2] == '|') {
        std::string kind, hs, ss, is_;
        size_t q = 3, bar;
        bar = line.find('|', q); if (bar == std::string::npos) return;
        kind = line.substr(q, bar - q); q = bar + 1;
        bar = line.find('|', q); if (bar == std::string::npos) return;
        hs = line.substr(q, bar - q); q = bar + 1;
        bar = line.find('|', q); if (bar == std::string::npos) return;
        ss = line.substr(q, bar - q); q = bar + 1;
        is_ = line.substr(q);
        long long hero = atoll(hs.c_str());
        long long slot = atoll(ss.c_str());
        long long item = atoll(is_.c_str());
        if (item < 0) item = 0;
        long long hi = item / 1000000;
        long long lo = item % 1000000;
        std::string key;
        if (kind == "E") {
            key = "iNativeEmote_" + std::to_string(hero) + "_" + std::to_string(slot);
        } else if (kind == "M") {
            key = "iNativeMelee";
        } else if (kind == "P") {
            key = "iNativePlayPal";
        } else if (kind == "C") {
            key = "iNativeCosmetic_" + std::to_string(hero) + "_" + std::to_string(slot);
        } else if (kind == "G") {
            // v10.13.3-r34 (debug-19): gun picks ride the same NP| channel.
            // hero carries the gun id; item carries the WEP template id
            // (hi/lo split - the Python V2193 re-arm validates the
            // template against the gun's own WEP row before applying).
            key = "iGunPick_" + std::to_string(hero);
        }
        if (!key.empty()) {
            ::sync_int[key + "_hi"] = (int)hi;
            ::sync_int[key + "_lo"] = (int)lo;
            ::SaveConfig();
        }
    } else if (line[0] == 'O') {
        // v7.21: scope catalog ("O|optic_id|name")
        size_t p1 = line.find('|'), p2 = line.find('|', p1+1);
        if (p1==std::string::npos||p2==std::string::npos) return;
        int id = atoi(line.substr(p1+1, p2-p1-1).c_str());
        std::string name = line.substr(p2+1);
        std::lock_guard<std::mutex> lk(g_mutex);
        for (auto& kv : g_optics) {
            if (kv.first == id) { kv.second = name; return; }
        }
        g_optics.push_back({id, name});
    } else if (line == "END") {
        if (g_catalogReceiving) {
            // Hold both locks in the same order as the W-line parser.
            // Readers see either the old complete catalog or the new
            // complete one - never a half-delivered train.
            std::unique_lock<std::mutex> lk(g_mutex);
            std::unique_lock<std::mutex> lk2(g_catMutex);

            // This reset is GUN-SCOPED (Eclipse). Preserve static and
            // dynamically discovered melee rows, filling any gaps in
            // an incomplete resend.
            std::vector<int> meleeIds = {33, 84, 86, 97, 107, 131, 141};
            for (const auto& kv : g_weaponCats) {
                if (kv.second == "MEL" &&
                    std::find(meleeIds.begin(), meleeIds.end(), kv.first)
                        == meleeIds.end())
                    meleeIds.push_back(kv.first);
            }
            for (int id : meleeIds) {
                auto oldName = g_weaponNames.find(id);
                if (oldName != g_weaponNames.end()) {
                    auto& name = g_pendingWeaponNames[id];
                    if (name.empty()) name = oldName->second;
                }
                auto oldSkins = g_skinNames.find(id);
                if (oldSkins != g_skinNames.end()) {
                    auto& dst = g_pendingSkinNames[id];
                    const auto& src = oldSkins->second;
                    if (dst.size() < src.size()) dst.resize(src.size());
                    for (size_t i = 0; i < src.size(); ++i)
                        if (dst[i].empty()) dst[i] = src[i];
                }
                auto oldIds = g_skinIds.find(id);
                if (oldIds != g_skinIds.end()) {
                    auto& dst = g_pendingSkinIds[id];
                    const auto& src = oldIds->second;
                    if (dst.size() < src.size()) dst.resize(src.size());
                    for (size_t i = 0; i < src.size(); ++i)
                        if (src[i] && !dst[i]) dst[i] = src[i];
                }
                if (g_pendingWeaponCats.find(id)
                        == g_pendingWeaponCats.end())
                    g_pendingWeaponCats[id] = "MEL";
                if (std::find(g_pendingWeaponOrder.begin(),
                              g_pendingWeaponOrder.end(), id)
                        == g_pendingWeaponOrder.end())
                    g_pendingWeaponOrder.push_back(id);
            }

            g_weaponNames.swap(g_pendingWeaponNames);
            g_skinNames.swap(g_pendingSkinNames);
            g_skinIds.swap(g_pendingSkinIds);
            g_weaponCats.swap(g_pendingWeaponCats);
            g_weaponOrder.swap(g_pendingWeaponOrder);
            g_pendingWeaponNames.clear(); g_pendingSkinNames.clear();
            g_pendingSkinIds.clear(); g_pendingWeaponCats.clear();
            g_pendingWeaponOrder.clear();
            g_catalogReceiving = false;
        }
        g_dataUpdated.store(true);
        g_catalogVersion.fetch_add(1);
    }
}

static void _parseHeroLine(const std::string& line) {
    if (line.empty()) return;
    // v6.1: the payload now opens every hero catalog with BEGIN, so a resend
    // replaces the tables instead of layering on top of them.
    // v8.40: the replace is TRANSACTIONAL now - BEGIN opens a train
    // buffer, END commits it atomically. The old clear-on-BEGIN left
    // HOLES when a UDP chunk dropped mid-train (nexora_debug-13: the
    // owner clicked a "Shardcrown" row that was really a hidden
    // duplicate idx - the rows before it were missing).
    if (line.rfind("BEGIN", 0) == 0) {
        std::lock_guard<std::mutex> lk(g_heroMutex);
        g_heroTrainActive = true;
        g_heroTrainNames.clear(); g_heroTrainSkinNames.clear();
        g_heroTrainSkinLevels.clear(); g_heroTrainSkinIds.clear();
        return;
    }
    if (line == "END") {
        std::lock_guard<std::mutex> lk(g_heroMutex);
        if (g_heroTrainActive) {
            g_heroNames       = g_heroTrainNames;
            g_heroSkinNames   = g_heroTrainSkinNames;
            g_heroSkinLevels  = g_heroTrainSkinLevels;
            g_heroSkinIds     = g_heroTrainSkinIds;
            g_heroTrainActive = false;
        }
        g_heroDataUpdated.store(true);
        return;
    }
    if (line[0] == 'H') {
        size_t p1=line.find('|'), p2=line.find('|',p1+1);
        if (p1==std::string::npos||p2==std::string::npos) return;
        int id = atoi(line.substr(p1+1, p2-p1-1).c_str());
        std::lock_guard<std::mutex> lk(g_heroMutex);
        auto& nm = (g_heroTrainActive ? g_heroTrainNames : g_heroNames);
        auto& sn = (g_heroTrainActive ? g_heroTrainSkinNames : g_heroSkinNames);
        auto& sl = (g_heroTrainActive ? g_heroTrainSkinLevels : g_heroSkinLevels);
        auto& si = (g_heroTrainActive ? g_heroTrainSkinIds : g_heroSkinIds);
        nm[id] = line.substr(p2+1);
        if (sn.find(id)==sn.end())  sn[id]={};
        if (sl.find(id)==sl.end())  sl[id]={};
        if (si.find(id)==si.end())  si[id]={};
    } else if (line[0] == 'K') {
        size_t p1=line.find('|'), p2=line.find('|',p1+1),
               p3=line.find('|',p2+1), p4=line.find('|',p3+1),
               p5=(p4==std::string::npos)?std::string::npos
                                         :line.find('|',p4+1);
        if (p1==std::string::npos||p2==std::string::npos||p3==std::string::npos) return;
        int id  = atoi(line.substr(p1+1, p2-p1-1).c_str());
        int idx = 0;
        if (!_catalogIndex(line.substr(p2+1, p3-p2-1), idx)) return;
        std::string name = line.substr(p3+1, p4==std::string::npos ? std::string::npos : p4-p3-1);
        int level = p4!=std::string::npos
            ? atoi(line.substr(p4+1, (p5==std::string::npos)?std::string::npos
                                                             :p5-p4-1).c_str())
            : 0;
        // v8.40: 5th field = the skin item id (duplicate-name tags)
        long long sid = p5!=std::string::npos
            ? atoll(line.substr(p5+1).c_str()) : 0;
        std::lock_guard<std::mutex> lk(g_heroMutex);
        auto& sn = (g_heroTrainActive ? g_heroTrainSkinNames : g_heroSkinNames);
        auto& sl = (g_heroTrainActive ? g_heroTrainSkinLevels : g_heroSkinLevels);
        auto& si = (g_heroTrainActive ? g_heroTrainSkinIds : g_heroSkinIds);
        auto& nv = sn[id];
        if ((int)nv.size()<idx) nv.resize(idx);
        nv[idx-1] = name;
        auto& lv = sl[id];
        if ((int)lv.size()<idx) lv.resize(idx);
        lv[idx-1] = level;
        auto& iv = si[id];
        if ((int)iv.size()<idx) iv.resize(idx);
        iv[idx-1] = sid;
    }
}

static void _parseFxLine(const std::string& line) {
    if (line.empty()) return;
    if (line[0] == 'F') {
        size_t p1 = line.find('|'), p2 = line.find('|', p1+1), p3 = line.find('|', p2+1);
        if (p1==std::string::npos || p2==std::string::npos) return;
        std::string kind = line.substr(p1+1, p2-p1-1);
        int count = atoi(line.substr(p2+1, p3==std::string::npos
                                      ? std::string::npos : p3-p2-1).c_str());
        std::string detail = (p3==std::string::npos) ? std::string() : line.substr(p3+1);
        std::lock_guard<std::mutex> lk(g_fxMutex);
        g_fxCount[kind] = count;
        g_fxSummary[kind] = detail;
    } else if (line.rfind("BEGIN", 0) == 0) {
        std::lock_guard<std::mutex> lk(g_fxMutex);
        g_fxCount.clear();
        g_fxSummary.clear();
    } else if (line == "END") {
        g_fxUpdated.store(true);
    }
}

// E|idx|item_id|name      END            (emotes only - no X| lines)
static void _parseEmoteLine(const std::string& line) {
    if (line.empty()) return;
    // v5.9: "END" begins with 'E', so it matched the emote branch below, failed
    // the '|' test and returned - the readiness flag was NEVER set. That is
    // exactly what the device showed: 575 emotes in the list, and the panel
    // still saying "scanning..." because IsEmoteDataReady() stayed false.
    // Control lines are handled first now.
    // v6.1: executions are gone - only E| lines exist on this port.
    // The compare is exact now: a trailing space or a CR must not swallow the
    // control lines, and END only counts once something has actually arrived.
    std::string head = line;
    while (!head.empty() && (head.back() == ' ' || head.back() == '\r'))
        head.pop_back();
    if (head.rfind("BEGIN", 0) == 0) {
        std::lock_guard<std::mutex> lk(g_emoteMutex);
        g_emotes.clear();
        return;
    }
    if (head == "END") {
        {
            std::lock_guard<std::mutex> lk(g_emoteMutex);
            if (g_emotes.empty()) return;      // nothing received yet
        }
        g_emoteUpdated.store(true);
        return;
    }
    if (line[0] == 'E' && line.size() > 1 && line[1] == '|') {
        size_t p1 = line.find('|'), p2 = line.find('|', p1+1), p3 = line.find('|', p2+1);
        if (p1 == std::string::npos || p2 == std::string::npos) return;
        int idx     = atoi(line.substr(p1+1, p2-p1-1).c_str());
        int item_id = atoi(line.substr(p2+1, p3==std::string::npos ? std::string::npos : p3-p2-1).c_str());
        std::string name = (p3 == std::string::npos) ? std::string() : line.substr(p3+1);
        if (idx < 1) return;
        std::lock_guard<std::mutex> lk(g_emoteMutex);
        auto& vec = g_emotes;
        if ((int)vec.size() < idx) vec.resize(idx, {0, std::string()});
        vec[idx-1] = { item_id, name };
    }
}

// ─── UDP reader thread ────────────────────────────────────────────────────────
// v8.24 executions: H|hero_id|hero_name   X|hero_id|idx|item_id|name   BEGIN/END
static void _parseExecLine(const std::string& line) {
    if (line.empty()) return;
    std::string head = line;
    while (!head.empty() && (head.back() == ' ' || head.back() == '\r'))
        head.pop_back();
    if (head.rfind("BEGIN", 0) == 0) {
        std::lock_guard<std::mutex> lk(g_execMutex);
        g_execHeroes.clear(); g_execHeroNames.clear();
        g_execNames.clear(); g_execIds.clear();
        return;
    }
    if (head == "END") {
        {
            std::lock_guard<std::mutex> lk(g_execMutex);
            if (g_execHeroes.empty()) return;      // nothing received yet
        }
        g_execUpdated.store(true);
        return;
    }
    if (line.size() > 2 && line[1] == '|') {
        if (line[0] == 'H') {
            int hid = atoi(line.c_str() + 2);
            size_t p1 = line.find('|', 2);
            if (p1 == std::string::npos) return;
            std::string nm = line.substr(p1 + 1);
            std::lock_guard<std::mutex> lk(g_execMutex);
            if (g_execHeroNames.find(hid) == g_execHeroNames.end())
                g_execHeroes.push_back(hid);
            g_execHeroNames[hid] = nm.empty() ? ("Hero " + std::to_string(hid)) : nm;
            g_execNames[hid]; g_execIds[hid];
        } else if (line[0] == 'X') {
            size_t p1 = line.find('|', 2);          // after hero
            if (p1 == std::string::npos) return;
            int hid = atoi(line.substr(2, p1 - 2).c_str());
            size_t p2 = line.find('|', p1 + 1);     // after idx
            if (p2 == std::string::npos) return;
            int idx = atoi(line.substr(p1 + 1, p2 - p1 - 1).c_str());
            size_t p3 = line.find('|', p2 + 1);     // after item_id
            if (p3 == std::string::npos) return;
            int iid = atoi(line.substr(p2 + 1, p3 - p2 - 1).c_str());
            std::string nm = line.substr(p3 + 1);
            if (idx < 1) return;
            std::lock_guard<std::mutex> lk(g_execMutex);
            auto& names = g_execNames[hid];
            auto& ids   = g_execIds[hid];
            if ((int)names.size() < idx) { names.resize(idx); ids.resize(idx, 0); }
            names[idx - 1] = nm.empty() ? ("Execution " + std::to_string(iid)) : nm;
            ids[idx - 1]   = iid;
        }
    }
}

static void _udpReaderThread(int port, bool is_hero) {
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) return;

    int rcvbuf = 2*1024*1024;
    setsockopt(fd, SOL_SOCKET, SO_RCVBUF, &rcvbuf, sizeof(rcvbuf));

    struct timeval tv{0, 10000};
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));

    int reuse = 1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse));

    struct sockaddr_in addr{};
    addr.sin_family      = AF_INET;
    addr.sin_port        = htons(port);
    addr.sin_addr.s_addr = inet_addr("127.0.0.1");

    // v5.8: retry. A single failed bind used to kill the reader for the whole
    // session (the payload is injected before this thread runs, so losing the
    // race is normal on a cold start).
    bool bound = false;
    int  last_errno = 0;
    for (int attempt = 0; attempt < 20 && !bound; attempt++) {
        if (::bind(fd, (struct sockaddr*)&addr, sizeof(addr)) == 0) { bound = true; break; }
        last_errno = errno;
        usleep(150000);
    }
    if (!bound) {
        g_rxBindErr.store(last_errno);
        g_rxPort.store(port);
        if (port == 50005) g_emoteBindErr.store(last_errno);
        if (port == 50007) g_execBindErr.store(last_errno);
        close(fd);
        return;
    }
    if (port == 50003) {
        g_rxBindErr.store(0);
        g_rxPort.store(port);
        g_rxBound.store(true);
    } else if (port == 50005) {
        g_emoteBindErr.store(0);
        g_emoteBound.store(true);
    } else if (port == 50007) {
        g_execBindErr.store(0);
        g_execBound.store(true);
    }

    char buf[65536];
    std::string accum;

    while (true) {
        ssize_t n = recv(fd, buf, sizeof(buf)-1, 0);
        if (n <= 0) { usleep(10000); continue; }
        buf[n] = '\0';
        if (port == 50003) {
            g_rxPackets.fetch_add(1);
            g_rxBytes.fetch_add(n);
        } else if (port == 50005) {
            g_emotePackets.fetch_add(1);
            g_emoteBytes.fetch_add(n);
        } else if (port == 50007) {
            g_execPackets.fetch_add(1);
            g_execBytes.fetch_add(n);
        }
        accum += buf;

        size_t pos = 0, nl;
        while ((nl = accum.find('\n', pos)) != std::string::npos) {
            std::string line = accum.substr(pos, nl-pos);
            while (!line.empty() && (line.back()=='\r'||line.back()=='\n'))
                line.pop_back();
            pos = nl+1;
            if (port == 50005)      _parseEmoteLine(line);
            else if (port == 50007) _parseExecLine(line);
            else if (port == 50004) _parseFxLine(line);
            else if (port == 50006) _parseIdsLine(line);
            else if (is_hero)       _parseHeroLine(line);
            else                    _parseLine(line);
        }
        accum = accum.substr(pos);
    }
    close(fd);
}

static void _injectHardcore() {
    std::lock_guard<std::mutex> lk(g_mutex);
    g_weaponNames[33] = "DANGER";
    auto& vec = g_skinNames[33];
    if ((int)vec.size() < 13) vec.resize(13);
    vec[11] = "Hardcore PIVOT";
    vec[12] = "Hardcore NEXUS";
}

// ─── Public API ───────────────────────────────────────────────────────────────
static inline void Init() {
    if (g_started.exchange(true)) return;
    _injectHardcore();
    std::thread([]{ _udpReaderThread(50002, false); }).detach();
    std::thread([]{ _udpReaderThread(50003, true);  }).detach();
    std::thread([]{ _udpReaderThread(50004, false); }).detach();   // FX report
    std::thread([]{ _udpReaderThread(50005, false); }).detach();   // v5.6 emotes
    std::thread([]{ _udpReaderThread(50006, false); }).detach();   // v7.30R6 IDS status
    std::thread([]{ _udpReaderThread(50007, false); }).detach();   // v8.24 executions
}

// v7.30R6: latest ID-scan counters. ageMs = ms since the last packet
// (-1 = nothing received yet).
static inline bool GetIdsStatus(long long& names, long long& mods,
                                long long& classes, long long& methods,
                                long long& funcs, long long& live,
                                long long& saves, long long& kb,
                                long long& ageMs) {
    names  = g_idsNames.load();   mods   = g_idsMods.load();
    classes= g_idsClasses.load(); methods= g_idsMethods.load();
    funcs  = g_idsFuncs.load();   live   = g_idsLive.load();
    saves  = g_idsSaves.load();   kb     = g_idsKb.load();
    long long last = g_idsLastRxMs.load();
    ageMs = (last < 0) ? -1 : (_idsNowMs() - last);
    return names >= 0;
}

static inline bool GetSkinName(int equipId, int idx1, char* out, size_t sz) {
    std::lock_guard<std::mutex> lk(g_mutex);
    auto it = g_skinNames.find(equipId);
    if (it==g_skinNames.end()||idx1<1||idx1>(int)it->second.size()) return false;
    const std::string& s = it->second[idx1-1];
    if (s.empty()) return false;
    snprintf(out, sz, "%s", s.c_str()); return true;
}

static inline bool GetWeaponName(int equipId, char* out, size_t sz) {
    std::lock_guard<std::mutex> lk(g_mutex);
    auto it = g_weaponNames.find(equipId);
    if (it==g_weaponNames.end()) return false;
    snprintf(out, sz, "%s", it->second.c_str()); return true;
}

static inline int GetSkinCount(int equipId) {
    std::lock_guard<std::mutex> lk(g_mutex);
    auto it = g_skinNames.find(equipId);
    return it==g_skinNames.end() ? 0 : (int)it->second.size();
}

// v8.41: skin item id of a row (0 when the train carried no ids).
static inline long long GetSkinId(int equipId, int idx1) {
    std::lock_guard<std::mutex> lk(g_mutex);
    auto it = g_skinIds.find(equipId);
    if (it==g_skinIds.end()||idx1<1||idx1>(int)it->second.size()) return 0;
    return it->second[idx1-1];
}

// v8.41: the menu stores the picked skin's ITEM ID in iSkin_<equip>
// / iHeroSkin_<hero>. Ids above int32 wrap to id % 2^31 - always a
// positive value that can never collide with the small legacy idx
// (ids are 8+ digits), so older configs keep parsing as idx picks.
static inline int PickEncode841(long long sid, int fallbackIdx) {
    if (sid <= 0) return fallbackIdx;
    return (int)((unsigned long long)sid % 2147483648ULL);
}

// encoded pick -> row index (for the [equipped] marker + recents)
static inline int SkinIdxFromEncoded841(int equipId, int enc) {
    if (enc < 1000000) return enc;
    int cnt841 = GetSkinCount(equipId);
    for (int i = 1; i <= cnt841; i++)
        if (PickEncode841(GetSkinId(equipId, i), 0) == (long long)enc) return i;
    return 0;
}


// v7.21: scope catalog accessors
static inline int GetOpticCount() {
    std::lock_guard<std::mutex> lk(g_mutex);
    return (int)g_optics.size();
}
static inline int GetOpticId(int idx0) {
    std::lock_guard<std::mutex> lk(g_mutex);
    return (idx0 >= 0 && idx0 < (int)g_optics.size()) ? g_optics[idx0].first : 0;
}
static inline bool GetOpticName(int idx0, char* out, size_t sz) {
    std::lock_guard<std::mutex> lk(g_mutex);
    if (idx0 < 0 || idx0 >= (int)g_optics.size()) return false;
    snprintf(out, sz, "%s", g_optics[idx0].second.c_str());
    return true;
}

static inline bool GetHeroName(int heroId, char* out, size_t sz) {
    std::lock_guard<std::mutex> lk(g_heroMutex);
    auto it = g_heroNames.find(heroId);
    if (it==g_heroNames.end()) return false;
    snprintf(out, sz, "%s", it->second.c_str()); return true;
}

static inline bool GetHeroSkinName(int heroId, int idx1, char* out, size_t sz) {
    std::lock_guard<std::mutex> lk(g_heroMutex);
    auto it = g_heroSkinNames.find(heroId);
    if (it==g_heroSkinNames.end()||idx1<1||idx1>(int)it->second.size()) return false;
    const std::string& s = it->second[idx1-1];
    if (s.empty()) return false;
    snprintf(out, sz, "%s", s.c_str()); return true;
}

static inline int GetHeroSkinLevel(int heroId, int idx1) {
    std::lock_guard<std::mutex> lk(g_heroMutex);
    auto it = g_heroSkinLevels.find(heroId);
    if (it==g_heroSkinLevels.end()||idx1<1||idx1>(int)it->second.size()) return 0;
    return it->second[idx1-1];
}

static inline long long GetHeroSkinId(int heroId, int idx1) {
    // v8.40: the skin item id carried by the K line (0 when the
    // payload did not send one)
    std::lock_guard<std::mutex> lk(g_heroMutex);
    auto it = g_heroSkinIds.find(heroId);
    if (it==g_heroSkinIds.end()||idx1<1||idx1>(int)it->second.size()) return 0;
    return it->second[idx1-1];
}

static inline int GetHeroSkinCount(int heroId) {
    std::lock_guard<std::mutex> lk(g_heroMutex);
    auto it = g_heroSkinNames.find(heroId);
    return it==g_heroSkinNames.end() ? 0 : (int)it->second.size();
}

// v8.41: encoded id pick -> striker row index (sits here because it
// needs GetHeroSkinId + GetHeroSkinCount above).
static inline int HeroIdxFromEncoded841(int heroId, int enc) {
    if (enc < 1000000) return enc;
    int cnt841 = GetHeroSkinCount(heroId);
    for (int i = 1; i <= cnt841; i++)
        if (PickEncode841(GetHeroSkinId(heroId, i), 0) == (long long)enc) return i;
    return 0;
}

static inline std::vector<int> GetAllWeaponIds() {
    std::lock_guard<std::mutex> lk(g_mutex);
    std::vector<int> ids;
    for (auto& kv : g_weaponNames) ids.push_back(kv.first);
    std::sort(ids.begin(), ids.end());
    return ids;
}

static inline std::vector<int> GetAllHeroIds() {
    std::lock_guard<std::mutex> lk(g_heroMutex);
    std::vector<int> ids;
    for (auto& kv : g_heroNames) ids.push_back(kv.first);
    std::sort(ids.begin(), ids.end());
    return ids;
}

// Ready means a complete catalog batch (END line) arrived. Do not infer
// readiness from the maps: they are mutex-protected elsewhere, and the
// weapon map is pre-seeded with the hardcoded melee entry at Init().
static inline bool IsWeaponDataReady() { return g_dataUpdated.load(); }
static inline bool IsHeroDataReady()   { return g_heroDataUpdated.load(); }

// v5.8 telemetry (hero reader on 50003)
static inline long long GetHeroPackets() { return g_rxPackets.load(); }
static inline long long GetEmotePackets() { return g_emotePackets.load(); }
static inline long long GetEmoteBytes()   { return g_emoteBytes.load(); }
static inline bool      GetEmoteBound()   { return g_emoteBound.load(); }
static inline int       GetEmoteBindErr() { return g_emoteBindErr.load(); }
static inline long long GetHeroBytes()   { return g_rxBytes.load(); }
static inline int       GetHeroBindErr() { return g_rxBindErr.load(); }
static inline bool      GetHeroBound()   { return g_rxBound.load(); }


// ─── v5.x: weapon FX donor report ────────────────────────────────────────────
static inline int GetFxFieldCount(const char* kind) {
    std::lock_guard<std::mutex> lk(g_fxMutex);
    auto it = g_fxCount.find(kind);
    return it == g_fxCount.end() ? 0 : it->second;
}
static inline std::string GetFxSummary(const char* kind) {
    std::lock_guard<std::mutex> lk(g_fxMutex);
    auto it = g_fxSummary.find(kind);
    return it == g_fxSummary.end() ? std::string() : it->second;
}
static inline bool IsFxDataReady() { return g_fxUpdated.load(); }

// ─── v5.6+: emotes ───────────────────────────────────────────────
static inline int GetEmoteCount() {
    std::lock_guard<std::mutex> lk(g_emoteMutex); return (int)g_emotes.size();
}
static inline std::string GetEmoteName(int idx1) {
    std::lock_guard<std::mutex> lk(g_emoteMutex);
    if (idx1 < 1 || idx1 > (int)g_emotes.size() || g_emotes[idx1-1].second.empty())
        return "Emote " + std::to_string(idx1);
    return g_emotes[idx1-1].second;
}
static inline bool IsEmoteDataReady() { return g_emoteUpdated.load(); }

// ─── v8.24: executions ───────────────────────────────────────────
static inline long long GetExecPackets() { return g_execPackets.load(); }
static inline long long GetExecBytes()   { return g_execBytes.load(); }
static inline bool      GetExecBound()   { return g_execBound.load(); }
static inline int       GetExecBindErr() { return g_execBindErr.load(); }
static inline bool      IsExecDataReady() { return g_execUpdated.load(); }
static inline int GetExecHeroCount() {
    std::lock_guard<std::mutex> lk(g_execMutex);
    return (int)g_execHeroes.size();
}
static inline int GetExecHeroIdAt(int i) {
    std::lock_guard<std::mutex> lk(g_execMutex);
    if (i < 0 || i >= (int)g_execHeroes.size()) return 0;
    return g_execHeroes[i];
}
static inline std::string GetExecHeroName(int hid) {
    std::lock_guard<std::mutex> lk(g_execMutex);
    auto it = g_execHeroNames.find(hid);
    return it == g_execHeroNames.end() ? ("Hero " + std::to_string(hid)) : it->second;
}
static inline int GetExecCountFor(int hid) {
    std::lock_guard<std::mutex> lk(g_execMutex);
    auto it = g_execIds.find(hid);
    return it == g_execIds.end() ? 0 : (int)it->second.size();
}
static inline std::string GetExecNameFor(int hid, int idx1) {
    std::lock_guard<std::mutex> lk(g_execMutex);
    auto it = g_execNames.find(hid);
    if (it == g_execNames.end() || idx1 < 1 || idx1 > (int)it->second.size())
        return "Execution " + std::to_string(idx1);
    return it->second[idx1 - 1];
}

} // namespace SkinInfoSync
