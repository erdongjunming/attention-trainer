"""
注意力训练系统 — 主入口
"""
import tkinter as tk
from config import *
from components.apple_ui import configure_ttk
from database import init_db
from pages.home_page import HomePage
from pages.difficulty_page import DifficultyPage
from pages.records_page import RecordsPage
from theme_manager import THEMES, apply_theme, initialize_theme, normalize_theme_id


def theme_menu_label(theme_id, active=False):
    """Return the user-facing label for one theme menu entry."""
    theme = THEMES[normalize_theme_id(theme_id)]
    marker = "✓ " if active else ""
    return f"{marker}{theme['name']} · {theme['description']}"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.configure(bg=COLOR_BG)
        initialize_theme(self)
        configure_ttk(self)

        # 居中显示
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - WINDOW_WIDTH) // 2
        y = (sh - WINDOW_HEIGHT) // 2
        self.geometry(f"+{x}+{y}")

        self.current_page = None
        self.page_stack = []
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_nav()
        self._build_container()
        init_db()
        self.show_page("home")

    # ── 顶部导航栏 ──────────────────────────
    def _build_nav(self):
        nav = tk.Frame(
            self, bg=COLOR_NAV_BG, height=64,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self.nav = nav
        nav.pack(fill=tk.X, side=tk.TOP)
        nav.pack_propagate(False)

        inner = tk.Frame(nav, bg=COLOR_NAV_BG)
        self.nav_inner = inner
        inner.pack(fill=tk.BOTH, padx=28, pady=10)

        # 标题
        brand = tk.Frame(inner, bg=COLOR_NAV_BG, cursor="hand2")
        self.nav_brand = brand
        brand.pack(side=tk.LEFT)
        mark = tk.Label(
            brand, text="◎", font=(FONT_DISPLAY, 22, "bold"),
            bg=COLOR_NAV_BG, fg=COLOR_PRIMARY, cursor="hand2",
        )
        self.nav_mark = mark
        mark.pack(side=tk.LEFT, padx=(0, 8))
        self.nav_title = tk.Label(
            brand, text="专注力", font=FONT_HEADING,
            bg=COLOR_NAV_BG, fg=COLOR_TITLE, cursor="hand2",
        )
        self.nav_title.pack(side=tk.LEFT)
        for widget in (brand, mark, self.nav_title):
            widget.bind("<Button-1>", lambda _event: self.show_page("home"))

        btn_frame = tk.Frame(
            inner, bg=COLOR_SURFACE_ALT,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self.nav_btn_frame = btn_frame
        btn_frame.pack(side=tk.RIGHT)

        self.nav_btns = {}
        for key, text in [("home", "首页"), ("records", "记录")]:
            btn = tk.Button(
                btn_frame, text=text, font=FONT_BODY,
                bg=COLOR_SURFACE_ALT, fg=COLOR_TEXT,
                activebackground=COLOR_SELECTION, activeforeground=COLOR_TITLE,
                padx=18, pady=6, cursor="hand2", relief="flat", bd=0,
                highlightthickness=1, highlightbackground=COLOR_DIVIDER,
                highlightcolor=COLOR_PRIMARY, takefocus=True,
                command=lambda k=key: self.show_page(k),
            )
            btn.bind(
                "<FocusIn>",
                lambda _event, widget=btn: widget.configure(
                    highlightbackground=COLOR_PRIMARY
                ),
            )
            btn.bind(
                "<FocusOut>",
                lambda _event, widget=btn: widget.configure(
                    highlightbackground=COLOR_DIVIDER
                ),
            )
            btn.pack(side=tk.LEFT, padx=2)
            self.nav_btns[key] = btn

        self.theme_menu = tk.Menu(self, tearoff=False)
        self.theme_menubutton = tk.Menubutton(
            inner,
            text="主题",
            menu=self.theme_menu,
            font=FONT_BODY,
            bg=COLOR_SURFACE_ALT,
            fg=COLOR_TEXT,
            activebackground=COLOR_SELECTION,
            activeforeground=COLOR_TITLE,
            relief="flat",
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            takefocus=True,
            highlightthickness=1,
            highlightbackground=COLOR_DIVIDER,
            highlightcolor=COLOR_PRIMARY,
        )
        self.theme_menubutton.bind(
            "<FocusIn>",
            lambda _event: self.theme_menubutton.configure(
                highlightbackground=COLOR_PRIMARY
            ),
        )
        self.theme_menubutton.bind(
            "<FocusOut>",
            lambda _event: self.theme_menubutton.configure(
                highlightbackground=COLOR_DIVIDER
            ),
        )
        self.theme_menubutton.pack(side=tk.RIGHT, padx=(10, 0))
        self._refresh_theme_menu()

    def _refresh_theme_menu(self):
        """Rebuild menu labels and colors without touching the current page."""
        self.theme_menu.delete(0, tk.END)
        for theme_id, theme in THEMES.items():
            self.theme_menu.add_command(
                label=theme_menu_label(theme_id, active=theme_id == self._theme_id),
                command=lambda selected=theme_id: self.set_theme(selected),
            )
        self.theme_menu.configure(
            bg=COLOR_CARD_BG,
            fg=COLOR_TITLE,
            activebackground=COLOR_SELECTION,
            activeforeground=COLOR_TITLE,
            disabledforeground=COLOR_TEXT_TERTIARY,
            relief="flat",
            bd=0,
        )
        self.theme_menubutton.configure(
            bg=COLOR_SURFACE_ALT,
            fg=COLOR_TEXT,
            activebackground=COLOR_SELECTION,
            activeforeground=COLOR_TITLE,
            highlightbackground=(
                COLOR_PRIMARY
                if self.theme_menubutton.focus_get() is self.theme_menubutton
                else COLOR_DIVIDER
            ),
            highlightcolor=COLOR_PRIMARY,
        )

    def _refresh_nav_theme(self, page_name=None):
        """Reapply navigation colors after a palette change."""
        self.nav.configure(bg=COLOR_NAV_BG, highlightbackground=COLOR_DIVIDER)
        self.nav_inner.configure(bg=COLOR_NAV_BG)
        self.nav_brand.configure(bg=COLOR_NAV_BG)
        self.nav_mark.configure(bg=COLOR_NAV_BG, fg=COLOR_PRIMARY)
        self.nav_title.configure(bg=COLOR_NAV_BG, fg=COLOR_TITLE)
        self.nav_btn_frame.configure(
            bg=COLOR_SURFACE_ALT,
            highlightbackground=COLOR_DIVIDER,
        )
        for key, btn in self.nav_btns.items():
            if page_name == key:
                btn.configure(
                    fg=COLOR_NAV_ACTIVE,
                    bg=COLOR_CARD_BG,
                    activebackground=COLOR_CARD_BG,
                    activeforeground=COLOR_NAV_ACTIVE,
                    font=FONT_BODY_BOLD,
                )
            else:
                btn.configure(
                    fg=COLOR_TEXT,
                    bg=COLOR_SURFACE_ALT,
                    activebackground=COLOR_SELECTION,
                    activeforeground=COLOR_TITLE,
                    font=FONT_BODY,
                )
            btn.configure(
                highlightbackground=(
                    COLOR_PRIMARY if btn.focus_get() is btn else COLOR_DIVIDER
                )
            )

    def set_theme(self, theme_id):
        """Apply a palette in place, preserving the current page and game state."""
        normalized = apply_theme(theme_id, self)
        self._refresh_theme_menu()
        page_name = getattr(self, "_active_page_name", None)
        self._refresh_nav_theme(page_name)
        page = self.current_page
        refresh_theme = getattr(page, "refresh_theme", None)
        if callable(refresh_theme):
            refresh_theme()
        return normalized

    def _build_container(self):
        self.container = tk.Frame(self, bg=COLOR_BG)
        self.container.pack(fill=tk.BOTH, expand=True)

    # ── 页面切换 ────────────────────────────
    def _active_leave_guard(self):
        """Find a live child that owns a navigation guard."""
        if self.current_page is None:
            return None
        pending = [self.current_page]
        while pending:
            widget = pending.pop()
            guard = getattr(widget, "confirm_leave", None)
            if callable(guard):
                return guard
            pending.extend(widget.winfo_children())
        return None

    def _on_close(self):
        guard = self._active_leave_guard()
        if guard is None or guard():
            self.destroy()

    def show_page(self, page_name, **kwargs):
        guard = self._active_leave_guard()
        if guard is not None and not guard():
            return
        self._active_page_name = page_name if page_name in self.nav_btns else None
        self._refresh_nav_theme(self._active_page_name)

        if self.current_page:
            old_page = self.current_page
            self.current_page = None
            old_page.destroy()

        if page_name == "home":
            self.current_page = HomePage(self.container, self, **kwargs)
        elif page_name == "difficulty":
            self.current_page = DifficultyPage(self.container, self, **kwargs)
        elif page_name == "records":
            self.current_page = RecordsPage(self.container, self, **kwargs)
        else:
            self.current_page = HomePage(self.container, self, **kwargs)

        self.current_page.pack(fill=tk.BOTH, expand=True)

    def start_game(self, game_info, difficulty):
        """直接在当前容器中启动游戏（全屏占用）"""
        self.show_page("difficulty", game_info=game_info, difficulty=difficulty)


if __name__ == "__main__":
    import traceback
    from tkinter import messagebox
    try:
        app = App()
        app.mainloop()
    except Exception:
        err = traceback.format_exc()
        print(err)
        try:
            messagebox.showerror("启动错误", f"程序出错了：\n\n{err}")
        except Exception:
            pass
