"""Regression guards for the slim core runtime feature set.

These source fragments target the game's Android runtime. Test the retained
entrypoints with stubs and statically ensure unrelated helpers stay disabled.
"""
from __future__ import annotations

import ast
from pathlib import Path
import time
import unittest
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "payload" / "parts" / "core"


def source(name: str) -> str:
    return (CORE / name).read_text(encoding="utf-8")


def tree(name: str) -> ast.Module:
    return ast.parse(source(name), filename=name)


def functions(module: ast.Module) -> dict[str, ast.FunctionDef]:
    return {node.name: node for node in module.body if isinstance(node, ast.FunctionDef)}


class SlimCoreCleanupTests(unittest.TestCase):
    def test_unrelated_execution_camera_and_probe_paths_are_absent(self):
        additions = source("core_additions.py")
        play = source("core_play_entry.py")
        funcs = functions(tree("core_additions.py"))
        self.assertFalse(any(name.startswith("_exec") for name in functions(tree("core_play_entry.py"))))
        self.assertNotIn("_install_exec_hooks", play)
        for removed in (
            "_v8_apply_exec_skin", "_cam_watchdog_ungated", "_shots_logger",
            "_kill_watch", "_bullet_kill_probe", "_TRACER-PROBE",
            "_V841PERF_AUTO_DIAGNOSTICS", "_v31_translate_names",
            "_v30_load_name_overrides",
        ):
            self.assertNotIn(removed, additions)
        self.assertNotIn("_v8_apply_exec_skin", funcs)
        # The stale external diagnostics fragment still launches this symbol;
        # it is intentionally a no-op rather than an active name worker.
        self.assertIn("_v31_name_worker", funcs)
        self.assertIn("return None", ast.get_source_segment(additions, funcs["_v31_name_worker"]))

    def test_retained_aim_weapon_fx_and_striker_tick_paths(self):
        additions = source("core_additions.py")
        funcs = functions(tree("core_additions.py"))
        for name in (
            "_v30_clamp_aim", "_v30_sanitize_sync", "_v30_aim_gate_open",
            "_v31_weapon_fx_pump", "_esp_aim_tick",
            "_ensure_space_tick_registered", "_install_esp_enter_hook",
        ):
            self.assertIn(name, funcs)
        tick = ast.get_source_segment(additions, funcs["_esp_aim_tick"])
        for retained in ("_game_pump()", "_v31_weapon_fx_pump()", "AIMUpdate", "_v79_install_reborn_hooks"):
            self.assertIn(retained, tick)
        self.assertIn("_v30_sanitized = [False]", additions)
        self.assertIn("_v30_aim_hold = [0.0]", additions)

    def test_runtime_tick_dispatches_aim_and_weapon_fx_without_exec(self):
        func = functions(tree("core_additions.py"))["_esp_aim_tick"]
        calls: list[str] = []
        attrs = {"bAIM": True, "bAIM_SafeMode": False}
        namespace = {
            "globals": lambda: namespace,
            "time": SimpleNamespace(time=lambda: 100.0),
            "sync_attrs": attrs,
            "_game_pump": lambda: calls.append("pump"),
            "_v31_weapon_fx_pump": lambda: calls.append("weapon_fx"),
            "_v30_sanitized": [True],
            "_v30_aim_hold": [0.0],
            "_v30_clamp_aim": lambda: calls.append("clamp"),
            "_v30_aim_gate_open": lambda: True,
            "_game_genv": lambda: SimpleNamespace(camera=SimpleNamespace(is_fps_placer=True)),
            "AIMUpdate": lambda: calls.append("aim"),
            "_V79_REBORN": {"installed": True, "tried_at": 0.0},
            "_game_space": lambda: None,
        }
        exec(compile(ast.Module(body=[func], type_ignores=[]), "core_tick_test.py", "exec"), namespace)
        namespace["_esp_aim_tick"](0.016)
        self.assertEqual(calls, ["pump", "weapon_fx", "clamp", "aim"])

        # Do not invoke AIMUpdate on a TPS, missing, or unreadable camera.
        no_fps_cameras = (
            SimpleNamespace(is_fps_placer=False),
            SimpleNamespace(),
            None,
        )
        for camera in no_fps_cameras:
            with self.subTest(camera=camera):
                calls.clear()
                namespace["_game_genv"] = lambda camera=camera: SimpleNamespace(camera=camera)
                namespace["_esp_aim_tick"](0.016)
                self.assertEqual(calls, ["pump", "weapon_fx", "clamp"])

        class UnreadableCamera:
            @property
            def is_fps_placer(self):
                raise RuntimeError("camera state unavailable")

        calls.clear()
        namespace["_game_genv"] = lambda: SimpleNamespace(camera=UnreadableCamera())
        namespace["_esp_aim_tick"](0.016)
        self.assertEqual(calls, ["pump", "weapon_fx", "clamp"])

        calls.clear()
        def broken_genv():
            raise RuntimeError("camera context unavailable")
        namespace["_game_genv"] = broken_genv
        namespace["_esp_aim_tick"](0.016)
        self.assertEqual(calls, ["pump", "weapon_fx", "clamp"])

    def test_feed_keeps_only_weapon_and_hero_catalog_delivery(self):
        feed = source("core_feed.py")
        self.assertIn("_build_hero_info_lines", feed)
        self.assertIn("_build_skin_info_lines", feed)
        self.assertIn("_send_hero_info", feed)
        self.assertIn("_write_udp_chunked(_write_udp_skin, weapon_payload)", feed)
        for removed in ("_emote_stats", "_v820_stall_sampled", "_current_frames", "emote_sent"):
            self.assertNotIn(removed, feed)

    def test_weapon_and_striker_shared_helpers_and_context_are_preserved(self):
        passive = functions(tree("core_passive.py"))
        for name in (
            "_hero_id_deep", "_hero_skin_data_row", "_hero_scene_stable",
            "_hero_in_match", "_hero_scene_ok", "_hero_live_objects",
        ):
            self.assertIn(name, passive)
        dlc = functions(tree("core_dlc_context.py"))
        self.assertIn("_v218li2_record_from_object", dlc)
        self.assertIn("_v218li_install_refresh", dlc)
        self.assertIn("_v218li2_refresh_factory", dlc)
        self.assertNotIn("_hero_stats2", source("core_passive.py"))

    def test_all_five_scoped_core_files_compile(self):
        for name in (
            "core_additions.py", "core_feed.py", "core_play_entry.py",
            "core_passive.py", "core_dlc_context.py",
        ):
            with self.subTest(name=name):
                compile(source(name), name, "exec")


if __name__ == "__main__":
    unittest.main()
