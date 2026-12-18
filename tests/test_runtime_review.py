import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import database
import theme_manager
from config import GAMES_INFO, ROUNDS_PER_GAME
from main import App


def contrast_ratio(first, second):
    def luminance(color):
        channels = (int(color[index:index + 2], 16) / 255 for index in (1, 3, 5))
        linear = [value / 12.92 if value <= 0.04045 else
                  ((value + 0.055) / 1.055) ** 2.4 for value in channels]
        return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear))

    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


class RuntimeReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.config_patch = patch.object(theme_manager, "CONFIG_PATH", root / "theme.json")
        self.database_patch = patch.object(database, "DB_PATH", str(root / "records.db"))
        self.resize_patch = patch("pages.home_page.HomePage._on_resize")
        self.confirm_patch = patch("tkinter.messagebox.askyesno", return_value=True)
        self.config_patch.start()
        self.database_patch.start()
        self.resize_patch.start()
        self.confirm_patch.start()
        self.addCleanup(self.config_patch.stop)
        self.addCleanup(self.database_patch.stop)
        self.addCleanup(self.resize_patch.stop)
        self.addCleanup(self.confirm_patch.stop)
        self.app = App()
        self.addCleanup(self._close_app)
        self.app.update()

    def _close_app(self):
        try:
            if self.app.winfo_exists():
                self.app.update_idletasks()
                self.app.destroy()
        except tk.TclError:
            pass
        theme_manager._sync_imported_color_globals(theme_manager.DEFAULT_THEME_ID)

    def launch(self, game_info, difficulty="easy"):
        self.app.show_page("difficulty", game_info=game_info)
        page = self.app.current_page
        page._launch_game(difficulty)
        self.app.update()
        return page, page.winfo_children()[0]

    def test_all_navigation_routes_share_one_cancelable_game_guard(self):
        page, game = self.launch(GAMES_INFO[0], difficulty="medium")
        pending = game._after_ids.copy()
        self.assertTrue(pending)
        active_page_name = self.app._active_page_name
        with patch("tkinter.messagebox.askyesno", return_value=False) as confirm:
            self.app.show_page("home")
            self.app.show_page("records")
            self.app.nav_mark.event_generate("<Button-1>")
            self.assertEqual(confirm.call_count, 3)
        self.assertIs(self.app.current_page, page)
        self.assertTrue(game.winfo_exists())
        self.assertEqual(game.current_round, 1)
        self.assertEqual(len(game._after_ids), len(pending))
        self.assertEqual(len(game._scheduled), len(pending))
        self.assertEqual(self.app._active_page_name, active_page_name)
        with patch("tkinter.messagebox.askyesno", return_value=True) as confirm:
            game._quit()
            confirm.assert_called_once()
        self.assertNotEqual(self.app.current_page, page)
        self.assertFalse(game.winfo_exists())

    def test_finished_game_navigates_without_prompt(self):
        _, game = self.launch(GAMES_INFO[0])
        game._training_complete = True
        with patch("tkinter.messagebox.askyesno") as confirm:
            self.app.show_page("records")
            confirm.assert_not_called()
        self.assertFalse(game.winfo_exists())

    def test_schulte_cells_and_result_action_retint_across_themes(self):
        _, game = self.launch(GAMES_INFO[0])
        original_canvas = game._canvas
        rect = next(iter(game._cells.values()))[0]
        self.assertEqual(original_canvas.itemcget(rect, "fill"), "#FFFFFF")
        self.app.set_theme("studio")
        self.assertIs(game._canvas, original_canvas)
        self.assertEqual(original_canvas.cget("bg"), "#202736")
        self.assertEqual(original_canvas.itemcget(rect, "fill"), "#202736")
        self.app.set_theme("calm")
        game._on_round_complete(80)
        self.assertEqual(game.round_label.cget("text"), "第 1 / 3 局  ·  本局 80")
        action = next(widget for widget in game.game_area.winfo_children()[0].winfo_children()
                      if isinstance(widget, tk.Button))
        self.app.set_theme("studio")
        studio = theme_manager.THEMES["studio"]["colors"]
        self.assertEqual(action.cget("bg"), studio["COLOR_PRIMARY"])
        self.assertEqual(action.cget("fg"), studio["COLOR_ON_PRIMARY"])
        self.app.set_theme("dashboard")
        self.assertEqual(action.cget("bg"), theme_manager.THEMES["dashboard"]["colors"]["COLOR_PRIMARY"])
        self.assertEqual(action.cget("fg"), theme_manager.THEMES["dashboard"]["colors"]["COLOR_ON_PRIMARY"])
        game.current_round = ROUNDS_PER_GAME
        game.round_scores = [80, 70, 90]
        game._show_final_result()
        self.assertEqual(game.round_label.cget("text"), "第 3 / 3 局  ·  平均 80")
        final_panel = game.game_area.winfo_children()[0]
        self.app.set_theme("studio")
        self.assertEqual(final_panel.cget("bg"), studio["COLOR_CARD_BG"])
        final_buttons = []
        stack = [final_panel]
        while stack:
            widget = stack.pop()
            stack.extend(widget.winfo_children())
            if isinstance(widget, tk.Button):
                final_buttons.append(widget)
        self.assertEqual(len(final_buttons), 3)
        self.assertEqual(final_buttons[0].cget("bg"), studio["COLOR_SURFACE_ALT"])
        self.assertEqual(final_buttons[-1].cget("bg"), studio["COLOR_PRIMARY"])

    def test_each_game_switches_in_place_with_scheduled_work_preserved(self):
        begin_methods = {
            "stroop": "_build_ui",
            "digit_memory": "_build_sequence_ui",
            "attentional_blink": "_begin",
            "dual_task": "_begin",
            "sustained_attention": "_begin",
        }
        for info in GAMES_INFO:
            with self.subTest(game=info["key"]):
                self.app.set_theme("calm")
                _, game = self.launch(info)
                if info["key"] in begin_methods:
                    game.cancel_scheduled()
                    game.game_area.winfo_children()[0].destroy()
                    getattr(game, begin_methods[info["key"]])()
                page = self.app.current_page
                pending = game._after_ids.copy()
                surfaces = []
                primary_ink = []
                stack = [game]
                while stack:
                    widget = stack.pop()
                    stack.extend(widget.winfo_children())
                    try:
                        if widget.cget("bg") == "#FFFFFF":
                            surfaces.append(widget)
                    except tk.TclError:
                        pass
                    try:
                        if widget.cget("fg") == "#2E7D72":
                            primary_ink.append(widget)
                    except tk.TclError:
                        pass
                self.assertTrue(surfaces)
                self.assertEqual(game.round_label.cget("text"), "第 1 / 3 局  ·  本局 0")
                self.app.set_theme("studio")
                self.assertIs(self.app.current_page, page)
                self.assertIs(page.winfo_children()[0], game)
                self.assertEqual(game.current_round, 1)
                self.assertEqual(game._after_ids, pending)
                self.assertEqual(game.game_area.cget("bg"), "#151A24")
                self.assertTrue(all(widget.cget("bg") == "#202736" for widget in surfaces))
                self.assertTrue(all(widget.cget("fg") == "#ECB44D" for widget in primary_ink))
                self.app.set_theme("dashboard")
                self.assertIs(page.winfo_children()[0], game)
                self.assertEqual(game.current_round, 1)
                self.assertEqual(game._after_ids, pending)
                self.assertEqual(game.game_area.cget("bg"), "#F5F1EA")
                game._training_complete = True
                self.app.show_page("home")
                self.app.update_idletasks()
                self.app.set_theme("calm")

    def test_modal_confirm_freezes_dual_task_and_resumes_without_duplicate_ticks(self):
        _, game = self.launch(GAMES_INFO[4])
        game.cancel_scheduled()
        game.game_area.winfo_children()[0].destroy()
        game._begin()
        elapsed = game.elapsed
        frames = game.tracking_frames
        game.signal_active = True
        game.current_signal_time = time.time()
        signal_hits = game.signal_hits
        score_text = game.round_label.cget("text")
        def wait_then_cancel(*_args, **_kwargs):
            done = tk.BooleanVar(master=self.app)
            self.app.after(300, lambda: done.set(True))
            self.app.wait_variable(done)
            self.assertEqual(game.elapsed, elapsed)
            self.assertEqual(game.tracking_frames, frames)
            game._on_signal_response(None)
            self.assertEqual(game.signal_hits, signal_hits)
            self.assertEqual(game.round_label.cget("text"), score_text)
            return False
        with patch("tkinter.messagebox.askyesno", side_effect=wait_then_cancel):
            self.app.show_page("records")
        self.assertTrue(game.winfo_exists())
        self.assertFalse(game._paused)
        self.assertEqual(len(game._after_ids), 1)
        done = tk.BooleanVar(master=self.app)
        self.app.after(120, lambda: done.set(True))
        self.app.wait_variable(done)
        self.assertGreater(game.elapsed, elapsed)
        self.assertGreater(game.tracking_frames, frames)
        self.assertEqual(len(game._after_ids), 1)

    def test_modal_cancel_preserves_schulte_input_and_wall_clock(self):
        page, game = self.launch(GAMES_INFO[0], difficulty="medium")
        self._click_schulte(game, 1)
        before = time.time() - game.start_time
        next_num = game.next_num
        score_text = game.round_label.cget("text")

        def wait_then_cancel(*_args, **_kwargs):
            done = tk.BooleanVar(master=self.app)
            self.app.after(300, lambda: done.set(True))
            self.app.wait_variable(done)
            self._click_schulte(game, 2)
            self.assertEqual(game.next_num, next_num)
            self.assertEqual(game.round_label.cget("text"), score_text)
            return False

        with patch("tkinter.messagebox.askyesno", side_effect=wait_then_cancel):
            self.app.show_page("home")
        self.assertIs(self.app.current_page, page)
        self.assertLess(abs((time.time() - game.start_time) - before), 0.15)
        self._click_schulte(game, 2)
        self.assertEqual(game.next_num, 3)

    def test_stroop_cancel_after_resume_removes_replayed_timeout(self):
        _, game = self.launch(GAMES_INFO[1])
        game.cancel_scheduled()
        game.game_area.winfo_children()[0].destroy()
        game._build_ui()
        old_timeout_id = game._timeout_id
        with patch("tkinter.messagebox.askyesno", return_value=False):
            self.app.show_page("home")
        self.assertNotIn(old_timeout_id, game._after_ids)
        game._respond("R")
        self.assertEqual(len(game._after_ids), 1)
        self.assertEqual(len(game._scheduled), 1)

    @staticmethod
    def _click_schulte(game, number):
        row, col = next(key for key, value in game._cells.items() if value[2] == number)
        event = type("Click", (), {
            "x": col * game._cell_size + 1,
            "y": row * game._cell_size + 1,
        })()
        game._on_click(event)

    def test_window_close_uses_same_guard(self):
        _, game = self.launch(GAMES_INFO[0])
        handler = self.app.protocol("WM_DELETE_WINDOW")
        self.assertTrue(handler)
        with patch("tkinter.messagebox.askyesno", return_value=False) as confirm:
            self.app.tk.call(handler)
            confirm.assert_called_once()
        self.assertTrue(self.app.winfo_exists())
        self.assertTrue(game.winfo_exists())
        with patch("tkinter.messagebox.askyesno", return_value=True) as confirm:
            self.app.tk.call(handler)
            confirm.assert_called_once()
        self.assertEqual(self.app.tk.call("info", "commands", self.app._w), "")

    def test_window_close_without_game_is_immediate(self):
        handler = self.app.protocol("WM_DELETE_WINDOW")
        with patch("tkinter.messagebox.askyesno") as confirm:
            self.app.tk.call(handler)
            confirm.assert_not_called()
        self.assertEqual(self.app.tk.call("info", "commands", self.app._w), "")

    def test_sustained_distractor_preset_keeps_original_x(self):
        from config import GAME_DIFFICULTY
        _, game = self.launch(GAMES_INFO[5], difficulty="very_hard")
        self.assertEqual(game.distractors, GAME_DIFFICULTY["sustained_attention"]["very_hard"]["distractor_set"])
        self.assertIn("X", game.distractors)

    def test_live_score_updates_in_each_game(self):
        cases = (
            ("schulte", lambda game: self._click_schulte(game, 1)),
            ("stroop", lambda game: game._respond(next(key for key, name in __import__("games.stroop_test", fromlist=["COLOR_KEYS"]).COLOR_KEYS.items() if name == game._current_color))),
            ("digit_memory", self._score_digit_memory),
            ("attentional_blink", self._score_attentional_blink),
            ("dual_task", self._score_dual_task),
            ("sustained_attention", self._score_sustained_attention),
        )
        begin_methods = {"stroop": "_build_ui", "digit_memory": "_build_sequence_ui", "attentional_blink": "_begin", "dual_task": "_begin", "sustained_attention": "_begin"}
        for key, score_action in cases:
            with self.subTest(game=key):
                self.app.set_theme("calm")
                _, game = self.launch(next(info for info in GAMES_INFO if info["key"] == key))
                if key in begin_methods:
                    game.cancel_scheduled()
                    game.game_area.winfo_children()[0].destroy()
                    getattr(game, begin_methods[key])()
                self.assertIn("本局 0", game.round_label.cget("text"))
                score_action(game)
                self.assertNotIn("本局 0", game.round_label.cget("text"))
                game._training_complete = True
                self.app.show_page("home")
                self.app.update_idletasks()

    @staticmethod
    def _score_digit_memory(game):
        game.cancel_scheduled()
        game._show_input_phase()
        game._input_var.set("".join(game.digits))
        game._check_result()

    @staticmethod
    def _score_attentional_blink(game):
        game.cancel_scheduled()
        game._show_response_phase()
        entries = [widget for widget in game._response_frame.winfo_children() if isinstance(widget, tk.Entry)]
        entries[0].insert(0, game.all_trials[0]["t1"])
        entries[1].insert(0, game.all_trials[0]["t2"])
        confirm = next(widget for widget in game._response_frame.winfo_children() if isinstance(widget, tk.Label) and widget.cget("text") == "按回车确认")
        game.update_idletasks()
        confirm.event_generate("<Button-1>")

    @staticmethod
    def _score_dual_task(game):
        game.mouse_x, game.mouse_y = game.ball_x, game.ball_y
        game._update()

    @staticmethod
    def _score_sustained_attention(game):
        game._current_is_target = True
        game.total_targets = 1
        game._char_start_time = time.time()
        game._on_space(None)

    def test_dynamic_canvas_items_follow_theme_without_restart(self):
        for info in (GAMES_INFO[4], GAMES_INFO[5]):
            with self.subTest(game=info["key"]):
                self.app.set_theme("calm")
                _, game = self.launch(info)
                game.cancel_scheduled()
                game.game_area.winfo_children()[0].destroy()
                game._begin()
                canvas = game._canvas if info["key"] == "dual_task" else game._progress_canvas
                ball_or_bar = game._ball if info["key"] == "dual_task" else game._progress_bar
                self.assertEqual(canvas.itemcget(ball_or_bar, "fill"), "#2E7D72")
                for theme_id in ("studio", "dashboard"):
                    self.app.set_theme(theme_id)
                    colors = theme_manager.THEMES[theme_id]["colors"]
                    self.assertEqual(canvas.itemcget(ball_or_bar, "fill"), colors["COLOR_PRIMARY"])
                    self.assertEqual(canvas.cget("bg"), colors["COLOR_CARD_BG"])
                game._training_complete = True
                self.app.show_page("home")
                self.app.update_idletasks()


class ThemeContrastTests(unittest.TestCase):
    def test_primary_action_text_meets_normal_contrast_in_all_themes(self):
        for theme_id, theme in theme_manager.THEMES.items():
            colors = theme["colors"]
            with self.subTest(theme=theme_id):
                for background in ("COLOR_PRIMARY", "COLOR_PRIMARY_HOVER"):
                    self.assertGreaterEqual(
                        contrast_ratio(colors["COLOR_ON_PRIMARY"], colors[background]), 4.5
                    )

    def test_error_action_text_meets_normal_contrast_in_all_themes(self):
        for theme_id, theme in theme_manager.THEMES.items():
            colors = theme["colors"]
            with self.subTest(theme=theme_id):
                self.assertGreaterEqual(
                    contrast_ratio(colors["COLOR_ON_ERROR"], colors["COLOR_ERROR"]), 4.5
                )


if __name__ == "__main__":
    unittest.main()
