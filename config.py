"""
注意力训练系统 — 全局配置
"""
import tkinter as tk
from tkinter import font

# ── 窗口 ─────────────────────────────────
APP_TITLE = "专注力"
WINDOW_WIDTH = 1120
WINDOW_HEIGHT = 780
WINDOW_MIN_WIDTH = 900
WINDOW_MIN_HEIGHT = 640

# ── Apple 风浅色设计系统 ─────────────────────
COLOR_BG = "#F5F5F7"
COLOR_CARD_BG = "#FFFFFF"
COLOR_SURFACE_ALT = "#F2F2F7"
COLOR_PRIMARY = "#007AFF"
COLOR_PRIMARY_HOVER = "#006EE6"
COLOR_ON_PRIMARY = "#FFFFFF"
COLOR_ACCENT = "#5AC8FA"
COLOR_TITLE = "#1D1D1F"
COLOR_TEXT = "#6E6E73"
COLOR_TEXT_TERTIARY = "#8E8E93"
COLOR_CORRECT = "#34C759"
COLOR_ERROR = "#FF3B30"
COLOR_ON_ERROR = "#101010"
COLOR_WARNING = "#FF9500"
COLOR_PURPLE = "#AF52DE"
COLOR_NAV_BG = "#FFFFFF"
COLOR_NAV_ACTIVE = "#007AFF"
COLOR_BORDER = "#D2D2D7"
COLOR_DIVIDER = "#E5E5EA"
COLOR_SELECTION = "#EAF3FF"

# ── 字体 ─────────────────────────────────
# Segoe UI Variable 是 Windows 11 上最接近 San Francisco 的系统字体。
FONT_FAMILY = "Segoe UI Variable Text"
FONT_DISPLAY = "Segoe UI Variable Display"
FONT_MONO = "Cascadia Mono"
FONT_TITLE = (FONT_DISPLAY, 26, "bold")
FONT_HEADING = (FONT_DISPLAY, 17, "bold")
FONT_BODY = (FONT_FAMILY, 12)
FONT_BODY_BOLD = (FONT_FAMILY, 12, "bold")
FONT_SMALL = (FONT_FAMILY, 10)
FONT_TINY = (FONT_FAMILY, 9)
FONT_LARGE = (FONT_DISPLAY, 48, "bold")
FONT_GAME_TEXT = (FONT_DISPLAY, 36, "bold")

# ── 难度标签 ──────────────────────────────
DIFFICULTY_LABELS = {
    "easy": "简单",
    "medium": "中等",
    "hard": "困难",
    "very_hard": "超难",
    "hell": "地狱",
}
DIFFICULTY_MULTIPLIERS = {
    "easy": 1.0,
    "medium": 1.25,
    "hard": 1.56,
    "very_hard": 1.95,
    "hell": 2.44,
}
ROUNDS_PER_GAME = 3
COUNTDOWN_INTERVAL_MS = 1000


def format_expected_duration(game_key, difficulty):
    """Return a compact Chinese estimate for one three-round training session."""
    params = GAME_DIFFICULTY.get(game_key, {}).get(difficulty, {})
    seconds = None
    if params.get("duration") is not None:
        seconds = float(params["duration"]) * ROUNDS_PER_GAME
    elif params.get("trials") is not None and params.get("time_per") is not None:
        seconds = float(params["trials"]) * float(params["time_per"]) * ROUNDS_PER_GAME
    elif params.get("stream_len") is not None and params.get("rate"):
        seconds = float(params["stream_len"]) / float(params["rate"])
        seconds *= float(params.get("trials", 1)) * ROUNDS_PER_GAME
    elif params.get("digits") is not None:
        seconds = (
            float(params["digits"])
            * (float(params.get("display_time", 0)) + float(params.get("gap", 0)))
            * ROUNDS_PER_GAME
        )
    elif params.get("grid") is not None:
        limit = params.get("time_limit")
        # Unlimited Schulte rounds have no hard bound; use a conservative
        # reference pace so the selector still communicates an estimate.
        seconds = float(limit or (params["grid"] ** 2 * 1.5)) * ROUNDS_PER_GAME

    if seconds is None or seconds <= 0:
        return "时长未知"
    minutes = seconds / 60
    if minutes < 1:
        return f"约 {max(1, round(seconds))} 秒"
    if minutes < 10:
        return f"约 {minutes:.1f} 分钟"
    return f"约 {round(minutes)} 分钟"

# ── 游戏元信息 ────────────────────────────
GAMES_INFO = [
    {
        "key": "schulte",
        "name": "舒尔特方格",
        "desc": "按顺序点击数字，训练视觉搜索速度",
        "icon": "⊞",
        "accent": "#007AFF",
    },
    {
        "key": "stroop",
        "name": "Stroop 色词测试",
        "desc": "按字体颜色按键，忽略字义干扰",
        "icon": "Aa",
        "accent": "#FF3B30",
    },
    {
        "key": "digit_memory",
        "name": "数字记忆",
        "desc": "记住闪现的数字序列并复现",
        "icon": "123",
        "accent": "#AF52DE",
    },
    {
        "key": "attentional_blink",
        "name": "注意力眨眼",
        "desc": "快速闪现中捕捉两个目标",
        "icon": "◎",
        "accent": "#5AC8FA",
    },
    {
        "key": "dual_task",
        "name": "双重任务",
        "desc": "同时完成跟踪与反应两个任务",
        "icon": "↔",
        "accent": "#FF9500",
    },
    {
        "key": "sustained_attention",
        "name": "持续注意测试",
        "desc": "长时间监控中捕捉罕见目标",
        "icon": "◉",
        "accent": "#34C759",
    },
]

DIFFICULTY_DESCRIPTIONS = {
    "easy": "熟悉规则，节奏从容",
    "medium": "稳定训练，适合日常",
    "hard": "更快节奏与更高负荷",
    "very_hard": "高强度专注挑战",
    "hell": "极限速度与持续负荷",
}

# ── 各游戏难度参数 ────────────────────────
GAME_DIFFICULTY = {
    "schulte": {
        "easy":    {"grid": 3, "time_limit": None},
        "medium":  {"grid": 4, "time_limit": 20},
        "hard":    {"grid": 5, "time_limit": 25},
        "very_hard": {"grid": 6, "time_limit": 35},
        "hell":    {"grid": 7, "time_limit": 50},
    },
    "stroop": {
        "easy":    {"trials": 20, "time_per": 2.0, "conflict_ratio": 0.20},
        "medium":  {"trials": 30, "time_per": 1.5, "conflict_ratio": 0.40},
        "hard":    {"trials": 40, "time_per": 1.2, "conflict_ratio": 0.55},
        "very_hard": {"trials": 40, "time_per": 0.9, "conflict_ratio": 0.70},
        "hell":    {"trials": 50, "time_per": 0.7, "conflict_ratio": 0.80},
    },
    "digit_memory": {
        "easy":    {"digits": 5,  "display_time": 1.2,  "gap": 0.5},
        "medium":  {"digits": 7,  "display_time": 1.0,  "gap": 0.4},
        "hard":    {"digits": 9,  "display_time": 0.8,  "gap": 0.3},
        "very_hard": {"digits": 11, "display_time": 0.65, "gap": 0.25},
        "hell":    {"digits": 13, "display_time": 0.5,  "gap": 0.2},
    },
    "attentional_blink": {
        "easy":    {"rate": 8,  "t1_t2_lag": 8,  "stream_len": 20, "trials": 12},
        "medium":  {"rate": 10, "t1_t2_lag": 5,  "stream_len": 25, "trials": 15},
        "hard":    {"rate": 12, "t1_t2_lag": 3,  "stream_len": 26, "trials": 18},
        "very_hard": {"rate": 14, "t1_t2_lag": 2,  "stream_len": 28, "trials": 20},
        "hell":    {"rate": 16, "t1_t2_lag": (1, 2), "stream_len": 30, "trials": 24},
    },
    "dual_task": {
        "easy":    {"ball_speed": 3,  "signal_interval": 3.0, "duration": 60},
        "medium":  {"ball_speed": 5,  "signal_interval": 2.2, "duration": 60},
        "hard":    {"ball_speed": 7,  "signal_interval": 1.7, "duration": 75},
        "very_hard": {"ball_speed": 9,  "signal_interval": 1.3, "duration": 75},
        "hell":    {"ball_speed": 12, "signal_interval": 1.0, "duration": 90},
    },
    "sustained_attention": {
        "easy":    {"duration": 180, "target_rate": 0.15, "distractor_set": ["A","B","C","D","E","F","G","H","J","K","L","M","N","P","Q","R","S","T","U","V","W","Y","Z"]},
        "medium":  {"duration": 300, "target_rate": 0.12, "distractor_set": ["K","Y","N","M","W","V","Z","A","B","C","D","E","F","G","H","J","L","P","Q","R","S","T","U"]},
        "hard":    {"duration": 480, "target_rate": 0.09, "distractor_set": ["K","Y","N","M","W","V","Z","H","R","S","T","A","B","C","D","E","F","G","J","L","P","Q","U"]},
        "very_hard": {"duration": 600, "target_rate": 0.07, "distractor_set": ["K","Y","N","M","W","V","Z","H","R","S","X"]},
        "hell":    {"duration": 900, "target_rate": 0.05, "distractor_set": ["K","Y","N","M","W","V","Z","X"]},
    },
}
