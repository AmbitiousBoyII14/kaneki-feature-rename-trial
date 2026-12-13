"""Source-level contracts for truthful loader status and aim UI controls."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
MENU = (ROOT / "src/main/jni/MENU_PORT.h").read_text(encoding="utf-8")
NATIVE = (ROOT / "src/main/jni/main.cpp").read_text(encoding="utf-8")
PAYLOAD = (ROOT / "payload/parts/core/core_session_stamp.py").read_text(encoding="utf-8")
LOGIN = (ROOT / "src/main/jni/key.cpp").read_text(encoding="utf-8")


class DashboardAimUiTests(unittest.TestCase):
    def test_dashboard_reports_only_observed_native_states(self):
        self.assertIn("g_pythonHookState.load(std::memory_order_acquire)", MENU)
        self.assertIn("g_payloadExecState.load(std::memory_order_acquire)", MENU)
        self.assertIn("g_payloadExecState.store(payloadResult ? 2 : -1", NATIVE)
        self.assertIn("Payload initialization stages: unverified in this UI.", MENU)
        self.assertNotIn('"Payload: loaded"', MENU)

    def test_aim_controls_have_no_seekbars_and_keep_sync_keys(self):
        start = MENU.index('ImGui::BeginTabItem("Aimbot")')
        end = MENU.index("ImGui::EndTabItem();", start)
        aim = MENU[start:end]
        self.assertNotIn("SliderInt", aim)
        self.assertNotIn("SliderFloat", aim)
        for key in (
            '"iAIM_Trigger"', '"iAIM_TargetBone"', '"iAIM_Priority"',
            '"fAIM_SnapStrength"', '"fAIM_Fov"', '"fAIM_MaxDist"',
            '"fAIM_RecoilStrength"',
        ):
            with self.subTest(key=key):
                self.assertIn(key, aim)
        self.assertIn("ImGui::CollapsingHeader", aim)
        self.assertIn("PortFloatChoice", aim)

    def test_bone_choices_match_payload_mappings_and_special_random_mode(self):
        payload_map = re.search(r"_AIM_BONE_MAP\s*=\s*\{(.*?)\}", PAYLOAD, re.S)
        self.assertIsNotNone(payload_map)
        expected = [name for _, name in re.findall(r"(\d+)\s*:\s*'([^']+)'", payload_map.group(1))]
        ui_block = re.search(r"kBoneNames\[\]\s*=\s*\{(.*?)\};", MENU, re.S)
        self.assertIsNotNone(ui_block)
        labels = re.findall(r'"([^"]+)"', ui_block.group(1))
        self.assertEqual([label[label.index("biped "):].rstrip(")") for label in labels[:5]], expected)
        self.assertEqual(labels[5], "Random (mapped bones)")
        self.assertIn("_AIM_RANDOM_BONES = tuple(_AIM_BONE_MAP.values())", PAYLOAD)
        self.assertIn("sniper_mode", PAYLOAD)

    def test_premium_shell_is_scoped_responsive_and_scrollable(self):
        self.assertIn('"CONTROL CENTER  /  MOBILE"', MENU)
        self.assertIn('"CONTROL / CENTER"', MENU)
        self.assertIn("PortPushPremiumStyle();", MENU)
        self.assertIn("PortPopPremiumStyle();", MENU)
        self.assertIn("ImGuiWindowFlags_AlwaysVerticalScrollbar", MENU)
        self.assertIn("ImGuiTabBarFlags_FittingPolicyScroll", MENU)
        self.assertIn("ImMin(560.f, workW - 20.f)", MENU)
        self.assertIn("ImMin(580.f, workH - 20.f)", MENU)
        for tab in ("Dashboard", "Nigga", "Unlocks", "Aimbot"):
            with self.subTest(tab=tab):
                self.assertIn(f'ImGui::BeginTabItem("{tab}")', MENU)
        style = MENU[MENU.index("static void PortPushPremiumStyle"):MENU.index("static void PortDrawBrandHeader")]
        self.assertEqual(style.count("ImGui::PushStyleColor("), 25)
        self.assertIn("ImGui::PopStyleColor(25)", style)

    def test_login_shares_dark_theme_and_shrinks_for_small_viewports(self):
        self.assertIn("ImMin(560.0f, io.DisplaySize.x - 20.0f)", LOGIN)
        self.assertIn("ImMin(580.0f, io.DisplaySize.y - 20.0f)", LOGIN)
        login_ui = LOGIN[LOGIN.index("static void KS_DrawScreen"):LOGIN.index("//------------------------VIRTUAL KEYBOARD")]
        self.assertIn("IM_COL32(14, 23, 30, 255)", login_ui)
        self.assertNotIn("ImGuiWindowFlags_NoScrollbar |", login_ui)
        self.assertIn("frameBg);", login_ui)


if __name__ == "__main__":
    unittest.main()
