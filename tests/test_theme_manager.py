import json
import tempfile
import unittest
from pathlib import Path

import theme_manager


class ThemeManagerTests(unittest.TestCase):
    def test_countdown_delay_is_one_second(self):
        from config import COUNTDOWN_INTERVAL_MS

        self.assertEqual(COUNTDOWN_INTERVAL_MS, 1000)

    def test_declares_three_themes_and_default_is_calm(self):
        self.assertEqual(theme_manager.DEFAULT_THEME_ID, "calm")
        self.assertEqual(set(theme_manager.THEMES), {"calm", "studio", "dashboard"})
        self.assertEqual(theme_manager.normalize_theme_id(None), "calm")

    def test_invalid_or_corrupt_preferences_fall_back_to_calm(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "theme.json"
            path.write_text("not-json", encoding="utf-8")
            self.assertEqual(theme_manager.load_theme_id(path), "calm")
            path.write_text(json.dumps({"theme": "unknown"}), encoding="utf-8")
            self.assertEqual(theme_manager.load_theme_id(path), "calm")

    def test_unhashable_theme_ids_fall_back_to_calm(self):
        self.assertEqual(theme_manager.normalize_theme_id([]), "calm")
        self.assertEqual(theme_manager.normalize_theme_id({"theme": "studio"}), "calm")

    def test_duplicate_source_colors_are_not_mapped_to_the_wrong_token(self):
        mapping = theme_manager.build_color_mapping("calm", "studio")
        # Calm card and navigation surfaces both use white, but studio assigns
        # them different colors. A value-only collision must not retint both
        # surfaces to the navigation color.
        self.assertNotIn("#FFFFFF", mapping)

    def test_token_mapping_preserves_duplicate_source_colors(self):
        mapping = theme_manager.build_token_mapping("calm", "studio")
        self.assertEqual(mapping["COLOR_CARD_BG"]["old"], "#FFFFFF")
        self.assertEqual(mapping["COLOR_CARD_BG"]["new"], "#202736")
        self.assertEqual(mapping["COLOR_NAV_BG"]["old"], "#FFFFFF")
        self.assertEqual(mapping["COLOR_NAV_BG"]["new"], "#1B2230")

    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "theme.json"
            theme_manager.save_theme_id("dashboard", path)
            self.assertEqual(theme_manager.load_theme_id(path), "dashboard")

    def test_palette_mapping_contains_all_color_tokens(self):
        mapping = theme_manager.build_color_mapping("calm", "studio")
        self.assertIn("#F5F5F7", mapping)
        self.assertEqual(
            mapping["#F5F5F7"],
            theme_manager.THEMES["studio"]["colors"]["COLOR_BG"],
        )

    def test_theme_menu_label_includes_metadata_and_current_marker(self):
        from main import theme_menu_label

        self.assertEqual(
            theme_menu_label("calm", active=True),
            "✓ 安静专注 · 浅色、低干扰",
        )
        self.assertEqual(
            theme_menu_label("studio", active=False),
            "训练工作室 · 深色、高对比",
        )

    def test_color_replacement_accepts_unhashable_tk_values(self):
        class TclColorLike:
            __hash__ = None

            def __str__(self):
                return "#F5F5F7"

        mapping = theme_manager.build_color_mapping("calm", "studio")
        self.assertEqual(
            theme_manager._replace_color(TclColorLike(), mapping),
            theme_manager.THEMES["studio"]["colors"]["COLOR_BG"],
        )


if __name__ == "__main__":
    unittest.main()
