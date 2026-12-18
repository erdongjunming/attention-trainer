"""Theme tokens, persistence, and runtime recoloring for the Tk application."""

from __future__ import annotations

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
            "COLOR_BG": "#F5F5F7",
            "COLOR_CARD_BG": "#FFFFFF",
            "COLOR_SURFACE_ALT": "#EEF4F3",
            "COLOR_PRIMARY": "#2E7D72",
            "COLOR_PRIMARY_HOVER": "#25685F",
            "COLOR_ON_PRIMARY": "#FFFFFF",
            "COLOR_ACCENT": "#65B9AD",
            "COLOR_TITLE": "#20302F",
            "COLOR_TEXT": "#60716F",
            "COLOR_TEXT_TERTIARY": "#8A9996",
            "COLOR_CORRECT": "#2E9B72",
            "COLOR_ERROR": "#D95D5D",
            "COLOR_ON_ERROR": "#101010",
            "COLOR_WARNING": "#C8892D",
            "COLOR_PURPLE": "#8D72B8",
            "COLOR_NAV_BG": "#FFFFFF",
            "COLOR_NAV_ACTIVE": "#2E7D72",
            "COLOR_BORDER": "#CFDCD9",
            "COLOR_DIVIDER": "#E3EBE8",
            "COLOR_SELECTION": "#E3F2EF",
        },
    },
    "studio": {
        "name": "训练工作室",
        "description": "深色、高对比",
        "colors": {
            "COLOR_BG": "#151A24",
            "COLOR_CARD_BG": "#202736",
            "COLOR_SURFACE_ALT": "#2A3345",
            "COLOR_PRIMARY": "#ECB44D",
            "COLOR_PRIMARY_HOVER": "#D99D31",
            "COLOR_ON_PRIMARY": "#101010",
            "COLOR_ACCENT": "#66C7D7",
            "COLOR_TITLE": "#F6F8FB",
            "COLOR_TEXT": "#AAB7C9",
            "COLOR_TEXT_TERTIARY": "#7F8DA3",
            "COLOR_CORRECT": "#64C89B",
            "COLOR_ERROR": "#F27D78",
            "COLOR_ON_ERROR": "#101010",
            "COLOR_WARNING": "#ECB44D",
            "COLOR_PURPLE": "#B69BE2",
            "COLOR_NAV_BG": "#1B2230",
            "COLOR_NAV_ACTIVE": "#ECB44D",
            "COLOR_BORDER": "#3B475C",
            "COLOR_DIVIDER": "#313C50",
            "COLOR_SELECTION": "#39465B",
        },
    },
    "dashboard": {
        "name": "进步仪表盘",
        "description": "暖白、数据优先",
        "colors": {
            "COLOR_BG": "#F5F1EA",
            "COLOR_CARD_BG": "#FFFDF9",
            "COLOR_SURFACE_ALT": "#F0E9DE",
            "COLOR_PRIMARY": "#A8793F",
            "COLOR_PRIMARY_HOVER": "#BC8C50",
            "COLOR_ON_PRIMARY": "#101010",
            "COLOR_ACCENT": "#C9A064",
            "COLOR_TITLE": "#2B2A27",
            "COLOR_TEXT": "#716C63",
            "COLOR_TEXT_TERTIARY": "#999187",
            "COLOR_CORRECT": "#5F9278",
            "COLOR_ERROR": "#C96C5E",
            "COLOR_ON_ERROR": "#101010",
            "COLOR_WARNING": "#B68745",
            "COLOR_PURPLE": "#8C7AA8",
            "COLOR_NAV_BG": "#FFFDF9",
            "COLOR_NAV_ACTIVE": "#A8793F",
            "COLOR_BORDER": "#DCD3C7",
            "COLOR_DIVIDER": "#E9E1D5",
            "COLOR_SELECTION": "#F2E8D9",
        },
    },
}


def normalize_theme_id(theme_id):
    """Return a supported theme identifier, falling back to the default."""
    try:
        return theme_id if theme_id in THEMES else DEFAULT_THEME_ID
    except (TypeError, ValueError):
        return DEFAULT_THEME_ID


def load_theme_id(path=None):
    """Load a saved theme identifier, treating malformed files as defaults."""
    target = Path(CONFIG_PATH if path is None else path)
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return DEFAULT_THEME_ID
        return normalize_theme_id(data.get("theme"))
    except (OSError, ValueError, TypeError, AttributeError):
        return DEFAULT_THEME_ID


def save_theme_id(theme_id, path=None):
    """Atomically save a normalized theme identifier and return it."""
    normalized = normalize_theme_id(theme_id)
    target = Path(CONFIG_PATH if path is None else path)
    temp_name = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent)
        )
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"theme": normalized}, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
        temp_name = None
    except (OSError, TypeError, ValueError):
        # Preferences are optional; an unavailable config must not stop startup.
        return DEFAULT_THEME_ID
    finally:
        if temp_name:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
    return normalized


def build_token_mapping(old_theme_id, new_theme_id):
    """Return token-specific old/new values, including duplicate source colors."""
    old_colors = THEMES[normalize_theme_id(old_theme_id)]["colors"]
    new_colors = THEMES[normalize_theme_id(new_theme_id)]["colors"]
    return {
        token: {"old": old_colors[token], "new": new_colors[token]}
        for token in old_colors
        if token in new_colors
    }


class _ColorMapping(dict):
    """Value mapping with token metadata for widgets that declare a token."""

    def __init__(self, *args, token_mapping=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.token_mapping = token_mapping or {}


def build_color_mapping(old_theme_id, new_theme_id):
    """Map unique color values and retain token mappings for duplicate values."""
    token_mapping = build_token_mapping(old_theme_id, new_theme_id)
    occurrences = {}
    for entry in token_mapping.values():
        value = entry["old"]
        occurrences[value] = occurrences.get(value, 0) + 1
    # A value-only map cannot distinguish tokens that shared the same source
    # color. Leave those values untouched instead of applying one token's new
    # color to every widget using the shared source value.
    return _ColorMapping(
        {
            entry["old"]: entry["new"]
            for entry in token_mapping.values()
            if occurrences[entry["old"]] == 1
        },
        token_mapping=token_mapping,
    )


def _sync_imported_color_globals(theme_id):
    """Update already-imported application modules that copied COLOR_* globals."""
    colors = THEMES[normalize_theme_id(theme_id)]["colors"]
    root_dir = Path(__file__).resolve().parent
    for module in tuple(sys.modules.values()):
        module_path = getattr(module, "__file__", None)
        if not module_path:
            continue
        try:
            module_path = Path(module_path).resolve()
            module_path.relative_to(root_dir)
        except (OSError, ValueError, TypeError):
            continue
        for name, value in colors.items():
            if hasattr(module, name):
                setattr(module, name, value)


def _replace_color(value, mapping):
    try:
        return mapping.get(value, value)
    except TypeError:
        # Some Tk options (notably Menu colors) are unhashable Tcl objects.
        # Their string form is the canonical color value used by the palette.
        text = str(value)
        return mapping.get(text, value)


def register_theme_binding(owner, widget, **options):
    """Register a live widget and remove the binding when Tk destroys it."""
    binding = (widget, options)
    owner._theme_bindings.append(binding)

    def discard(_event):
        bindings = getattr(owner, "_theme_bindings", None)
        if bindings is not None:
            try:
                bindings.remove(binding)
            except ValueError:
                pass

    widget.bind("<Destroy>", discard, add="+")


def refresh_theme_bindings(owner, token_values):
    """Refresh registered widgets and prune any bindings Tk already destroyed."""
    live_bindings = []
    for widget, options in tuple(owner._theme_bindings):
        try:
            if not widget.winfo_exists():
                continue
            widget.configure(**{
                option: token_values[token] if token in token_values else token
                for option, token in options.items()
            })
            if widget.focus_get() is widget:
                widget.configure(highlightbackground=token_values["COLOR_PRIMARY"])
            live_bindings.append((widget, options))
        except tk.TclError:
            continue
    owner._theme_bindings[:] = live_bindings


def retint_tree(widget, mapping, token=None):
    """Recursively replace known palette values on Tk widgets and Canvas items."""
    token = token or getattr(widget, "_theme_color_token", None)
    token_mapping = getattr(mapping, "token_mapping", {})
    source_tokens = {}
    for name, entry in token_mapping.items():
        source_tokens.setdefault(entry["old"], []).append(name)

    def replacement_for(value, option, bindings, canvas_type=None):
        source = str(value)
        bound_token = bindings.get(option, token)
        if bound_token in token_mapping and source == token_mapping[bound_token]["old"]:
            return token_mapping[bound_token]["new"]
        if bound_token in bindings:
            bindings.pop(option)

        candidates = source_tokens.get(source, ())
        if len(candidates) == 1:
            chosen = candidates[0]
        elif "COLOR_CARD_BG" in candidates and (
            option in ("background", "activebackground", "fieldbackground")
            or (option == "fill" and canvas_type != "text")
        ):
            chosen = "COLOR_CARD_BG"
        elif "COLOR_PRIMARY" in candidates and option in (
            "background", "foreground", "activeforeground", "fill"
        ):
            chosen = "COLOR_PRIMARY"
        else:
            chosen = None
        if chosen:
            bindings[option] = chosen
            return token_mapping[chosen]["new"]
        return _replace_color(value, mapping)

    if isinstance(widget, tk.Canvas):
        item_bindings = getattr(widget, "_theme_item_tokens", {})
        widget._theme_item_tokens = item_bindings
        for item in widget.find_all():
            bindings = item_bindings.setdefault(item, {})
            item_type = widget.type(item)
            for option in ("fill", "outline", "activefill", "activeoutline"):
                try:
                    value = widget.itemcget(item, option)
                    replacement = replacement_for(value, option, bindings, item_type)
                    if replacement != value:
                        widget.itemconfigure(item, **{option: replacement})
                except tk.TclError:
                    continue

    options = (
        "background", "foreground", "activebackground", "activeforeground",
        "highlightbackground", "highlightcolor", "disabledforeground",
        "insertbackground", "selectbackground", "selectforeground",
        "troughcolor", "fieldbackground", "bordercolor", "lightcolor",
        "darkcolor", "arrowcolor",
    )
    bindings = getattr(widget, "_theme_option_tokens", {})
    widget._theme_option_tokens = bindings
    changes = {}
    for option in options:
        try:
            value = widget.cget(option)
        except (tk.TclError, AttributeError):
            continue
        replacement = replacement_for(value, option, bindings)
        if replacement != value:
            changes[option] = replacement
    if changes:
        try:
            widget.configure(**changes)
        except tk.TclError:
            pass

    try:
        children = widget.winfo_children()
    except (tk.TclError, AttributeError):
        children = ()
    for child in children:
        retint_tree(child, mapping)


def apply_theme(theme_id, root, persist=True):
    """Apply a theme to imported tokens, existing widgets, and ttk styles."""
    old_theme_id = getattr(root, "_theme_id", DEFAULT_THEME_ID)
    normalized = normalize_theme_id(theme_id)
    _sync_imported_color_globals(normalized)
    retint_tree(root, build_color_mapping(old_theme_id, normalized))
    try:
        from components.apple_ui import configure_ttk

        configure_ttk(root)
    except (ImportError, tk.TclError):
        # The manager remains usable in import-only and lightweight test contexts.
        pass
    root._theme_id = normalized
    if persist:
        save_theme_id(normalized)
    return normalized


def initialize_theme(root):
    """Load the saved theme and apply it without writing during startup."""
    root._theme_id = DEFAULT_THEME_ID
    return apply_theme(load_theme_id(), root, persist=False)
