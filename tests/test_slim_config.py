"""Regression checks for fail-closed slim-build config loading.

The Android payload is not executable in this host test suite. These checks
pin the C++ config guard's policy and ensure it runs after defaulting, legacy
config restoration/migration, failed loads, and before persistence.
"""
from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
DRAW_H = ROOT / "src" / "main" / "jni" / "draw.h"
SOURCE = DRAW_H.read_text(encoding="utf-8")


def function_body(name: str) -> str:
    """Return a C++ function body using brace counting (comments harmless here)."""
    match = re.search(r"\b" + re.escape(name) + r"\s*\([^)]*\)\s*\{", SOURCE)
    if not match:
        raise AssertionError(f"missing function {name}")
    start = match.end() - 1
    depth = 0
    for pos in range(start, len(SOURCE)):
        if SOURCE[pos] == "{":
            depth += 1
        elif SOURCE[pos] == "}":
            depth -= 1
            if depth == 0:
                return SOURCE[start + 1 : pos]
    raise AssertionError(f"unterminated function {name}")


class SlimConfigTests(unittest.TestCase):
    def test_legacy_categories_have_false_defaults(self):
        defaults = function_body("SetDefaultConfig")
        keys = (
            "bEmoteHack", "bUnlockHeroes",
            "bCosmeticUnlockProfile", "bCosmeticUnlockOther", "bUnlockPlayPal",
            "bUnlockVehicles", "bUnlockParachute", "bUnlockGlide",
            "bUnlockLoadoutDrop", "bUnlockSkydive", "bUnlockGrenades",
            "bUnlockMeds", "bUnlockAvatar", "bUnlockProfile",
        )
        for key in keys:
            with self.subTest(key=key):
                self.assertRegex(defaults, rf'sync_bool\["{key}"\]\s*=\s*false\s*;')

    def test_guard_catches_known_and_future_non_slim_families(self):
        guard = function_body("ApplySlimFeatureConfigGuard")
        for key in (
            "bUnlockEmote", "bUnlockAllVault", "bUnlockLootCrate",
            "bUnlockExecution", "bUnlockSkybox", "bUnlockBanner",
            "bUnlockTrail", "bUnlockMusic",
        ):
            self.assertIn(f'"{key}"', guard)
        self.assertIn('key.rfind("bUnlock", 0) == 0', guard)
        self.assertIn('key.rfind("bEmote", 0) == 0', guard)
        self.assertIn('key.rfind("bMelee", 0) == 0', guard)
        self.assertIn('key.rfind("bCosmeticUnlock", 0) == 0', guard)
        self.assertIn('key != "bUnlockWeapons"', guard)
        self.assertIn('key != "bUnlockMelee"', guard)
        self.assertIn('key != "bUnlockEmotes"', guard)
        self.assertIn('key != "bCosmeticUnlockStriker"', guard)
        self.assertIn("value = false;", guard)

    def test_guard_preserves_weapon_striker_and_aim_state(self):
        guard = function_body("ApplySlimFeatureConfigGuard")
        for protected in (
            "bSkinHack", "bForceFX", "bUnlockWeapons", "bUnlockMelee",
            "bUnlockEmotes", "bStrikerHack", "bHeroSkinHack",
            "bStrikerLobby", "bStrikerEmote",
            "bStrikerMatch", "bAIM", "bAIM_Lane", "bAIM_Dot",
            "bAIM_AutoFire", "bAIM_Prediction",
        ):
            with self.subTest(key=protected):
                self.assertNotRegex(guard, rf'"{protected}"\s*\]\s*=')
        self.assertIn('key != "bUnlockWeapons"', guard)
        self.assertIn('key != "bCosmeticUnlockStriker"', guard)

    def test_guard_is_applied_at_every_config_boundary(self):
        save = function_body("SaveConfig")
        defaults = function_body("SetDefaultConfig")
        load = function_body("LoadConfig")
        self.assertIn("ApplySlimFeatureConfigGuard();", save)
        self.assertIn("ApplySlimFeatureConfigGuard();", defaults)
        self.assertIn("ApplySlimFeatureConfigGuard();", load)
        # It must follow restoration and the Striker alias migration so a
        # legacy value or a migration cannot re-enable these categories.
        restore = load.rfind('sync_bool[k] = v.get<bool>();')
        guard = load.find("ApplySlimFeatureConfigGuard();", restore)
        self.assertGreater(restore, -1)
        self.assertGreater(guard, restore)
        self.assertNotIn('sync_bool["bEmoteHack"] = true;', load)
        # Missing/unreadable files may return early; clamp an already-live map.
        failure = load.find('if (!r.ok)')
        early_guard = load.find("ApplySlimFeatureConfigGuard();", failure)
        early_return = load.find("return false;", failure)
        self.assertGreater(early_guard, failure)
        self.assertGreater(early_return, early_guard)


if __name__ == "__main__":
    unittest.main()
