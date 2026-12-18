"""
游戏：持续注意测试 (Sustained Attention)
长时间监控，看到目标字母 X 就按空格键
"""
import tkinter as tk
import random
import time
from games.base_game import BaseGame
from config import *


class SustainedAttentionGame(BaseGame):
    def _play_round(self):
        params = self.params
        self.total_duration = params["duration"]    # 秒
        self.target_rate = params["target_rate"]
        self.target_char = "X"
        self.distractors = params["distractor_set"]

        self.start_time = None
        self.elapsed = 0.0
        self.paused = False

        # 成绩统计
        self.hits = 0           # 正确击中目标
        self.misses = 0         # 漏掉目标
        self.false_alarms = 0   # 对非目标按键
        self.total_targets = 0
        self.total_non_targets = 0
        self.reaction_times = []

        self._current_is_target = False
        self._char_start_time = None
        self._responded = False

        self.start_countdown(self._begin)

    def _begin(self):
        self._build_ui()
        self.bind_global("<space>", self._on_space)
        self.focus_set()
        self._next_char()

    def _build_ui(self):
        hint = tk.Label(
            self.game_area,
            text="看到字母 X 时请尽快按 空格键！\n其他字母不要按键",
            font=FONT_BODY, bg=COLOR_BG, fg=COLOR_TEXT, justify="center",
        )
        hint.pack(pady=(20, 20))

        self._char_label = tk.Label(
            self.game_area, text="", font=(FONT_MONO, 72, "bold"),
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self._char_label.pack(pady=40)

        # 进度条
        self.update_idletasks()
        self._progress_width = max(
            320, min(620, self.game_area.winfo_width() - 40)
        )
        self._progress_canvas = tk.Canvas(
            self.game_area, width=self._progress_width, height=24,
            bg=COLOR_CARD_BG, highlightthickness=1, highlightbackground=COLOR_BORDER,
        )
        self._progress_canvas.pack(pady=10)
        self._progress_bar = self._progress_canvas.create_rectangle(
            0, 0, 0, 24, fill=COLOR_PRIMARY, outline="",
        )

        self._time_label = tk.Label(
            self.game_area, text="", font=FONT_SMALL,
            bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._time_label.pack()

        self._feedback_label = tk.Label(
            self.game_area, text="", font=FONT_BODY,
            bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._feedback_label.pack(pady=(10, 0))
        self._refresh_game_theme()

    def _refresh_game_theme(self):
        if not hasattr(self, "_progress_canvas") or not self._progress_canvas.winfo_exists():
            return
        self._progress_canvas.configure(
            bg=COLOR_CARD_BG,
            highlightbackground=COLOR_BORDER,
        )
        self._progress_canvas.itemconfigure(
            self._progress_bar, fill=COLOR_PRIMARY,
        )
        if hasattr(self, "_char_label"):
            self._char_label.configure(
                bg=COLOR_BG,
                fg=COLOR_ERROR if self._current_is_target else COLOR_TITLE,
            )
        if hasattr(self, "_time_label"):
            self._time_label.configure(bg=COLOR_BG, fg=COLOR_TEXT)
        if hasattr(self, "_feedback_label"):
            self._feedback_label.configure(bg=COLOR_BG)

    def _next_char(self):
        if self.elapsed >= self.total_duration:
            self._finish_round()
            return

        # 检查上一轮是否漏掉
        if self._current_is_target and not self._responded and self._char_start_time:
            self.misses += 1

        self._responded = False

        # 决定下一个字符
        if random.random() < self.target_rate:
            char = self.target_char
            self._current_is_target = True
            self.total_targets += 1
        else:
            char = random.choice(self.distractors)
            self._current_is_target = False
            self.total_non_targets += 1
        self.update_current_score(self._current_score())

        self._char_label.configure(
            text=char,
            fg=COLOR_ERROR if char == self.target_char else COLOR_TITLE,
        )
        self._char_start_time = time.time()
        if self.start_time is None:
            self.start_time = time.time()

        # 每个字符显示 1 秒
        self.schedule(1000, self._advance)

    def _advance(self):
        if self._paused:
            return
        self.elapsed += 1
        # 更新进度条
        ratio = min(1, self.elapsed / self.total_duration)
        progress_width = max(
            1, self._progress_canvas.winfo_width() or self._progress_width
        )
        bar_width = ratio * progress_width
        self._progress_canvas.coords(self._progress_bar, 0, 0, bar_width, 24)
        remaining = max(0, self.total_duration - self.elapsed)
        mins = int(remaining // 60)
        secs = int(remaining % 60)
        self._time_label.configure(text=f"剩余: {mins}:{secs:02d}")

        self._feedback_label.configure(text="")
        self._next_char()

    def _on_space(self, event):
        if self._responded or self._char_start_time is None or self._paused:
            return

        rt = time.time() - self._char_start_time
        if self._current_is_target:
            self.hits += 1
            self.reaction_times.append(rt)
            self._feedback_label.configure(text="✓ 击中！", fg=COLOR_CORRECT)
        else:
            self.false_alarms += 1
            self._feedback_label.configure(text="✗ 误报！", fg=COLOR_ERROR)

        self._responded = True
        self.update_current_score(self._current_score())

    def _current_score(self):
        hit_rate = self.hits / max(1, self.total_targets)
        false_alarm_rate = self.false_alarms / max(1, self.total_non_targets)
        return max(0, (hit_rate - false_alarm_rate * 0.5) * 100)

    def _finish_round(self):
        # 最后检查
        if self._current_is_target and not self._responded:
            self.misses += 1

        # 计分
        hit_rate = self.hits / max(1, self.total_targets)
        score = self._current_score()

        avg_rt = (sum(self.reaction_times) / len(self.reaction_times) * 1000
                  if self.reaction_times else 0)

        self._on_round_complete(
            score,
            accuracy=hit_rate,
            reaction_time=avg_rt,
            details={
                "hits": self.hits,
                "misses": self.misses,
                "false_alarms": self.false_alarms,
                "total_targets": self.total_targets,
            },
        )
