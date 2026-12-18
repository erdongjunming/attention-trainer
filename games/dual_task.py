"""
游戏：双重任务 (Dual Task)
任务A：鼠标跟踪移动球 | 任务B：对边缘红光按空格
"""
import tkinter as tk
import random
import time
import math
from games.base_game import BaseGame
from config import *


class DualTaskGame(BaseGame):
    def _play_round(self):
        params = self.params
        self.ball_speed = params["ball_speed"]      # 像素/帧
        self.signal_interval = params["signal_interval"]
        self.total_duration = params["duration"]

        # 状态
        self.elapsed = 0.0
        self.tracking_frames = 0
        self.tracking_hit_frames = 0
        self.signal_count = 0
        self.signal_hits = 0
        self.signal_rt_sum = 0.0
        self.current_signal_time = None
        self.signal_active = False
        self.running = True
        self._signal_token = 0

        # 球位置
        self.ball_x = 300
        self.ball_y = 250
        self.ball_r = 25
        self.ball_vx = self.ball_speed
        self.ball_vy = self.ball_speed

        # 鼠标
        self.mouse_x = 0
        self.mouse_y = 0

        # 信号计时
        self.next_signal_at = self.signal_interval

        self.start_countdown(self._begin)

    def _begin(self):
        self._build_ui()
        self.focus_set()
        self.bind_global("<space>", self._on_signal_response)
        self._update()

    def _build_ui(self):
        hint = tk.Label(
            self.game_area,
            text="用鼠标跟踪蓝色球  ·  边缘变红时按空格键",
            font=FONT_BODY, bg=COLOR_BG, fg=COLOR_TEXT,
        )
        hint.pack(pady=(12, 8))

        # The game area can be shorter than the original 620x480 surface on
        # compact windows. Keep the interaction surface usable while fitting
        # the space that remains below the hint and progress indicators.
        self.update_idletasks()
        available_width = max(620, self.game_area.winfo_width() - 20)
        available_height = max(360, self.game_area.winfo_height() - 105)
        self._canvas_width = int(min(760, available_width))
        self._canvas_height = int(min(480, available_height))
        self._canvas_width = max(620, self._canvas_width)
        self._canvas_height = max(360, self._canvas_height)

        self._canvas = tk.Canvas(
            self.game_area, width=self._canvas_width, height=self._canvas_height,
            bg=COLOR_CARD_BG, highlightthickness=1, highlightbackground=COLOR_BORDER,
        )
        self._canvas.pack(pady=8)

        # 外框信号指示器
        self._signal_indicator = self._canvas.create_rectangle(
            0, 0, self._canvas_width, self._canvas_height, outline="", width=6,
        )

        # 球
        self.ball_x = self._canvas_width / 2
        self.ball_y = self._canvas_height / 2
        self._ball = self._canvas.create_oval(
            self.ball_x - self.ball_r, self.ball_y - self.ball_r,
            self.ball_x + self.ball_r, self.ball_y + self.ball_r,
            fill=COLOR_PRIMARY, outline=COLOR_NAV_ACTIVE, width=2,
        )

        # 进度
        self._progress_width = self._canvas_width
        self._progress_canvas = tk.Canvas(
            self.game_area, width=self._progress_width, height=16,
            bg=COLOR_SURFACE_ALT, highlightthickness=0,
        )
        self._progress_canvas.pack()
        self._progress_bar = self._progress_canvas.create_rectangle(
            0, 0, 0, 16, fill=COLOR_PRIMARY, outline="",
        )

        self._time_label = tk.Label(
            self.game_area, text="", font=FONT_SMALL,
            bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._time_label.pack(pady=4)

        # 绑定鼠标
        self._canvas.bind("<Motion>", self._on_mouse_move)
        self._refresh_game_theme()

    def _refresh_game_theme(self):
        if not hasattr(self, "_canvas") or not self._canvas.winfo_exists():
            return
        self._canvas.configure(
            bg=COLOR_CARD_BG,
            highlightbackground=COLOR_BORDER,
        )
        self._canvas.itemconfigure(
            self._ball, fill=COLOR_PRIMARY, outline=COLOR_NAV_ACTIVE,
        )
        self._canvas.itemconfigure(
            self._signal_indicator,
            outline=COLOR_ERROR if self.signal_active else "",
        )
        if hasattr(self, "_progress_canvas"):
            self._progress_canvas.configure(bg=COLOR_SURFACE_ALT)
            self._progress_canvas.itemconfigure(
                self._progress_bar, fill=COLOR_PRIMARY,
            )

    def _on_mouse_move(self, event):
        if self._paused:
            return
        self.mouse_x = event.x
        self.mouse_y = event.y

    def _update(self):
        if not self.running or self._paused:
            return

        dt = 0.05  # 50ms 更新间隔 ≈ 20fps
        self.elapsed += dt

        if self.elapsed >= self.total_duration:
            self._finish_round()
            return

        # ── 移动球 ──
        self.ball_x += self.ball_vx * dt * 10
        self.ball_y += self.ball_vy * dt * 10

        # 碰壁反弹
        canvas_w = max(620, self._canvas.winfo_width() or self._canvas_width)
        canvas_h = max(360, self._canvas.winfo_height() or self._canvas_height)
        if self.ball_x - self.ball_r < 0:
            self.ball_x = self.ball_r
            self.ball_vx = abs(self.ball_vx) + random.uniform(-0.5, 0.5)
        if self.ball_x + self.ball_r > canvas_w:
            self.ball_x = canvas_w - self.ball_r
            self.ball_vx = -abs(self.ball_vx) + random.uniform(-0.5, 0.5)
        if self.ball_y - self.ball_r < 0:
            self.ball_y = self.ball_r
            self.ball_vy = abs(self.ball_vy) + random.uniform(-0.5, 0.5)
        if self.ball_y + self.ball_r > canvas_h:
            self.ball_y = canvas_h - self.ball_r
            self.ball_vy = -abs(self.ball_vy) + random.uniform(-0.5, 0.5)

        # 更新球位置
        self._canvas.coords(
            self._ball,
            self.ball_x - self.ball_r, self.ball_y - self.ball_r,
            self.ball_x + self.ball_r, self.ball_y + self.ball_r,
        )

        # ── 跟踪检测 ──
        dist = math.hypot(self.mouse_x - self.ball_x, self.mouse_y - self.ball_y)
        self.tracking_frames += 1
        if dist <= self.ball_r + 8:
            self.tracking_hit_frames += 1
        self.update_current_score(self._current_score())

        # ── 信号系统 ──
        if not self.signal_active and self.elapsed >= self.next_signal_at:
            self.signal_active = True
            self._signal_token += 1
            self.signal_count += 1
            self.current_signal_time = time.time()
            self._canvas.itemconfig(
                self._signal_indicator, outline=COLOR_ERROR, width=6,
            )
            # 信号持续 1.5 秒
            token = self._signal_token
            self.schedule(1500, lambda: self._clear_signal(token))

        # 进度条
        ratio = min(1, self.elapsed / self.total_duration)
        progress_width = max(1, self._progress_canvas.winfo_width() or self._progress_width)
        self._progress_canvas.coords(self._progress_bar, 0, 0, ratio * progress_width, 16)
        remaining = max(0, self.total_duration - self.elapsed)
        self._time_label.configure(text=f"剩余: {int(remaining)}s")

        self._update_id = self.schedule(50, self._update)

    def _clear_signal(self, token):
        if self.signal_active and token == self._signal_token:
            self.signal_active = False
            self._canvas.itemconfig(
                self._signal_indicator, outline="", width=0,
            )
            self.next_signal_at = self.elapsed + self.signal_interval + random.uniform(-0.3, 0.3)

    def _on_signal_response(self, event):
        if not self.signal_active or self._paused:
            return
        rt = time.time() - self.current_signal_time
        self.signal_hits += 1
        self.signal_rt_sum += rt
        self.update_current_score(self._current_score())
        # 立即清除信号
        self.signal_active = False
        self._signal_token += 1
        self._canvas.itemconfig(self._signal_indicator, outline="", width=0)
        self.next_signal_at = self.elapsed + self.signal_interval + random.uniform(-0.3, 0.3)

    def _current_score(self):
        tracking_accuracy = self.tracking_hit_frames / max(1, self.tracking_frames)
        tracking_score = tracking_accuracy * 50
        if self.signal_count > 0:
            signal_acc = self.signal_hits / self.signal_count
            avg_rt = self.signal_rt_sum / max(1, self.signal_hits)
            signal_score = signal_acc * 50 * max(0, 1 - avg_rt / 1.5)
        else:
            signal_score = 0
        return tracking_score + signal_score

    def _finish_round(self):
        self.running = False
        tracking_accuracy = self.tracking_hit_frames / max(1, self.tracking_frames)
        score = self._current_score()

        self._on_round_complete(
            score,
            accuracy=tracking_accuracy,
            reaction_time=(self.signal_rt_sum / max(1, self.signal_hits) * 1000
                          if self.signal_hits else 0),
            details={
                "tracking_acc": tracking_accuracy,
                "signals_hit": self.signal_hits,
                "signals_total": self.signal_count,
            },
        )
