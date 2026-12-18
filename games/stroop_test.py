"""Stroop color-word test with guarded keyboard and pointer input."""
import random
import time
import tkinter as tk

from config import *
from games.base_game import BaseGame

COLOR_NAMES = ("红", "绿", "蓝")
COLOR_HEX = {"红": "#FF3B30", "绿": "#34C759", "蓝": "#007AFF"}
COLOR_KEYS = {"R": "红", "G": "绿", "B": "蓝"}


class StroopTestGame(BaseGame):
    def _play_round(self):
        self.trials_total = self.params["trials"]
        self.time_per = self.params["time_per"]
        self.conflict_ratio = self.params["conflict_ratio"]
        self.trials = []
        for _ in range(self.trials_total):
            word = random.choice(COLOR_NAMES)
            if random.random() < self.conflict_ratio:
                font_color = random.choice([color for color in COLOR_NAMES if color != word])
            else:
                font_color = word
            self.trials.append((word, font_color))

        self.trial_idx = 0
        self.correct_count = 0
        self.correct_reaction_times = []
        self.accepting_response = False
        self._timeout_id = None
        self.start_countdown(self._build_ui)

    def _build_ui(self):
        tk.Label(
            self.game_area,
            text="选择文字显示的颜色，忽略文字本身的含义",
            font=FONT_BODY, bg=COLOR_BG, fg=COLOR_TEXT,
        ).pack(pady=(8, 16))

        self._progress = tk.Label(
            self.game_area, text="", font=FONT_SMALL,
            bg=COLOR_BG, fg=COLOR_TEXT_TERTIARY,
        )
        self._progress.pack()

        stimulus = tk.Frame(
            self.game_area, bg=COLOR_CARD_BG, height=190,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        stimulus.pack(fill=tk.X, padx=100, pady=(10, 16))
        stimulus.pack_propagate(False)
        self._stim_label = tk.Label(
            stimulus, text="", font=(FONT_DISPLAY, 58, "bold"),
            bg=COLOR_CARD_BG,
        )
        self._stim_label.pack(expand=True)

        controls = tk.Frame(self.game_area, bg=COLOR_BG)
        controls.pack()
        for key, color_name in COLOR_KEYS.items():
            color = COLOR_HEX[color_name]
            tk.Button(
                controls, text=f"{key}  {color_name}",
                command=lambda k=key: self._respond(k),
                font=FONT_BODY_BOLD, bg=color, fg="#FFFFFF",
                activebackground=color, activeforeground="#FFFFFF",
                relief="flat", bd=0, highlightthickness=0,
                padx=22, pady=11, cursor="hand2", width=8,
            ).pack(side=tk.LEFT, padx=6)

        self._feedback = tk.Label(
            self.game_area, text="", font=FONT_HEADING,
            bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._feedback.pack(pady=(14, 0))
        self.bind_global("<KeyPress>", self._on_key)
        self.focus_set()
        self._show_trial()

    def _on_key(self, event):
        key = event.keysym.upper()
        if key in COLOR_KEYS:
            self._respond(key)

    def _show_trial(self):
        if self.trial_idx >= self.trials_total:
            self._finish_round()
            return

        self._feedback.configure(text="")
        word, font_color_name = self.trials[self.trial_idx]
        self._current_color = font_color_name
        self._trial_start = time.perf_counter()
        self.accepting_response = True
        self._stim_label.configure(text=word, fg=COLOR_HEX[font_color_name])
        self._progress.configure(text=f"{self.trial_idx + 1} / {self.trials_total}")
        self._timeout_id = self.schedule(int(self.time_per * 1000), self._on_timeout)

    def _respond(self, key):
        if not self.accepting_response or self._paused:
            return
        self.accepting_response = False
        self.cancel_task(self._timeout_id)
        reaction_time = time.perf_counter() - self._trial_start
        is_correct = COLOR_KEYS[key] == self._current_color

        if is_correct:
            self.correct_count += 1
            self.correct_reaction_times.append(reaction_time)
            self._feedback.configure(text="正确", fg=COLOR_CORRECT)
        else:
            self._feedback.configure(text="错误", fg=COLOR_ERROR)

        self.trial_idx += 1
        self._update_live_score()
        self.schedule(260, self._show_trial)

    def _on_timeout(self):
        if not self.accepting_response or self._paused:
            return
        self.accepting_response = False
        self._feedback.configure(text="超时", fg=COLOR_ERROR)
        self.trial_idx += 1
        self._update_live_score()
        self.schedule(260, self._show_trial)

    def _update_live_score(self):
        observed = self.trial_idx / self.trials_total
        average_rt = (
            sum(self.correct_reaction_times) / len(self.correct_reaction_times)
            if self.correct_reaction_times else self.time_per
        )
        speed_factor = max(0, 1 - average_rt / (self.time_per * 2))
        self.update_current_score(
            self.correct_count / self.trials_total * 70 + speed_factor * observed * 30
        )

    def _finish_round(self):
        accuracy = self.correct_count / self.trials_total
        average_rt = (
            sum(self.correct_reaction_times) / len(self.correct_reaction_times)
            if self.correct_reaction_times else self.time_per
        )
        speed_factor = max(0, 1 - average_rt / (self.time_per * 2))
        score = (accuracy * 0.7 + speed_factor * 0.3) * 100
        self._on_round_complete(
            score,
            accuracy=accuracy,
            reaction_time=average_rt * 1000,
            details={"correct": self.correct_count, "total": self.trials_total},
        )
