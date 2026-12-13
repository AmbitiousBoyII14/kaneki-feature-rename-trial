// key.cpp — included directly by main.cpp via #include "key.cpp"
// No headers needed here; all includes come from main.cpp before this point.

//------------------------KEY SYSTEM GLOBALS-------------------------------

enum KeyState { KEY_IDLE, KEY_CHECKING, KEY_VALID, KEY_INVALID, KEY_EXPIRED, KEY_USED, KEY_ERROR };
std::atomic<KeyState> g_keyState(KEY_IDLE);
bool g_keyAuthenticated = false;
char g_keyInput[64] = {0};
char g_keyStatusMsg[128] = {0};
char g_keyExpiry[32] = {0}; 
char g_keyName[64] = {0};
std::mutex g_keyMutex;

enum GHStatus { GH_UNKNOWN, GH_CHECKING, GH_LIVE, GH_FAILED };
std::atomic<GHStatus> g_ghStatus(GH_UNKNOWN);
std::atomic<int> g_userCount(0);
bool g_imguiHidden = false;

static bool s_vkb_open  = false;
static bool vkb_shift   = false;
static bool vkb_nummode = false;

// ── Virtual keyboard generic target ─────────────────────────────────────────
static char        *s_vkb_buf         = g_keyInput;
static int          s_vkb_bufMax      = 64;
// Saved ActiveId/Window of the InputText that owns the VKB so we can
// restore focus after every key press (lets io.AddInputCharacter land).
static ImGuiID      s_vkb_restore_id  = 0;
static ImGuiWindow *s_vkb_restore_win = nullptr;

static void VKB_SetTarget(char *buf, int maxLen) {
    s_vkb_buf        = buf;
    s_vkb_bufMax     = maxLen;
    // Capture the currently-active InputText so we can restore it after VKB clicks
    s_vkb_restore_id  = GImGui->ActiveId;
    s_vkb_restore_win = GImGui->ActiveIdWindow;
}
// ─────────────────────────────────────────────────────────────────────────────

//------------------------SHOW / HIDE ANDROID SOFT KEYBOARD---------------

static void ShowKeyboard(bool show) {
    if (!g_javaVM || !g_appContext) return;
    JNIEnv *env = nullptr;
    bool attached = false;
    if (g_javaVM->GetEnv((void **)&env, JNI_VERSION_1_6) != JNI_OK) {
        g_javaVM->AttachCurrentThread(&env, nullptr);
        attached = true;
    }
    do {
        jclass ctxCls = env->FindClass("android/content/Context");
        if (!ctxCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jfieldID fid = env->GetStaticFieldID(ctxCls, "INPUT_METHOD_SERVICE", "Ljava/lang/String;");
        if (!fid || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jstring svcStr = (jstring)env->GetStaticObjectField(ctxCls, fid);
        if (!svcStr || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID getSvc = env->GetMethodID(ctxCls, "getSystemService", "(Ljava/lang/String;)Ljava/lang/Object;");
        if (!getSvc || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jobject imm = env->CallObjectMethod(g_appContext, getSvc, svcStr);
        env->DeleteLocalRef(svcStr); env->DeleteLocalRef(ctxCls);
        if (!imm || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jclass immCls = env->GetObjectClass(imm);
        if (!immCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID toggleMethod = env->GetMethodID(immCls, "toggleSoftInput", "(II)V");
        if (!toggleMethod || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        env->CallVoidMethod(imm, toggleMethod, show ? 2 : 0, show ? 0 : 1);
        if (env->ExceptionCheck()) env->ExceptionClear();
        env->DeleteLocalRef(immCls); env->DeleteLocalRef(imm);
    } while (false);
    if (env->ExceptionCheck()) env->ExceptionClear();
    if (attached) g_javaVM->DetachCurrentThread();
}

//------------------------KEY SYSTEM FUNCTIONS-------------------------------

static std::string KS_ExtractString(const std::string &json, const std::string &field) {
    std::string token = "\"" + field + "\"";
    size_t pos = json.find(token);
    if (pos == std::string::npos) return "";
    pos = json.find(":", pos + token.size());
    if (pos == std::string::npos) return "";
    pos = json.find("\"", pos + 1);
    if (pos == std::string::npos) return "";
    size_t end = json.find("\"", pos + 1);
    if (end == std::string::npos) return "";
    return json.substr(pos + 1, end - pos - 1);
}

static bool KS_ExtractBool(const std::string &json, const std::string &field) {
    std::string token = "\"" + field + "\"";
    size_t pos = json.find(token);
    if (pos == std::string::npos) return false;
    pos = json.find(":", pos + token.size());
    if (pos == std::string::npos) return false;
    pos++;
    while (pos < json.size() && (json[pos] == ' ' || json[pos] == '\t')) pos++;
    return json.compare(pos, 4, "true") == 0;
}

static std::string KS_FetchURL(const char *urlStr) {
    if (!g_javaVM) return "";
    JNIEnv *env = nullptr;
    bool attached = false;
    if (g_javaVM->GetEnv((void **)&env, JNI_VERSION_1_6) != JNI_OK) {
        g_javaVM->AttachCurrentThread(&env, nullptr);
        attached = true;
    }
    std::string result;
    do {
        if (!g_cls_URL || !g_cls_Http || !g_cls_IS) break;
        jmethodID urlInit = env->GetMethodID(g_cls_URL, "<init>", "(Ljava/lang/String;)V");
        if (!urlInit || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jstring jUrl = env->NewStringUTF(urlStr);
        jobject urlObj = env->NewObject(g_cls_URL, urlInit, jUrl);
        env->DeleteLocalRef(jUrl);
        if (!urlObj || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID openConn = env->GetMethodID(g_cls_URL, "openConnection", "()Ljava/net/URLConnection;");
        if (!openConn || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jobject connObj = env->CallObjectMethod(urlObj, openConn);
        env->DeleteLocalRef(urlObj);
        if (!connObj || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID setConnTO = env->GetMethodID(g_cls_Http, "setConnectTimeout", "(I)V");
        if (setConnTO && !env->ExceptionCheck()) env->CallVoidMethod(connObj, setConnTO, (jint)15000);
        if (env->ExceptionCheck()) env->ExceptionClear();
        jmethodID setReadTO = env->GetMethodID(g_cls_Http, "setReadTimeout", "(I)V");
        if (setReadTO && !env->ExceptionCheck()) env->CallVoidMethod(connObj, setReadTO, (jint)15000);
        if (env->ExceptionCheck()) env->ExceptionClear();
        jmethodID setRedir = env->GetMethodID(g_cls_Http, "setInstanceFollowRedirects", "(Z)V");
        if (setRedir && !env->ExceptionCheck()) env->CallVoidMethod(connObj, setRedir, (jboolean)JNI_TRUE);
        if (env->ExceptionCheck()) env->ExceptionClear();
        jmethodID setReqProp = env->GetMethodID(g_cls_Http, "setRequestProperty", "(Ljava/lang/String;Ljava/lang/String;)V");
        if (setReqProp && !env->ExceptionCheck()) {
            jstring hKey = env->NewStringUTF("User-Agent");
            jstring hVal = env->NewStringUTF("Mozilla/5.0");
            env->CallVoidMethod(connObj, setReqProp, hKey, hVal);
            env->DeleteLocalRef(hKey); env->DeleteLocalRef(hVal);
        }
        if (env->ExceptionCheck()) env->ExceptionClear();
        jmethodID getIS = env->GetMethodID(g_cls_Http, "getInputStream", "()Ljava/io/InputStream;");
        if (!getIS || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jobject isObj = env->CallObjectMethod(connObj, getIS);
        if (!isObj || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID readMeth = env->GetMethodID(g_cls_IS, "read", "([B)I");
        if (!readMeth || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jbyteArray buf = env->NewByteArray(8192);
        jint n;
        while ((n = env->CallIntMethod(isObj, readMeth, buf)) > 0) {
            if (env->ExceptionCheck()) { env->ExceptionClear(); break; }
            jbyte *bytes = env->GetByteArrayElements(buf, nullptr);
            result.append((char *)bytes, (size_t)n);
            env->ReleaseByteArrayElements(buf, bytes, JNI_ABORT);
        }
        env->DeleteLocalRef(buf);
        env->DeleteLocalRef(isObj);
        env->DeleteLocalRef(connObj);
    } while (false);
    if (env->ExceptionCheck()) env->ExceptionClear();
    if (attached) g_javaVM->DetachCurrentThread();
    return result;
}

static void *KS_ValidateThread(void *arg) {
    char *key = (char *)arg;
    g_keyState = KEY_CHECKING;
    snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "[1/4] Connecting to the server...");
    std::string json = KS_FetchURL(OBFUSCATE("https://github.com/AmbitiousBoyII14/keys/raw/main/key.json"));
    if (json.empty()) {
        snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "ERROR: Could not reach the server. Check internet.");
        g_keyState = KEY_ERROR;
        free(arg); return nullptr;
    }
    snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "[2/4] Server reached! Keys loaded (%d bytes).", (int)json.size());
    usleep(300000);
    snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "[3/4] Searching for your key...");
    usleep(200000);
    std::string searchKey = "\"" + std::string(key) + "\"";
    size_t keyPos = json.find(searchKey);
    if (keyPos == std::string::npos) {
        snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "INVALID: Key not found in database.");
        g_keyState = KEY_INVALID;
        free(arg); return nullptr;
    }
    size_t blockStart = json.find("{", keyPos);
    size_t blockEnd   = json.find("}", blockStart);
    if (blockStart == std::string::npos || blockEnd == std::string::npos) {
        snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "INVALID: Key entry is malformed.");
        g_keyState = KEY_INVALID;
        free(arg); return nullptr;
    }
    snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "[4/4] Key found! Checking validity...");
    usleep(200000);
    std::string block = json.substr(blockStart, blockEnd - blockStart + 1);
    std::string expiry = KS_ExtractString(block, "expiry");
    bool used = KS_ExtractBool(block, "used");
    if (used) {
        snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "DENIED: Key already used on another device!");
        g_keyState = KEY_USED;
        free(arg); return nullptr;
    }
    if (!expiry.empty()) {
        int yr = 0, mo = 0, dy = 0;
        sscanf(expiry.c_str(), "%d-%d-%d", &yr, &mo, &dy);
        struct tm expTm = {0};
        expTm.tm_year = yr - 1900; expTm.tm_mon = mo - 1; expTm.tm_mday = dy;
        expTm.tm_hour = 23; expTm.tm_min = 59; expTm.tm_sec = 59;
        time_t expTime = mktime(&expTm);
        if (time(nullptr) > expTime) {
            snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "EXPIRED: Key expired on %s.", expiry.c_str());
            g_keyState = KEY_EXPIRED;
            free(arg); return nullptr;
        }
    }
    snprintf(g_keyStatusMsg, sizeof(g_keyStatusMsg), "VALID! Welcome! Expires: %s", expiry.c_str());
    g_keyAuthenticated = true;
    g_keyState = KEY_VALID;
    strncpy(g_keyExpiry, expiry.c_str(), 31); g_keyExpiry[31] = '\0';
    strncpy(g_keyName, key, 63);              g_keyName[63]   = '\0';
    std::ofstream kf("/sdcard/mod_key.txt");
    if (kf.is_open()) { kf << key; kf.close(); }
    free(arg); return nullptr;
}

static std::string KS_GetClipboard() {
    if (!g_javaVM || !g_appContext) return "";
    JNIEnv *env = nullptr;
    bool attached = false;
    if (g_javaVM->GetEnv((void **)&env, JNI_VERSION_1_6) != JNI_OK) {
        g_javaVM->AttachCurrentThread(&env, nullptr);
        attached = true;
    }
    std::string result;
    {
        jclass loopCls = env->FindClass("android/os/Looper");
        if (loopCls && !env->ExceptionCheck()) {
            jmethodID myLooper = env->GetStaticMethodID(loopCls, "myLooper", "()Landroid/os/Looper;");
            if (myLooper && !env->ExceptionCheck()) {
                jobject existing = env->CallStaticObjectMethod(loopCls, myLooper);
                if (env->ExceptionCheck()) env->ExceptionClear();
                if (!existing) {
                    jmethodID prep = env->GetStaticMethodID(loopCls, "prepare", "()V");
                    if (prep && !env->ExceptionCheck()) env->CallStaticVoidMethod(loopCls, prep);
                    if (env->ExceptionCheck()) env->ExceptionClear();
                }
            } else { if (env->ExceptionCheck()) env->ExceptionClear(); }
            env->DeleteLocalRef(loopCls);
        } else { if (env->ExceptionCheck()) env->ExceptionClear(); }
    }
    do {
        jclass ctxCls = env->FindClass("android/content/Context");
        if (!ctxCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jfieldID fid = env->GetStaticFieldID(ctxCls, "CLIPBOARD_SERVICE", "Ljava/lang/String;");
        if (!fid || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jstring svcStr = (jstring)env->GetStaticObjectField(ctxCls, fid);
        if (!svcStr || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID getSvc = env->GetMethodID(ctxCls, "getSystemService", "(Ljava/lang/String;)Ljava/lang/Object;");
        if (!getSvc || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jobject cm = env->CallObjectMethod(g_appContext, getSvc, svcStr);
        env->DeleteLocalRef(svcStr); env->DeleteLocalRef(ctxCls);
        if (!cm || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jclass cmCls = env->FindClass("android/content/ClipboardManager");
        if (!cmCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID hasPrim = env->GetMethodID(cmCls, "hasPrimaryClip", "()Z");
        if (!hasPrim || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jboolean has = env->CallBooleanMethod(cm, hasPrim);
        if (env->ExceptionCheck()) { env->ExceptionClear(); break; }
        if (!has) break;
        jmethodID getPrim = env->GetMethodID(cmCls, "getPrimaryClip", "()Landroid/content/ClipData;");
        if (!getPrim || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jobject clipData = env->CallObjectMethod(cm, getPrim);
        env->DeleteLocalRef(cmCls);
        if (!clipData || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jclass cdCls = env->FindClass("android/content/ClipData");
        if (!cdCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID getItem = env->GetMethodID(cdCls, "getItemAt", "(I)Landroid/content/ClipData$Item;");
        if (!getItem || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jobject item = env->CallObjectMethod(clipData, getItem, (jint)0);
        env->DeleteLocalRef(cdCls);
        if (!item || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jclass itemCls = env->FindClass("android/content/ClipData$Item");
        if (!itemCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID getText = env->GetMethodID(itemCls, "getText", "()Ljava/lang/CharSequence;");
        if (!getText || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jobject cs = env->CallObjectMethod(item, getText);
        env->DeleteLocalRef(itemCls);
        if (!cs || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jclass objCls = env->FindClass("java/lang/Object");
        if (!objCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID toStr = env->GetMethodID(objCls, "toString", "()Ljava/lang/String;");
        if (!toStr || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jstring str = (jstring)env->CallObjectMethod(cs, toStr);
        env->DeleteLocalRef(objCls);
        if (!str || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        const char *chars = env->GetStringUTFChars(str, nullptr);
        if (chars) { result = chars; env->ReleaseStringUTFChars(str, chars); }
    } while (false);
    if (env->ExceptionCheck()) env->ExceptionClear();
    if (attached) g_javaVM->DetachCurrentThread();
    return result;
}

static void KS_StartValidation(const char *key) {
    char *copy = (char *)malloc(64);
    strncpy(copy, key, 63); copy[63] = '\0';
    pthread_t t;
    pthread_create(&t, nullptr, KS_ValidateThread, copy);
    pthread_detach(t);
}

static int KS_CountUsers(const std::string &json) {
    int count = 0;
    size_t pos = 0;
    while ((pos = json.find("\"expiry\"", pos)) != std::string::npos) {
        count++;
        pos += 8;
    }
    return count;
}

static void *KS_PingThread(void *) {
    g_ghStatus = GH_CHECKING;
    std::string result = KS_FetchURL(OBFUSCATE("https://github.com/AmbitiousBoyII14/keys/raw/main/key.json"));
    if (result.empty()) {
        g_ghStatus = GH_FAILED;
    } else {
        g_ghStatus  = GH_LIVE;
        g_userCount = KS_CountUsers(result);
    }
    return nullptr;
}

static void KS_StartPing() {
    pthread_t t;
    pthread_create(&t, nullptr, KS_PingThread, nullptr);
    pthread_detach(t);
}

static void KS_LoadSavedKey() {
    std::ifstream kf("/sdcard/mod_key.txt");
    if (!kf.is_open()) return;
    std::string saved; kf >> saved; kf.close();
    if (saved.empty() || saved.size() >= 64) return;
    strncpy(g_keyInput, saved.c_str(), 63);
    KS_StartValidation(g_keyInput);
}

static void KS_OpenURL(const char *url) {
    if (!g_javaVM || !g_appContext) return;
    JNIEnv *env = nullptr;
    bool attached = false;
    if (g_javaVM->GetEnv((void **)&env, JNI_VERSION_1_6) != JNI_OK) {
        g_javaVM->AttachCurrentThread(&env, nullptr);
        attached = true;
    }
    do {
        jclass uriCls = env->FindClass("android/net/Uri");
        if (!uriCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID parseMid = env->GetStaticMethodID(uriCls, "parse", "(Ljava/lang/String;)Landroid/net/Uri;");
        if (!parseMid || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jstring jUrl = env->NewStringUTF(url);
        jobject uri = env->CallStaticObjectMethod(uriCls, parseMid, jUrl);
        env->DeleteLocalRef(jUrl);
        if (!uri || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jclass intentCls = env->FindClass("android/content/Intent");
        if (!intentCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jfieldID actionViewFid = env->GetStaticFieldID(intentCls, "ACTION_VIEW", "Ljava/lang/String;");
        if (!actionViewFid || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jstring actionView = (jstring)env->GetStaticObjectField(intentCls, actionViewFid);
        jmethodID intentInit = env->GetMethodID(intentCls, "<init>", "(Ljava/lang/String;Landroid/net/Uri;)V");
        if (!intentInit || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jobject intent = env->NewObject(intentCls, intentInit, actionView, uri);
        if (!intent || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID addFlags = env->GetMethodID(intentCls, "addFlags", "(I)Landroid/content/Intent;");
        if (addFlags && !env->ExceptionCheck())
            env->CallObjectMethod(intent, addFlags, (jint)0x10000000);
        if (env->ExceptionCheck()) env->ExceptionClear();
        jclass ctxCls = env->FindClass("android/content/Context");
        if (!ctxCls || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        jmethodID startActivity = env->GetMethodID(ctxCls, "startActivity", "(Landroid/content/Intent;)V");
        if (!startActivity || env->ExceptionCheck()) { env->ExceptionClear(); break; }
        env->CallVoidMethod(g_appContext, startActivity, intent);
        if (env->ExceptionCheck()) env->ExceptionClear();
    } while (false);
    if (env->ExceptionCheck()) env->ExceptionClear();
    if (attached) g_javaVM->DetachCurrentThread();
}

//------------------------KEY SCREEN UI-------------------------------

static void KS_DrawScreen() {
    ImGuiIO& io = ImGui::GetIO();
    const float W = ImMax(180.0f, ImMin(560.0f, io.DisplaySize.x - 20.0f));
    const float H = ImMax(180.0f, ImMin(580.0f, io.DisplaySize.y - 20.0f));

    ImGui::SetNextWindowPos(
        ImVec2(ImMax(10.0f, (io.DisplaySize.x - W) * 0.5f),
               ImMax(10.0f, (io.DisplaySize.y - H) * 0.5f)), ImGuiCond_Always);
    ImGui::SetNextWindowSize(ImVec2(W, H), ImGuiCond_Always);

    // Match the main graphite / sea-glass shell; retain the same nominal size.
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding,  ImVec2(22.0f, 18.0f));
    ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding,  8.0f);
    ImGui::PushStyleVar(ImGuiStyleVar_FramePadding,   ImVec2(12.0f, 13.0f));
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing,    ImVec2(10.0f, 12.0f));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowBorderSize, 1.0f);
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(.035f,.047f,.062f,1.f));
    ImGui::PushStyleColor(ImGuiCol_Border, ImVec4(.15f,.20f,.24f,.92f));
    ImGui::PushStyleColor(ImGuiCol_Text, ImVec4(.91f,.94f,.96f,1.f));
    ImGui::PushStyleColor(ImGuiCol_TextDisabled, ImVec4(.52f,.59f,.65f,1.f));

    ImGui::Begin("##ks_win", nullptr,
        ImGuiWindowFlags_NoTitleBar  |
        ImGuiWindowFlags_NoResize    |
        ImGuiWindowFlags_NoMove);

    g_window = ImGui::GetCurrentWindow();
    ImGui::PopStyleColor(4);
    ImGui::PopStyleVar(5);

    static bool s_keyLoaded = false;
    if (!s_keyLoaded) { s_keyLoaded = true; KS_StartPing(); }

    // ── HIDE button (top-right corner) ────────────────────────────────────────
    {
        ImVec2 wp = ImGui::GetWindowPos();
        float  ww = ImGui::GetWindowWidth();
        ImVec2 bSz = ImVec2(52.0f, 24.0f);
        ImVec2 bMin = ImVec2(wp.x + ww - bSz.x - 12.0f, wp.y + 12.0f);
        ImVec2 bMax = ImVec2(bMin.x + bSz.x, bMin.y + bSz.y);
        bool hov = ImGui::IsMouseHoveringRect(bMin, bMax, false);
        ImDrawList *fdl = ImGui::GetForegroundDrawList();
        fdl->AddRectFilled(bMin, bMax, hov ? IM_COL32(66,150,250,220) : IM_COL32(200,215,245,220), 5.0f);
        fdl->AddRect(bMin, bMax, IM_COL32(66, 150, 250, 200), 5.0f, 0, 1.2f);
        const char *htxt = "HIDE";
        ImVec2 ts = ImGui::CalcTextSize(htxt);
        fdl->AddText(ImVec2(bMin.x + (bSz.x - ts.x) * 0.5f, bMin.y + (bSz.y - ts.y) * 0.5f),
            hov ? IM_COL32(255,255,255,255) : IM_COL32(30,60,130,255), htxt);
        if (hov && io.MouseReleased[0]) g_imguiHidden = true;
    }

    // ── Logo / Title area ─────────────────────────────────────────────────────
    ImGui::Spacing();
    {
        // Glowing title bar drawn with DrawList
        ImDrawList *dl = ImGui::GetWindowDrawList();
        ImVec2 titlePos = ImGui::GetCursorScreenPos();
        float  titleW   = W - 44.0f;
        float  titleH   = 54.0f;

        // Graphite title card with a quiet sea-glass accent.
        dl->AddRectFilled(titlePos,
            ImVec2(titlePos.x + titleW, titlePos.y + titleH),
            IM_COL32(14, 23, 30, 255), 10.0f);
        dl->AddRectFilled(titlePos,
            ImVec2(titlePos.x + 4.0f, titlePos.y + titleH),
            IM_COL32(82, 196, 174, 255), 2.0f);
        dl->AddRect(titlePos,
            ImVec2(titlePos.x + titleW, titlePos.y + titleH),
            IM_COL32(38, 58, 64, 255), 10.0f, 0, 1.0f);

        const char *title1 = "@TreackyModz";
        const char *title2 = "License Activation";
        float t1w = ImGui::CalcTextSize(title1).x;
        float t2w = ImGui::CalcTextSize(title2).x;
        float cx  = titlePos.x + titleW * 0.5f;
        float lh  = ImGui::GetTextLineHeight();
        float gap  = 4.0f;
        float totalH = lh * 2 + gap;
        float ty  = titlePos.y + (titleH - totalH) * 0.5f;
        dl->AddText(ImVec2(cx - t1w * 0.5f, ty),
            IM_COL32(191, 231, 220, 255), title1);
        dl->AddText(ImVec2(cx - t2w * 0.5f, ty + lh + gap),
            IM_COL32(137, 158, 165, 255), title2);

        ImGui::Dummy(ImVec2(titleW, titleH));
    }
    ImGui::Spacing();

    // ── Server status bar ─────────────────────────────────────────────────────
    {
        GHStatus gh = g_ghStatus.load();
        ImVec2 barPos = ImGui::GetCursorScreenPos();
        float  barW   = W - 44.0f;
        float  barH   = 36.0f;
        ImDrawList *dl = ImGui::GetWindowDrawList();

        ImU32 bgCol, dotCol, borderCol;
        const char *label;
        if (gh == GH_UNKNOWN || gh == GH_CHECKING) {
            bgCol     = IM_COL32(48, 39, 18, 255);
            dotCol    = IM_COL32(232, 181, 75, 255);
            borderCol = IM_COL32(118, 91, 39, 255);
            label     = "Connecting to server...";
        } else if (gh == GH_LIVE) {
            bgCol     = IM_COL32(18, 48, 41, 255);
            dotCol    = IM_COL32(82, 206, 164, 255);
            borderCol = IM_COL32(40, 111, 89, 255);
            label     = "Server Online";
        } else {
            bgCol     = IM_COL32(54, 27, 31, 255);
            dotCol    = IM_COL32(225, 92, 102, 255);
            borderCol = IM_COL32(119, 49, 57, 255);
            label     = "Server Offline";
        }

        dl->AddRectFilled(barPos, ImVec2(barPos.x + barW, barPos.y + barH), bgCol, 7.0f);
        dl->AddRect(barPos, ImVec2(barPos.x + barW, barPos.y + barH), borderCol, 7.0f, 0, 1.0f);

        float dotR = 5.5f;
        ImVec2 dotC = ImVec2(barPos.x + 16.0f, barPos.y + barH * 0.5f);
        dl->AddCircleFilled(dotC, dotR, dotCol);

        // Dark text on white background
        ImVec2 textP = ImVec2(dotC.x + dotR + 10.0f, barPos.y + (barH - ImGui::GetTextLineHeight()) * 0.5f);
        dl->AddText(textP, IM_COL32(30, 30, 50, 230), label);

        if (gh == GH_LIVE) {
            int uc = g_userCount.load();
            if (uc > 0) {
                char ubuf[32];
                snprintf(ubuf, sizeof(ubuf), "%d active keys", uc);
                float tw = ImGui::CalcTextSize(ubuf).x;
                dl->AddText(
                    ImVec2(barPos.x + barW - tw - 12.0f, barPos.y + (barH - ImGui::GetTextLineHeight()) * 0.5f),
                    IM_COL32(40, 100, 210, 220), ubuf);
            }
        }
        ImGui::Dummy(ImVec2(barW, barH));
    }
    ImGui::Spacing();

    // ── Subtitle ──────────────────────────────────────────────────────────────
    {
        const char *sub = "Enter your license key to unlock the mod menu";
        float tw = ImGui::CalcTextSize(sub).x;
        ImGui::SetCursorPosX((W - tw) * 0.5f);
        ImGui::TextDisabled("%s", sub);
    }
    ImGui::Spacing();
// ── Key InputText ─────────────────────────────────────────────────────────
{
    KeyState state = g_keyState.load();
    bool busy = (state == KEY_CHECKING);

    // Highlight border based on state
    ImVec4 frameBg = ImVec4(0.12f, 0.15f, 0.22f, 1.0f);
    if      (state == KEY_VALID)   frameBg = ImVec4(0.05f, 0.22f, 0.10f, 1.0f);
    else if (state == KEY_INVALID || state == KEY_EXPIRED || state == KEY_USED || state == KEY_ERROR)
                                   frameBg = ImVec4(0.22f, 0.06f, 0.06f, 1.0f);
    else if (state == KEY_CHECKING)frameBg = ImVec4(0.15f, 0.15f, 0.06f, 1.0f);

    // Match the login field to the graphite status card and preserve readable input text.
    ImGui::PushStyleColor(ImGuiCol_FrameBg, frameBg);
    ImGui::PushStyleColor(ImGuiCol_FrameBgHovered, ImVec4(.11f,.16f,.18f,1.f));
    ImGui::PushStyleColor(ImGuiCol_FrameBgActive, ImVec4(.12f,.20f,.21f,1.f));
    ImGui::PushStyleColor(ImGuiCol_Text, ImVec4(.92f,.96f,.95f,1.f));
    ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding, 8.0f);
    ImGui::PushStyleVar(ImGuiStyleVar_FramePadding,  ImVec2(14.0f, 15.0f));
    ImGui::SetNextItemWidth(W - 44.0f);

    if (busy) ImGui::BeginDisabled();

    // No ReadOnly — keep focus so io.AddInputCharacter() from VKB lands here.
    ImGui::InputText(
        "##keyin", g_keyInput, sizeof(g_keyInput),
        ImGuiInputTextFlags_Password
    );

    // Open VKB when this field is tapped. Keep focus (don't zero ActiveId).
    if (!s_vkb_open && ImGui::IsItemActivated()) {
        VKB_SetTarget(g_keyInput, (int)sizeof(g_keyInput));
        s_vkb_open = true;
    }

    if (busy) ImGui::EndDisabled();
    ImGui::PopStyleVar(2);
    ImGui::PopStyleColor(4);  // Pop all 4 colors (the white backgrounds + text color)
}
ImGui::Spacing();
    // ── LOGIN + PASTE + GET KEY row ───────────────────────────────────────────
    {
        KeyState state = g_keyState.load();
        bool busy = (state == KEY_CHECKING);

        const float gap     = 8.0f;
        const float totalW  = W - 44.0f;
        const float loginW  = totalW * 0.50f;
        const float pasteW  = totalW * 0.22f;
        const float getKeyW = totalW - loginW - pasteW - gap * 2.0f;
        const float btnH    = 54.0f;

        // LOGIN button
        ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding, 8.0f);
        ImGui::PushStyleVar(ImGuiStyleVar_FramePadding,  ImVec2(10.0f, 15.0f));
        ImGui::PushStyleColor(ImGuiCol_Button,        ImVec4(.12f,.43f,.38f,1.f));
        ImGui::PushStyleColor(ImGuiCol_ButtonHovered, ImVec4(.16f,.57f,.49f,1.f));
        ImGui::PushStyleColor(ImGuiCol_ButtonActive,  ImVec4(.10f,.34f,.31f,1.f));
        ImGui::PushStyleColor(ImGuiCol_Text,          ImVec4(1.0f,  1.0f,  1.0f,  1.0f));

        if (busy) ImGui::BeginDisabled();
        if (ImGui::Button(busy ? "Verifying..." : "  Login  ", ImVec2(loginW, btnH))
                && strlen(g_keyInput) > 0)
            KS_StartValidation(g_keyInput);
        if (busy) ImGui::EndDisabled();

        ImGui::PopStyleColor(4);
        ImGui::PopStyleVar(2);
        ImGui::SameLine(0.0f, gap);

        // PASTE button — white theme
        ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding, 8.0f);
        ImGui::PushStyleVar(ImGuiStyleVar_FramePadding,  ImVec2(10.0f, 15.0f));
        ImGui::PushStyleColor(ImGuiCol_Button,        ImVec4(.09f,.13f,.16f,1.f));
        ImGui::PushStyleColor(ImGuiCol_ButtonHovered, ImVec4(.12f,.20f,.22f,1.f));
        ImGui::PushStyleColor(ImGuiCol_ButtonActive,  ImVec4(.10f,.24f,.24f,1.f));
        ImGui::PushStyleColor(ImGuiCol_Text,          ImVec4(.78f,.87f,.87f,1.f));

        if (ImGui::Button("Paste", ImVec2(pasteW, btnH))) {
            std::string clip = KS_GetClipboard();
            if (!clip.empty() && clip.size() < 64) {
                strncpy(g_keyInput, clip.c_str(), 63);
                g_keyInput[63] = '\0';
            }
        }

        ImGui::PopStyleColor(4);
        ImGui::PopStyleVar(2);
        ImGui::SameLine(0.0f, gap);

        // GET KEY button — white theme
        ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding, 8.0f);
        ImGui::PushStyleVar(ImGuiStyleVar_FramePadding,  ImVec2(10.0f, 15.0f));
        ImGui::PushStyleColor(ImGuiCol_Button,        ImVec4(.09f,.13f,.16f,1.f));
        ImGui::PushStyleColor(ImGuiCol_ButtonHovered, ImVec4(.12f,.20f,.22f,1.f));
        ImGui::PushStyleColor(ImGuiCol_ButtonActive,  ImVec4(.10f,.24f,.24f,1.f));
        ImGui::PushStyleColor(ImGuiCol_Text,          ImVec4(.78f,.87f,.87f,1.f));

        if (ImGui::Button("Get Key", ImVec2(getKeyW, btnH)))
            KS_OpenURL(OBFUSCATE("https://www.youtube.com/@TreackyModz"));

        ImGui::PopStyleColor(4);
        ImGui::PopStyleVar(2);
    }

    // ── Status message ────────────────────────────────────────────────────────
    ImGui::Spacing();
    {
        KeyState state = g_keyState.load();
        if (state != KEY_IDLE) {
            ImVec4 col;
            if      (state == KEY_CHECKING) col = ImVec4(1.0f, 0.80f, 0.0f, 1.0f);
            else if (state == KEY_VALID)    col = ImVec4(0.1f, 0.90f, 0.3f, 1.0f);
            else                            col = ImVec4(1.0f, 0.30f, 0.30f, 1.0f);

            float tw    = ImGui::CalcTextSize(g_keyStatusMsg).x;
            float avail = W - 44.0f;
            if (tw < avail)
                ImGui::SetCursorPosX(ImGui::GetCursorPosX() + (avail - tw) * 0.5f);
            ImGui::TextColored(col, "%s", g_keyStatusMsg);
        }
    }
    ImGui::Spacing();
    ImGui::Separator();
    ImGui::Spacing();

    // ── Footer: channel link ──────────────────────────────────────────────────
    {
        ImDrawList *dl   = ImGui::GetWindowDrawList();
        const float bannerW = W - 44.0f;
        const float bannerH = 64.0f;
        ImVec2 bPos = ImGui::GetCursorScreenPos();

        // White-theme footer banner
        dl->AddRectFilled(bPos,
            ImVec2(bPos.x + bannerW, bPos.y + bannerH),
            IM_COL32(14, 23, 30, 255), 10.0f);
        dl->AddRect(bPos,
            ImVec2(bPos.x + bannerW, bPos.y + bannerH),
            IM_COL32(38, 58, 64, 255), 10.0f, 0, 1.0f);
        // Accent pill
        dl->AddRectFilled(bPos, ImVec2(bPos.x + 4.0f, bPos.y + bannerH), IM_COL32(82, 196, 174, 255), 2.0f);

        float lh = ImGui::GetTextLineHeight();
        float ty = bPos.y + (bannerH - lh * 2.0f - 4.0f) * 0.5f;
        dl->AddText(ImVec2(bPos.x + 14.0f, ty),
            IM_COL32(225, 235, 235, 255), "Need a key? Subscribe for free keys!");
        dl->AddText(ImVec2(bPos.x + 14.0f, ty + lh + 4.0f),
            IM_COL32(137, 226, 199, 255), "youtube.com/@TreackyModz");

        const float btnW = 80.0f, btnH2 = 30.0f;
        ImVec2 btnMin = ImVec2(bPos.x + bannerW - btnW - 10.0f, bPos.y + (bannerH - btnH2) * 0.5f);
        ImVec2 btnMax = ImVec2(btnMin.x + btnW, btnMin.y + btnH2);
        dl->AddRectFilled(btnMin, btnMax, IM_COL32(48, 129, 113, 255), 7.0f);
        ImVec2 ts = ImGui::CalcTextSize("Open >");
        dl->AddText(ImVec2(btnMin.x + (btnW - ts.x) * 0.5f, btnMin.y + (btnH2 - ts.y) * 0.5f),
            IM_COL32(255, 255, 255, 255), "Open >");

        ImGui::InvisibleButton("##footer", ImVec2(bannerW, bannerH));
        if (ImGui::IsItemClicked())
            KS_OpenURL(OBFUSCATE("https://www.youtube.com/@TreackyModz"));
    }

    ImGui::End();
}

//------------------------VIRTUAL KEYBOARD-------------------------------

static void DrawVirtualKeyboard() {
    ImGuiIO& io = ImGui::GetIO();
    if (io.WantTextInput) s_vkb_open = true;
    if (!s_vkb_open) { g_vkb_window = nullptr; return; }

    const float SW   = io.DisplaySize.x;
    const float SH   = io.DisplaySize.y;
    const float WPad = 6.0f;
    const float IPad = 4.0f;
    const float KW   = SW * 0.88f;
    const float rowW = KW - 2.0f * WPad;
    const float kw   = (rowW - 9.0f * IPad) / 10.0f;
    const float kh   = kw * 1.0f;
    const float bigKey = (rowW - 7.0f * kw - 8.0f * IPad) * 0.5f;
    const float spaceW = rowW - 2.0f * bigKey - 2.0f * IPad;
    const float winH   = 2.0f * WPad + 4.0f * kh + 3.0f * IPad;
    const float safeBottom = SH * 0.09f;

    ImGui::SetNextWindowPos(ImVec2((SW - KW) * 0.5f, SH - winH - safeBottom), ImGuiCond_FirstUseEver);
    ImGui::SetNextWindowSize(ImVec2(KW, winH), ImGuiCond_FirstUseEver);
    ImGui::SetNextWindowBgAlpha(0.97f);

    ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding, 8.0f);
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding,  ImVec2(WPad, WPad));
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing,    ImVec2(IPad, IPad));

    ImGuiWindowFlags flags =
        ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoScrollbar |
        ImGuiWindowFlags_NoScrollWithMouse | ImGuiWindowFlags_NoCollapse |
        ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus |
        ImGuiWindowFlags_NoFocusOnAppearing | ImGuiWindowFlags_NoNav |
        ImGuiWindowFlags_NoTitleBar;

    bool open = ImGui::Begin("##vkb", nullptr, flags);
    ImGui::PopStyleVar(3);

    if (!open) { ImGui::End(); g_vkb_window = nullptr; return; }
    g_vkb_window = ImGui::GetCurrentWindow();

    // ── VKB focus-restore helper ──────────────────────────────────────────────
    // After every VKB button click the button briefly steals ActiveId.
    // Calling this immediately after a click restores the original InputText
    // as the active widget so io.AddInputCharacter() is consumed next frame.
    auto RestoreFocus = [&]() {
        if (s_vkb_restore_id && s_vkb_restore_win) {
            GImGui->ActiveId       = s_vkb_restore_id;
            GImGui->ActiveIdWindow = s_vkb_restore_win;
        }
    };

    // ── Key: send char to ImGui IO AND restore InputText focus ───────────────
    auto Key = [&](const char* lbl, unsigned int ch, float w) {
        if (ImGui::Button(lbl, ImVec2(w, kh))) {
            if (ch && ch < 128) {
                io.AddInputCharacter(ch);   // queued in g.InputEventsQueue
                RestoreFocus();             // re-activate the InputText widget
                if (vkb_shift) vkb_shift = false;
            }
        }
        ImGui::SameLine(0.0f, IPad);
    };

    auto Bksp = [&](float w) {
        if (ImGui::Button("\xe2\x8c\xab", ImVec2(w, kh))) {
            io.AddKeyEvent(ImGuiKey_Backspace, true);
            io.AddKeyEvent(ImGuiKey_Backspace, false);
            RestoreFocus();
        }
        ImGui::SameLine(0.0f, IPad);
    };

    if (!vkb_nummode) {
        const char* r1 = "qwertyuiop";
        for (int i = 0; i < 10; i++) {
            char lbl[3] = {0}; lbl[0] = vkb_shift ? (char)(r1[i]-'a'+'A') : r1[i];
            Key(lbl, (unsigned int)lbl[0], kw);
        }
        ImGui::NewLine();

        const char* r2 = "asdfghjkl";
        ImGui::SetCursorPosX(WPad + (kw + IPad) * 0.5f);
        for (int i = 0; i < 9; i++) {
            char lbl[3] = {0}; lbl[0] = vkb_shift ? (char)(r2[i]-'a'+'A') : r2[i];
            Key(lbl, (unsigned int)lbl[0], kw);
        }
        ImGui::NewLine();

        const char* r3 = "zxcvbnm";
        if (ImGui::Button(vkb_shift ? "[^]" : "[ ]", ImVec2(bigKey, kh))) vkb_shift = !vkb_shift;
        ImGui::SameLine(0.0f, IPad);
        for (int i = 0; i < 7; i++) {
            char lbl[3] = {0}; lbl[0] = vkb_shift ? (char)(r3[i]-'a'+'A') : r3[i];
            Key(lbl, (unsigned int)lbl[0], kw);
        }
        Bksp(bigKey);
        ImGui::NewLine();

        if (ImGui::Button("123", ImVec2(bigKey, kh))) { vkb_nummode = true; vkb_shift = false; }
        ImGui::SameLine(0.0f, IPad);
        Key("SPACE", ' ', spaceW);
        if (ImGui::Button("OK", ImVec2(bigKey, kh))) {
            io.AddKeyEvent(ImGuiKey_Enter, true);
            io.AddKeyEvent(ImGuiKey_Enter, false);
            GImGui->ActiveId = 0; GImGui->ActiveIdWindow = nullptr;
            s_vkb_open = false;
        }
        ImGui::NewLine();
    } else {
        const char* n1   = "1234567890";
        const char* s1   = "!@#$%^&*()";
        const char* row2 = "-_=+[]{}|;";
        const char* row3 = "':\",./<>?`";
        const char* row1 = vkb_shift ? s1 : n1;
        for (int i = 0; i < 10; i++) {
            char lbl[3] = {0}; lbl[0] = row1[i];
            Key(lbl, (unsigned int)lbl[0], kw);
        }
        ImGui::NewLine();
        for (int i = 0; i < 10; i++) {
            char lbl[3] = {0}; lbl[0] = row2[i];
            Key(lbl, (unsigned int)lbl[0], kw);
        }
        ImGui::NewLine();
        if (ImGui::Button(vkb_shift ? "[!]" : "[1]", ImVec2(bigKey, kh))) vkb_shift = !vkb_shift;
        ImGui::SameLine(0.0f, IPad);
        for (int i = 0; i < 7; i++) {
            char lbl[3] = {0}; lbl[0] = row3[i];
            Key(lbl, (unsigned int)lbl[0], kw);
        }
        Bksp(bigKey);
        ImGui::NewLine();
        if (ImGui::Button("ABC", ImVec2(bigKey, kh))) { vkb_nummode = false; vkb_shift = false; }
        ImGui::SameLine(0.0f, IPad);
        Key("SPACE", ' ', spaceW);
        if (ImGui::Button("OK", ImVec2(bigKey, kh))) {
            io.AddKeyEvent(ImGuiKey_Enter, true);
            io.AddKeyEvent(ImGuiKey_Enter, false);
            GImGui->ActiveId = 0; GImGui->ActiveIdWindow = nullptr;
            s_vkb_open = false;
        }
        ImGui::NewLine();
    }

    ImGui::End();
}
