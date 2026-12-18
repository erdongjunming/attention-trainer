"""Training history, summary metrics, and native score chart."""
import tkinter as tk
from tkinter import messagebox, ttk

from components.apple_ui import button, configure_ttk
from components.chart_view import BarChartView
from config import *
from database import clear_records, get_all_records, get_game_averages
from theme_manager import refresh_theme_bindings, register_theme_binding


class RecordsPage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        super().__init__(parent, bg=COLOR_BG, **kwargs)
        self.app = app
        self._theme_bindings = []

        content = tk.Frame(self, bg=COLOR_BG)
        self._theme(content, bg="COLOR_BG")
        content.pack(fill=tk.BOTH, expand=True, padx=36, pady=(26, 28))

        control = tk.Frame(content, bg=COLOR_BG)
        self._theme(control, bg="COLOR_BG")
        control.pack(fill=tk.X)
        title = tk.Frame(control, bg=COLOR_BG)
        self._theme(title, bg="COLOR_BG")
        title.pack(side=tk.LEFT)
        title_label = tk.Label(
            title, text="训练记录", font=FONT_TITLE,
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self._theme(title_label, bg="COLOR_BG", fg="COLOR_TITLE")
        title_label.pack(anchor="w")
        subtitle = tk.Label(
            title, text="查看各项目的平均分与历史记录。", font=FONT_BODY,
            bg=COLOR_BG, fg=COLOR_TEXT,
        )
        self._theme(subtitle, bg="COLOR_BG", fg="COLOR_TEXT")
        subtitle.pack(anchor="w", pady=(4, 0))

        filter_frame = tk.Frame(control, bg=COLOR_BG)
        self._theme(filter_frame, bg="COLOR_BG")
        filter_frame.pack(side=tk.RIGHT, anchor="s")
        game_names = [("all", "所有项目")] + [
            (game["key"], game["name"]) for game in GAMES_INFO
        ]
        self._game_key_map = {name: key for key, name in game_names}
        self._game_var = tk.StringVar(value="所有项目")
        self._game_dropdown = ttk.Combobox(
            filter_frame, textvariable=self._game_var,
            values=[name for _, name in game_names], state="readonly",
            width=15, style="Apple.TCombobox",
        )
        self._game_dropdown.pack(side=tk.LEFT, padx=(0, 10))
        self._game_dropdown.bind("<<ComboboxSelected>>", self._refresh)
        clear_button = button(
            filter_frame, "清除", self._confirm_clear,
            variant="danger", padx=13, pady=7,
        )
        self._theme(
            clear_button, bg="COLOR_SURFACE_ALT", fg="COLOR_ERROR",
            activebackground="COLOR_SELECTION", activeforeground="COLOR_ERROR",
            highlightbackground="COLOR_DIVIDER", highlightcolor="COLOR_PRIMARY",
        )
        clear_button.pack(side=tk.LEFT)

        self._metric_band = tk.Frame(content, bg=COLOR_BG)
        self._theme(self._metric_band, bg="COLOR_BG")
        self._metric_band.pack(fill=tk.X, pady=(20, 12))

        self._chart = BarChartView(content, height=238)
        self._chart.pack(fill=tk.X)
        self._chart.pack_propagate(False)

        list_header = tk.Frame(content, bg=COLOR_BG)
        self._theme(list_header, bg="COLOR_BG")
        list_header.pack(fill=tk.X, pady=(18, 8))
        recent_label = tk.Label(
            list_header, text="最近记录", font=FONT_HEADING,
            bg=COLOR_BG, fg=COLOR_TITLE,
        )
        self._theme(recent_label, bg="COLOR_BG", fg="COLOR_TITLE")
        recent_label.pack(side=tk.LEFT)
        self._count_label = tk.Label(
            list_header, text="", font=FONT_SMALL,
            bg=COLOR_BG, fg=COLOR_TEXT_TERTIARY,
        )
        self._theme(self._count_label, bg="COLOR_BG", fg="COLOR_TEXT_TERTIARY")
        self._count_label.pack(side=tk.RIGHT)

        table_frame = tk.Frame(
            content, bg=COLOR_CARD_BG,
            highlightthickness=1, highlightbackground=COLOR_DIVIDER,
        )
        self._theme(table_frame, bg="COLOR_CARD_BG", highlightbackground="COLOR_DIVIDER")
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("game", "difficulty", "round", "score", "accuracy", "rt", "time")
        self._tree = ttk.Treeview(
            table_frame, columns=columns, show="headings",
            style="Apple.Treeview", selectmode="browse",
        )
        headers = {
            "game": "项目", "difficulty": "难度", "round": "局数",
            "score": "得分", "accuracy": "正确率", "rt": "反应时 / 用时",
            "time": "训练时间",
        }
        widths = {
            "game": 160, "difficulty": 90, "round": 70, "score": 80,
            "accuracy": 90, "rt": 130, "time": 165,
        }
        for column in columns:
            self._tree.heading(column, text=headers[column], anchor="w")
            self._tree.column(
                column, width=widths[column], minwidth=60,
                stretch=column in ("game", "time"), anchor="w",
            )
        self._tree.tag_configure("even", background=COLOR_CARD_BG)
        self._tree.tag_configure("odd", background=COLOR_SURFACE_ALT)

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self._tree.yview,
            style="Apple.Vertical.TScrollbar",
        )
        self._tree.configure(yscrollcommand=scrollbar.set)
        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._refresh()

    def _selected_key(self):
        return self._game_key_map.get(self._game_var.get(), "all")

    def _refresh(self, _event=None):
        game_key = self._selected_key()
        averages = get_game_averages(None if game_key == "all" else game_key)
        self._chart.update_chart(averages)

        records = get_all_records()
        if game_key != "all":
            records = [record for record in records if record["game_key"] == game_key]

        for child in self._metric_band.winfo_children():
            child.destroy()
        scores = [record["score"] for record in records]
        metrics = [
            ("训练局数", str(len(records))),
            ("平均得分", f"{sum(scores) / len(scores):.0f}" if scores else "--"),
            ("最佳得分", f"{max(scores):.0f}" if scores else "--"),
        ]
        for label, value in metrics:
            item = tk.Frame(
                self._metric_band, bg=COLOR_CARD_BG,
                highlightthickness=1, highlightbackground=COLOR_DIVIDER,
            )
            self._theme(item, bg="COLOR_CARD_BG", highlightbackground="COLOR_DIVIDER")
            item.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
            metric_label = tk.Label(
                item, text=label, font=FONT_SMALL,
                bg=COLOR_CARD_BG, fg=COLOR_TEXT,
            )
            self._theme(metric_label, bg="COLOR_CARD_BG", fg="COLOR_TEXT")
            metric_label.pack(anchor="w", padx=18, pady=(11, 0))
            metric_value = tk.Label(
                item, text=value, font=(FONT_DISPLAY, 19, "bold"),
                bg=COLOR_CARD_BG, fg=COLOR_TITLE,
            )
            self._theme(metric_value, bg="COLOR_CARD_BG", fg="COLOR_TITLE")
            metric_value.pack(anchor="w", padx=18, pady=(1, 11))

        self._tree.delete(*self._tree.get_children())
        for index, record in enumerate(records):
            accuracy = record["accuracy"]
            reaction_time = record["reaction_time"]
            acc_text = f"{accuracy * 100:.0f}%" if accuracy is not None else "--"
            rt_text = f"{reaction_time:.0f} ms" if reaction_time is not None else "--"
            self._tree.insert(
                "", "end",
                values=(
                    record["game_name"],
                    DIFFICULTY_LABELS.get(record["difficulty"], record["difficulty"]),
                    f"第 {record['round_num']} 局", f"{record['score']:.0f}",
                    acc_text, rt_text, record["created_at"] or "--",
                ),
                tags=("even" if index % 2 == 0 else "odd",),
            )
        self._count_label.configure(text=f"共 {len(records)} 条")

    def _confirm_clear(self):
        game_key = self._selected_key()
        scope = self._game_var.get() if game_key != "all" else "全部训练记录"
        confirmed = messagebox.askyesno(
            "清除记录", f"确定要清除{scope}吗？\n\n此操作无法撤销。",
            parent=self,
        )
        if confirmed:
            clear_records(None if game_key == "all" else game_key)
            self._refresh()

    def _theme(self, widget, **options):
        register_theme_binding(self, widget, **options)

    def refresh_theme(self):
        self.configure(bg=COLOR_BG)
        try:
            configure_ttk(self.winfo_toplevel())
        except tk.TclError:
            pass
        refresh_theme_bindings(self, globals())
        try:
            self._tree.tag_configure("even", background=COLOR_CARD_BG)
            self._tree.tag_configure("odd", background=COLOR_SURFACE_ALT)
        except tk.TclError:
            pass
        self._chart.refresh_theme()
