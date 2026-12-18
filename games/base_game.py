"""Shared round lifecycle, callback cleanup, and result presentation."""
import math
import time
import tkinter as tk
from tkinter import messagebox

from components.apple_ui import button
from config import *
from database import get_game_best, save_record


class BaseGame(tk.Frame):
    def __init__(self, parent, app, difficulty, game_name, game_key, **kwargs):
        super().__init__(parent, bg=COLOR_BG, **kwargs)
        self.app = app
        self.difficulty = difficulty
        self.game_name = game_name
        self.game_key = game_key
        self.params = GAME_DIFFICULTY.get(game_key, {}).get(difficulty, {})

        self.round_scores = []
        self.current_round = 0
        self._after_ids = set()
        self._scheduled = {}
        self._rescheduled_ids = {}
        self._paused_callbacks = []
        self._paused = False
        self._global_bindings = []
        self._round_complete = False
        self._continuing = False
        self._destroying = False
        self._training_complete = False
        self._theme_bindings = []

        self._build_header()
        self.schedule(0, self._start_next_round)

    def _build_header(self):
        header = tk.Frame(
            self, bg=COLOR_CARD_BG, height=52,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self._theme(header, bg="COLOR_CARD_BG", highlightbackground="COLOR_DIVIDER")
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        inner = tk.Frame(header, bg=COLOR_CARD_BG)
        self._theme(inner, bg="COLOR_CARD_BG")
        inner.pack(fill=tk.BOTH, padx=22, pady=8)
        title_label = tk.Label(
            inner,
            text=f"{self.game_name}  ·  {DIFFICULTY_LABELS[self.difficulty]}",
            font=FONT_BODY_BOLD, bg=COLOR_CARD_BG, fg=COLOR_TITLE,
        )
        self._theme(title_label, bg="COLOR_CARD_BG", fg="COLOR_TITLE")
        title_label.pack(side=tk.LEFT)

        quit_button = button(
            inner, "退出训练", self._quit, variant="danger", padx=12, pady=6,
        )
        self._theme(
            quit_button,
            bg="COLOR_ERROR",
            fg="COLOR_ON_ERROR",
            activebackground="COLOR_ERROR",
            activeforeground="COLOR_ON_ERROR",
            highlightbackground="COLOR_DIVIDER",
            highlightcolor="COLOR_PRIMARY",
        )
        quit_button.pack(side=tk.RIGHT)
        self.round_label = tk.Label(
            inner, text="", font=FONT_SMALL,
            bg=COLOR_CARD_BG, fg=COLOR_TEXT,
        )
        self._theme(self.round_label, bg="COLOR_CARD_BG", fg="COLOR_TEXT")
        self.round_label.pack(side=tk.RIGHT, padx=(0, 16))

        self.game_area = tk.Frame(self, bg=COLOR_BG)
        self._theme(self.game_area, bg="COLOR_BG")
        self.game_area.pack(fill=tk.BOTH, expand=True, padx=28, pady=18)

    def _theme(self, widget, **options):
        self._theme_bindings.append((widget, options))
        tokens = getattr(widget, "_theme_option_tokens", {}).copy()
        for option, token in options.items():
            tokens[{"bg": "background", "fg": "foreground"}.get(option, option)] = token
        widget._theme_option_tokens = tokens

    def refresh_theme(self):
        """Reapply explicit game colors while retaining all game state."""
        self.configure(bg=COLOR_BG)
        for widget, options in tuple(self._theme_bindings):
            try:
                widget.configure(**{
                    option: globals().get(token, token)
                    for option, token in options.items()
                })
            except tk.TclError:
                continue
        refresh = getattr(self, "_refresh_game_theme", None)
        if callable(refresh):
            refresh()

    def schedule(self, delay_ms, callback):
        if self._paused:
            self._paused_callbacks.append((delay_ms, callback, None))
            return None
        holder = {}

        def run():
            after_id = holder.get("id")
            if after_id:
                self._after_ids.discard(after_id)
                self._scheduled.pop(after_id, None)
                for old_id, current_id in tuple(self._rescheduled_ids.items()):
                    if current_id == after_id:
                        self._rescheduled_ids.pop(old_id, None)
            if not self._destroying and self.winfo_exists():
                callback()

        after_id = self.after(delay_ms, run)
        holder["id"] = after_id
        self._after_ids.add(after_id)
        self._scheduled[after_id] = (time.monotonic() + delay_ms / 1000, callback)
        return after_id

    def _pause_training(self):
        if self._paused:
            return
        self._paused = True
        self._pause_started = time.monotonic()
        self._paused_callbacks = [
            (max(0, round((deadline - self._pause_started) * 1000)), callback, after_id)
            for after_id, (deadline, callback) in self._scheduled.items()
        ]
        for after_id in tuple(self._after_ids):
            self.after_cancel(after_id)
        self._after_ids.clear()
        self._scheduled.clear()

    def _resume_training(self):
        if not self._paused or self._destroying:
            return
        paused_seconds = time.monotonic() - self._pause_started
        for field in ("start_time", "_char_start_time", "current_signal_time", "_trial_start"):
            value = getattr(self, field, None)
            if value is not None:
                setattr(self, field, value + paused_seconds)
        callbacks = self._paused_callbacks
        self._paused_callbacks = []
        self._paused = False
        for delay_ms, callback, old_id in callbacks:
            new_id = self.schedule(delay_ms, callback)
            if old_id and new_id:
                for alias, current_id in tuple(self._rescheduled_ids.items()):
                    if current_id == old_id:
                        self._rescheduled_ids[alias] = new_id
                self._rescheduled_ids[old_id] = new_id

    def cancel_scheduled(self):
        for after_id in tuple(self._after_ids):
            try:
                self.after_cancel(after_id)
            except tk.TclError:
                pass
        self._after_ids.clear()
        self._scheduled.clear()
        self._paused_callbacks.clear()
        self._rescheduled_ids.clear()

    def cancel_task(self, after_id):
        if not after_id:
            return
        while after_id in self._rescheduled_ids:
            after_id = self._rescheduled_ids[after_id]
        try:
            self.after_cancel(after_id)
        except tk.TclError:
            pass
        self._after_ids.discard(after_id)
        self._scheduled.pop(after_id, None)
        self._paused_callbacks = [
            task for task in self._paused_callbacks if task[2] != after_id
        ]
        for old_id, current_id in tuple(self._rescheduled_ids.items()):
            if current_id == after_id:
                self._rescheduled_ids.pop(old_id, None)

    def bind_global(self, sequence, callback):
        root = self.winfo_toplevel()
        func_id = root.bind(sequence, callback, add="+")
        self._global_bindings.append((sequence, func_id))

    def unbind_globals(self):
        if not self.winfo_exists():
            self._global_bindings.clear()
            return
        root = self.winfo_toplevel()
        for sequence, func_id in self._global_bindings:
            try:
                root.unbind(sequence, func_id)
            except tk.TclError:
                pass
        self._global_bindings.clear()

    def _clear_round_resources(self):
        self.cancel_scheduled()
        self.unbind_globals()
        try:
            self.game_area.unbind("<Button-1>")
        except tk.TclError:
            pass

    def _start_next_round(self):
        if self._destroying:
            return
        self._clear_round_resources()
        if self.current_round >= ROUNDS_PER_GAME:
            self._show_final_result()
            return

        self.current_round += 1
        self._round_complete = False
        self._continuing = False
        self.round_label.configure(
            text=f"第 {self.current_round} / {ROUNDS_PER_GAME} 局  ·  本局 0"
        )
        for widget in self.game_area.winfo_children():
            widget.destroy()
        self._play_round()

    def _play_round(self):
        raise NotImplementedError

    def update_current_score(self, score):
        if self._round_complete or self._paused or self._destroying:
            return
        score = float(score)
        if not math.isfinite(score):
            score = 0.0
        score = max(0.0, min(100.0, score))
        self.round_label.configure(
            text=f"第 {self.current_round} / {ROUNDS_PER_GAME} 局  ·  本局 {score:.0f}"
        )

    def _on_round_complete(self, score, accuracy=None, reaction_time=None, details=None):
        if self._round_complete or self._destroying:
            return
        self._round_complete = True
        self._clear_round_resources()
        if self.current_round >= ROUNDS_PER_GAME:
            self._training_complete = True

        score = float(score) if math.isfinite(float(score)) else 0.0
        score = max(0.0, min(100.0, score))
        self.round_scores.append(score)
        self.round_label.configure(
            text=f"第 {self.current_round} / {ROUNDS_PER_GAME} 局  ·  本局 {score:.0f}"
        )
        save_record(
            game_name=self.game_name,
            game_key=self.game_key,
            difficulty=self.difficulty,
            round_num=self.current_round,
            score=score,
            accuracy=accuracy,
            reaction_time=reaction_time,
            details=details,
        )

        for widget in self.game_area.winfo_children():
            widget.destroy()
        panel = tk.Frame(
            self.game_area, bg=COLOR_CARD_BG,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self._theme(panel, bg="COLOR_CARD_BG", highlightbackground="COLOR_DIVIDER")
        panel.pack(expand=True, ipadx=58, ipady=32)
        title = tk.Label(
            panel, text=f"第 {self.current_round} 局完成",
            font=FONT_HEADING, bg=COLOR_CARD_BG, fg=COLOR_TITLE,
        )
        self._theme(title, bg="COLOR_CARD_BG", fg="COLOR_TITLE")
        title.pack(padx=40)
        score_label = tk.Label(
            panel, text=f"{score:.0f}",
            font=(FONT_DISPLAY, 44, "bold"), bg=COLOR_CARD_BG, fg=COLOR_PRIMARY,
        )
        self._theme(score_label, bg="COLOR_CARD_BG", fg="COLOR_PRIMARY")
        score_label.pack(pady=(9, 0))
        score_caption = tk.Label(
            panel, text="得分", font=FONT_SMALL,
            bg=COLOR_CARD_BG, fg=COLOR_TEXT,
        )
        self._theme(score_caption, bg="COLOR_CARD_BG", fg="COLOR_TEXT")
        score_caption.pack()

        label = "查看结果" if self.current_round == ROUNDS_PER_GAME else "下一局"
        button(panel, label, self._continue, width=12).pack(pady=(22, 0))
        self.bind_global("<space>", lambda _event: self._continue())
        self.bind_global("<Return>", lambda _event: self._continue())

    def _continue(self):
        if self._continuing or not self._round_complete:
            return
        self._continuing = True
        self._start_next_round()

    def _show_final_result(self):
        self._clear_round_resources()
        self._training_complete = True
        average = sum(self.round_scores) / max(1, len(self.round_scores))
        self.round_label.configure(
            text=f"第 {self.current_round} / {ROUNDS_PER_GAME} 局  ·  平均 {average:.0f}"
        )
        session_best = max(self.round_scores, default=0.0)
        historical_best = get_game_best(self.game_key, self.difficulty)
        for widget in self.game_area.winfo_children():
            widget.destroy()

        panel = tk.Frame(
            self.game_area, bg=COLOR_CARD_BG,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self._theme(panel, bg="COLOR_CARD_BG", highlightbackground="COLOR_DIVIDER")
        panel.pack(expand=True, ipadx=52, ipady=28)
        title = tk.Label(
            panel, text="训练完成", font=FONT_HEADING,
            bg=COLOR_CARD_BG, fg=COLOR_TITLE,
        )
        self._theme(title, bg="COLOR_CARD_BG", fg="COLOR_TITLE")
        title.pack(padx=42)
        average_label = tk.Label(
            panel, text=f"{average:.0f}",
            font=(FONT_DISPLAY, 48, "bold"), bg=COLOR_CARD_BG, fg=COLOR_PRIMARY,
        )
        self._theme(average_label, bg="COLOR_CARD_BG", fg="COLOR_PRIMARY")
        average_label.pack(pady=(8, 0))
        average_caption = tk.Label(
            panel, text="本次平均得分", font=FONT_SMALL,
            bg=COLOR_CARD_BG, fg=COLOR_TEXT,
        )
        self._theme(average_caption, bg="COLOR_CARD_BG", fg="COLOR_TEXT")
        average_caption.pack()
        session_caption = tk.Label(
            panel, text=f"本次最好一局  {session_best:.0f}", font=FONT_SMALL,
            bg=COLOR_CARD_BG, fg=COLOR_TEXT_TERTIARY,
        )
        self._theme(session_caption, bg="COLOR_CARD_BG", fg="COLOR_TEXT_TERTIARY")
        session_caption.pack(pady=(4, 0))
        if historical_best is not None:
            historical_caption = tk.Label(
                panel, text=f"历史单局最佳  {historical_best:.0f}", font=FONT_SMALL,
                bg=COLOR_CARD_BG, fg=COLOR_TEXT_TERTIARY,
            )
            self._theme(historical_caption, bg="COLOR_CARD_BG", fg="COLOR_TEXT_TERTIARY")
            historical_caption.pack(pady=(2, 0))

        details = tk.Frame(panel, bg=COLOR_SURFACE_ALT)
        self._theme(details, bg="COLOR_SURFACE_ALT")
        details.pack(fill=tk.X, padx=34, pady=(18, 0))
        for index, value in enumerate(self.round_scores, 1):
            item = tk.Frame(details, bg=COLOR_SURFACE_ALT)
            self._theme(item, bg="COLOR_SURFACE_ALT")
            item.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=10, pady=10)
            round_label = tk.Label(
                item, text=f"第 {index} 局", font=FONT_TINY,
                bg=COLOR_SURFACE_ALT, fg=COLOR_TEXT,
            )
            self._theme(round_label, bg="COLOR_SURFACE_ALT", fg="COLOR_TEXT")
            round_label.pack()
            value_label = tk.Label(
                item, text=f"{value:.0f}", font=FONT_BODY_BOLD,
                bg=COLOR_SURFACE_ALT, fg=COLOR_TITLE,
            )
            self._theme(value_label, bg="COLOR_SURFACE_ALT", fg="COLOR_TITLE")
            value_label.pack()

        actions = tk.Frame(panel, bg=COLOR_CARD_BG)
        self._theme(actions, bg="COLOR_CARD_BG")
        actions.pack(pady=(22, 0))
        retry = button(actions, "再来一次", self._restart, width=10)
        retry.pack(side=tk.LEFT, padx=5)
        self._bind_action_keys(retry, self._restart)
        change = button(
            actions, "更换难度", self._change_difficulty,
            variant="secondary", width=10,
        )
        change.pack(side=tk.LEFT, padx=5)
        self._bind_action_keys(change, self._change_difficulty)
        home = button(
            actions, "返回首页", self._quit, variant="secondary", width=10,
        )
        home.pack(side=tk.LEFT, padx=5)
        self._bind_action_keys(home, self._quit)

    def _bind_action_keys(self, widget, command):
        widget.bind(
            "<Return>", lambda _event: (command(), "break")[1], add="+"
        )
        widget.bind(
            "<space>", lambda _event: (command(), "break")[1], add="+"
        )

    def _change_difficulty(self):
        game_info = next(
            (info for info in GAMES_INFO if info.get("key") == self.game_key),
            {"key": self.game_key, "name": self.game_name, "desc": "", "icon": "◎", "accent": COLOR_PRIMARY},
        )
        self.app.show_page("difficulty", game_info=game_info)

    def start_countdown(self, callback, seconds=3):
        overlay = tk.Frame(self.game_area, bg=COLOR_BG)
        overlay.pack(fill=tk.BOTH, expand=True)
        label = tk.Label(
            overlay, text="", font=FONT_LARGE, bg=COLOR_BG, fg=COLOR_PRIMARY,
        )
        label.pack(expand=True)

        def tick(value):
            if value <= 0:
                overlay.destroy()
                callback()
                return
            label.configure(text=str(value))
            self.schedule(COUNTDOWN_INTERVAL_MS, lambda: tick(value - 1))

        tick(seconds)

    def _restart(self):
        self._clear_round_resources()
        self.round_scores = []
        self.current_round = 0
        self._round_complete = False
        self._continuing = False
        self._training_complete = False
        self._start_next_round()

    def confirm_leave(self):
        if self._destroying or self._training_complete:
            return True
        if self._paused:
            return False
        self._pause_training()
        confirmed = False
        try:
            confirmed = messagebox.askyesno(
                "退出训练", "当前训练尚未完成，确定退出吗？", parent=self,
            )
            return confirmed
        finally:
            if not confirmed:
                self._resume_training()

    def _quit(self):
        if self._destroying:
            return
        self.app.show_page("home")

    def destroy(self):
        if self._destroying:
            return
        self._destroying = True
        self.cancel_scheduled()
        self.unbind_globals()
        super().destroy()
