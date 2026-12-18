"""
游戏：注意力眨眼 (Attentional Blink)
RSVP 快速序列视觉呈现 — 捕捉 T1(数字) 和 T2(字母)
"""
import tkinter as tk
import random
import string
from games.base_game import BaseGame
from config import *


class AttentionalBlinkGame(BaseGame):
    def _play_round(self):
        params = self.params
        self.rate = params["rate"]           # 每秒显示个数
        self.stream_len = params["stream_len"]
        self.total_trials = params["trials"]
        lag = params["t1_t2_lag"]

        self.trial_idx = 0
        self.t1_correct = 0
        self.t2_correct = 0
        self.accepting_response = False

        # 生成所有试次
        self.all_trials = []
        for _ in range(self.total_trials):
            # T1 位置（避开开头和结尾）
            t1_pos = random.randint(2, self.stream_len - 5)
            # T2 位置
            if isinstance(lag, tuple):
                t2_lag = random.randint(lag[0], lag[1])
            else:
                t2_lag = lag
            t2_pos = min(t1_pos + t2_lag, self.stream_len - 1)

            # 生成字符流
            letters = [c for c in string.ascii_uppercase if c not in ('I', 'O')]
            stream = []
            for i in range(self.stream_len):
                if i == t1_pos:
                    stream.append(("digit", str(random.randint(2, 9))))
                elif i == t2_pos:
                    stream.append(("target", random.choice(letters)))
                else:
                    stream.append(("distractor", random.choice(letters)))

            self.all_trials.append({
                "stream": stream,
                "t1": stream[t1_pos][1],
                "t2": stream[t2_pos][1],
            })

        self.start_countdown(self._begin)

    def _begin(self):
        self._build_ui()
        self._start_trial()

    def _build_ui(self):
        hint = tk.Label(
            self.game_area,
            text="屏幕中央将快速闪过一串字符\n记住红色数字（T1）与蓝色字母（T2）",
            font=FONT_BODY, bg=COLOR_BG, fg=COLOR_TEXT, justify="center",
        )
        hint.pack(pady=(30, 20))

        self._stream_label = tk.Label(
            self.game_area, text="", font=(FONT_MONO, 56, "bold"),
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self._stream_label.pack(pady=40)

        self._progress_label = tk.Label(
            self.game_area, text="", font=FONT_SMALL,
            bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._progress_label.pack()

        self._response_frame = tk.Frame(self.game_area, bg=COLOR_BG)

    def _start_trial(self):
        if self.trial_idx >= self.total_trials:
            self._finish_round()
            return

        trial = self.all_trials[self.trial_idx]
        self._stream_label.pack(pady=40)
        if self._response_frame.winfo_exists():
            self._response_frame.pack_forget()
        self._progress_label.configure(
            text=f"试次 {self.trial_idx + 1} / {self.total_trials}"
        )

        self._stream_chars = trial["stream"]
        self._stream_pos = 0
        self._show_stream_char()

    def _show_stream_char(self):
        if self._stream_pos >= len(self._stream_chars):
            self._show_response_phase()
            return

        char_type, char = self._stream_chars[self._stream_pos]
        if char_type == "digit":
            # T1：数字用红色显示
            self._stream_label.configure(text=char, fg=COLOR_ERROR)
        elif char_type == "target":
            # T2：目标字母使用系统浅蓝强调色。
            self._stream_label.configure(text=char, fg=COLOR_ACCENT)
        else:
            # 干扰项使用主文本色。
            self._stream_label.configure(text=char, fg=COLOR_TITLE)

        self._stream_pos += 1
        interval = int(1000 / self.rate)
        self.schedule(interval, self._show_stream_char)

    def _show_response_phase(self):
        self._stream_label.pack_forget()

        trial = self.all_trials[self.trial_idx]
        self.accepting_response = True
        self._response_frame = tk.Frame(self.game_area, bg=COLOR_BG)
        self._response_frame.pack(pady=20)

        tk.Label(
            self._response_frame,
            text="你看到的数字(T1)是什么？", font=FONT_BODY,
            bg=COLOR_BG, fg=COLOR_TEXT,
        ).pack()

        t1_var = tk.StringVar()
        t1_entry = tk.Entry(
            self._response_frame, textvariable=t1_var,
            font=(FONT_MONO, 22), justify="center", width=6,
            bg=COLOR_CARD_BG, fg=COLOR_TITLE, insertbackground=COLOR_PRIMARY,
            relief="flat", highlightthickness=1,
            highlightbackground=COLOR_BORDER, highlightcolor=COLOR_PRIMARY,
        )
        t1_entry.pack(pady=4)

        tk.Label(
            self._response_frame,
            text="你看到的字母(T2)是什么？", font=FONT_BODY,
            bg=COLOR_BG, fg=COLOR_TEXT,
        ).pack(pady=(12, 0))

        t2_var = tk.StringVar()
        t2_entry = tk.Entry(
            self._response_frame, textvariable=t2_var,
            font=(FONT_MONO, 22), justify="center", width=6,
            bg=COLOR_CARD_BG, fg=COLOR_TITLE, insertbackground=COLOR_PRIMARY,
            relief="flat", highlightthickness=1,
            highlightbackground=COLOR_BORDER, highlightcolor=COLOR_PRIMARY,
        )
        t2_entry.pack(pady=4)

        def on_confirm(e=None):
            if not self.accepting_response or self._paused:
                return
            self.accepting_response = False
            if t1_var.get().strip() == trial["t1"]:
                self.t1_correct += 1
            if t2_var.get().strip().upper() == trial["t2"].upper():
                self.t2_correct += 1

            self.trial_idx += 1
            self.update_current_score(
                (self.t1_correct * 0.4 + self.t2_correct * 0.6)
                / self.total_trials * 100
            )
            self._response_frame.destroy()
            self._start_trial()

        confirm = tk.Label(
            self._response_frame, text="按回车确认", font=FONT_BODY,
            bg=COLOR_BG, fg=COLOR_PRIMARY, cursor="hand2",
        )
        confirm.pack(pady=12)
        confirm.bind("<Button-1>", on_confirm)
        t1_entry.bind("<Return>", lambda _event: t2_entry.focus_set())
        t2_entry.bind("<Return>", on_confirm)
        t1_entry.focus_set()

    def _finish_round(self):
        t1_acc = self.t1_correct / self.total_trials
        t2_acc = self.t2_correct / self.total_trials
        # T2 更难 → 权重更高
        score = (t1_acc * 0.4 + t2_acc * 0.6) * 100

        self._on_round_complete(
            score,
            accuracy=(t1_acc + t2_acc) / 2,
            details={
                "t1_correct": self.t1_correct,
                "t2_correct": self.t2_correct,
                "trials": self.total_trials,
            },
        )
