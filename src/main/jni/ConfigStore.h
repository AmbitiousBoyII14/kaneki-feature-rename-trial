#pragma once
// v8.41 (Eclipse): small, host-testable, atomic JSON text store.
// Android path selection and JSON (de)serialization stay in draw.h;
// this header owns only directories and honest file I/O results.

#include <cerrno>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

namespace NexoraConfig {

struct Result {
    bool ok = false;
    std::string path;
    std::string error;
};

static inline std::string Join(const std::string& dir, const char* leaf) {
    if (dir.empty()) return std::string(leaf ? leaf : "");
    if (dir.back() == '/') return dir + (leaf ? leaf : "");
    return dir + "/" + (leaf ? leaf : "");
}

static inline bool IsDirectory(const std::string& path) {
    struct stat st {};
    return !path.empty() && stat(path.c_str(), &st) == 0 && S_ISDIR(st.st_mode);
}

static inline bool EnsureDirectory(const std::string& path, std::string& error) {
    if (path.empty()) {
        error = "empty config directory";
        return false;
    }
    std::string current;
    size_t pos = 0;
    if (path[0] == '/') {
        current = "/";
        pos = 1;
    }
    while (pos <= path.size()) {
        size_t slash = path.find('/', pos);
        if (slash == std::string::npos) slash = path.size();
        std::string part = path.substr(pos, slash - pos);
        pos = slash + 1;
        if (part.empty() || part == ".") {
            if (slash == path.size()) break;
            continue;
        }
        if (!current.empty() && current.back() != '/') current += '/';
        current += part;
        if (mkdir(current.c_str(), 0700) != 0 && errno != EEXIST) {
            error = current + ": " + std::string(std::strerror(errno));
            return false;
        }
        if (!IsDirectory(current)) {
            error = current + ": not a directory";
            return false;
        }
        if (slash == path.size()) break;
    }
    if (access(path.c_str(), W_OK) != 0) {
        error = path + ": " + std::string(std::strerror(errno));
        return false;
    }
    return true;
}

static inline Result SaveText(const std::vector<std::string>& dirs,
                              const std::string& text) {
    Result last;
    for (const std::string& dir : dirs) {
        if (dir.empty()) continue;
        Result r;
        r.path = Join(dir, "config.json");
        std::string dirError;
        if (!EnsureDirectory(dir, dirError)) {
            last.error = dirError;
            continue;
        }
        const std::string tmp = r.path + ".tmp." + std::to_string((long long)getpid());
        FILE* fp = std::fopen(tmp.c_str(), "wb");
        if (!fp) {
            last.error = tmp + ": " + std::string(std::strerror(errno));
            continue;
        }
        int savedErrno = 0;
        size_t written = std::fwrite(text.data(), 1, text.size(), fp);
        if (written != text.size()) savedErrno = errno ? errno : EIO;
        if (!savedErrno && std::fflush(fp) != 0) savedErrno = errno ? errno : EIO;
        if (!savedErrno && fsync(fileno(fp)) != 0) savedErrno = errno ? errno : EIO;
        if (std::fclose(fp) != 0 && !savedErrno) savedErrno = errno ? errno : EIO;
        if (savedErrno) {
            unlink(tmp.c_str());
            last.error = tmp + ": " + std::string(std::strerror(savedErrno));
            continue;
        }
        if (std::rename(tmp.c_str(), r.path.c_str()) != 0) {
            int e = errno;
            unlink(tmp.c_str());
            last.error = r.path + ": rename: " + std::string(std::strerror(e));
            continue;
        }
        r.ok = true;
        return r;
    }
    if (last.error.empty()) last.error = "no writable config directory";
    return last;
}

static inline Result LoadText(const std::vector<std::string>& dirs,
                              std::string& text) {
    Result last;
    // Commit through text.swap(data) only after a complete successful read.
    for (const std::string& dir : dirs) {
        if (dir.empty()) continue;
        Result r;
        r.path = Join(dir, "config.json");
        FILE* fp = std::fopen(r.path.c_str(), "rb");
        if (!fp) {
            last = r;
            last.error = r.path + ": " + std::string(std::strerror(errno));
            continue;
        }
        std::string data;
        char buf[4096];
        bool tooLarge = false;
        while (true) {
            size_t n = std::fread(buf, 1, sizeof(buf), fp);
            if (n) data.append(buf, n);
            if (data.size() > 4 * 1024 * 1024) { tooLarge = true; break; }
            if (n < sizeof(buf)) break;
        }
        int readErrno = std::ferror(fp) ? (errno ? errno : EIO) : 0;
        std::fclose(fp);
        if (tooLarge || readErrno) {
            last = r;
            last.error = r.path + (tooLarge ? ": file exceeds 4 MiB" :
                ": " + std::string(std::strerror(readErrno)));
            continue;
        }
        r.ok = true;
        text.swap(data);
        return r;
    }
    if (last.error.empty()) last.error = "no saved config found";
    return last;
}

} // namespace NexoraConfig
