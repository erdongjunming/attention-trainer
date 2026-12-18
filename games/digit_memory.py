"""Sequential digit memory task."""
import random
import tkinter as tk

from components.apple_ui import button
from config import *
from games.base_game import BaseGame


class DigitMemoryGame(BaseGame):
    def _play_round(self):
        self.digits = [str(random.randint(0, 9)) for _ in range(self.params["digits"])]
        self.show_idx = 0
        self.accepting_response = False
        self.start_countdown(self._build_sequence_ui)

    def _build_sequence_ui(self):
        self._status = tk.Label(
            self.game_area, text="记住依次出现的数字",
            font=FONT_BODY, bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._status.pack(pady=(24, 14))
        panel = tk.Frame(
            self.game_area, bg=COLOR_CARD_BG, height=230,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        panel.pack(fill=tk.X, padx=120)
        panel.pack_propagate(False)
        self._digit_display = tk.Label(
            panel, text="", font=(FONT_MONO, 70, "bold"),
            bg=COLOR_CARD_BG, fg=COLOR_PRIMARY,
        )
        self._digit_display.pack(expand=True)
        self._show_next()

    def _show_next(self):
        if self.show_idx >= len(self.digits):
            self._show_input_phase()
            return
        self._digit_display.configure(text=self.digits[self.show_idx])
        self.show_idx += 1
        self.schedule(int(self.params["display_time"] * 1000), self._hide_digit)

    def _hide_digit(self):
        self._digit_display.configure(text="")
        self.schedule(int(self.params["gap"] * 1000), self._show_next)

    def _show_input_phase(self):
        for widget in self.game_area.winfo_children():
            widget.destroy()
        panel = tk.Frame(
            self.game_area, bg=COLOR_CARD_BG,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        panel.pack(expand=True, ipadx=62, ipady=32)
        tk.Label(
            panel, text="输入刚才的数字序列", font=FONT_HEADING,
            bg=COLOR_CARD_BG, fg=COLOR_TITLE,
        ).pack(padx=36)
        tk.Label(
            panel, text=f"共 {len(self.digits)} 位", font=FONT_SMALL,
            bg=COLOR_CARD_BG, fg=COLOR_TEXT,
        ).pack(pady=(4, 16))

        self._input_var = tk.StringVar()
        validate = (self.register(self._validate_input), "%P")
        self._entry = tk.Entry(
            panel, textvariable=self._input_var,
            font=(FONT_MONO, 25), justify="center", width=20,
            bg=COLOR_SURFACE_ALT, fg=COLOR_TITLE,
            insertbackground=COLOR_PRIMARY, relief="flat", bd=0,
            highlightthickness=1, highlightbackground=COLOR_BORDER,
            highlightcolor=COLOR_PRIMARY, validate="key", validatecommand=validate,
        )
        self._entry.pack(ipady=9)
        self._entry.bind("<Return>", lambda _event: self._check_result())
        button(panel, "确认", self._check_result, width=11).pack(pady=(18, 0))
        self.accepting_response = True
        self._entry.focus_set()

    def _validate_input(self, proposed):
        return (not proposed or proposed.isdigit()) and len(proposed) <= len(self.digits)

    def _check_result(self):
        if not self.accepting_response or self._paused:
            return
        self.accepting_response = False
        user = self._input_var.get().strip()
        correct_count = sum(
            1 for index, digit in enumerate(self.digits)
            if index < len(user) and user[index] == digit
        )
        accuracy = correct_count / len(self.digits)
        self.update_current_score(accuracy * 100)
        self._entry.configure(state="readonly")

        for widget in self.game_area.winfo_children():
            widget.destroy()
        panel = tk.Frame(self.game_area, bg=COLOR_BG)
        panel.pack(expand=True)
        tk.Label(
            panel, text=f"{correct_count} / {len(self.digits)} 位正确",
            font=FONT_HEADING, bg=COLOR_BG,
            fg=COLOR_CORRECT if accuracy == 1 else COLOR_TITLE,
        ).pack()
        tk.Label(
            panel, text=f"你的输入  {user or '--'}\n正确序列  {''.join(self.digits)}",
            font=(FONT_MONO, 16), bg=COLOR_BG, fg=COLOR_TEXT, justify="left",
        ).pack(pady=(12, 0))

        self.schedule(1100, lambda: self._on_round_complete(
            accuracy * 100,
            accuracy=accuracy,
            details={"digits": "".join(self.digits), "input": user},
        ))
