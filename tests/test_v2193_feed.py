"""Regression checks for bounded V2193 feed work and diagnostics."""
from __future__ import annotations

import ast
from pathlib import Path
import sys
import types
import unittest


ROOT = Path(__file__).resolve().parents[1]
FEED_PATH = ROOT / "payload/parts/melee/melee_vault_port_3.py"


def feed_functions(*names: str) -> tuple[dict[str, object], dict[str, ast.AST]]:
    tree = ast.parse(FEED_PATH.read_text(encoding="utf-8"), filename=str(FEED_PATH))
    nodes = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    chosen = [nodes[name] for name in names]
    namespace: dict[str, object] = {
        "_V2193_EMPTY_WEP": {},
        "_V2193_STATE": {
            "ids": [], "seen_ids": set(), "index": 0, "added": 0,
            "guns_iter": None, "skin_entries": None, "skin_index": 0,
            "wep_ref": None, "weapon_scanned": 0,
            "row_iter": None, "rows_ref": None, "row_scan_started": False,
            "log": 0, "t0": 0.0,
        },
        "_V2193_MAX_ITEMS_PER_TICK": 16,
        "_V2193_PROGRESS_EVERY_TICKS": 50,
        "_plog": lambda message: namespace.setdefault("logs", []).append(message),
    }
    exec(compile(ast.Module(body=chosen, type_ignores=[]), str(FEED_PATH), "exec"), namespace)
    return namespace, nodes


class Clock:
    def __init__(self):
        self.now = 0.0

    def time(self):
        return self.now


class IncrementalItems(dict):
    """Dict view that advances a fake clock as each entry is visited."""
    def __init__(self, *args, clock: Clock, **kwargs):
        super().__init__(*args, **kwargs)
        self.clock = clock
        self.visited = 0

    def items(self):
        for item in super().items():
            self.visited += 1
            self.clock.now += 0.003
            yield item


class RaisesOnceItems(dict):
    """Mapping whose first live iterator fails after yielding one row."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.iterations = 0

    def items(self):
        self.iterations += 1
        if self.iterations == 1:
            iterator = iter(super().items())
            yield next(iterator)
            raise RuntimeError("mapping changed during iteration")
        yield from super().items()


class V2193FeedTests(unittest.TestCase):
    def test_weapon_scan_is_incremental_and_deduplicates_ids(self):
        namespace, _ = feed_functions("_v2193_queue_id", "_v2193_weapon_ids_step")
        clock = Clock()
        weapon_map = IncrementalItems(
            {i: ["label", "skin-%d" % i] for i in range(100)}, clock=clock
        )
        namespace.update({
            "time": types.SimpleNamespace(time=clock.time),
            "WEP": weapon_map,
            "WEP_SKIN_INFO": {},
            "SKIN_TO_ITEM": {"skin-%d" % i: (i % 2) + 1000 for i in range(100)},
            "_v109_int": lambda value, default=0: int(value) if value else default,
        })
        step = namespace["_v2193_weapon_ids_step"]

        done = step(clock.now + 0.02)
        self.assertFalse(done)
        self.assertLess(weapon_map.visited, len(weapon_map))
        self.assertLessEqual(namespace["_V2193_STATE"]["index"], 0)

        for _ in range(100):
            done = step(clock.now + 0.02)
            if done:
                break
        self.assertTrue(done)
        self.assertEqual(namespace["_V2193_STATE"]["ids"], [1000, 1001])
        self.assertEqual(namespace["_V2193_STATE"]["seen_ids"], {1000, 1001})

    def test_weapon_iterator_exception_restarts_without_completing(self):
        namespace, _ = feed_functions("_v2193_queue_id", "_v2193_weapon_ids_step")
        weapon_map = RaisesOnceItems({
            "gun-a": ["label", "skin-a"],
            "gun-b": ["label", "skin-b"],
        })
        namespace.update({
            "time": types.SimpleNamespace(time=lambda: 0.0),
            "WEP": weapon_map,
            "WEP_SKIN_INFO": {},
            "SKIN_TO_ITEM": {"skin-a": 101, "skin-b": 202},
            "_v109_int": lambda value, default=0: int(value) if value else default,
        })
        step = namespace["_v2193_weapon_ids_step"]

        self.assertFalse(step(10.0))
        self.assertEqual(namespace["_V2193_STATE"]["ids"], [101])
        self.assertIsNone(namespace["_V2193_STATE"]["guns_iter"])
        self.assertTrue(step(10.0))
        self.assertEqual(namespace["_V2193_STATE"]["ids"], [101, 202])

    def test_weapon_mapping_replacement_is_scanned_before_completion(self):
        namespace, _ = feed_functions("_v2193_queue_id", "_v2193_weapon_ids_step")
        namespace.update({
            "time": types.SimpleNamespace(time=lambda: 0.0),
            "WEP": {"old": ["label", "old-skin"]},
            "WEP_SKIN_INFO": {},
            "SKIN_TO_ITEM": {"old-skin": 101, "new-skin": 202},
            "_v109_int": lambda value, default=0: int(value) if value else default,
            "_V2193_MAX_ITEMS_PER_TICK": 1,
        })
        step = namespace["_v2193_weapon_ids_step"]

        self.assertFalse(step(10.0))
        namespace["WEP"] = {"new": ["label", "new-skin"]}
        self.assertFalse(step(10.0))
        self.assertTrue(step(10.0))
        self.assertEqual(namespace["_V2193_STATE"]["ids"], [101, 202])

    def test_row_iterator_exception_restarts_without_completing(self):
        namespace, _ = feed_functions("_v2193_queue_id", "_v2193_row_ids_step")
        rows = RaisesOnceItems({1: {"id": 1}, 2: {"id": 2}})
        sys.modules["gclient.data.lobby_item_data"] = types.SimpleNamespace(data=rows)
        namespace.update({
            "time": types.SimpleNamespace(time=lambda: 0.0),
            "sys": sys,
            "_v109_int": lambda value, default=0: int(value) if value else default,
            "_v109_category": lambda item_id, row: "other",
        })
        step = namespace["_v2193_row_ids_step"]
        try:
            self.assertFalse(step(10.0))
            self.assertEqual(namespace["_V2193_STATE"]["ids"], [1])
            self.assertTrue(step(10.0))
            self.assertEqual(namespace["_V2193_STATE"]["ids"], [1, 2])
        finally:
            sys.modules.pop("gclient.data.lobby_item_data", None)

    def test_row_mapping_replacement_is_scanned_before_completion(self):
        namespace, _ = feed_functions("_v2193_queue_id", "_v2193_row_ids_step")
        module = types.SimpleNamespace(data={1: {"id": 1}, 2: {"id": 2}})
        sys.modules["gclient.data.lobby_item_data"] = module
        namespace.update({
            "time": types.SimpleNamespace(time=lambda: 0.0),
            "sys": sys,
            "_v109_int": lambda value, default=0: int(value) if value else default,
            "_v109_category": lambda item_id, row: "other",
            "_V2193_MAX_ITEMS_PER_TICK": 1,
        })
        step = namespace["_v2193_row_ids_step"]
        try:
            self.assertFalse(step(10.0))
            self.assertEqual(namespace["_V2193_STATE"]["ids"], [1])
            module.data = {8: {"id": 8}, 9: {"id": 9}}
            self.assertFalse(step(10.0))
            self.assertFalse(step(10.0))
            self.assertTrue(step(10.0))
            self.assertEqual(namespace["_V2193_STATE"]["ids"], [1, 8, 9])
        finally:
            sys.modules.pop("gclient.data.lobby_item_data", None)

    def test_rows_scan_is_incremental_and_restarts_from_live_map(self):
        namespace, _ = feed_functions("_v2193_queue_id", "_v2193_row_ids_step")
        clock = Clock()
        rows = IncrementalItems({str(i): {"id": i} for i in range(100)}, clock=clock)
        module = types.SimpleNamespace(data=rows)
        sys.modules["gclient.data.lobby_item_data"] = module
        namespace.update({
            "time": types.SimpleNamespace(time=clock.time),
            "sys": sys,
            "_v109_int": lambda value, default=0: int(value) if value else default,
            "_v109_category": lambda item_id, row: "other",
        })
        step = namespace["_v2193_row_ids_step"]
        try:
            done = step(clock.now + 0.02)
            self.assertFalse(done)
            self.assertLess(rows.visited, len(rows))
            for _ in range(100):
                done = step(clock.now + 0.02)
                if done:
                    break
            self.assertTrue(done)
            self.assertEqual(namespace["_V2193_STATE"]["ids"], list(range(1, 100)))
        finally:
            sys.modules.pop("gclient.data.lobby_item_data", None)

    def test_insert_work_has_a_per_tick_item_cap(self):
        namespace, _ = feed_functions("_v2193_insert_step")
        state = namespace["_V2193_STATE"]
        state["ids"] = list(range(1, 101))
        inserted = []
        namespace.update({
            "time": types.SimpleNamespace(time=lambda: 0.0),
            "_V109_RETRY_FAILED_SECONDS": 5.0,
            "_v109_category": lambda item_id: "other",
            "_v109_category_enabled": lambda category: True,
            "_v109_insert": lambda warehouse, state109, item_id, category:
                inserted.append(item_id) or True,
        })
        step = namespace["_v2193_insert_step"]
        runtime_state = {"busy": False, "by_item": {}, "owned_at": 0.0,
                         "owned": set(), "failed": {}}

        self.assertFalse(step(10.0, object(), runtime_state))
        self.assertEqual(len(inserted), 16)
        self.assertEqual(state["index"], 16)
        self.assertTrue(runtime_state["busy"] is False)
        for _ in range(10):
            before = len(inserted)
            done = step(10.0, object(), runtime_state)
            self.assertLessEqual(len(inserted) - before, 16)
            self.assertTrue(runtime_state["busy"] is False)
            if done:
                break
        self.assertTrue(done)
        self.assertEqual(len(inserted), 100)

    def test_progress_logging_is_periodic_with_phase_force_available(self):
        namespace, _ = feed_functions("_v2193_log")
        state = namespace["_V2193_STATE"]
        namespace["time"] = types.SimpleNamespace(time=lambda: 2.0)
        state.update({"phase": 3, "index": 20, "ids": [1] * 3,
                      "added": 5, "t0": 1.0, "log": 49})
        log = namespace["_v2193_log"]

        log()
        self.assertEqual(namespace.get("logs", []), [])
        state["log"] = 50
        log()
        self.assertEqual(len(namespace["logs"]), 1)
        self.assertIn("rows_scanned=20 queued=3", namespace["logs"][0])
        self.assertIn("2.5ms budget, 100ms cadence", namespace["logs"][0])
        log(force=True)
        self.assertEqual(len(namespace["logs"]), 2)

    def test_weapon_phase_reports_scanned_and_queued_separately(self):
        namespace, _ = feed_functions("_v2193_log")
        state = namespace["_V2193_STATE"]
        namespace["time"] = types.SimpleNamespace(time=lambda: 2.0)
        state.update({"phase": 1, "weapon_scanned": 1380, "ids": [1] * 579,
                      "added": 0, "t0": 1.0, "log": 50})

        namespace["_v2193_log"]()

        self.assertIn("weapon_scanned=1380 queued=579", namespace["logs"][0])


if __name__ == "__main__":
    unittest.main()
