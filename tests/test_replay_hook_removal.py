import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / 'payload' / 'parts'


def assigned_constant_sequence(tree, name):
    node = next(n for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))
    return ast.literal_eval(node.value)

class ReplayHookRemovalTests(unittest.TestCase):
    def test_replay_methods_removed_from_mod_hook_lists(self):
        source = (PARTS / 'melee/melee_vault_port.py').read_text()
        tree = ast.parse(source)
        methods = assigned_constant_sequence(tree, '_V2101_MODEL_METHODS')
        builders = assigned_constant_sequence(tree, '_FIXR1_ARM_BUILDERS')
        specs = assigned_constant_sequence(tree, '_V2102_COMBAT_SPECS')
        rebuild = assigned_constant_sequence(tree, '_V2104_REBUILD')
        noarg = assigned_constant_sequence(tree, '_V2105_EVO_NOARG')
        self.assertFalse({'OnReplayHandModelLoaded', 'OnReplayHandModelReloaded'} & set(methods))
        self.assertNotIn('OnReplayHandModelLoaded', builders)
        self.assertNotIn('OnReplayHandModelLoaded', repr(specs))
        self.assertNotIn('OnReplayHandModelReloaded', repr(specs))
        self.assertNotIn('ReplayForHandModel', rebuild)
        self.assertNotIn('ReplayForHandModel', noarg)
        self.assertIn('OnReloadHandModel', rebuild)
        self.assertIn('OnReloadHandModel', builders)

    def test_replay_hand_effect_binding_removed(self):
        source = (PARTS / 'scope/scope_sync_3.py').read_text()
        self.assertNotIn('gclient.gameplay.logic_base.models.replay_hand_model', source)
        self.assertIn('HandModel', source)

if __name__ == '__main__':
    unittest.main()
