"""
游戏：舒尔特方格
N×N 方格中按顺序点击数字
"""
import tkinter as tk
import random
import time
from games.base_game import BaseGame
from config import *


class SchulteGridGame(BaseGame):
    def _refresh_game_theme(self):
        if not hasattr(self, "_canvas") or not self._canvas.winfo_exists():
            return
        self._canvas.configure(bg=COLOR_CARD_BG, highlightbackground=COLOR_BORDER)
        for rect, text, number in self._cells.values():
            selected = number in self._clicked
            self._canvas.itemconfigure(
                rect, fill=COLOR_CORRECT if selected else COLOR_CARD_BG,
                outline=COLOR_DIVIDER,
            )
            self._canvas.itemconfigure(text, fill="white" if selected else COLOR_TITLE)

    def _play_round(self):
        self.grid_n = self.params["grid"]
        self.time_limit = self.params["time_limit"]  # None = 不限制

        total = self.grid_n * self.grid_n
        self.numbers = list(range(1, total + 1))
        random.shuffle(self.numbers)
        self.next_num = 1
        self.errors = 0
        self.start_time = None
        self.finished = False

        # 状态标签
        self._status = tk.Label(
            self.game_area, text="从 1 开始，按顺序点击所有数字",
            font=FONT_BODY, bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._status.pack(pady=(2, 7))

        self._next_label = tk.Label(
            self.game_area, text=f"下一个：{self.next_num}",
            font=FONT_HEADING, bg=COLOR_BG, fg=COLOR_ACCENT,
        )
        self._next_label.pack()

        self._timer_label = tk.Label(
            self.game_area, text="", font=FONT_BODY,
            bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._timer_label.pack(pady=(0, 6))

        # Canvas 画方格 — 大小按可用空间自适应
        self.update_idletasks()
        available_width = max(340, self.game_area.winfo_width() - 40)
        available_height = max(320, self.game_area.winfo_height() - 118)
        canvas_size = int(min(520, available_width, available_height))
        self._canvas = tk.Canvas(
            self.game_area, width=canvas_size, height=canvas_size,
            bg=COLOR_CARD_BG, highlightthickness=1, highlightbackground=COLOR_BORDER,
        )
        self._canvas.pack(pady=6)

        cell_size = canvas_size / self.grid_n
        self._cell_size = cell_size
        # 字号按格子大小等比例缩放，约占格子 60%
        font_size = max(12, int(cell_size * 0.55))
        self._cells = {}
        self._clicked = set()  # 记录已正确点击的数字

        for i, num in enumerate(self.numbers):
            row, col = divmod(i, self.grid_n)
            x1 = col * cell_size
            y1 = row * cell_size
            x2 = x1 + cell_size
            y2 = y1 + cell_size

            rect = self._canvas.create_rectangle(
                x1, y1, x2, y2, fill=COLOR_CARD_BG, outline=COLOR_DIVIDER, width=1,
            )
            text = self._canvas.create_text(
                (x1 + x2) / 2, (y1 + y2) / 2,
                text=str(num),
                font=(FONT_MONO, font_size, "bold"),
                fill=COLOR_TITLE,
            )
            self._cells[(row, col)] = (rect, text, num)

        self._canvas.bind("<Button-1>", self._on_click)

        if self.time_limit:
            self._remaining = self.time_limit
            self._update_timer()

    def _on_click(self, event):
        if self.finished or self._paused:
            return

        if self.start_time is None:
            self.start_time = time.time()

        col = int(self._canvas.canvasx(event.x) / self._cell_size)
        row = int(self._canvas.canvasy(event.y) / self._cell_size)
        if (row, col) not in self._cells:
            return

        rect, text, num = self._cells[(row, col)]
        
        # 如果已经正确点击过，忽略
        if num in self._clicked:
            return
        
        if num == self.next_num:
            self._clicked.add(num)  # 记录已点击
            self._canvas.itemconfig(rect, fill=COLOR_CORRECT)
            self._canvas.itemconfig(text, fill="white")
            self.next_num += 1
            self.update_current_score(
                (self.next_num - 1) / (self.grid_n * self.grid_n) * 60 - self.errors * 5
            )

            if self.next_num > self.grid_n * self.grid_n:
                self._finish_round_ok()
            else:
                self._next_label.configure(text=f"下一个：{self.next_num}")
        else:
            # 错误点击：保持原样，不改变颜色
            self.errors += 1
            self.update_current_score(
                (self.next_num - 1) / (self.grid_n * self.grid_n) * 60 - self.errors * 5
            )

    def _update_timer(self):
        if self.finished or self._paused:
            return
        elapsed = time.time() - self.start_time if self.start_time else 0
        remaining = max(0, self.time_limit - elapsed)
        self._timer_label.configure(
            text=f"剩余时间: {remaining:.1f}s",
            fg=COLOR_ERROR if remaining < 5 else COLOR_TEXT,
        )
        if remaining <= 0:
            self._timeout()
        else:
            self._timer_id = self.schedule(100, self._update_timer)

    def _timeout(self):
        self.finished = True
        elapsed = time.time() - self.start_time if self.start_time else self.time_limit
        progress = (self.next_num - 1) / (self.grid_n * self.grid_n)
        score = progress * 60  # 超时最多 60 分
        self._on_round_complete(
            score, accuracy=progress,
            reaction_time=elapsed * 1000,
            details={"completed": self.next_num - 1,
                     "total": self.grid_n * self.grid_n, "errors": self.errors},
        )

    def _finish_round_ok(self):
        self.finished = True
        elapsed = time.time() - self.start_time
        # 时间越短分越高
        if self.time_limit:
            speed_score = max(0, (1 - elapsed / self.time_limit)) * 40
        else:
            # 无时间限制：基于网格大小的参考时间
            ref_time = self.grid_n * self.grid_n * 1.5
            speed_score = max(0, min(40, (1 - elapsed / ref_time) * 40))
        accuracy_score = max(0, 60 - self.errors * 5)
        score = speed_score + accuracy_score
        accuracy = (self.grid_n * self.grid_n) / max(
            1, self.grid_n * self.grid_n + self.errors
        )

        self._on_round_complete(
            score, accuracy=accuracy, reaction_time=elapsed * 1000,
            details={"time": elapsed, "errors": self.errors,
                     "grid": f"{self.grid_n}x{self.grid_n}"},
        )
