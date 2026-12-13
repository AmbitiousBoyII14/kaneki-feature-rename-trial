#pragma once
#include <cstdint>

// ============================================================================
// MessiahOffsets.h - the ONE hardcoded native target in this mod.
//
// On every Blood Strike update this is the first thing that breaks: the
// offset points into libGame.so at (as far as the SRC shows) the game's
// Python source-execution entry, inferred signature:
//     void* (const char* source, int mode, void*, void*, void*)
// The payload is injected on the kExecOnCall-th call whose mode argument
// equals kExecMode (257, seen during game Python init).
//
// If a new game version crashes on injection or the menu opens but no skin
// catalog arrives (Dashboard stays at 0), re-find this offset in the new
// libGame.so first (reference/find_pyrun.py) - everything else (Python
// payload) is name-based and survives updates as long as the game
// class/method names survive.
//
// VERIFIED 2026-10-19 against the real binary:
//   Blood Strike 1.003.650025 (versionCode 163, com.netease.newspike)
//   libGame.so 118,819,880 bytes, BuildID d7e58141e5169ea006e5b726834a1d3e4219fd3a
//   sha256 8c3d0ba69b5be3d92fbc9f69bb887998eb49d354118cb4c7630a51a8ccdc18a0
//   -> PyRun_StringFlags at libGame + 0x38A9750 (7 BL callers, 5 with W1=257;
//      disasm: saves str/start/globals/locals/flags, compiles "<string>",
//      runs code object - textbook CPython PyRun_StringFlags).
//   The previous 0x471E320 is DEAD on this build (0 callers, lands
//   mid-function in an unrelated hashmap routine). Do NOT reuse it here.
//   NOTE: a vc161 variant of 1.003.650025 also exists; this offset was
//   verified on vc163. The prologue check below protects other builds.
// ============================================================================
namespace MessiahOffsets {
    static constexpr uintptr_t kPythonExecOffset = 0x38A9750; // libGame.so + this (vc163)
    static constexpr int       kExecMode         = 257;       // mode arg of init calls
    static constexpr int       kExecOnCall       = 2;         // inject on 2nd matching call
    // First two instruction words at the verified target (prologue).
    // Checked at runtime before hooking: on a different game build these
    // won't match and the hook is skipped instead of corrupting whatever
    // function now lives at this address.
    static constexpr uint32_t  kPrologue0        = 0xA9BB7BFDu; // stp x29,x30,[sp,#-0x50]!
    static constexpr uint32_t  kPrologue1        = 0xF9000BF9u; // str x25,[sp,#0x10]

    // --------------------------------------------------------------------
    // Runtime auto-finder (native port of reference/find_pyrun.py).
    // Used ONLY when the hardcoded offset's prologue does not match
    // (i.e. a different game build than vc163). Returns the RUNTIME
    // address of PyRun_StringFlags, or 0 if nothing passes validation
    // (then the hook is skipped - never guess-hook).
    //
    // Method: scan executable PT_LOADs for `MOV W1,#257` (Py_file_input
    // as 2nd arg), tally the first BL within the next 40 instructions.
    // Candidates are then filtered/scored:
    //   - PLT stubs (...; br x17) rejected
    //   - arg-save score: PyRun_StringFlags saves x0/x2/x3/x4 + w1 into
    //     callee-saved regs in its first instructions (vc163: all 5)
    //   - accept only if (tally>=3 && argSaves>=4) || tally>=6
    // Validated against the vc163 binary: winner 0x38A9750 scores 55,
    // runner-ups 32, PLT false-positive rejected.
    // --------------------------------------------------------------------
    struct FindDiag {
        int movSites = 0;
        int bestTally = 0;
        int bestSaves = 0;
        int bestScore = 0;
    };

    inline uintptr_t FindPyRunStringFlags(uintptr_t libBase, FindDiag* diag = nullptr) {
        auto rd16 = [](const uint8_t* p) -> uint16_t {
            return (uint16_t)(p[0] | (p[1] << 8));
        };
        auto rd32 = [](const uint8_t* p) -> uint32_t {
            return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
                   ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
        };
        auto rd64 = [&rd32](const uint8_t* p) -> uint64_t {
            return (uint64_t)rd32(p) | ((uint64_t)rd32(p + 4) << 32);
        };

        const uint8_t* eh = reinterpret_cast<const uint8_t*>(libBase);
        if (!eh || eh[0] != 0x7f || eh[1] != 'E' || eh[2] != 'L' || eh[3] != 'F' || eh[4] != 2)
            return 0; // not ELF64 at base
        uint64_t phoff = rd64(eh + 0x20);
        uint16_t phentsize = rd16(eh + 0x36);
        uint16_t phnum = rd16(eh + 0x38);
        if (phoff == 0 || phentsize < 56 || phnum == 0 || phnum > 64) return 0;

        // load bias from lowest PT_LOAD vaddr (page aligned)
        uint64_t minVaddr = ~0ull;
        for (int i = 0; i < phnum; i++) {
            const uint8_t* ph = eh + phoff + (uint64_t)i * phentsize;
            if (rd32(ph) == 1) { // PT_LOAD
                uint64_t va = rd64(ph + 16);
                if (va < minVaddr) minVaddr = va;
            }
        }
        if (minVaddr == ~0ull) return 0;
        uintptr_t bias = libBase - (uintptr_t)(minVaddr & ~0xFFFull);

        struct Cand { uintptr_t addr; int tally; };
        Cand cands[64] = {};
        int ncand = 0;
        int movSites = 0;

        auto isMovzW1_257 = [](uint32_t w) -> bool {
            return ((w & 0xFF80001Fu) == 0x52800001u) &&
                   (((w >> 5) & 0xFFFFu) == 0x101u) && (((w >> 21) & 3u) == 0);
        };
        auto isBl = [](uint32_t w) -> bool { return (w & 0xFC000000u) == 0x94000000u; };
        auto isRetOrB = [](uint32_t w) -> bool {
            return (w & 0xFFFFFC00u) == 0xD65F0000u || (w & 0x7C000000u) == 0x14000000u;
        };

        for (int i = 0; i < phnum; i++) {
            const uint8_t* ph = eh + phoff + (uint64_t)i * phentsize;
            if (rd32(ph) != 1) continue;              // PT_LOAD only
            if ((rd32(ph + 4) & 1u) == 0) continue;   // PF_X only
            uint64_t va = rd64(ph + 16);
            uint64_t fsz = rd64(ph + 32);
            if (fsz == 0 || fsz > (256ull << 20)) continue;
            const uint32_t* code = reinterpret_cast<const uint32_t*>(bias + (uintptr_t)va);
            uint64_t n = fsz / 4;
            for (uint64_t k = 0; k < n; k++) {
                if (!isMovzW1_257(code[k])) continue;
                movSites++;
                uintptr_t pc = bias + (uintptr_t)va + (uintptr_t)(k * 4);
                for (int j = 1; j <= 40 && k + (uint64_t)j < n; j++) {
                    uint32_t w = code[k + (uint64_t)j];
                    if (isBl(w)) {
                        int64_t imm = (int64_t)(w & 0x3FFFFFFu);
                        if (imm & 0x2000000) imm -= 0x4000000;
                        uintptr_t tgt = (uintptr_t)((int64_t)pc + j * 4 + (imm << 2));
                        int idx = -1;
                        for (int c = 0; c < ncand; c++) if (cands[c].addr == tgt) { idx = c; break; }
                        if (idx < 0 && ncand < 64) { idx = ncand++; cands[idx].addr = tgt; cands[idx].tally = 0; }
                        if (idx >= 0) cands[idx].tally++;
                        break;
                    }
                    if (isRetOrB(w)) break;
                }
            }
        }

        uintptr_t best = 0;
        int bestTally = 0, bestSaves = 0, bestScore = -1;
        for (int c = 0; c < ncand; c++) {
            const uint32_t* fn = reinterpret_cast<const uint32_t*>(cands[c].addr);
            if (fn[3] == 0xD61F0220u) continue; // PLT stub: br x17
            unsigned saveMask = 0;
            for (int k = 0; k < 16; k++) {
                uint32_t w = fn[k];
                unsigned rm = (w >> 16) & 31u;
                if ((w & 0xFFE0FFE0u) == 0xAA0003E0u && (rm == 0 || rm == 2 || rm == 3 || rm == 4))
                    saveMask |= (1u << rm);            // mov x?, x0/x2/x3/x4
                if ((w & 0xFFE0FFE0u) == 0x2A0003E0u && rm == 1)
                    saveMask |= (1u << 1);             // mov w?, w1
            }
            int saves = 0;
            for (unsigned m = saveMask; m; m &= (m - 1)) saves++;
            int score = cands[c].tally * 10 + saves;
            if (score > bestScore) {
                bestScore = score; best = cands[c].addr;
                bestTally = cands[c].tally; bestSaves = saves;
            }
        }
        if (diag) {
            diag->movSites = movSites; diag->bestTally = bestTally;
            diag->bestSaves = bestSaves; diag->bestScore = bestScore;
        }
        if (best && ((bestTally >= 3 && bestSaves >= 4) || bestTally >= 6))
            return best;
        return 0;
    }
}
