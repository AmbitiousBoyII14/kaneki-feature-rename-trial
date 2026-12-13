"""Source-level guards for the slim melee-vault runtime cleanup."""
from __future__ import annotations

import ast
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "payload" / "parts"


def parse(path: str) -> ast.Module:
    return ast.parse((PARTS / path).read_text(encoding="utf-8"), filename=path)


def module_level_calls(module: ast.Module) -> set[str]:
    """Return named calls outside function/class bodies, including try blocks."""
    names: set[str] = set()

    class Visitor(ast.NodeVisitor):
        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            return

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            return

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Name):
                names.add(node.func.id)
            self.generic_visit(node)

    visitor = Visitor()
    for node in module.body:
        visitor.visit(node)
    return names


def all_called_names(module: ast.Module) -> set[str]:
    return {
        node.func.id for node in ast.walk(module)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }


class SlimPortCleanupTests(unittest.TestCase):
    def test_unrelated_port3_ticks_are_not_started(self):
        module = parse("melee/melee_vault_port_3.py")
        top_calls = module_level_calls(module)
        for name in (
            "_v218r_match_replay_tick",
            "_v218r_slot_install_tick",
            "_v218r_title_tick",
            "_v218r_guard_tick",
            "_v218r_install_guard_import_hook",
        ):
            with self.subTest(name=name):
                self.assertNotIn(name, top_calls)
        # The match replay is no longer wired into the per-frame weapon pump.
        self.assertNotIn("_v218r_match_replay_tick", all_called_names(module))

    def test_weapon_and_feature_x_installs_remain_live(self):
        source = (PARTS / "melee/melee_vault_port_3.py").read_text(encoding="utf-8")
        module = parse("melee/melee_vault_port_3.py")
        # Scope modification is deliberately inactive; other weapon and
        # feature X paths below remain installed.
        self.assertNotIn("_v2190_optic_install_tick", module_level_calls(module))
        self.assertIn("_patch_hit_validation", source)
        self.assertIn("_ab_add(5.0, _ab_watch)", source)
        self.assertIn("'Clothes': 'striker'", source)

    def test_unrelated_catalog_categories_fail_closed(self):
        source = (PARTS / "melee/melee_vault_port_3.py").read_text(encoding="utf-8")
        # v8.30: melee unlock is re-enabled; only vehicles/other stay off.
        self.assertNotIn("sync_attrs['bUnlockMelee'] = False", source)
        self.assertIn("sync_attrs['bUnlockVehicles'] = False", source)
        self.assertIn("sync_attrs['bUnlockOther'] = False", source)
        self.assertIn("category not in ('weapon', 'striker', 'melee')", source)
        feed = source.split("def _v2194_feed_all_categories():", 1)[1]
        self.assertIn("'MeleeWeapon': 'melee'", feed)
        self.assertNotIn("'Vehicle': 'vehicle'", feed)
        self.assertNotIn("'Panpan': 'other'", feed)

    def test_port4_has_only_weapon_catalog_wrappers(self):
        module = parse("melee/melee_vault_port_4.py")
        funcs = {node.name for node in ast.walk(module) if isinstance(node, ast.FunctionDef)}
        self.assertEqual(funcs, {"_build_skin_info_lines", "_count_cjk_weapon_names"})
        source = (PARTS / "melee/melee_vault_port_4.py").read_text(encoding="utf-8")
        for removed in ("_v2195_ping_pump", "threading.Thread", "socket.socket",
                        "_v2196_pump_report", "_game_pump", "_gc2196.freeze",
                        "_gc2196.collect"):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, source)

    def test_changed_fragments_compile(self):
        for name in (
            "melee/melee_vault_port_3.py",
            "melee/melee_vault_port_4.py",
        ):
            with self.subTest(name=name):
                compile((PARTS / name).read_text(encoding="utf-8"), name, "exec")


if __name__ == "__main__":
    unittest.main()
