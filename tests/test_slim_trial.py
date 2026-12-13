"""Static and sandboxed regression checks for the 56-part slim payload.

The full payload is Android/game-runtime code and is deliberately never
executed here. Tests compile the complete concatenation, execute only its
first three startup fragments with external effects stubbed, and inspect
cross-fragment bindings and feature entrypoints statically.
"""
from __future__ import annotations

import ast
import builtins
import json
from pathlib import Path
import socket
import sys
import threading
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "payload" / "parts"
ORDER_FILE = ROOT / "payload" / "ORDER.txt"
EMBEDDED_CPP = ROOT / "src" / "main" / "jni" / "include" / "cpp" / "srcpy.cpp"


def ordered_parts() -> list[Path]:
    entries = [
        line.strip()
        for line in ORDER_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    return [PARTS / entry for entry in entries]


def assembled_source() -> str:
    return "\n".join(path.read_text(encoding="utf-8") for path in ordered_parts())


def top_level_bindings(tree: ast.Module) -> dict[str, list[ast.AST]]:
    """Return module-scope function/class/simple assignment bindings in order."""
    found: dict[str, list[ast.AST]] = {}
    for node in tree.body:
        names: list[str] = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names = [node.name]
        elif isinstance(node, ast.Assign):
            names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names = [node.target.id]
        for name in names:
            found.setdefault(name, []).append(node)
    return found


def binding_locations(parts: list[Path], name: str) -> list[tuple[int, str]]:
    locations = []
    for index, path in enumerate(parts):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        if name in top_level_bindings(tree):
            locations.append((index, path.relative_to(PARTS).as_posix()))
    return locations


class SlimPayloadTrialTests(unittest.TestCase):
    def test_order_is_exactly_53_existing_unique_fragments(self):
        parts = ordered_parts()
        self.assertEqual(len(parts), 53)
        self.assertEqual(len({p.relative_to(PARTS) for p in parts}), 53)
        missing = [p.relative_to(PARTS).as_posix() for p in parts if not p.is_file()]
        self.assertEqual(missing, [])
        listed = {p.resolve() for p in parts}
        on_disk = {p.resolve() for p in PARTS.rglob("*.py")}
        self.assertEqual(on_disk, listed, "ORDER.txt must neither omit nor invent fragments")

    def test_full_concatenation_parses_and_matches_embedded_cpp_exactly(self):
        source = assembled_source()
        tree = ast.parse(source, filename="ordered_payload.py")
        compile(tree, "ordered_payload.py", "exec")

        cpp = EMBEDDED_CPP.read_text(encoding="utf-8")
        opening = 'const char *srcpy = R"srcpy('
        closing = ')srcpy";'
        self.assertIn(opening, cpp)
        self.assertIn(closing, cpp)
        embedded = cpp.split(opening, 1)[1].rsplit(closing, 1)[0]
        self.assertEqual(embedded, source, "generated C++ payload must match ordered fragments byte-for-byte")
        self.assertNotIn(closing, source, "raw-string delimiter collision would truncate the payload")

    def test_early_startup_executes_with_only_socket_and_thread_start_stubbed(self):
        parts = ordered_parts()
        prefix = "\n".join(path.read_text(encoding="utf-8") for path in parts[:3])
        sent = []

        class SocketStub:
            def sendto(self, data, address):
                sent.append((data, address))

        saved_open = builtins.open
        sentinel = getattr(sys, "_skins_only_v2_loaded", None)
        had_sentinel = hasattr(sys, "_skins_only_v2_loaded")
        namespace: dict[str, object] = {"__name__": "slim_payload_startup_test"}
        try:
            with mock.patch.object(socket, "socket", side_effect=lambda *a, **k: SocketStub()), \
                    mock.patch.object(threading.Thread, "start", autospec=True):
                exec(compile(prefix, "slim_payload_startup_prefix.py", "exec"), namespace)
            self.assertTrue(callable(namespace.get("_stage")))
            self.assertTrue(callable(namespace.get("_plog")))
            self.assertTrue(any(
                json.loads(data.decode()).get("stage") == "boot"
                and json.loads(data.decode()).get("state") == "start"
                and address == ("127.0.0.1", 50004)
                for data, address in sent
            ), "startup should publish the boot/start stage through the stub socket")
            self.assertTrue(any("[BOOT] exec start" in line for line in namespace.get("_PLOG_BUF", [])))
        finally:
            # core_names.py deliberately redirects builtins.open and sets this
            # process-wide re-exec flag; keep this test isolated from the suite.
            builtins.open = saved_open
            if had_sentinel:
                sys._skins_only_v2_loaded = sentinel
            elif hasattr(sys, "_skins_only_v2_loaded"):
                delattr(sys, "_skins_only_v2_loaded")

    def test_shared_globals_are_module_bindings_in_the_declared_order(self):
        parts = ordered_parts()
        source = assembled_source()
        bindings = top_level_bindings(ast.parse(source, filename="ordered_payload.py"))

        # These names cross fragment boundaries. _plog intentionally has an
        # earlier implementation for startup and a later module-level override;
        # the concatenated module's last-write behavior is part of this layout.
        expected_locations = {
            "_stage": [(0, "boot/boot_header.py")],
            "_plog": [(2, "core/core_names.py"), (50, "melee/melee_vault_port_2.py")],
            "_game_genv": [(12, "aim/aimbot.py")],
            "_esp_aim_tick": [(14, "core/core_additions.py")],
            "_install_esp_aim": [(15, "core/core_session_stamp.py")],
            "_ab_flags": [(51, "melee/melee_vault_port_3.py")],
            "_wrap_is_lock": [(26, "unlock/unlock_panel.py")],
            "_unlock_active": [(32, "unlock/unlock_hallitems.py")],
            "_install_striker_skin_addon": [(22, "striker/striker_arm_skin.py")],
        }
        for name, expected in expected_locations.items():
            with self.subTest(name=name):
                self.assertIn(name, bindings)
                self.assertEqual(binding_locations(parts, name), expected)

        # Verify the same module's shared symbols are actually consumed by
        # later fragments, rather than merely existing as isolated definitions.
        for path, symbol in (
            ("core/core_translate.py", "_stage"),
            ("core/core_game_thread.py", "_plog"),
            ("core/core_additions.py", "_game_genv"),
            ("core/core_session_stamp.py", "_game_genv"),
            ("melee/melee_vault_port_3.py", "_plog"),
        ):
            text = (PARTS / path).read_text(encoding="utf-8")
            self.assertIn(symbol, text, f"{path} should consume shared module global {symbol}")

    def test_feature_x_aim_weapon_unlock_and_striker_entrypoints_remain(self):
        source = assembled_source()
        bindings = top_level_bindings(ast.parse(source, filename="ordered_payload.py"))
        required_payload_names = (
            "_ab_flags", "_patch_qsec", "_aim_sniper_snap", "_install_esp_aim",
            "_get_forced_weapon_skin", "_wrap_is_lock", "_unlock_active",
            "_install_striker_skin_addon", "_striker_show_on_doll",
        )
        for name in required_payload_names:
            with self.subTest(name=name):
                self.assertIn(name, bindings, f"missing retained payload binding: {name}")

        # These are source-level preservation checks, not an assertion that
        # feature X hooks or game-side unlocks work on a live process.
        feature_x_cpp = (ROOT / "src/main/jni/include/cpp/feature_x_hooks.cpp").read_text(encoding="utf-8")
        for native_symbol in ("InitFeatureXHooks", "FeatureXProbeLibc", "FeatureXStatusGet", "hooks_open"):
            self.assertIn(native_symbol, feature_x_cpp)
        self.assertIn("'bUnlockWeapons': True", source)
        self.assertIn("'bCosmeticUnlockStriker': True", source)

    def test_removed_sdk_dump_runtime_has_no_live_symbols_or_stage(self):
        source = assembled_source()
        tree = ast.parse(source, filename="ordered_payload.py")
        bindings = top_level_bindings(tree)
        removed_symbols = (
            "_SD_DIR", "_sd_state", "_sd_progress", "_sd_dump_code",
            "_sd_dump_module", "_sd_dump_all", "_sd_runtime_dump",
        )
        for name in removed_symbols:
            with self.subTest(name=name):
                self.assertNotIn(name, bindings)
                self.assertNotIn(name, source)
        self.assertNotIn("sdkdump", source.lower())


if __name__ == "__main__":
    unittest.main()
