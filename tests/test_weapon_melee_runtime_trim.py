"""Source-level guards for the weapon-only melee fragment trim.

The ordered payload targets an Android/game runtime, so these tests exercise
only the retained gun-list adapter against harmless host stubs and statically
verify the hooks we deliberately removed or preserved.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys
import threading
import types
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "payload" / "parts"


def tree(path: str) -> ast.Module:
    return ast.parse((PARTS / path).read_text(encoding="utf-8"), filename=path)


def functions(module: ast.Module) -> dict[str, ast.FunctionDef]:
    return {node.name: node for node in module.body if isinstance(node, ast.FunctionDef)}


class WeaponMeleeRuntimeTrimTests(unittest.TestCase):
    def test_vault_installs_weapon_hooks_only_and_filters_catalog_to_guns(self):
        module = tree("melee/melee_vault.py")
        funcs = functions(module)
        self.assertIn("_v839_install_upgrade_level", funcs)
        self.assertIn("_v841all_gun_upgrade_items", funcs)
        self.assertIn("_v841all_is_gun_upgrade_item", funcs)
        self.assertNotIn("_v839_install_melee_access", funcs)
        self.assertNotIn("_v839_install_favorite_recovery", funcs)
        self.assertNotIn("_v839_legacy_melee_active", funcs)

        install_source = ast.get_source_segment(
            (PARTS / "melee/melee_vault.py").read_text(encoding="utf-8"),
            funcs["_v839_install"],
        )
        self.assertIn("_v841m2_install", install_source)  # retained gun-list retry
        self.assertIn("_v842g_install", install_source)   # retained gun FX
        self.assertNotIn("_v839_install_melee_access", install_source)
        self.assertNotIn("_v839_install_favorite_recovery", install_source)

        gun_scope = ast.get_source_segment(
            (PARTS / "melee/melee_vault.py").read_text(encoding="utf-8"),
            funcs["_v841all_gun_upgrade_items"],
        )
        self.assertIn("WEP_GUN_IDS", gun_scope)
        self.assertIn("WEP_MELEE_IDS", gun_scope)
        self.assertIn("equip_id not in gun_equips", gun_scope)
        self.assertIn("equip_id in melee_equips", gun_scope)
        self.assertNotIn("_v839_is_selected_upgrade_item", (PARTS / "melee/melee_vault.py").read_text(encoding="utf-8"))

    def test_catalog_retains_only_gun_list_adapter(self):
        module = tree("melee/melee_catalog.py")
        funcs = functions(module)
        self.assertEqual(
            {name for name in funcs if name.startswith("_v841m2")},
            {
                "_v841m2_int", "_v841m2_result_shape", "_v841m2_log",
                "_v841m2_install_module", "_v841m2_gun_skin_targets",
                "_v841m2_install",
            },
        )
        self.assertIn("_v841g4_install", funcs)
        self.assertNotIn("_v841m2_is_catalog_melee_item", funcs)
        self.assertFalse(any(name.startswith("_v841m3") for name in funcs))

    def test_weapon_gun_list_hooks_preserve_game_results_and_scope_visibility(self):
        source = (PARTS / "melee/melee_catalog.py").read_text(encoding="utf-8")
        gun_module = types.ModuleType("gclient.util.gun_skin_util")
        release_module = types.ModuleType("gshare.gun_skin_release_util")
        observed = []
        original_result = ["game-owned-gun-skin"]

        def can_show(gun_id):
            observed.append(gun_id)
            return False

        release_module.CheckGunSkinCanShow = can_show
        gun_module.CheckGunSkinCanShow = can_show

        class GunSkinUtil:
            def GetAllGunSkinItemList(self, gun_id):
                observed.append(("list", gun_id))
                observed.append(("visible-in-list", release_module.CheckGunSkinCanShow(gun_id)))
                return original_result

        gun_module.GunSkinUtil = GunSkinUtil

        def wrap_method(cls, name, factory):
            setattr(cls, name, factory(getattr(cls, name)))
            return True

        namespace = {
            "sys": sys,
            "threading": threading,
            "_plog": lambda *_args, **_kwargs: None,
            "_v839_skin_hack_active": lambda: True,
            "_v839_wrap_method": wrap_method,
        }
        with mock.patch.dict(sys.modules, {
            "gclient.util.gun_skin_util": gun_module,
            "gshare.gun_skin_release_util": release_module,
        }):
            exec(compile(source, "melee_catalog_test.py", "exec"), namespace)
            stats = namespace["_v841m2_install"]()
            self.assertEqual(stats, {"gun_list": 1, "gun_can_show": 2})
            result = GunSkinUtil().GetAllGunSkinItemList(33)
            self.assertIs(result, original_result)
            self.assertIn(("visible-in-list", True), observed)
            self.assertFalse(release_module.CheckGunSkinCanShow(33))
            self.assertFalse(gun_module.CheckGunSkinCanShow(33))

    def test_shared_weapon_and_striker_dependencies_remain(self):
        equip = (PARTS / "melee/melee_equip.py").read_text(encoding="utf-8")
        scope = (PARTS / "scope/scope_sync.py").read_text(encoding="utf-8")
        port3 = (PARTS / "melee/melee_vault_port_3.py").read_text(encoding="utf-8")
        self.assertIn("_get_forced_weapon_skin = _v842_get_forced_weapon_skin", equip)
        self.assertIn("_striker_show_on_doll = _v842_striker_show_on_doll", equip)
        # Port 3 reaches these scope helpers dynamically; removing the whole
        # scope fragment would break its attachment-evidence path.
        self.assertIn("def _v218scope_equipped_part", scope)
        self.assertIn("def _v218scope_named_call", scope)
        self.assertIn("'_v218scope_equipped_part'", port3)
        self.assertIn("'_v218scope_named_call'", port3)

    def test_changed_fragments_compile(self):
        for name in (
            "melee/melee_vault.py", "melee/melee_catalog.py",
            "scope/scope_sync.py",
        ):
            with self.subTest(name=name):
                compile((PARTS / name).read_text(encoding="utf-8"), name, "exec")


if __name__ == "__main__":
    unittest.main()
