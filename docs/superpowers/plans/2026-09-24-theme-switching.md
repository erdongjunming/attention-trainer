# 三主题切换与页面逻辑优化 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有 Tkinter + SQLite 注意力训练应用中加入三套可持久化切换的视觉主题，并修正页面导航、训练退出、结果摘要和键盘操作逻辑。

**Architecture:** 新增 `theme_manager.py` 作为主题令牌、配置持久化和运行时换肤边界；`App` 负责顶部主题菜单和全局应用主题，现有页面/游戏继续通过当前模块中的颜色常量创建控件。切换主题时先同步已导入模块中的令牌，再递归更新现有 Tk 控件和 Canvas 项目，因此不销毁正在进行的游戏对象。页面层只补充主入口、状态文案、退出确认和键盘焦点，不改变训练算法或 SQLite 表结构。

**Tech Stack:** Python 3.14、Tkinter/ttk、SQLite、标准库 `json`/`tempfile`/`unittest`；不增加第三方依赖。

---

## 文件地图

- Create: `E:/attention_trainer/theme_manager.py` — 三套主题、配置读写、模块令牌同步和 Tk 递归换肤。
- Create: `E:/attention_trainer/tests/__init__.py` — 测试包标记。
- Create: `E:/attention_trainer/tests/test_theme_manager.py` — 主题选择、回退、持久化和颜色映射测试。
- Modify: `E:/attention_trainer/config.py` — 暴露主题配置路径和预计时长辅助函数。
- Modify: `E:/attention_trainer/components/apple_ui.py` — 为动态主题补齐 ttk 样式刷新与可见焦点样式。
- Modify: `E:/attention_trainer/main.py` — 初始化主题、添加主题菜单、刷新当前树、统一导航高亮。
- Modify: `E:/attention_trainer/pages/home_page.py` — 首页主入口和卡片键盘操作。
- Modify: `E:/attention_trainer/pages/difficulty_page.py` — 训练信息摘要、预计时长和键盘聚焦。
- Modify: `E:/attention_trainer/pages/records_page.py` — 修正文案和主题刷新后的图表标题。
- Modify: `E:/attention_trainer/games/base_game.py` — 退出确认、结果区分、本次训练去向和准确倒计时。
- Modify: `E:/attention_trainer/games/dual_task.py` — 使用可用画布尺寸，避免窄窗口裁切。
- Modify: `E:/attention_trainer/games/sustained_attention.py` — 使用可用进度条宽度并保持主题切换后的 Canvas 颜色。

本项目当前不是 Git 仓库，实施步骤中的“提交”不能执行；每个任务改完后用对应测试和 smoke check 作为检查点，不会重置或覆盖用户已有文件。

### Task 1: 添加主题管理和持久化

**Files:**
- Create: `E:/attention_trainer/theme_manager.py`
- Create: `E:/attention_trainer/tests/__init__.py`
- Create: `E:/attention_trainer/tests/test_theme_manager.py`
- Modify: `E:/attention_trainer/config.py:1-8`

- [ ] **Step 1: 写失败测试，锁定三主题和配置容错行为。**

```python
# E:/attention_trainer/tests/test_theme_manager.py
import json
import tempfile
import unittest
from pathlib import Path

import theme_manager


class ThemeManagerTests(unittest.TestCase):
    def test_declares_three_themes_and_default_is_calm(self):
        self.assertEqual(theme_manager.DEFAULT_THEME_ID, "calm")
        self.assertEqual(set(theme_manager.THEMES), {"calm", "studio", "dashboard"})
        self.assertEqual(theme_manager.normalize_theme_id(None), "calm")

    def test_invalid_or_corrupt_preferences_fall_back_to_calm(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "theme.json"
            path.write_text("not-json", encoding="utf-8")
            self.assertEqual(theme_manager.load_theme_id(path), "calm")
            path.write_text(json.dumps({"theme": "unknown"}), encoding="utf-8")
            self.assertEqual(theme_manager.load_theme_id(path), "calm")

    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "theme.json"
            theme_manager.save_theme_id("dashboard", path)
            self.assertEqual(theme_manager.load_theme_id(path), "dashboard")

    def test_palette_mapping_contains_all_color_tokens(self):
        mapping = theme_manager.build_color_mapping("calm", "studio")
        self.assertIn("#F5F5F7", mapping)
        self.assertEqual(mapping["#F5F5F7"], theme_manager.THEMES["studio"]["colors"]["COLOR_BG"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试，确认当前实现缺失。**

Run from `E:\attention_trainer`:

```powershell
python -m unittest tests.test_theme_manager -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'theme_manager'`.

- [ ] **Step 3: 实现主题令牌、持久化和递归换肤。**

```python
# E:/attention_trainer/theme_manager.py
import json
import os
import sys
import tempfile
import tkinter as tk
from pathlib import Path

DEFAULT_THEME_ID = "calm"
CONFIG_PATH = Path(__file__).with_name("theme_preferences.json")

THEMES = {
    "calm": {
        "name": "安静专注",
        "description": "浅色、低干扰",
        "colors": {
            "COLOR_BG": "#F5F7F7", "COLOR_CARD_BG": "#FFFFFF",
            "COLOR_SURFACE_ALT": "#EEF4F3", "COLOR_PRIMARY": "#2E7D72",
            "COLOR_PRIMARY_HOVER": "#25685F", "COLOR_ACCENT": "#65B9AD",
            "COLOR_TITLE": "#20302F", "COLOR_TEXT": "#60716F",
            "COLOR_TEXT_TERTIARY": "#8A9996", "COLOR_CORRECT": "#2E9B72",
            "COLOR_ERROR": "#D95D5D", "COLOR_WARNING": "#C8892D",
            "COLOR_PURPLE": "#8D72B8", "COLOR_NAV_BG": "#FFFFFF",
            "COLOR_NAV_ACTIVE": "#2E7D72", "COLOR_BORDER": "#CFDCD9",
            "COLOR_DIVIDER": "#E3EBE8", "COLOR_SELECTION": "#E3F2EF",
        },
    },
    "studio": {
        "name": "训练工作室",
        "description": "深色、高对比",
        "colors": {
            "COLOR_BG": "#151A24", "COLOR_CARD_BG": "#202736",
            "COLOR_SURFACE_ALT": "#2A3345", "COLOR_PRIMARY": "#ECB44D",
            "COLOR_PRIMARY_HOVER": "#D99D31", "COLOR_ACCENT": "#66C7D7",
            "COLOR_TITLE": "#F6F8FB", "COLOR_TEXT": "#AAB7C9",
            "COLOR_TEXT_TERTIARY": "#7F8DA3", "COLOR_CORRECT": "#64C89B",
            "COLOR_ERROR": "#F27D78", "COLOR_WARNING": "#ECB44D",
            "COLOR_PURPLE": "#B69BE2", "COLOR_NAV_BG": "#1B2230",
            "COLOR_NAV_ACTIVE": "#ECB44D", "COLOR_BORDER": "#3B475C",
            "COLOR_DIVIDER": "#313C50", "COLOR_SELECTION": "#39465B",
        },
    },
    "dashboard": {
        "name": "进步仪表盘",
        "description": "暖白、数据优先",
        "colors": {
            "COLOR_BG": "#F5F1EA", "COLOR_CARD_BG": "#FFFDF9",
            "COLOR_SURFACE_ALT": "#F0E9DE", "COLOR_PRIMARY": "#A8793F",
            "COLOR_PRIMARY_HOVER": "#8D6333", "COLOR_ACCENT": "#C9A064",
            "COLOR_TITLE": "#2B2A27", "COLOR_TEXT": "#716C63",
            "COLOR_TEXT_TERTIARY": "#999187", "COLOR_CORRECT": "#5F9278",
            "COLOR_ERROR": "#C96C5E", "COLOR_WARNING": "#B68745",
            "COLOR_PURPLE": "#8C7AA8", "COLOR_NAV_BG": "#FFFDF9",
            "COLOR_NAV_ACTIVE": "#A8793F", "COLOR_BORDER": "#DCD3C7",
            "COLOR_DIVIDER": "#E9E1D5", "COLOR_SELECTION": "#F2E8D9",
        },
    },
}


def normalize_theme_id(theme_id):
    return theme_id if theme_id in THEMES else DEFAULT_THEME_ID


def load_theme_id(path=CONFIG_PATH):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return normalize_theme_id(data.get("theme"))
    except (OSError, ValueError, TypeError, AttributeError):
        return DEFAULT_THEME_ID


def save_theme_id(theme_id, path=CONFIG_PATH):
    theme_id = normalize_theme_id(theme_id)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="theme-", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"theme": theme_id}, stream, ensure_ascii=False, indent=2)
        os.replace(temp_name, target)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    return theme_id


def build_color_mapping(old_theme_id, new_theme_id):
    old = THEMES[normalize_theme_id(old_theme_id)]["colors"]
    new = THEMES[normalize_theme_id(new_theme_id)]["colors"]
    return {old[key]: new[key] for key in old if key in new}


def _sync_imported_color_globals(theme_id):
    colors = THEMES[normalize_theme_id(theme_id)]["colors"]
    root_dir = str(Path(__file__).resolve().parent)
    for module in tuple(sys.modules.values()):
        module_path = getattr(module, "__file__", None)
        if not module_path or not os.path.abspath(module_path).startswith(root_dir):
            continue
        for name, value in colors.items():
            if hasattr(module, name):
                setattr(module, name, value)


def _replace_color(value, mapping):
    return mapping.get(value, value)


def retint_tree(widget, mapping):
    if isinstance(widget, tk.Canvas):
        for item in widget.find_all():
            for option in ("fill", "outline", "activefill", "activeoutline"):
                try:
                    value = widget.itemcget(item, option)
                    replacement = _replace_color(value, mapping)
                    if replacement != value:
                        widget.itemconfigure(item, **{option: replacement})
                except tk.TclError:
                    pass
    options = (
        "background", "foreground", "activebackground", "activeforeground",
        "highlightbackground", "highlightcolor", "disabledforeground",
        "insertbackground", "selectbackground", "selectforeground",
        "troughcolor", "fieldbackground", "bordercolor", "lightcolor",
        "darkcolor", "arrowcolor",
    )
    changes = {}
    for option in options:
        try:
            value = widget.cget(option)
        except (tk.TclError, AttributeError):
            continue
        replacement = _replace_color(value, mapping)
        if replacement != value:
            changes[option] = replacement
    if changes:
        try:
            widget.configure(**changes)
        except tk.TclError:
            pass
    for child in widget.winfo_children():
        retint_tree(child, mapping)


def apply_theme(theme_id, root, persist=True):
    old_theme_id = getattr(root, "_theme_id", DEFAULT_THEME_ID)
    theme_id = normalize_theme_id(theme_id)
    _sync_imported_color_globals(theme_id)
    retint_tree(root, build_color_mapping(old_theme_id, theme_id))
    from components.apple_ui import configure_ttk
    configure_ttk(root)
    root._theme_id = theme_id
    if persist:
        save_theme_id(theme_id)
    return theme_id


def initialize_theme(root):
    theme_id = load_theme_id()
    root._theme_id = DEFAULT_THEME_ID
    return apply_theme(theme_id, root, persist=False)
```

- [ ] **Step 4: 运行主题单元测试，确认行为完整。**

Run:

```powershell
python -m unittest tests.test_theme_manager -v
```

Expected: `4 tests`, all `ok`.

### Task 2: 将主题接入 App 和通用控件

**Files:**
- Modify: `E:/attention_trainer/main.py:1-125`
- Modify: `E:/attention_trainer/components/apple_ui.py:1-110`
- Modify: `E:/attention_trainer/config.py:1-20`

- [ ] **Step 1: 为主题菜单写行为测试。**

在 `tests/test_theme_manager.py` 增加：

```python
    def test_theme_menu_uses_theme_names(self):
        self.assertEqual(theme_manager.THEMES["calm"]["name"], "安静专注")
        self.assertEqual(theme_manager.THEMES["studio"]["description"], "深色、高对比")
```

Run `python -m unittest tests.test_theme_manager -v`; Expected: `5 tests`, all `ok`.

- [ ] **Step 2: 在 `App.__init__` 初始化主题，再创建导航。**

在 `main.py` 的 `configure_ttk(self)` 前接入：

```python
from theme_manager import THEMES, apply_theme, initialize_theme

# ...
initialize_theme(self)
configure_ttk(self)
```

新增 `_build_theme_menu`，使用 `tk.Menubutton` + `tk.Menu(tearoff=False)`，每项绑定 `self.set_theme(theme_id)`；菜单项标签来自 `THEMES[theme_id]["name"]`，当前项前缀使用 `✓ `。`set_theme` 调用 `apply_theme(theme_id, self)`，更新菜单文字和导航状态，再调用当前页面的 `refresh_theme()`；不销毁或重建当前页面，尤其不销毁正在进行的游戏对象。

- [ ] **Step 3: 让 `apple_ui.configure_ttk` 每次调用都重设动态颜色和焦点样式。**

所有已有 `COLOR_*` 引用保持不变；新增：

```python
style.configure("Apple.Focus.TButton", focuscolor=COLOR_PRIMARY)
style.map("Apple.Focus.TButton", foreground=[("focus", COLOR_TITLE)])
```

`button()` 增加 `takefocus=True`、`highlightthickness=1`、`highlightbackground=COLOR_DIVIDER`，并在 `<FocusIn>/<FocusOut>` 中切换 `highlightbackground=COLOR_PRIMARY/COLOR_DIVIDER`。

- [ ] **Step 4: 运行导入与 GUI 构造 smoke test。**

Run:

```powershell
python -m compileall -q -b .
@'
import tkinter as tk
from main import App
root = App()
assert root._theme_id in {"calm", "studio", "dashboard"}
root.update_idletasks()
root.destroy()
print("theme app smoke ok")
'@ | python
```

Expected: `theme app smoke ok` and no traceback.

### Task 3: 统一页面主题刷新、导航和键盘入口

**Files:**
- Modify: `E:/attention_trainer/pages/home_page.py:1-170`
- Modify: `E:/attention_trainer/pages/difficulty_page.py:1-160`
- Modify: `E:/attention_trainer/pages/records_page.py:1-210`
- Modify: `E:/attention_trainer/components/chart_view.py:1-130`

- [ ] **Step 1: 为页面增加明确的可调用刷新边界。**

每个页面新增：

```python
def refresh_theme(self):
    self.configure(bg=COLOR_BG)
    # 页面自有动态 Canvas/Treeview 样式在这里重新配置；数据不重新查询除非控件被重建。
```

`App.set_theme` 只调用当前页面的 `refresh_theme`，不改变页面参数。首页、难度页和记录页中新增按钮/卡片均设置 `takefocus=True`，绑定 `<Return>` 和 `<space>` 到同一 command，焦点进入时使用主色边框。

- [ ] **Step 2: 首页增加主入口语义且不重复创建训练。**

在概览条下新增“继续训练”按钮；当没有可恢复 session 时按钮文案为“开始训练”，点击默认打开第一个项目的难度页。项目卡片保留原有点击行为，并在卡片 frame 上设置 `takefocus=True`、`<Return>/<space>`。

- [ ] **Step 3: 难度页补充预计时长、训练局数和键盘焦点。**

新增 `format_expected_duration(game_key, difficulty)`，按 `GAME_DIFFICULTY` 参数返回中文时长；难度每行的“开始”按钮增加 `takefocus=True` 和可见焦点，返回按钮支持 Enter/Space。进入难度页时 `App` 将导航高亮保持在“首页/训练”状态，不让顶部菜单失去当前上下文。

- [ ] **Step 4: 记录页修正文案和主题图表。**

将“查看各项目的成绩与训练变化”改为“查看各项目的平均分与历史记录”，将图表空状态改为“完成训练后，这里会显示平均分”。`BarChartView.refresh_theme()` 重新配置 Canvas 背景、柱色和文字；颜色来源只取当前 `COLOR_*` 值。

- [ ] **Step 5: 运行页面 smoke test。**

Run the App smoke snippet from Task 2, then call:

```python
root.show_page("records")
root.show_page("home")
root.show_page("difficulty", game_info=GAMES_INFO[0])
root.destroy()
```

Expected: no `TclError`, no duplicate pages, and all three target pages construct successfully.

### Task 4: 保护训练状态并改善结果逻辑

**Files:**
- Modify: `E:/attention_trainer/games/base_game.py:1-260`
- Modify: `E:/attention_trainer/games/dual_task.py:1-220`
- Modify: `E:/attention_trainer/games/sustained_attention.py:1-180`

- [ ] **Step 1: 为退出确认和准确倒计时写失败测试/手工断言。**

在 `tests/test_theme_manager.py` 增加纯函数断言：

```python
    def test_countdown_delay_is_one_second(self):
        from config import COUNTDOWN_INTERVAL_MS
        self.assertEqual(COUNTDOWN_INTERVAL_MS, 1000)
```

Run test; Expected: FAIL until constant is added.

- [ ] **Step 2: 实现安全退出确认和准确倒计时。**

在 `config.py` 增加 `COUNTDOWN_INTERVAL_MS = 1000`；在 `BaseGame._quit` 中调用 `messagebox.askyesno("退出训练", "当前训练尚未完成，确定退出吗？", parent=self)`；只有确认后才清理回调并返回首页。结果页和已完成状态直接退出，不重复弹窗。倒计时调度读取 `COUNTDOWN_INTERVAL_MS`，不再使用固定 `650`。

- [ ] **Step 3: 区分本次训练平均分与单局最佳。**

结果页保留平均分主指标，新增 `max(self.round_scores)` 的“本次最好一局”；数据库查询得到的历史最佳改名为“历史单局最佳”，避免把历史单局分误称为本次训练最佳。结果页三个按钮分别调用 `_restart`、`app.show_page("difficulty", game_info=...)`、`_quit`，并为按钮绑定 Enter/Space。

- [ ] **Step 4: 修正固定画布和主题颜色。**

`DualTaskGame._build_ui` 根据 `self.game_area.winfo_width()`/`winfo_height()` 设置画布上限，至少保留 `620x360`，不再假定窗口一定能容纳 `620x480`；进度条宽度读取实际画布宽度。`SustainedAttentionGame` 的进度条使用实际宽度，所有 Canvas 项目在 `refresh_theme` 或构建后读取当前令牌。

- [ ] **Step 5: 运行游戏模块导入和最小 BaseGame smoke。**

Run:

```powershell
python -m compileall -q -b .
@'
import tkinter as tk
from games.schulte_grid import SchulteGridGame
root = tk.Tk(); root.withdraw()
game = SchulteGridGame(root, root, "easy", game_name="舒尔特方格", game_key="schulte")
root.update_idletasks(); game.destroy(); root.destroy()
print("game smoke ok")
'@ | python
```

Expected: `game smoke ok` and no traceback.

### Task 5: 完成主题持久化、启动兼容和验收检查

**Files:**
- Modify: `E:/attention_trainer/启动.pyw:1-30`
- Modify: `E:/attention_trainer/启动.bat:1-40`
- Modify: `E:/attention_trainer/安装并启动.bat:1-20`
- Create: `E:/attention_trainer/tests/test_app_smoke.py`

- [ ] **Step 1: 统一启动脚本的解释器探测。**

让两个 `.bat` 都优先使用 `E:\py项目\pythonw.exe`，其次 `E:\py项目\python.exe`，最后 `where pythonw`/`where python`；找不到时显示同一条中文错误并返回非零码。快捷方式目标 `启动.pyw` 不修改。

- [ ] **Step 2: 增加启动与持久化 smoke 测试。**

```python
# E:/attention_trainer/tests/test_app_smoke.py
import tempfile
import unittest
from pathlib import Path
import theme_manager


class PersistenceSmokeTests(unittest.TestCase):
    def test_dashboard_survives_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "theme.json"
            theme_manager.save_theme_id("dashboard", path)
            self.assertEqual(theme_manager.load_theme_id(path), "dashboard")


if __name__ == "__main__":
    unittest.main()
```

Run:

```powershell
python -m unittest discover -s tests -v
```

Expected: all theme and persistence tests pass.

- [ ] **Step 3: 做三主题人工验收。**

启动 `python 启动.pyw`，依次在首页、难度页、训练中、结果页和记录页选择“安静专注”“训练工作室”“进步仪表盘”；确认菜单勾选、背景/文字/按钮对比、图表颜色和焦点边框均更新。训练中切换主题后完成 3 局，确认局数、输入、计时和成绩不重置。

- [ ] **Step 4: 做最终回归检查。**

Run:

```powershell
python -m compileall -q -b .
python -m unittest discover -s tests -v
```

Expected: compile succeeds; every test passes; no new `error_log.txt` traceback is produced; existing `records.db` remains readable and record count is unchanged by the checks.

## Final Self-Review

- Spec coverage: themes/default/persistence are covered by Tasks 1, 2, and 5; page flow and navigation by Task 3; safe exit/result semantics and responsive game surfaces by Task 4; keyboard and fallback behavior by Tasks 1-3; acceptance and compatibility by Task 5.
- Placeholder scan: every implementation step names concrete files, commands, expected output, and behavior.
- Type consistency: theme IDs are consistently `calm`, `studio`, `dashboard`; persistence uses `load_theme_id(path)`/`save_theme_id(theme_id, path)`; App uses `initialize_theme`/`apply_theme`; all test commands target the same `tests` package.
