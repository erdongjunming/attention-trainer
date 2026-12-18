"""Training dashboard and responsive game picker."""
import tkinter as tk

from components.apple_ui import bind_card_hover, button
from config import *
from database import get_summary_stats
from theme_manager import refresh_theme_bindings, register_theme_binding


_ACCENT_TOKENS = {
    "#007AFF": "COLOR_PRIMARY",
    "#FF3B30": "COLOR_ERROR",
    "#AF52DE": "COLOR_PURPLE",
    "#5AC8FA": "COLOR_ACCENT",
    "#FF9500": "COLOR_WARNING",
    "#34C759": "COLOR_CORRECT",
}


class HomePage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        super().__init__(parent, bg=COLOR_BG, **kwargs)
        self.app = app
        self._columns = None
        self._layout_mode = None
        self._resize_job = None
        self._theme_bindings = []

        content = tk.Frame(self, bg=COLOR_BG)
        self._content = content
        self._theme(content, bg="COLOR_BG")
        content.pack(fill=tk.BOTH, expand=True, padx=30, pady=(20, 22))

        header = tk.Frame(content, bg=COLOR_BG)
        self._theme(header, bg="COLOR_BG")
        header.pack(fill=tk.X)
        heading = tk.Label(
            header, text="专注力训练", font=FONT_TITLE,
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self._theme(heading, bg="COLOR_BG", fg="COLOR_TITLE")
        heading.pack(anchor="w")
        subtitle = tk.Label(
            header, text="选择一项训练，连续完成 3 局后生成本次成绩。",
            font=FONT_BODY, bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._theme(subtitle, bg="COLOR_BG", fg="COLOR_TEXT")
        subtitle.pack(anchor="w", pady=(5, 0))

        self._build_summary(content)

        self._primary_action = button(
            content, "开始训练", self._start_default_training,
            padx=18, pady=9,
        )
        self._theme(
            self._primary_action, bg="COLOR_PRIMARY", fg="COLOR_ON_PRIMARY",
            activebackground="COLOR_PRIMARY_HOVER", activeforeground="COLOR_ON_PRIMARY",
            highlightbackground="COLOR_DIVIDER", highlightcolor="COLOR_PRIMARY",
        )
        self._primary_action.bind(
            "<Return>", lambda _event: (self._start_default_training(), "break")[1], add="+"
        )
        self._primary_action.bind(
            "<space>", lambda _event: (self._start_default_training(), "break")[1], add="+"
        )
        self._primary_action.pack(anchor="w", pady=(16, 0))

        title_row = tk.Frame(content, bg=COLOR_BG)
        self._theme(title_row, bg="COLOR_BG")
        title_row.pack(fill=tk.X, pady=(26, 12))
        project_title = tk.Label(
            title_row, text="训练项目", font=FONT_HEADING,
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self._theme(project_title, bg="COLOR_BG", fg="COLOR_TITLE")
        project_title.pack(side=tk.LEFT)
        count_label = tk.Label(
            title_row, text="6 个项目", font=FONT_SMALL,
            bg=COLOR_BG, fg=COLOR_TEXT_TERTIARY,
        )
        self._theme(count_label, bg="COLOR_BG", fg="COLOR_TEXT_TERTIARY")
        count_label.pack(side=tk.RIGHT)

        self.grid_host = tk.Frame(content, bg=COLOR_BG)
        self._theme(self.grid_host, bg="COLOR_BG")
        self.grid_host.pack(fill=tk.BOTH, expand=True)
        self.bind("<Configure>", self._on_resize)
        self.after_idle(self._rebuild_grid)

    def _build_summary(self, parent):
        stats = get_summary_stats()
        sessions = stats["sessions"] or 0
        avg_score = stats["avg_score"]
        games = stats["games"] or 0

        band = tk.Frame(
            parent, bg=COLOR_CARD_BG,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self._theme(band, bg="COLOR_CARD_BG", highlightbackground="COLOR_DIVIDER")
        band.pack(fill=tk.X, pady=(14, 0))
        self._summary_band = band

        metrics = [
            ("已完成", f"{sessions} 局"),
            ("平均得分", f"{avg_score:.0f}" if avg_score is not None else "--"),
            ("已训练项目", f"{games} / {len(GAMES_INFO)}"),
        ]
        for index, (label, value) in enumerate(metrics):
            item = tk.Frame(band, bg=COLOR_CARD_BG)
            self._theme(item, bg="COLOR_CARD_BG")
            item.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=20, pady=10)
            metric_label = tk.Label(
                item, text=label, font=FONT_SMALL,
                bg=COLOR_CARD_BG, fg=COLOR_TEXT,
            )
            self._theme(metric_label, bg="COLOR_CARD_BG", fg="COLOR_TEXT")
            metric_label.pack(anchor="w")
            metric_value = tk.Label(
                item, text=value, font=(FONT_DISPLAY, 20, "bold"),
                bg=COLOR_CARD_BG, fg=COLOR_TITLE,
            )
            self._theme(metric_value, bg="COLOR_CARD_BG", fg="COLOR_TITLE")
            metric_value.pack(anchor="w", pady=(2, 0))
            if index < len(metrics) - 1:
                divider = tk.Frame(band, bg=COLOR_DIVIDER, width=1)
                self._theme(divider, bg="COLOR_DIVIDER")
                divider.pack(
                    side=tk.LEFT, fill=tk.Y, pady=10,
                )

    def _on_resize(self, _event):
        mode = "wide" if self.winfo_width() >= 1000 else "compact"
        if mode == self._layout_mode:
            return
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(80, self._rebuild_grid)

    def _rebuild_grid(self):
        self._resize_job = None
        mode = "wide" if self.winfo_width() >= 1000 else "compact"
        columns = 3
        if mode == self._layout_mode:
            return
        self._layout_mode = mode
        self._columns = columns
        if mode == "compact":
            self._content.pack_configure(padx=24, pady=(14, 16))
        else:
            self._content.pack_configure(padx=30, pady=(20, 22))
        for child in self.grid_host.winfo_children():
            child.destroy()

        for index, info in enumerate(GAMES_INFO):
            row, column = divmod(index, columns)
            card = self._make_card(self.grid_host, info, compact=mode == "compact")
            card.grid(row=row, column=column, padx=6, pady=6, sticky="nsew")

        for column in range(columns):
            self.grid_host.columnconfigure(column, weight=1, uniform="games")
        for row in range((len(GAMES_INFO) + columns - 1) // columns):
            self.grid_host.rowconfigure(row, weight=1, uniform="games")

    def _make_card(self, parent, info, compact=False):
        accent_token = _ACCENT_TOKENS.get(info["accent"], "COLOR_PRIMARY")
        card = tk.Frame(
            parent, bg=COLOR_CARD_BG, cursor="hand2",
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self._theme(card, bg="COLOR_CARD_BG", highlightbackground="COLOR_DIVIDER")
        card.configure(height=112 if compact else 126)
        card.configure(takefocus=True)
        card.grid_propagate(False)
        card.columnconfigure(1, weight=1)

        icon = tk.Label(
            card, text=info["icon"], font=(FONT_DISPLAY, 21, "bold"),
            bg=globals()[accent_token], fg="#FFFFFF", width=3, height=1,
            cursor="hand2",
        )
        self._theme(icon, bg=accent_token)
        icon.grid(
            row=0, column=0, padx=(12 if compact else 16, 10),
            pady=(16 if compact else 18, 0), sticky="n",
        )

        copy = tk.Frame(card, bg=COLOR_CARD_BG, cursor="hand2")
        self._theme(copy, bg="COLOR_CARD_BG")
        copy.grid(
            row=0, column=1, padx=(0, 12 if compact else 16),
            pady=(12 if compact else 14, 8), sticky="nsew",
        )
        name = tk.Label(
            copy, text=info["name"], font=FONT_HEADING,
            bg=COLOR_CARD_BG, fg=COLOR_TITLE, anchor="w", cursor="hand2",
        )
        self._theme(name, bg="COLOR_CARD_BG", fg="COLOR_TITLE")
        name.pack(fill=tk.X)
        desc = None
        if not compact:
            desc = tk.Label(
                copy, text=info["desc"], font=FONT_SMALL,
                bg=COLOR_CARD_BG, fg=COLOR_TEXT, anchor="w", justify="left",
                wraplength=220, cursor="hand2",
            )
            self._theme(desc, bg="COLOR_CARD_BG", fg="COLOR_TEXT")
            desc.pack(fill=tk.X, pady=(3, 0))

        start = tk.Label(
            copy, text="开始训练  ›", font=FONT_SMALL,
            bg=COLOR_CARD_BG, fg=globals()[accent_token], cursor="hand2",
        )
        self._theme(
            start, bg="COLOR_CARD_BG", fg=accent_token,
        )
        start.pack(anchor="w", pady=(3, 0))

        widgets = tuple(
            widget for widget in (card, icon, copy, name, desc, start)
            if widget is not None
        )
        bind_card_hover(
            widgets, card, info["accent"],
            lambda: self.app.show_page("difficulty", game_info=info),
        )
        action = lambda info=info: self.app.show_page("difficulty", game_info=info)
        card.bind("<Return>", lambda _event: (action(), "break")[1])
        card.bind("<space>", lambda _event: (action(), "break")[1])
        card.bind(
            "<FocusIn>",
            lambda _event: card.configure(
                highlightbackground=COLOR_PRIMARY, highlightthickness=2
            ),
        )
        card.bind(
            "<FocusOut>",
            lambda _event: card.configure(
                highlightbackground=COLOR_DIVIDER, highlightthickness=1
            ),
        )
        return card

    def _theme(self, widget, **options):
        """Register direct token-to-option bindings for duplicate source colors."""
        register_theme_binding(self, widget, **options)

    def refresh_theme(self):
        self.configure(bg=COLOR_BG)
        refresh_theme_bindings(self, globals())
        if hasattr(self, "grid_host"):
            self.grid_host.configure(bg=COLOR_BG)

    def _start_default_training(self):
        self.app.show_page("difficulty", game_info=GAMES_INFO[0])

    def destroy(self):
        if self._resize_job:
            try:
                self.after_cancel(self._resize_job)
            except tk.TclError:
                pass
            self._resize_job = None
        super().destroy()
