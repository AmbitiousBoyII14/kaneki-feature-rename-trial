"""Regression checks for the anti-ban saved-key rename in draw.h."""
from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "src/main/jni/draw.h").read_text(encoding="utf-8")

MAPPINGS = {
    "bAntiBan": "bFeatureMaster",
    "bAntiBanQSec": "bFeatureQSec",
    "bAntiBanMoveTelemetry": "bFeatureMoveTelemetry",
    "bAntiBanAntiPlugin": "bFeatureAntiPlugin",
    "bAntiBanACSM": "bFeatureACSM",
    "bAntiBanSALog": "bFeatureSALog",
    "bAntiBanCallServer": "bFeatureCallServer",
    "bAntiBanHitCheck": "bFeatureHitCheck",
    "bAntiBanScreenShot": "bFeatureScreenShot",
    "bAntiBanHouseDetect": "bFeatureHouseDetect",
    "bAntiBanPenetrateDraw": "bFeaturePenetrateDraw",
    "bAntiBanDeviceMark": "bFeatureDeviceMark",
    "bAntiBanPharos": "bFeaturePharos",
}


def function_body(name: str) -> str:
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


class FeatureConfigMigrationTests(unittest.TestCase):
    def test_all_legacy_keys_map_to_canonical_feature_keys(self):
        migration = function_body("MigrateFeatureConfigAliases")
        for legacy, canonical in MAPPINGS.items():
            with self.subTest(legacy=legacy):
                self.assertIn(f'{{"{legacy}", "{canonical}"}}', migration)

    def test_saved_canonical_wins_and_explicit_false_is_preserved(self):
        migration = function_body("MigrateFeatureConfigAliases")
        canonical_branch = migration.index("if (savedCanonical != savedBool.end())")
        legacy_branch = migration.index("} else if (savedLegacy != savedBool.end())")
        self.assertLess(canonical_branch, legacy_branch)
        self.assertIn("sync_bool[alias.canonical] = savedCanonical->second;", migration)
        self.assertIn("sync_bool[alias.canonical] = savedLegacy->second;", migration)
        self.assertIn("sync_bool.erase(alias.legacy);", migration)

    def test_migration_follows_saved_restore_and_runs_on_failed_load_paths(self):
        load = function_body("LoadConfig")
        last_restore = load.rfind("sync_bool[k] = v.get<bool>();")
        migration = load.find("MigrateFeatureConfigAliases(loadedBool)")
        guard = load.find("ApplySlimFeatureConfigGuard();", migration)
        self.assertGreater(last_restore, -1)
        self.assertGreater(migration, last_restore)
        self.assertGreater(guard, migration)
        self.assertIn("MigrateFeatureConfigAliases({});", load)
        self.assertIn("sync_bool.erase(alias.legacy);", function_body("MigrateFeatureConfigAliases"))


if __name__ == "__main__":
    unittest.main()
