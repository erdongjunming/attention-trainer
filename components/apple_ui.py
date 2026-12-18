"""Small reusable widgets for the application's light system UI."""
import tkinter as tk
from tkinter import ttk

import config as _config
from config import *


_DYNAMIC_NAMES = (
    "COLOR_BG", "COLOR_CARD_BG", "COLOR_SURFACE_ALT", "COLOR_PRIMARY",
    "COLOR_PRIMARY_HOVER", "COLOR_ON_PRIMARY", "COLOR_ACCENT", "COLOR_TITLE", "COLOR_TEXT",
    "COLOR_TEXT_TERTIARY", "COLOR_CORRECT", "COLOR_ERROR", "COLOR_ON_ERROR", "COLOR_WARNING",
    "COLOR_PURPLE", "COLOR_NAV_BG", "COLOR_NAV_ACTIVE", "COLOR_BORDER",
    "COLOR_DIVIDER", "COLOR_SELECTION", "FONT_FAMILY", "FONT_DISPLAY",
    "FONT_BODY", "FONT_BODY_BOLD", "FONT_SMALL", "FONT_TINY", "FONT_TITLE",
    "FONT_HEADING", "FONT_LARGE", "FONT_GAME_TEXT",
)


def _refresh_config_globals():
    """Refresh copied config values after the theme manager updates them."""
    module_globals = globals()
    for name in _DYNAMIC_NAMES:
        if hasattr(_config, name):
            module_globals[name] = getattr(_config, name)


def configure_ttk(root):
    _refresh_config_globals()
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Apple.TCombobox",
        fieldbackground=COLOR_CARD_BG,
        background=COLOR_CARD_BG,
        foreground=COLOR_TITLE,
        bordercolor=COLOR_BORDER,
        lightcolor=COLOR_BORDER,
        darkcolor=COLOR_BORDER,
        arrowcolor=COLOR_TEXT,
        padding=(10, 7),
        font=FONT_SMALL,
    )
    style.map(
        "Apple.TCombobox",
        bordercolor=[("focus", COLOR_PRIMARY)],
        lightcolor=[("focus", COLOR_PRIMARY)],
        darkcolor=[("focus", COLOR_PRIMARY)],
    )
    style.configure(
        "Apple.Treeview",
        background=COLOR_CARD_BG,
        fieldbackground=COLOR_CARD_BG,
        foreground=COLOR_TITLE,
        borderwidth=0,
        relief="flat",
        rowheight=34,
        font=FONT_SMALL,
    )
    style.configure(
        "Apple.Treeview.Heading",
        background=COLOR_SURFACE_ALT,
        foreground=COLOR_TEXT,
        borderwidth=0,
        relief="flat",
        padding=(8, 8),
        font=(FONT_FAMILY, 9, "bold"),
    )
    style.map(
        "Apple.Treeview",
        background=[("selected", COLOR_SELECTION)],
        foreground=[("selected", COLOR_TITLE)],
    )
    style.map(
        "Apple.Treeview.Heading",
        background=[("active", COLOR_SURFACE_ALT)],
    )
    style.configure(
        "Apple.Vertical.TScrollbar",
        background=COLOR_BORDER,
        troughcolor=COLOR_SURFACE_ALT,
        borderwidth=0,
        arrowsize=0,
        width=10,
    )
    style.configure("Apple.Focus.TButton", focuscolor=COLOR_PRIMARY)
    style.map(
        "Apple.Focus.TButton",
        foreground=[("focus", COLOR_TITLE)],
    )


def button(parent, text, command, variant="primary", width=None, **kwargs):
    _refresh_config_globals()
    palettes = {
        "primary": (COLOR_PRIMARY, COLOR_ON_PRIMARY, COLOR_PRIMARY_HOVER),
        "secondary": (COLOR_SURFACE_ALT, COLOR_TITLE, COLOR_DIVIDER),
        "danger": (COLOR_ERROR, COLOR_ON_ERROR, COLOR_ERROR),
        "ghost": (COLOR_CARD_BG, COLOR_PRIMARY, COLOR_SELECTION),
    }
    tokens = {
        "primary": ("COLOR_PRIMARY", "COLOR_ON_PRIMARY", "COLOR_PRIMARY_HOVER"),
        "secondary": ("COLOR_SURFACE_ALT", "COLOR_TITLE", "COLOR_DIVIDER"),
        "danger": ("COLOR_ERROR", "COLOR_ON_ERROR", "COLOR_ERROR"),
        "ghost": ("COLOR_CARD_BG", "COLOR_PRIMARY", "COLOR_SELECTION"),
    }
    bg, fg, active_bg = palettes[variant]
    options = {
        "text": text,
        "command": command,
        "font": FONT_BODY_BOLD,
        "bg": bg,
        "fg": fg,
        "activebackground": active_bg,
        "activeforeground": fg,
        "relief": "flat",
        "bd": 0,
        "highlightthickness": 1,
        "highlightbackground": COLOR_DIVIDER,
        "highlightcolor": COLOR_PRIMARY,
        "cursor": "hand2",
        "padx": 18,
        "pady": 9,
        "takefocus": True,
    }
    if width is not None:
        options["width"] = width
    options.update(kwargs)
    widget = tk.Button(parent, **options)
    bg_token, fg_token, active_bg_token = tokens[variant]
    widget._theme_option_tokens = {
        "background": bg_token,
        "foreground": fg_token,
        "activebackground": active_bg_token,
        "activeforeground": fg_token,
        "highlightbackground": "COLOR_DIVIDER",
        "highlightcolor": "COLOR_PRIMARY",
    }
    widget.bind(
        "<FocusIn>",
        lambda _event: widget.configure(highlightbackground=COLOR_PRIMARY),
    )
    widget.bind(
        "<FocusOut>",
        lambda _event: widget.configure(highlightbackground=COLOR_DIVIDER),
    )
    return widget


def bind_card_hover(widgets, card, accent=COLOR_PRIMARY, command=None):
    def enter(_event):
        card.configure(highlightbackground=accent, highlightthickness=2)

    def leave(_event):
        card.configure(highlightbackground=COLOR_DIVIDER, highlightthickness=1)

    for widget in widgets:
        widget.bind("<Enter>", enter)
        widget.bind("<Leave>", leave)
        if command:
            widget.bind("<Button-1>", lambda _event: command())


def rounded_rectangle(canvas, x1, y1, x2, y2, radius=8, **kwargs):
    radius = max(0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [
        x1 + radius, y1, x2 - radius, y1,
        x2, y1, x2, y1 + radius,
        x2, y2 - radius, x2, y2,
        x2 - radius, y2, x1 + radius, y2,
        x1, y2, x1, y2 - radius,
        x1, y1 + radius, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=20, **kwargs)
