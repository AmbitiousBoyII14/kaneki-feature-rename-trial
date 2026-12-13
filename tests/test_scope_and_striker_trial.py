import ast
import unittest
import weakref
from pathlib import Path

PARTS = Path(__file__).resolve().parents[1] / 'payload' / 'parts'


def load_function(path, name, env):
    tree = ast.parse((PARTS / path).read_text(encoding='utf-8'))
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), env)
    return env[name]


class TrialTests(unittest.TestCase):
    def test_queued_hands_refresh_is_local_and_current(self):
        class Avatar:
            pass
        owner, combat = Avatar(), Avatar()
        calls = []
        state = {'skin': 42, 'enabled': True, 'local': True}
        env = {
            '_V109_STRIKER_COMBAT_GENERATION': [3],
            '_v109_category_enabled': lambda _: state['enabled'],
            '_v109_striker_current_hero': lambda _: 7,
            '_v109_striker_actual_skin': lambda *_: state['skin'],
            '_v109_native_avatar': lambda: (owner, None),
            '_local_combat_avatar': lambda: combat,
            '_v109_striker_local_combat': lambda _: state['local'],
            '_v2100_fps_refresh': lambda *args: calls.append(args) or 1,
        }
        fn = load_function('scope/scope_sync_2.py', '_v109_striker_post_show_hands', env)
        ref = weakref.ref(owner)
        self.assertTrue(fn(ref, 7, 42, 3))
        self.assertEqual(calls, [(owner, 7, 42)])
        state['skin'] = 43
        self.assertFalse(fn(ref, 7, 42, 3))
        state['skin'] = 42
        self.assertFalse(fn(ref, 7, 42, 2))
        state['local'] = False
        self.assertFalse(fn(ref, 7, 42, 3))
        state['local'] = True
        state['enabled'] = False
        self.assertFalse(fn(ref, 7, 42, 3))
        self.assertEqual(len(calls), 1)

    def test_scope_entry_points_not_installed(self):
        tracer = (PARTS / 'weapon/weapon_tracer.py').read_text()
        scope = (PARTS / 'scope/scope_sync.py').read_text()
        melee = (PARTS / 'melee/melee_vault_port_3.py').read_text()
        self.assertNotIn('_v2190_install_optic_recorder()', tracer)
        self.assertNotIn('_v2190_restore_optic(result, wid)', tracer)
        self.assertNotIn('_apply_weapon_case_skin = _v218scope_apply_weapon_case_skin', scope)
        self.assertNotIn('_v31_weapon_fx_pump = _v218scope_weapon_fx_pump', scope)
        self.assertNotIn('_v31_weapon_fx_pump = _v2190_weapon_fx_pump', melee)

if __name__ == '__main__':
    unittest.main()
