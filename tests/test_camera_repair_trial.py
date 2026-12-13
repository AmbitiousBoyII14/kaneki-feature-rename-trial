"""Regression checks for removed camera-repair trials in the slim payload."""
from pathlib import Path
import ast
import unittest

ROOT = Path(__file__).resolve().parents[1]

class CameraRepairRemovalTests(unittest.TestCase):
    def test_camera_rebuild_guard_fails_closed_on_unreadable_state(self):
        source = (ROOT / 'payload/parts/striker/striker_arm_skin.py').read_text()
        tree = ast.parse(source)
        guard = next(n for n in tree.body
                     if isinstance(n, ast.FunctionDef)
                     and n.name == '_v2100_rebuild_forbidden')
        namespace = {}
        exec(compile(ast.Module(body=[guard], type_ignores=[]),
                     '<camera guard>', 'exec'), namespace)

        class UnreadableAvatar:
            @property
            def is_alive(self):
                raise RuntimeError('engine state unavailable')

        self.assertEqual(namespace['_v2100_rebuild_forbidden'](UnreadableAvatar()),
                         (True, 'guard-error'))

        def broken_check(_avatar):
            raise RuntimeError('engine state unavailable')

        namespace['_v92_downed'] = broken_check
        self.assertEqual(namespace['_v2100_rebuild_forbidden'](object()),
                         (True, 'downed-check-error'))
        namespace.pop('_v92_downed')
        namespace['_v2199_hand_loading'] = broken_check
        self.assertEqual(namespace['_v2100_rebuild_forbidden'](object()),
                         (True, 'hand-model-check-error'))

    def test_tps_emote_camera_hook_not_in_ordered_runtime(self):
        order = ROOT / 'payload/ORDER.txt'
        fragments = [line.strip() for line in order.read_text().splitlines()
                     if line.strip() and not line.lstrip().startswith('#')]
        source = '\n'.join((ROOT / 'payload' / 'parts' / f).read_text()
                           for f in fragments)
        tree = ast.parse(source)
        functions = {n.name for n in ast.walk(tree)
                     if isinstance(n, ast.FunctionDef)}
        self.assertNotIn('_install_v810_camera_hook', functions)
        self.assertNotIn('SwitchToEmoteCamera', source)
        self.assertIn('_install_v810_twin_hook', functions)
        self.assertIn('_install_v810_anim_check_hook', functions)

    def test_camera_repair_trial_not_in_ordered_runtime(self):
        order = ROOT / 'payload/ORDER.txt'
        fragments = [line.strip() for line in order.read_text().splitlines()
                     if line.strip() and not line.lstrip().startswith('#')]
        self.assertFalse(any('striker_cinematics.py' in f for f in fragments))
        source = '\n'.join((ROOT / 'payload' / 'parts' / f).read_text() for f in fragments)
        tree = ast.parse(source)
        removed = {'_cam_watchdog_ungated', '_core_camera_repair_opted_in',
                   '_v91_cam_fix', '_striker_camera_repair_opted_in'}
        functions = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        self.assertFalse(removed & functions)
        calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name)}
        self.assertFalse(removed & calls)

if __name__ == '__main__':
    unittest.main()
