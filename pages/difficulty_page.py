"""Difficulty selection and game host."""
import tkinter as tk

from components.apple_ui import button
from config import *
from database import get_game_best
from theme_manager import refresh_theme_bindings, register_theme_binding
from games.attentional_blink import AttentionalBlinkGame
from games.digit_memory import DigitMemoryGame
from games.dual_task import DualTaskGame
from games.schulte_grid import SchulteGridGame
from games.stroop_test import StroopTestGame
from games.sustained_attention import SustainedAttentionGame

GAME_CLASSES = {
    "schulte": SchulteGridGame,
    "stroop": StroopTestGame,
    "digit_memory": DigitMemoryGame,
    "attentional_blink": AttentionalBlinkGame,
    "dual_task": DualTaskGame,
    "sustained_attention": SustainedAttentionGame,
}

_ACCENT_TOKENS = {
    "#007AFF": "COLOR_PRIMARY",
    "#FF3B30": "COLOR_ERROR",
    "#AF52DE": "COLOR_PURPLE",
    "#5AC8FA": "COLOR_ACCENT",
    "#FF9500": "COLOR_WARNING",
    "#34C759": "COLOR_CORRECT",
}


class DifficultyPage(tk.Frame):
    def __init__(self, parent, app, game_info=None, difficulty=None, **kwargs):
        super().__init__(parent, bg=COLOR_BG, **kwargs)
        self.app = app
        self.game_info = game_info or GAMES_INFO[0]
        self._launching = False
        self._theme_bindings = []

        # Difficulty selection is part of the training flow, so keep the
        # existing Home/Training navigation context highlighted.
        if hasattr(self.app, "_refresh_nav_theme"):
            self.app._active_page_name = "home"
            self.app._refresh_nav_theme("home")

        if difficulty:
            self.after_idle(lambda: self._launch_game(difficulty))
        else:
            self._build_selector()

    def _build_selector(self):
        content = tk.Frame(self, bg=COLOR_BG)
        self._theme(content, bg="COLOR_BG")
        content.pack(fill=tk.BOTH, expand=True, padx=32, pady=(14, 18))

        back_button = button(
            content, "‹  返回", lambda: self.app.show_page("home"),
            variant="secondary", padx=13, pady=7,
        )
        self._theme(
            back_button, bg="COLOR_SURFACE_ALT", fg="COLOR_TITLE",
            activebackground="COLOR_DIVIDER", activeforeground="COLOR_TITLE",
            highlightbackground="COLOR_DIVIDER", highlightcolor="COLOR_PRIMARY",
        )
        self._bind_keyboard(back_button, lambda: self.app.show_page("home"))
        back_button.pack(anchor="w")

        header = tk.Frame(content, bg=COLOR_BG)
        self._theme(header, bg="COLOR_BG")
        header.pack(fill=tk.X, pady=(12, 10))
        icon_label = tk.Label(
            header, text=self.game_info["icon"],
            font=(FONT_DISPLAY, 24, "bold"),
            bg=globals()[_ACCENT_TOKENS.get(self.game_info["accent"], "COLOR_PRIMARY")],
            fg="#FFFFFF", width=3, height=1,
        )
        self._theme(
            icon_label,
            bg=_ACCENT_TOKENS.get(self.game_info["accent"], "COLOR_PRIMARY"),
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 16))

        copy = tk.Frame(header, bg=COLOR_BG)
        self._theme(copy, bg="COLOR_BG")
        copy.pack(side=tk.LEFT, fill=tk.X, expand=True)
        name_label = tk.Label(
            copy, text=self.game_info["name"], font=FONT_HEADING,
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self._theme(name_label, bg="COLOR_BG", fg="COLOR_TITLE")
        name_label.pack(anchor="w")
        desc_label = tk.Label(
            copy, text=self.game_info["desc"], font=FONT_SMALL,
            bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._theme(desc_label, bg="COLOR_BG", fg="COLOR_TEXT")
        desc_label.pack(anchor="w", pady=(2, 0))
        meta_label = tk.Label(
            copy,
            text=(
                f"预计时长 {format_expected_duration(self.game_info['key'], 'medium')}"
                f" · 共 {ROUNDS_PER_GAME} 局"
            ),
            font=FONT_TINY, bg=COLOR_BG, fg=COLOR_TEXT_TERTIARY,
        )
        self._theme(meta_label, bg="COLOR_BG", fg="COLOR_TEXT_TERTIARY")
        meta_label.pack(anchor="w", pady=(3, 0))

        selector_title = tk.Label(
            content, text="选择难度", font=FONT_HEADING,
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self._theme(selector_title, bg="COLOR_BG", fg="COLOR_TITLE")
        selector_title.pack(anchor="w", pady=(0, 8))

        list_panel = tk.Frame(
            content, bg=COLOR_CARD_BG,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self._theme(list_panel, bg="COLOR_CARD_BG", highlightbackground="COLOR_DIVIDER")
        list_panel.pack(fill=tk.BOTH, expand=True)

        diff_colors = {
            "easy": COLOR_CORRECT,
            "medium": COLOR_PRIMARY,
            "hard": COLOR_WARNING,
            "very_hard": COLOR_PURPLE,
            "hell": COLOR_ERROR,
        }
        diff_keys = ["easy", "medium", "hard", "very_hard", "hell"]

        for index, difficulty_key in enumerate(diff_keys):
            row = tk.Frame(list_panel, bg=COLOR_CARD_BG, height=62)
            self._theme(row, bg="COLOR_CARD_BG")
            row.pack(fill=tk.BOTH, expand=True, padx=18)
            row.pack_propagate(False)

            accent_bar = tk.Frame(
                row, bg=diff_colors[difficulty_key], width=4, height=38,
            )
            accent_token = {
                "easy": "COLOR_CORRECT",
                "medium": "COLOR_PRIMARY",
                "hard": "COLOR_WARNING",
                "very_hard": "COLOR_PURPLE",
                "hell": "COLOR_ERROR",
            }[difficulty_key]
            self._theme(accent_bar, bg=accent_token)
            accent_bar.pack(side=tk.LEFT, padx=(0, 14))

            copy = tk.Frame(row, bg=COLOR_CARD_BG)
            self._theme(copy, bg="COLOR_CARD_BG")
            copy.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=7)
            difficulty_label = tk.Label(
                copy, text=DIFFICULTY_LABELS[difficulty_key],
                font=FONT_BODY_BOLD, bg=COLOR_CARD_BG, fg=COLOR_TITLE,
            )
            self._theme(difficulty_label, bg="COLOR_CARD_BG", fg="COLOR_TITLE")
            difficulty_label.pack(anchor="w")
            description_label = tk.Label(
                copy,
                text=(
                    f"{DIFFICULTY_DESCRIPTIONS[difficulty_key]} · "
                    f"预计 {format_expected_duration(self.game_info['key'], difficulty_key)}"
                ),
                font=FONT_SMALL, bg=COLOR_CARD_BG, fg=COLOR_TEXT,
            )
            self._theme(description_label, bg="COLOR_CARD_BG", fg="COLOR_TEXT")
            description_label.pack(anchor="w", pady=(1, 0))

            best = get_game_best(self.game_info["key"], difficulty_key)
            best_text = f"最佳 {best:.0f}" if best is not None else "尚无成绩"
            best_label = tk.Label(
                row, text=best_text, font=FONT_SMALL,
                bg=COLOR_CARD_BG, fg=COLOR_TEXT_TERTIARY,
            )
            self._theme(best_label, bg="COLOR_CARD_BG", fg="COLOR_TEXT_TERTIARY")
            best_label.pack(side=tk.LEFT, padx=16)

            start_button = button(
                row, "开始", lambda d=difficulty_key: self._launch_game(d),
                variant="ghost", padx=14, pady=7,
            )
            self._theme(
                start_button, bg="COLOR_CARD_BG", fg="COLOR_PRIMARY",
                activebackground="COLOR_SELECTION", activeforeground="COLOR_PRIMARY",
                highlightbackground="COLOR_DIVIDER", highlightcolor="COLOR_PRIMARY",
            )
            self._bind_keyboard(
                start_button, lambda d=difficulty_key: self._launch_game(d)
            )
            start_button.pack(side=tk.RIGHT)

            if index < len(diff_keys) - 1:
                divider = tk.Frame(list_panel, bg=COLOR_DIVIDER, height=1)
                self._theme(divider, bg="COLOR_DIVIDER")
                divider.pack(
                fill=tk.X, padx=18,
                )

    def _launch_game(self, difficulty):
        if self._launching:
            return
        self._launching = True
        game_cls = GAME_CLASSES[self.game_info["key"]]
        for widget in self.winfo_children():
            widget.destroy()
        game = game_cls(
            self, self.app, difficulty,
            game_name=self.game_info["name"],
            game_key=self.game_info["key"],
        )
        game.pack(fill=tk.BOTH, expand=True)

    def _theme(self, widget, **options):
        register_theme_binding(self, widget, **options)

    def _bind_keyboard(self, widget, command):
        widget.bind("<Return>", lambda _event: (command(), "break")[1], add="+")
        widget.bind("<space>", lambda _event: (command(), "break")[1], add="+")
        widget.bind(
            "<FocusIn>",
            lambda _event: widget.configure(highlightbackground=COLOR_PRIMARY),
            add="+",
        )
        widget.bind(
            "<FocusOut>",
            lambda _event: widget.configure(highlightbackground=COLOR_DIVIDER),
            add="+",
        )

    def refresh_theme(self):
        self.configure(bg=COLOR_BG)
        refresh_theme_bindings(self, globals())
        # A running game lives directly inside this page. Refresh it in place
        # so theme changes do not recreate or reset the active round.
        for child in self.winfo_children():
            refresh = getattr(child, "refresh_theme", None)
            if callable(refresh):
                refresh()
