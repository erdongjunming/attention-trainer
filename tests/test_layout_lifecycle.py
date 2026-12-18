import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import database
import theme_manager
from config import GAMES_INFO
from main import App


class LayoutAndThemeLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.config_patch = patch.object(
            theme_manager, "CONFIG_PATH", root / "theme.json"
        )
        self.database_patch = patch.object(
            database, "DB_PATH", str(root / "records.db")
        )
        self.config_patch.start()
        self.database_patch.start()
        self.addCleanup(self.config_patch.stop)
        self.addCleanup(self.database_patch.stop)
        self.app = App()
        self.addCleanup(self._close_app)
        self._settle()

    def _close_app(self):
        try:
            if self.app.winfo_exists():
                self.app.destroy()
        except tk.TclError:
            pass
        theme_manager._sync_imported_color_globals(theme_manager.DEFAULT_THEME_ID)

    def _settle(self, delay=120):
        self.app.update_idletasks()
        done = tk.BooleanVar(master=self.app)
        self.app.after(delay, lambda: done.set(True))
        self.app.wait_variable(done)
        self.app.update_idletasks()

    def _resize(self, width, height):
        self.app.geometry(f"{width}x{height}+0+0")
        self._settle()

    @staticmethod
    def _rect(widget):
        return (
            widget.winfo_rootx(),
            widget.winfo_rooty(),
            widget.winfo_rootx() + widget.winfo_width(),
            widget.winfo_rooty() + widget.winfo_height(),
        )

    def assert_visible_inside(self, widget, boundary):
        self.assertTrue(widget.winfo_ismapped(), str(widget))
        x1, y1, x2, y2 = self._rect(widget)
        bx1, by1, bx2, by2 = self._rect(boundary)
        self.assertGreater(x2 - x1, 1, str(widget))
        self.assertGreater(y2 - y1, 1, str(widget))
        self.assertGreaterEqual(x1, bx1, str(widget))
        self.assertGreaterEqual(y1, by1, str(widget))
        self.assertLessEqual(x2, bx2, str(widget))
        self.assertLessEqual(y2, by2, str(widget))

    def assert_no_overlap(self, widgets):
        rectangles = [(widget, self._rect(widget)) for widget in widgets]
        for index, (left_widget, left) in enumerate(rectangles):
            for right_widget, right in rectangles[index + 1:]:
                overlap_width = min(left[2], right[2]) - max(left[0], right[0])
                overlap_height = min(left[3], right[3]) - max(left[1], right[1])
                self.assertFalse(
                    overlap_width > 0 and overlap_height > 0,
                    f"{left_widget} overlaps {right_widget}: {left} vs {right}",
                )

    @staticmethod
    def _walk(widget):
        pending = [widget]
        while pending:
            current = pending.pop()
            yield current
            pending.extend(current.winfo_children())

    def test_home_key_content_fits_at_default_and_minimum_sizes(self):
        for size in ((1120, 780), (900, 640)):
            with self.subTest(size=size):
                self.app.show_page("home")
                self._resize(*size)
                page = self.app.current_page
                content = page.winfo_children()[0]
                header, summary, primary, title_row, grid_host = content.winfo_children()
                cards = grid_host.winfo_children()
                self.assertEqual(len(cards), len(GAMES_INFO))

                for widget in (header, summary, primary, title_row, *cards):
                    self.assert_visible_inside(widget, page)
                self.assert_no_overlap((header, summary, primary, title_row, grid_host))
                self.assert_no_overlap(cards)

                card_actions = [
                    widget for card in cards for widget in self._walk(card)
                    if isinstance(widget, tk.Label)
                    and widget.cget("text").startswith("开始训练")
                ]
                self.assertEqual(len(card_actions), len(GAMES_INFO))
                for card, action in zip(cards, card_actions):
                    self.assert_visible_inside(action, card)
                    for widget in self._walk(card):
                        if widget is not card:
                            self.assert_visible_inside(widget, card)
                    self.assertEqual(card.cget("takefocus"), "1")
                    self.assertTrue(card.bind("<Return>"))
                    self.assertTrue(card.bind("<space>"))
                    self.assertTrue(card.bind("<Button-1>"))

    def test_difficulty_key_content_fits_at_default_and_minimum_sizes(self):
        for size in ((1120, 780), (900, 640)):
            with self.subTest(size=size):
                self.app.show_page("difficulty", game_info=GAMES_INFO[0])
                self._resize(*size)
                page = self.app.current_page
                content = page.winfo_children()[0]
                back_button, header, selector_title, list_panel = content.winfo_children()
                rows = [
                    widget for widget in list_panel.winfo_children()
                    if isinstance(widget, tk.Frame) and widget.winfo_height() > 1
                ]
                start_buttons = [
                    widget for row in rows for widget in row.winfo_children()
                    if isinstance(widget, tk.Button) and widget.cget("text") == "开始"
                ]
                best_labels = [
                    widget for row in rows for widget in row.winfo_children()
                    if isinstance(widget, tk.Label)
                    and (widget.cget("text").startswith("最佳")
                         or widget.cget("text") == "尚无成绩")
                ]
                meta_labels = [
                    widget for widget in self._walk(header)
                    if isinstance(widget, tk.Label)
                    and "预计时长" in widget.cget("text")
                    and "共 3 局" in widget.cget("text")
                ]

                self.assertEqual(len(rows), 5)
                self.assertEqual(len(start_buttons), 5)
                self.assertEqual(len(best_labels), 5)
                self.assertEqual(len(meta_labels), 1)
                for widget in (
                    back_button, header, selector_title, list_panel,
                    *rows, *start_buttons, *best_labels, *meta_labels,
                ):
                    self.assert_visible_inside(widget, page)
                self.assert_no_overlap(
                    (back_button, header, selector_title, list_panel)
                )
                self.assert_no_overlap(rows)
                for row in rows:
                    for widget in self._walk(row):
                        if widget is not row:
                            self.assert_visible_inside(widget, row)
                for button in (back_button, *start_buttons):
                    self.assertTrue(button.bind("<Return>"))
                    self.assertTrue(button.bind("<space>"))

    def test_theme_bindings_stay_stable_across_rebuilds_and_refreshes(self):
        page = self.app.current_page
        home_baseline = len(page._theme_bindings)
        for index in range(10):
            self._resize(900 if index % 2 == 0 else 1120, 640 if index % 2 == 0 else 780)
        self.assertEqual(len(page._theme_bindings), home_baseline)
        self._assert_bindings_are_live(page)

        self.app.show_page("records")
        self._settle()
        page = self.app.current_page
        records_baseline = len(page._theme_bindings)
        for index in range(10):
            page._game_var.set("所有项目" if index % 2 == 0 else GAMES_INFO[0]["name"])
            page._refresh()
            self.app.update_idletasks()
        self.assertEqual(len(page._theme_bindings), records_baseline)
        self._assert_bindings_are_live(page)
        for theme_id in ("calm", "studio", "dashboard"):
            self.app.set_theme(theme_id)
            self._assert_bindings_are_live(page)
            self.assertEqual(len(page._theme_bindings), records_baseline)

    def _assert_bindings_are_live(self, page):
        for widget, _options in page._theme_bindings:
            self.assertTrue(widget.winfo_exists(), str(widget))

    def test_focused_buttons_receive_each_new_theme_focus_color(self):
        page_button = self.app.current_page._primary_action
        for button in (page_button, self.app.nav_btns["home"]):
            with self.subTest(button=str(button)):
                self.app.set_theme("calm")
                button.focus_force()
                self.app.update()
                self.assertIs(button.focus_get(), button)
                for theme_id in ("studio", "dashboard"):
                    self.app.set_theme(theme_id)
                    self.assertEqual(
                        button.cget("highlightbackground"),
                        theme_manager.THEMES[theme_id]["colors"]["COLOR_PRIMARY"],
                    )


if __name__ == "__main__":
    unittest.main()
