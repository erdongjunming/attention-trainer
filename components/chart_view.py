"""Dependency-free score chart drawn with tkinter Canvas."""
import tkinter as tk

from components.apple_ui import rounded_rectangle
from config import *


class BarChartView(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent, bg=COLOR_CARD_BG,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
            **kwargs,
        )
        self._data = []
        self._title = None
        self._theme_color_token = "COLOR_CARD_BG"
        self.canvas = tk.Canvas(
            self, bg=COLOR_CARD_BG, bd=0, highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda _event: self._draw())

    def update_chart(self, data, title=None):
        self._data = list(data)
        self._title = title
        self._draw()

    def _series(self):
        if not self._data:
            return [], [], self._title or "平均分"

        games = list(dict.fromkeys(row["game_name"] for row in self._data))
        if len(games) > 1:
            values = []
            colors = [
                COLOR_PRIMARY, COLOR_ACCENT, COLOR_CORRECT,
                COLOR_WARNING, COLOR_PURPLE, COLOR_ERROR,
            ]
            for game in games:
                rows = [row for row in self._data if row["game_name"] == game]
                total = sum(row["count"] for row in rows)
                value = sum(row["avg_score"] * row["count"] for row in rows) / max(1, total)
                values.append((game, value))
            return values, colors[:len(values)], self._title or "各项目平均分"

        diff_order = ["easy", "medium", "hard", "very_hard", "hell"]
        by_diff = {row["difficulty"]: row for row in self._data}
        values = [
            (DIFFICULTY_LABELS[key], by_diff[key]["avg_score"])
            for key in diff_order if key in by_diff
        ]
        palette = [COLOR_CORRECT, COLOR_PRIMARY, COLOR_WARNING, COLOR_PURPLE, COLOR_ERROR]
        colors = [palette[diff_order.index(key)] for key in diff_order if key in by_diff]
        return values, colors, self._title or f"{games[0]} · 难度表现"

    def _draw(self):
        canvas = self.canvas
        canvas.delete("all")
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width < 120 or height < 100:
            return

        values, colors, title = self._series()
        canvas.create_text(
            22, 18, text=title, anchor="nw",
            font=FONT_BODY_BOLD, fill=COLOR_TITLE,
        )
        if not values:
            canvas.create_text(
                width / 2, height / 2 + 8,
                text="完成训练后，这里会显示平均分",
                font=FONT_BODY, fill=COLOR_TEXT,
            )
            return

        left, right, top, bottom = 48, 22, 52, 42
        chart_w = max(1, width - left - right)
        chart_h = max(1, height - top - bottom)

        for score in (0, 25, 50, 75, 100):
            y = top + chart_h * (1 - score / 100)
            canvas.create_line(left, y, width - right, y, fill=COLOR_DIVIDER)
            canvas.create_text(
                left - 10, y, text=str(score), anchor="e",
                font=FONT_TINY, fill=COLOR_TEXT_TERTIARY,
            )

        slot = chart_w / len(values)
        bar_width = min(64, max(24, slot * 0.46))
        for index, ((label, value), color) in enumerate(zip(values, colors)):
            center = left + slot * (index + 0.5)
            x1, x2 = center - bar_width / 2, center + bar_width / 2
            y = top + chart_h * (1 - max(0, min(100, value)) / 100)
            rounded_rectangle(
                canvas, x1, y, x2, top + chart_h,
                radius=min(8, bar_width / 4), fill=color, outline="",
            )
            canvas.create_text(
                center, max(top + 8, y - 13), text=f"{value:.0f}",
                font=FONT_TINY, fill=COLOR_TEXT,
            )
            canvas.create_text(
                center, height - 22, text=label, width=max(70, slot - 8),
                font=FONT_TINY, fill=COLOR_TEXT, justify="center",
            )

    def refresh_theme(self):
        """Reconfigure the frame/canvas and redraw labels and bars in place."""
        self.configure(bg=COLOR_CARD_BG, highlightbackground=COLOR_DIVIDER)
        self.canvas.configure(bg=COLOR_CARD_BG)
        self._draw()
