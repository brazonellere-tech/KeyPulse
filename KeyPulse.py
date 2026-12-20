import ctypes
import json
import logging
import math
import os
import random
import subprocess
import sys
import threading
import time
import customtkinter as ctk
import tkinter as tk

if sys.platform == "win32":
    from ctypes import wintypes

    _user32 = ctypes.windll.user32
    _dwmapi = ctypes.windll.dwmapi
    _gdi32 = ctypes.windll.gdi32

    _user32.SendMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
    _user32.SendMessageW.restype = wintypes.LPARAM
    _user32.RedrawWindow.argtypes = [wintypes.HWND, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
    _user32.RedrawWindow.restype = wintypes.BOOL
    _user32.GetParent.argtypes = [wintypes.HWND]
    _user32.GetParent.restype = wintypes.HWND
    _user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.ShowWindow.restype = wintypes.BOOL
    _user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _user32.SetForegroundWindow.restype = wintypes.BOOL
    _dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
    _dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
    _gdi32.CreateSolidBrush.argtypes = [wintypes.COLORREF]
    _gdi32.CreateSolidBrush.restype = wintypes.HBRUSH
    _gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    _gdi32.DeleteObject.restype = wintypes.BOOL

    _set_class_long = (
        _user32.SetClassLongPtrW
        if hasattr(_user32, "SetClassLongPtrW") and ctypes.sizeof(ctypes.c_void_p) == 8
        else _user32.SetClassLongW
    )
    _set_class_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    _set_class_long.restype = ctypes.c_ssize_t

    GCLP_HBRBACKGROUND = -10
    SW_HIDE = 0
    SW_SHOWNOACTIVATE = 4
    SW_SHOW = 5
    SW_RESTORE = 9
    DWMWA_TRANSITIONS_FORCEDISABLED = 3
    DWMWA_CLOAK = 13
    DARK_COLORREF = 0x00120F0F   # #0F0F12 en BGR
    LIGHT_COLORREF = 0x00F7F2F2  # #F2F2F7 en BGR


# Import différé de pynput pour accélérer l'ouverture de la fenêtre
_PYNPUT_LOADED = False
KeyboardController = None
MouseController = None
Key = None
KeyCode = None
KBListener = None
MouseListener = None
SPECIAL_KEYS: dict = {}


def _ensure_pynput():
    global _PYNPUT_LOADED, KeyboardController, MouseController, Key, KeyCode, KBListener, MouseListener
    if _PYNPUT_LOADED:
        return
    from pynput.keyboard import Controller as _KC, Key as _K, KeyCode as _KCde, Listener as _KL
    from pynput.mouse import Controller as _MC, Listener as _ML

    KeyboardController = _KC
    MouseController = _MC
    Key = _K
    KeyCode = _KCde
    KBListener = _KL
    MouseListener = _ML
    SPECIAL_KEYS.update({
        "space": Key.space,
        "enter": Key.enter,
        "tab": Key.tab,
        "esc": Key.esc,
        "shift": Key.shift,
        "ctrl": Key.ctrl,
        "alt": Key.alt,
        "backspace": Key.backspace,
        "insert": Key.insert,
        "delete": Key.delete,
        "home": Key.home,
        "end": Key.end,
        "up": Key.up,
        "down": Key.down,
        "left": Key.left,
        "right": Key.right,
        "f1": Key.f1,
        "f2": Key.f2,
        "f3": Key.f3,
        "f4": Key.f4,
        "f5": Key.f5,
        "f6": Key.f6,
        "f7": Key.f7,
        "f8": Key.f8,
        "f9": Key.f9,
        "f10": Key.f10,
        "f11": Key.f11,
        "f12": Key.f12,
    })
    _PYNPUT_LOADED = True


def _show_error(title: str, msg: str):
    from tkinter import messagebox
    messagebox.showerror(title, msg)


def _show_warning(title: str, msg: str):
    from tkinter import messagebox
    messagebox.showwarning(title, msg)


BASE_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "KeyPulse")
os.makedirs(BASE_DIR, exist_ok=True)
PROFILES_FILE = os.path.join(BASE_DIR, "keypulse_profiles.json")
LOG_FILE = os.path.join(BASE_DIR, "keypulse.log")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
ICON_FILE = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "KeyPulse.ico")

def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# Couleur clé absente de THEME pour des coins réellement arrondis sur la capsule Windows
MINI_KEY_COLOR = "#010203"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    encoding="utf-8",
)


def _excepthook(exc_type, exc_value, exc_tb):
    logging.critical("Exception non gérée", exc_info=(exc_type, exc_value, exc_tb))
    sys.__excepthook__(exc_type, exc_value, exc_tb)


sys.excepthook = _excepthook

# Couleurs natives CustomTkinter : (mode clair, mode sombre)
THEME = {
    "bg": ("#F2F2F7", "#0F0F12"),
    "card": ("#FFFFFF", "#1B1B1E"),
    "subcard": ("#F7F7FA", "#232327"),
    "border": ("#D6D6DC", "#2D2D33"),
    "subborder": ("#E4E4EA", "#34343B"),
    "seg_bg": ("#E9E9EF", "#25252A"),
    "seg_hover": ("#DCDCE4", "#323238"),
    "seg_text": ("#3A3A3C", "#CFCFD6"),
    "text": ("#1D1D1F", "#F5F5F7"),
    "muted": ("#6E6E73", "#9898A0"),
    "dim_text": ("#AEAEB2", "#63636A"),
    "accent": ("#007AFF", "#0A84FF"),
    "accent_hover": ("#0066D6", "#3B9BFF"),
    "accent_soft": ("#E8F2FF", "#162A45"),
    "danger": ("#FF3B30", "#FF453A"),
    "danger_hover": ("#E03127", "#FF6259"),
    "ok_bg": ("#E8F8EE", "#143320"),
    "ok_fg": ("#1B7F3B", "#30D158"),
    "warn_bg": ("#FFF4E5", "#3A280A"),
    "warn_fg": ("#9A5B00", "#FFD60A"),
    "idle_bg": ("#E7E7EC", "#28282E"),
    "idle_fg": ("#3A3A3C", "#D8D8DF"),
    "secondary_btn": ("#E7E7EC", "#2A2A30"),
    "secondary_hover": ("#D8D8DF", "#383840"),
    "secondary_fg": ("#1D1D1F", "#F2F2F7"),
    "btn_disabled_bg": ("#E5E5EA", "#232328"),
    "btn_disabled_fg": ("#9A9AA2", "#5D5D66"),
    "input_bg": ("#FFFFFF", "#1B1B1F"),
    "input_disabled_bg": ("#EFEFF4", "#1E1E22"),
    "input_border": ("#CFCFD6", "#3B3B43"),
    "switch_off": ("#D1D1D6", "#3A3A42"),
    "option_bg": ("#EFEFF4", "#2B2B31"),
    "option_btn": ("#E3E3E9", "#34343C"),
    "option_hover": ("#D6D6DF", "#41414A"),
}

TAB_NAMES = ("Spam / Macro", "Anti-AFK", "Combiné", "Sécurité")

SPECIAL_KEY_NAMES = (
    "space", "enter", "tab", "esc", "shift", "ctrl", "alt", "backspace",
    "insert", "delete", "home", "end", "up", "down", "left", "right",
    "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12",
)

QUICK_KEY_CHIPS = [
    ("E", "e"),
    ("Space", "space"),
    ("Enter", "enter"),
    ("F", "f"),
    ("Tab", "tab"),
    ("Shift", "shift"),
]

PRESET_KEY_CHOICES = [k.capitalize() for k in SPECIAL_KEY_NAMES]
HOTKEY_CHOICES = [
    "F6", "F7", "F8", "F9", "F10", "F11", "F12",
    "Insert", "Delete", "Home", "End", "Esc",
]
MINI_HOTKEY_CHOICES = ["Aucun"] + HOTKEY_CHOICES
MODIFIER_CHOICES = ["Aucun", "Ctrl", "Alt", "Shift"]
MOUSE_MODES = ["Aléatoire (retour centre)", "Aller-retour", "Cercle"]
OPPOSITE_PAIRS = (("w", "s"), ("a", "d"))


def detect_ui_font() -> str:
    if sys.platform == "darwin":
        return "SF Pro Text"
    if sys.platform == "win32":
        return "Segoe UI Variable"
    return "DejaVu Sans"


def get_active_window_title() -> str:
    if sys.platform != "win32":
        return ""
    try:
        hwnd = _user32.GetForegroundWindow()
        length = _user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return ""
        buf = ctypes.create_unicode_buffer(length + 1)
        _user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value
    except Exception:
        return ""


def open_path(path: str):
    try:
        if sys.platform == "win32":
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception as exc:
        logging.warning("Impossible d'ouvrir %s : %s", path, exc)


def match_choice(raw: str, choices: list[str], fallback: str) -> str:
    target = str(raw).strip().lower()
    for c in choices:
        if c.lower() == target:
            return c
    return fallback


ctk.set_appearance_mode("dark")


class AutoKeySpammerApp(ctk.CTk):
    def __init__(self):
        self.theme_mode = "dark"
        self._main_hwnd = 0
        self._mini_hwnd = 0
        self._restore_after_id = None
        super().__init__()
        self._startup_time = time.perf_counter()

        self.font_family = detect_ui_font()
        self._font_cache: dict[tuple[int, str], ctk.CTkFont] = {}
        self.configure(fg_color=THEME["bg"])

        self.title("KeyPulse 1.6.4")
        self.settings = load_settings()
        if os.path.isfile(ICON_FILE):
            try:
                self.iconbitmap(ICON_FILE)
            except Exception:
                logging.exception("Icône Windows")
        self.geometry("660x910")
        self.minsize(625, 875)

        self.keyboard = None
        self.mouse = None

        self.running = False
        self.stopping = False
        self.session_id = 0
        self.auto_paused = False
        self.capturing_hotkey = False
        self.closing = False
        self.stop_event = threading.Event()
        self.state_lock = threading.Lock()
        self.offset_lock = threading.Lock()

        self.profiles = self._load_profiles()
        initial_name = "Humain / Lent" if "Humain / Lent" in self.profiles else next(iter(self.profiles))
        self._current_profile_name = initial_name
        self._profile_data = dict(self.profiles[initial_name])

        self.dark_mode_var = ctk.BooleanVar(value=True)
        self.topmost_var = ctk.BooleanVar(value=bool(self._profile_data.get("topmost", False)))
        self.use_tempo_var = ctk.BooleanVar(value=bool(self._profile_data.get("use_tempo", False)))
        self.use_simple_var = ctk.BooleanVar(value=bool(self._profile_data.get("use_simple", not self._profile_data.get("use_sequence", False) and not self._profile_data.get("use_tempo", False))))
        self.use_seq_var = ctk.BooleanVar(value=bool(self._profile_data.get("use_sequence", False)))
        self.mouse_afk_var = ctk.BooleanVar(value=bool(self._profile_data.get("mouse_afk", True)))
        self.move_afk_var = ctk.BooleanVar(value=bool(self._profile_data.get("move_afk", True)))
        self.combo_spam_var = ctk.BooleanVar(value=True)
        self.combo_mouse_var = ctk.BooleanVar(value=True)
        self.combo_move_var = ctk.BooleanVar(value=True)
        self.pause_human_var = ctk.BooleanVar(value=bool(self._profile_data.get("pause_on_human", True)))
        self.auto_mini_var = ctk.BooleanVar(value=bool(self._profile_data.get("auto_mini", False)))
        try:
            init_opacity = max(0.55, min(1.0, float(self._profile_data.get("mini_opacity", 0.94))))
        except (TypeError, ValueError):
            init_opacity = 0.94
        self.mini_opacity_var = ctk.DoubleVar(value=init_opacity)
        self._applied_mini_opacity = init_opacity
        self._applied_topmost = bool(self.topmost_var.get())

        self.hotkey_mod = "aucun"
        self.hotkey_name = match_choice(self.settings.get("start_key", self._profile_data.get("hotkey_name", "f6")), HOTKEY_CHOICES, "F6").lower()
        self.hotkey_key = None
        self.mini_hotkey_name = match_choice(
            self.settings.get("mini_key", self._profile_data.get("mini_hotkey_name", "f7")), MINI_HOTKEY_CHOICES, "F7"
        ).lower()
        self.mini_hotkey_mod = "aucun"
        self.mini_hotkey_key = None
        self.active_modifiers: set[str] = set()
        self.last_toggle_time = 0.0
        self.last_mini_toggle_time = 0.0
        self._mini_pressed_key = None
        self._mini_last_release = -float("inf")
        self._mini_transition = False
        self.last_mouse_move_event_time = 0.0
        self._last_mouse_xy: tuple[int, int] | None = None

        self.mini_win: tk.Toplevel | None = None
        self._mini_mapped = False
        self.is_mini = False
        pos = self.settings.get("mini_pos")
        self._mini_pos = tuple(pos) if isinstance(pos, list) and len(pos) == 2 and all(type(v) is int for v in pos) else None
        self._mini_drag_ox = 0
        self._mini_drag_oy = 0
        self._mini_chips: list[tuple[ctk.CTkFrame, ctk.CTkLabel, ctk.CTkLabel]] = []
        self._running_mode_snapshot: tuple[str, list[tuple[str, bool]]] | None = None

        self._tempo_run = ()
        self._cached_pause_human = bool(self.pause_human_var.get())
        self._cached_win_filter = str(self._profile_data.get("window_filter", "")).strip().lower()
        self._cached_mouse_mode = match_choice(self._profile_data.get("mouse_mode", ""), MOUSE_MODES, MOUSE_MODES[0]).lower()

        self._suppress_mouse_until = 0.0
        self._suppress_key_until = 0.0
        self._last_bot_key = None

        self.last_human_input_time = 0.0
        try:
            self.human_pause_duration = max(0.5, float(str(self._profile_data.get("human_pause_sec", "3")).replace(",", ".")))
        except ValueError:
            self.human_pause_duration = 3.0
        self.session_start_time = 0.0
        self.key_press_count = 0
        self.mouse_move_count = 0
        self.pending_offset_x = 0.0
        self.pending_offset_y = 0.0

        self._last_main_pill_state = None
        self._last_mini_pill_state = None
        self._last_buttons_running: bool | None = None
        self._last_mini_btn_running: bool | None = None
        self._last_main_time_str = "00:00"
        self._last_mini_time_str = "00:00"
        self._last_main_keys_str = "0"
        self._last_main_mouse_str = "0"
        self._last_mini_counts_str = "0t · 0s"
        self._last_mini_chips_key = None
        self._last_time_sec = 0
        self._last_status_text = ""
        self._group_states: dict[str, bool] = {}

        self.active_tab = TAB_NAMES[0]
        self.tab_buttons: dict[str, ctk.CTkButton] = {}
        self.tab_frames: dict[str, ctk.CTkFrame] = {}
        self._tab_built: dict[str, bool] = {name: False for name in TAB_NAMES}
        self._pending_tabs = ["Anti-AFK", "Combiné", "Sécurité"]

        self._seq_widgets: list = []
        self._mouse_widgets: list = []
        self._mouse_labels: list = []
        self._move_widgets: list = []
        self._move_labels: list = []
        self._guard_pause_widgets: list = []

        self.kb_listener = None
        self.mouse_listener = None
        self.tray_icon = None
        self.stats_after_id = None

        self.tempo = self._load_tempo(self._profile_data.get("tempo", []))
        self._tempo_recording = False
        self._tempo_down = set()
        self._tempo_run = ()
        self._build_ui()
        if self._applied_topmost:
            self.attributes("-topmost", True)
        self._refresh_action_buttons(running=False)
        self._refresh_idle_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Prépare le handle Win32, le fond sombre anti-flash et coupe les animations Windows
        self.update_idletasks()
        self._main_hwnd = self._get_win32_hwnd(self)
        self._apply_native_window_theme(self.theme_mode)
        self._disable_dwm_transitions(self._main_hwnd)

        # Tâches différées légères (pas de polling ni de hook souris au repos)
        self.after_idle(self._finish_startup)
        self.after(250, self._start_keyboard_listener)
        self.after(800, lambda: threading.Thread(target=self._lazy_start_tray, daemon=True).start())

    # -------------------- Fenêtre Windows sans flash blanc ni latence --------------------

    def _finish_startup(self):
        if self.closing or self.is_mini:
            return
        self.attributes("-alpha", 1.0)
        logging.info("Interface prête en %.3f s", time.perf_counter() - self._startup_time)

    def report_callback_exception(self, exc, value, tb):
        logging.error("Erreur interface", exc_info=(exc, value, tb))
        _show_error("KeyPulse", str(value))

    def _get_win32_hwnd(self, window=None) -> int:
        if sys.platform != "win32":
            return 0
        target = self if window is None else window
        try:
            frame = target.wm_frame()
            if frame and frame != "0x0":
                return int(frame, 16)
        except Exception:
            pass
        try:
            inner = target.winfo_id()
            parent = _user32.GetParent(inner)
            return int(parent if parent else inner)
        except Exception:
            return 0

    def _disable_dwm_transitions(self, hwnd: int):
        if sys.platform != "win32" or not hwnd:
            return
        try:
            val = ctypes.c_int(1)
            _dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_TRANSITIONS_FORCEDISABLED, ctypes.byref(val), ctypes.sizeof(val)
            )
        except Exception:
            pass

    def _apply_native_window_theme(self, color_mode: str):
        if sys.platform != "win32":
            return
        hwnd = self._main_hwnd or self._get_win32_hwnd(self)
        if not hwnd:
            return
        try:
            is_dark = 1 if str(color_mode).lower() == "dark" else 0
            value = ctypes.c_int(is_dark)
            res = _dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
            if res != 0:
                _dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(value), ctypes.sizeof(value))
        except Exception:
            pass

    def _toggle_theme_mode(self):
        new_mode = "dark" if self.dark_mode_var.get() else "light"
        if new_mode == self.theme_mode:
            return
        self.theme_mode = new_mode
        ctk.set_appearance_mode(new_mode)
        self._apply_native_window_theme(new_mode)
        self.update_idletasks()

    def _safe_after(self, delay_ms: int, callback):
        if self.closing:
            return
        try:
            self.after(delay_ms, callback)
        except Exception:
            pass

    def _set_status(self, text: str):
        if text == self._last_status_text or self.closing:
            return
        self._last_status_text = text
        if not self.is_mini:
            try:
                self.status_label.configure(text=text)
            except Exception:
                pass

    # -------------------- Profils JSON --------------------

    def _default_profiles(self) -> dict:
        return {
            "Humain / Lent": {
                "target_key": "e",
                "sequence": "e, space",
                "use_sequence": False,
                "spam_interval": "1.8",
                "delay": "2",
                "mouse_afk": True,
                "mouse_mode": "aléatoire (retour centre)",
                "mouse_amp": "24",
                "mouse_interval": "8.0",
                "glide_duration": "0.55",
                "return_delay": "0.85",
                "jitter": "40",
                "move_afk": True,
                "tap_duration": "0.08",
                "move_interval": "14.0",
                "idle_chance": "25",
                "duration_minutes": "0",
                "pause_on_human": True,
                "human_pause_sec": "3",
                "auto_mini": False,
                "mini_opacity": 0.94,
                "mini_hotkey_name": "f7",
                "window_filter": "",
                "topmost": False,
                "hotkey_mod": "aucun",
                "hotkey_name": "f6",
            },
            "Farm Touche": {
                "target_key": "e",
                "sequence": "e",
                "use_sequence": False,
                "spam_interval": "0.6",
                "delay": "1.5",
                "mouse_afk": False,
                "mouse_mode": "aller-retour",
                "mouse_amp": "20",
                "mouse_interval": "8.0",
                "glide_duration": "0.4",
                "return_delay": "0.5",
                "jitter": "25",
                "move_afk": False,
                "tap_duration": "0.07",
                "move_interval": "12.0",
                "idle_chance": "15",
                "duration_minutes": "30",
                "pause_on_human": True,
                "human_pause_sec": "3",
                "auto_mini": False,
                "mini_opacity": 0.94,
                "mini_hotkey_name": "f7",
                "window_filter": "",
                "topmost": False,
                "hotkey_mod": "aucun",
                "hotkey_name": "f6",
            },
        }

    def _load_profiles(self) -> dict:
        defaults = self._default_profiles()
        if not os.path.exists(PROFILES_FILE):
            return defaults
        try:
            with open(PROFILES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data:
                return defaults | data
        except Exception as exc:
            logging.warning("Erreur chargement profils : %s", exc)
        return defaults

    def _save_profiles_file(self):
        try:
            with open(PROFILES_FILE, "w", encoding="utf-8") as f:
                json.dump(self.profiles, f, indent=2, ensure_ascii=False)
        except Exception as exc:
            logging.error("Erreur sauvegarde profils : %s", exc)
            _show_error("Erreur", f"Impossible de sauvegarder les profils : {exc}")

    def _collect_ui_profile(self) -> dict:
        self._ensure_all_tabs_built()
        return {
            "target_key": self.key_entry.get().strip() or "e",
            "sequence": self.seq_entry.get().strip() or "e, space",
            "use_sequence": self.use_seq_var.get(),
            "use_simple": self.use_simple_var.get(),
            "use_tempo": self.use_tempo_var.get(),
            "spam_interval": self.interval_entry.get().strip(),
            "delay": self.delay_entry.get().strip(),
            "mouse_afk": self.mouse_afk_var.get(),
            "mouse_mode": self.mouse_mode_menu.get().lower(),
            "mouse_amp": self.mouse_amp_entry.get().strip(),
            "mouse_interval": self.mouse_interval_entry.get().strip(),
            "glide_duration": self.glide_duration_entry.get().strip(),
            "return_delay": self.return_delay_entry.get().strip(),
            "jitter": self.jitter_entry.get().strip(),
            "move_afk": self.move_afk_var.get(),
            "tap_duration": self.tap_duration_entry.get().strip(),
            "move_interval": self.move_interval_entry.get().strip(),
            "idle_chance": self.idle_chance_entry.get().strip(),
            "duration_minutes": self.duration_entry.get().strip(),
            "pause_on_human": self.pause_human_var.get(),
            "human_pause_sec": self.human_pause_entry.get().strip(),
            "auto_mini": self.auto_mini_var.get(),
            "mini_opacity": round(float(self.mini_opacity_var.get()), 2),
            "mini_hotkey_name": self.mini_hotkey_name,
            "window_filter": self.win_filter_entry.get().strip(),
            "topmost": self.topmost_var.get(),
            "tempo": list(self.tempo),
            "hotkey_mod": self.hotkey_mod,
            "hotkey_name": self.hotkey_name,
        }

    def _set_entry(self, entry: ctk.CTkEntry, value: str):
        text = str(value)
        if entry.get() == text:
            return
        prev_state = entry.cget("state")
        if prev_state == "disabled":
            entry.configure(state="normal")
        entry.delete(0, "end")
        if text:
            entry.insert(0, text)
        if prev_state == "disabled":
            entry.configure(state="disabled")

    def _apply_profile_to_ui(self, name: str):
        p = self.profiles.get(name)
        if not p:
            return
        if self._tempo_recording:
            self._tempo_toggle()
        self._current_profile_name = name
        self._profile_data = dict(p)
        if self.profile_menu.get() != name:
            self.profile_menu.set(name)

        self.use_seq_var.set(bool(p.get("use_sequence", False)))
        self.use_tempo_var.set(bool(p.get("use_tempo", False)))
        self.use_simple_var.set(bool(p.get("use_simple", not self.use_seq_var.get() and not self.use_tempo_var.get())))
        self.mouse_afk_var.set(bool(p.get("mouse_afk", True)))
        self.move_afk_var.set(bool(p.get("move_afk", True)))

        mouse_disp = match_choice(p.get("mouse_mode", ""), MOUSE_MODES, MOUSE_MODES[0])
        self._cached_mouse_mode = mouse_disp.lower()

        pause_on = bool(p.get("pause_on_human", True))
        self.pause_human_var.set(pause_on)
        self._cached_pause_human = pause_on
        pause_sec_str = str(p.get("human_pause_sec", "3"))
        try:
            self.human_pause_duration = max(0.5, float(pause_sec_str.replace(",", ".")))
        except ValueError:
            self.human_pause_duration = 3.0

        self.auto_mini_var.set(bool(p.get("auto_mini", False)))
        try:
            opacity = max(0.55, min(1.0, float(p.get("mini_opacity", 0.94))))
        except (TypeError, ValueError):
            opacity = 0.94
        self.mini_opacity_var.set(opacity)
        self._on_mini_opacity_changed(opacity)

        mini_hk_disp = match_choice(self.mini_hotkey_name, MINI_HOTKEY_CHOICES, "F7")
        self.mini_hotkey_name = mini_hk_disp.lower()
        self.mini_hotkey_key = (
            None if self.mini_hotkey_name == "aucun"
            else (self._parse_key(self.mini_hotkey_name) if _PYNPUT_LOADED else None)
        )

        win_filt = str(p.get("window_filter", "")).strip()
        self._cached_win_filter = win_filt.lower()

        topmost = bool(p.get("topmost", False))
        self.topmost_var.set(topmost)
        self._apply_topmost(topmost)

        self.hotkey_mod = "aucun"
        self.hotkey_name = match_choice(self.settings.get("start_key", p.get("hotkey_name", "f6")), HOTKEY_CHOICES, "F6").lower()
        self.hotkey_key = self._parse_key(self.hotkey_name) if _PYNPUT_LOADED else None
        self.tempo = self._load_tempo(p.get("tempo", []))
        self._tempo_refresh()

        if self._tab_built["Spam / Macro"]:
            self._set_entry(self.key_entry, p.get("target_key", "e"))
            self._set_entry(self.seq_entry, p.get("sequence", "e, space"))
            self._set_entry(self.interval_entry, p.get("spam_interval", "1.8"))
            self._set_entry(self.delay_entry, p.get("delay", "2"))

        if self._tab_built["Anti-AFK"]:
            if self.mouse_mode_menu.get() != mouse_disp:
                self.mouse_mode_menu.set(mouse_disp)
            self._set_entry(self.mouse_amp_entry, p.get("mouse_amp", "24"))
            self._set_entry(self.mouse_interval_entry, p.get("mouse_interval", "8.0"))
            self._set_entry(self.glide_duration_entry, p.get("glide_duration", "0.55"))
            self._set_entry(self.return_delay_entry, p.get("return_delay", "0.85"))
            self._set_entry(self.jitter_entry, p.get("jitter", "40"))
            self._set_entry(self.tap_duration_entry, p.get("tap_duration", "0.08"))
            self._set_entry(self.move_interval_entry, p.get("move_interval", "14.0"))
            self._set_entry(self.idle_chance_entry, p.get("idle_chance", "25"))

        if self._tab_built["Sécurité"]:
            self._set_entry(self.duration_entry, p.get("duration_minutes", "0"))
            self._set_entry(self.human_pause_entry, pause_sec_str)
            self._set_entry(self.win_filter_entry, win_filt)

        self._sync_dim_states()
        if self._tab_built["Combiné"]:
            self._refresh_combo_summaries()
        self._refresh_idle_ui()
        if self.is_mini and self.mini_win is not None:
            self._refresh_mini_chips()

    def save_current_profile(self):
        name = self.profile_menu.get().strip() or "Perso"
        data = self._collect_ui_profile()
        self.profiles[name] = data
        self._profile_data = dict(data)
        self._current_profile_name = name
        self.profile_menu.configure(values=list(self.profiles.keys()))
        self.profile_menu.set(name)
        self._save_profiles_file()
        self._set_status(f"Profil enregistré : {name}")
        logging.info("Profil sauvegardé : %s", name)

    def reset_profile(self):
        name = self.profile_menu.get()
        defaults = self._default_profiles()
        if name in defaults:
            self.profiles[name] = defaults[name]
            self._save_profiles_file()
            self._apply_profile_to_ui(name)
            self._set_status(f"Profil réinitialisé : {name}")
        else:
            self._set_status("Aucun preset par défaut pour ce profil.")

    # -------------------- Helpers UI (polices mises en cache) --------------------

    def _font(self, size: int, weight: str = "normal") -> ctk.CTkFont:
        key = (size, weight)
        f = self._font_cache.get(key)
        if f is None:
            f = ctk.CTkFont(family=self.font_family, size=size, weight=weight)
            self._font_cache[key] = f
        return f

    def _make_card(self, parent, corner_radius: int = 16) -> ctk.CTkFrame:
        return ctk.CTkFrame(
            parent,
            fg_color=THEME["card"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=corner_radius,
        )

    def _make_subcard(self, parent, corner_radius: int = 12) -> ctk.CTkFrame:
        return ctk.CTkFrame(
            parent,
            fg_color=THEME["subcard"],
            border_width=1,
            border_color=THEME["subborder"],
            corner_radius=corner_radius,
        )

    def _make_entry(self, parent, initial: str = "", **kwargs) -> ctk.CTkEntry:
        opts = dict(
            height=34,
            corner_radius=10,
            border_width=1,
            fg_color=THEME["input_bg"],
            border_color=THEME["input_border"],
            text_color=THEME["text"],
            placeholder_text_color=THEME["muted"],
            font=self._font(13),
        )
        opts.update(kwargs)
        entry = ctk.CTkEntry(parent, **opts)
        if initial != "":
            entry.insert(0, str(initial))
        return entry

    def _make_option(self, parent, values, command=None, **kwargs) -> ctk.CTkOptionMenu:
        opts = dict(
            values=values,
            command=command,
            height=34,
            corner_radius=10,
            fg_color=THEME["option_bg"],
            button_color=THEME["option_btn"],
            button_hover_color=THEME["option_hover"],
            dropdown_fg_color=THEME["card"],
            dropdown_hover_color=THEME["seg_hover"],
            dropdown_text_color=THEME["text"],
            text_color=THEME["text"],
            font=self._font(13),
            dropdown_font=self._font(12),
            anchor="w",
        )
        opts.update(kwargs)
        return ctk.CTkOptionMenu(parent, **opts)

    def _make_switch(self, parent, text: str, variable, command=None, bold: bool = False) -> ctk.CTkSwitch:
        return ctk.CTkSwitch(
            parent,
            text=text,
            variable=variable,
            command=command,
            font=self._font(12, "bold" if bold else "normal"),
            switch_width=38,
            switch_height=20,
            fg_color=THEME["switch_off"],
            progress_color=THEME["accent"],
            button_color="#FFFFFF",
            button_hover_color="#F2F2F7",
            text_color=THEME["text"],
        )

    def _make_secondary_btn(self, parent, text: str, command, **kwargs) -> ctk.CTkButton:
        opts = dict(
            text=text,
            command=command,
            height=32,
            corner_radius=10,
            font=self._font(12, "bold"),
            fg_color=THEME["secondary_btn"],
            hover_color=THEME["secondary_hover"],
            text_color=THEME["secondary_fg"],
        )
        opts.update(kwargs)
        return ctk.CTkButton(parent, **opts)

    # -------------------- États visuels dynamiques --------------------

    def _set_group_enabled(self, group_key: str, widgets: list, labels: list, enabled: bool, force: bool = False):
        if not force and self._group_states.get(group_key) == enabled:
            return
        self._group_states[group_key] = enabled
        state = "normal" if enabled else "disabled"
        entry_bg = THEME["input_bg"] if enabled else THEME["input_disabled_bg"]
        text_col = THEME["text"] if enabled else THEME["dim_text"]
        lbl_col = THEME["muted"] if enabled else THEME["dim_text"]
        for w in widgets:
            if isinstance(w, ctk.CTkOptionMenu):
                w.configure(
                    state=state,
                    text_color=text_col,
                    fg_color=THEME["option_bg"] if enabled else THEME["input_disabled_bg"],
                )
            else:
                w.configure(state=state, fg_color=entry_bg, text_color=text_col)
        for lbl in labels:
            lbl.configure(text_color=lbl_col)

    def _sync_dim_states(self):
        if self._tab_built["Spam / Macro"]:
            self._set_group_enabled("seq", self._seq_widgets, [], self.use_seq_var.get())
        if self._tab_built["Anti-AFK"]:
            self._set_group_enabled("mouse", self._mouse_widgets, self._mouse_labels, self.mouse_afk_var.get())
            self._set_group_enabled("move", self._move_widgets, self._move_labels, self.move_afk_var.get())
        if self._tab_built["Sécurité"]:
            self._set_group_enabled("guard_pause", self._guard_pause_widgets, [], self.pause_human_var.get())

        self._cached_pause_human = bool(self.pause_human_var.get())
        if not self._cached_pause_human:
            self.last_human_input_time = 0.0
            self.auto_paused = False
            self._refresh_pill_style()
        if self.is_mini and self.mini_win is not None:
            self._refresh_mini_chips()

    def _refresh_action_buttons(self, running: bool):
        if self._last_buttons_running != running:
            self._last_buttons_running = running
            if running:
                self.start_btn.configure(
                    state="disabled",
                    fg_color=THEME["btn_disabled_bg"],
                    text_color_disabled=THEME["btn_disabled_fg"],
                )
                self.stop_btn.configure(
                    state="normal",
                    fg_color=THEME["danger"],
                    hover_color=THEME["danger_hover"],
                    text_color="#FFFFFF",
                )
            else:
                self.start_btn.configure(
                    state="normal",
                    fg_color=THEME["accent"],
                    hover_color=THEME["accent_hover"],
                    text_color="#FFFFFF",
                )
                self.stop_btn.configure(
                    state="disabled",
                    fg_color=THEME["btn_disabled_bg"],
                    text_color_disabled=THEME["btn_disabled_fg"],
                )

        if self.mini_win is not None and self._last_mini_btn_running != running:
            self._last_mini_btn_running = running
            if running:
                self.mini_toggle_btn.configure(
                    text="Stop",
                    fg_color=THEME["danger"],
                    hover_color=THEME["danger_hover"],
                    text_color="#FFFFFF",
                )
            else:
                self.mini_toggle_btn.configure(
                    text="Start",
                    fg_color=THEME["accent"],
                    hover_color=THEME["accent_hover"],
                    text_color="#FFFFFF",
                )

    def _refresh_combo_summaries(self):
        if not self._tab_built["Combiné"]:
            return
        if self._tab_built["Spam / Macro"]:
            seq_raw = self.seq_entry.get().strip() or "e, space"
            key_raw = self.key_entry.get().strip() or "e"
            int_raw = self.interval_entry.get().strip() or "1.8"
        else:
            seq_raw = str(self._profile_data.get("sequence", "e, space"))
            key_raw = str(self._profile_data.get("target_key", "e"))
            int_raw = str(self._profile_data.get("spam_interval", "1.8"))

        if self.use_tempo_var.get():
            spam_desc = "Macro enregistrée · lecture en boucle"
        elif not self.use_simple_var.get() and not self.use_seq_var.get():
            spam_desc = "Aucun mode clavier actif"
        elif self.use_seq_var.get():
            spam_desc = f"Séquence [{seq_raw}]  ·  intervalle ~{int_raw} s"
        else:
            spam_desc = f"Touche {key_raw.upper()}  ·  intervalle ~{int_raw} s"
        self.combo_spam_desc.configure(text=spam_desc)

        if self._tab_built["Anti-AFK"]:
            mode_txt = self.mouse_mode_menu.get()
            amp_txt = self.mouse_amp_entry.get().strip() or "24"
            mint_txt = self.mouse_interval_entry.get().strip() or "8.0"
            tap_txt = self.tap_duration_entry.get().strip() or "0.08"
            mv_txt = self.move_interval_entry.get().strip() or "14.0"
            idle_txt = self.idle_chance_entry.get().strip() or "25"
        else:
            mode_txt = match_choice(self._profile_data.get("mouse_mode", ""), MOUSE_MODES, MOUSE_MODES[0])
            amp_txt = str(self._profile_data.get("mouse_amp", "24"))
            mint_txt = str(self._profile_data.get("mouse_interval", "8.0"))
            tap_txt = str(self._profile_data.get("tap_duration", "0.08"))
            mv_txt = str(self._profile_data.get("move_interval", "14.0"))
            idle_txt = str(self._profile_data.get("idle_chance", "25"))

        self.combo_mouse_desc.configure(text=f"{mode_txt}  ·  {amp_txt} px toutes les ~{mint_txt} s")
        self.combo_move_desc.configure(text=f"Appui {tap_txt} s  ·  pause ~{mv_txt} s  ·  pause longue {idle_txt} %")

    def _compute_mode_snapshot(self) -> tuple[str, list[tuple[str, bool]]]:
        tab = self.active_tab
        if tab == "Spam / Macro":
            if self._tab_built["Spam / Macro"]:
                int_raw = (self.interval_entry.get().strip() or "1.8").rstrip("s").strip() or "1.8"
                key_txt = self.key_entry.get().strip().upper() or "E"
            else:
                int_raw = str(self._profile_data.get("spam_interval", "1.8")).rstrip("s").strip() or "1.8"
                key_txt = str(self._profile_data.get("target_key", "e")).upper() or "E"
            if self.use_tempo_var.get():
                return ("Macro", [("Tempo enregistré", True)])
            if not self.use_simple_var.get() and not self.use_seq_var.get():
                return ("Spam", [("Aucun mode actif", False)])
            if self.use_seq_var.get():
                return ("Spam", [(f"Séquence · {int_raw}s", True)])
            return ("Spam", [(f"Touche {key_txt} · {int_raw}s", True)])

        if tab == "Anti-AFK":
            amp_txt = (
                (self.mouse_amp_entry.get().strip() or "24")
                if self._tab_built["Anti-AFK"]
                else str(self._profile_data.get("mouse_amp", "24"))
            )
            return (
                "Anti-AFK",
                [
                    (f"Souris · {amp_txt}px", bool(self.mouse_afk_var.get())),
                    ("AWSD", bool(self.move_afk_var.get())),
                ],
            )

        if self.use_tempo_var.get():
            k_lbl = "Macro"
        elif self.use_seq_var.get():
            k_lbl = "Seq"
        elif self._tab_built["Spam / Macro"]:
            k_lbl = self.key_entry.get().strip().upper() or "E"
        else:
            k_lbl = str(self._profile_data.get("target_key", "e")).upper() or "E"
        return (
            "Combiné",
            [
                (k_lbl, bool(self.combo_spam_var.get())),
                ("Souris", bool(self.combo_mouse_var.get())),
                ("AWSD", bool(self.combo_move_var.get())),
            ],
        )

    # -------------------- Construction différée des onglets --------------------

    def _ensure_tab_built(self, name: str):
        if self._tab_built.get(name):
            return
        frame = ctk.CTkFrame(self.tab_stack, fg_color=THEME["card"], corner_radius=0)
        frame.grid(row=0, column=0, sticky="nsew")
        self.tab_frames[name] = frame
        if name == "Spam / Macro":
            self._build_spam_tab(frame)
        elif name == "Anti-AFK":
            self._build_afk_tab(frame)
        elif name == "Combiné":
            self._build_combo_tab(frame)
        elif name == "Sécurité":
            self._build_guard_tab(frame)
        self._tab_built[name] = True
        if name in self._pending_tabs:
            self._pending_tabs.remove(name)
        if name != self.active_tab:
            self.tab_frames[self.active_tab].tkraise()

    def _ensure_all_tabs_built(self):
        for name in TAB_NAMES:
            if not self._tab_built[name]:
                self._ensure_tab_built(name)

    def _build_next_pending_tab(self):
        if self.closing or not self._pending_tabs:
            return
        nxt = self._pending_tabs.pop(0)
        self._ensure_tab_built(nxt)
        if self._pending_tabs:
            self.after(20, self._build_next_pending_tab)

    def _select_tab(self, name: str):
        if name == self.active_tab:
            return
        self._ensure_tab_built(name)
        old_btn = self.tab_buttons.get(self.active_tab)
        new_btn = self.tab_buttons[name]
        if old_btn is not None:
            old_btn.configure(
                fg_color=THEME["seg_bg"],
                hover_color=THEME["seg_hover"],
                text_color=THEME["seg_text"],
            )
        new_btn.configure(
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#FFFFFF",
        )
        self.active_tab = name
        if name == "Combiné":
            self._refresh_combo_summaries()
        if self.is_mini and self.mini_win is not None and not self.running:
            self._refresh_mini_chips()
        self.tab_frames[name].tkraise()

    # -------------------- Construction UI principale --------------------

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.grid(row=0, column=0, padx=22, pady=(16, 10), sticky="ew")
        self.header.grid_columnconfigure(0, weight=1)

        title_box = ctk.CTkFrame(self.header, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w")

        logo_dot = ctk.CTkFrame(
            title_box, width=26, height=26, corner_radius=8, fg_color=THEME["accent"]
        )
        logo_dot.pack(side="left", padx=(0, 8))
        logo_dot.pack_propagate(False)
        ctk.CTkLabel(
            logo_dot, text="K", font=self._font(14, "bold"), text_color="#FFFFFF"
        ).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            title_box, text="KeyPulse", font=self._font(21, "bold"), text_color=THEME["text"]
        ).pack(side="left")

        self.theme_switch = self._make_switch(
            self.header, "Sombre", self.dark_mode_var, command=self._toggle_theme_mode
        )
        self.theme_switch.grid(row=0, column=1, padx=(0, 10))

        self.topmost_switch = self._make_switch(
            self.header, "Épingler", self.topmost_var, command=self._toggle_topmost
        )
        self.topmost_switch.grid(row=0, column=2, padx=(0, 10))

        self.mini_btn = ctk.CTkButton(
            self.header,
            text="↙ Mini",
            width=72,
            height=28,
            corner_radius=999,
            font=self._font(11, "bold"),
            fg_color=THEME["accent_soft"],
            hover_color=THEME["seg_hover"],
            text_color=THEME["accent"],
            command=self.enter_mini_mode,
        )
        self.mini_btn.grid(row=0, column=3, padx=(0, 10))

        self.pill = ctk.CTkFrame(
            self.header,
            corner_radius=999,
            border_width=1,
            fg_color=THEME["idle_bg"],
            border_color=THEME["border"],
        )
        self.pill.grid(row=0, column=4, sticky="e")
        self.dot_lbl = ctk.CTkLabel(
            self.pill, text="●", font=self._font(9), text_color=THEME["muted"]
        )
        self.dot_lbl.pack(side="left", padx=(11, 5), pady=5)
        self.badge_lbl = ctk.CTkLabel(
            self.pill, text="Arrêté", font=self._font(12, "bold"), text_color=THEME["idle_fg"]
        )
        self.badge_lbl.pack(side="left", padx=(0, 11), pady=5)

        self.prof_bar = self._make_card(self, corner_radius=14)
        self.prof_bar.grid(row=1, column=0, padx=22, pady=(0, 10), sticky="ew")
        self.prof_bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self.prof_bar, text="Profil", font=self._font(12, "bold"), text_color=THEME["muted"]
        ).grid(row=0, column=0, padx=(16, 10), pady=10)

        self.profile_menu = self._make_option(
            self.prof_bar,
            values=list(self.profiles.keys()),
            command=self._apply_profile_to_ui,
            height=32,
        )
        self.profile_menu.set(self._current_profile_name)
        self.profile_menu.grid(row=0, column=1, padx=(0, 8), pady=10, sticky="ew")

        self.save_btn = ctk.CTkButton(
            self.prof_bar,
            text="Enregistrer",
            width=96,
            height=32,
            corner_radius=10,
            font=self._font(12, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#FFFFFF",
            command=self.save_current_profile,
        )
        self.save_btn.grid(row=0, column=2, padx=(0, 6), pady=10)

        self.reset_btn = self._make_secondary_btn(
            self.prof_bar, text="Reset", command=self.reset_profile, width=68
        )
        self.reset_btn.grid(row=0, column=3, padx=(0, 12), pady=10)

        self.tabs_card = self._make_card(self)
        self.tabs_card.grid(row=2, column=0, padx=22, pady=0, sticky="nsew")
        self.tabs_card.grid_columnconfigure(0, weight=1)
        self.tabs_card.grid_rowconfigure(1, weight=1)

        self.seg_bar = ctk.CTkFrame(self.tabs_card, fg_color=THEME["seg_bg"], corner_radius=11)
        self.seg_bar.grid(row=0, column=0, padx=14, pady=(12, 6), sticky="ew")

        for i, name in enumerate(TAB_NAMES):
            self.seg_bar.grid_columnconfigure(i, weight=1)
            is_selected = name == self.active_tab
            btn = ctk.CTkButton(
                self.seg_bar,
                text=name,
                height=34,
                corner_radius=8,
                font=self._font(12, "bold"),
                fg_color=THEME["accent"] if is_selected else THEME["seg_bg"],
                hover_color=THEME["accent_hover"] if is_selected else THEME["seg_hover"],
                text_color="#FFFFFF" if is_selected else THEME["seg_text"],
                command=lambda n=name: self._select_tab(n),
            )
            btn.grid(row=0, column=i, padx=3, pady=3, sticky="ew")
            self.tab_buttons[name] = btn

        self.tab_stack = ctk.CTkFrame(self.tabs_card, fg_color=THEME["card"], corner_radius=0)
        self.tab_stack.grid(row=1, column=0, padx=14, pady=(0, 14), sticky="nsew")
        self.tab_stack.grid_columnconfigure(0, weight=1)
        self.tab_stack.grid_rowconfigure(0, weight=1)

        self._ensure_tab_built(self.active_tab)
        self.tab_frames[self.active_tab].tkraise()

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=4, column=0, padx=22, pady=(12, 10), sticky="ew")
        actions.grid_columnconfigure((0, 1), weight=1)

        self.start_btn = ctk.CTkButton(
            actions,
            text="Démarrer",
            height=46,
            corner_radius=12,
            font=self._font(14, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#FFFFFF",
            command=self.start,
        )
        self.start_btn.grid(row=0, column=0, padx=(0, 6), sticky="ew")

        self.stop_btn = ctk.CTkButton(
            actions,
            text="Arrêter",
            height=46,
            corner_radius=12,
            font=self._font(14, "bold"),
            fg_color=THEME["btn_disabled_bg"],
            hover_color=THEME["danger_hover"],
            text_color="#FFFFFF",
            text_color_disabled=THEME["btn_disabled_fg"],
            state="disabled",
            command=self.stop,
        )
        self.stop_btn.grid(row=0, column=1, padx=(6, 0), sticky="ew")

        stats_row = ctk.CTkFrame(self, fg_color="transparent")
        stats_row.grid(row=5, column=0, padx=22, pady=(0, 4), sticky="ew")
        stats_row.grid_columnconfigure((0, 1, 2), weight=1)

        self.time_lbl = self._make_kpi_tile(stats_row, 0, "DURÉE", "00:00", padx=(0, 5))
        self.keys_lbl = self._make_kpi_tile(stats_row, 1, "TOUCHES", "0", padx=5)
        self.mouse_lbl = self._make_kpi_tile(stats_row, 2, "SOURIS", "0", padx=(5, 0))

        self.status_label = ctk.CTkLabel(
            self, text="Prêt", font=self._font(12), text_color=THEME["muted"]
        )
        self.status_label.grid(row=6, column=0, padx=24, pady=(2, 12), sticky="w")
        self._make_secondary_btn(self, "Outils", self._open_tools, width=80).grid(row=6, column=0, padx=22, pady=(2, 12), sticky="e")

    @staticmethod
    def _load_tempo(raw):
        if not isinstance(raw, list):
            return []
        return [dict(e) for e in raw[:2000] if isinstance(e, dict)
                and isinstance(e.get("vk"), int) and 1 <= e["vk"] <= 254
                and isinstance(e.get("dt"), (int, float)) and 0 <= e["dt"] <= 3600
                and isinstance(e.get("down"), bool)]

    def _tempo_refresh(self):
        if not hasattr(self, "tempo_label"):
            return
        count = sum(e["down"] for e in self.tempo)
        self.tempo_label.configure(text=f"{count} appuis · {sum(e['dt'] for e in self.tempo):.2f} s")
        self.tempo_record.configure(text="Terminer" if self._tempo_recording else "Enregistrer")

    def _tempo_toggle(self):
        if self.running or self.stopping:
            return
        if not self._tempo_recording:
            self.tempo = []
            self._tempo_down.clear()
            self._tempo_last = None
            self._tempo_recording = True
            self.tempo_pad.focus_set()
        else:
            for vk in list(self._tempo_down):
                self.tempo.append({"vk": vk, "dt": 0.0, "down": False})
            self._tempo_down.clear()
            self._tempo_recording = False
            self.profiles[self._current_profile_name]["tempo"] = list(self.tempo)
            self._save_profiles_file()
        self._tempo_refresh()

    def _tempo_key(self, event, down):
        if not self._tempo_recording:
            return "break"
        vk = int(event.keycode)
        if not 1 <= vk <= 254:
            return "break"
        if down == (vk in self._tempo_down):
            return "break"
        if len(self.tempo) >= 1900:
            self._tempo_toggle()
            return "break"
        now = time.monotonic()
        self.tempo.append({"vk": vk, "dt": 0.0 if self._tempo_last is None else now-self._tempo_last, "down": down})
        self._tempo_last = now
        if down:
            self._tempo_down.add(vk)
        else:
            self._tempo_down.discard(vk)
        self._tempo_refresh()
        return "break"

    def _tempo_loop(self, sid):
        held = set()
        def release_all():
            for k in list(held):
                try:
                    self.keyboard.release(k)
                finally:
                    held.discard(k)
        try:
            while not self.stop_event.is_set() and sid == self.session_id:
                interrupted = False
                for e in self._tempo_run:
                    deadline = time.monotonic() + e["dt"]
                    while True:
                        if self.stop_event.is_set() or sid != self.session_id:
                            return
                        if self._is_auto_paused() or not self._window_ok():
                            release_all()
                            interrupted = True
                            break
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            break
                        if self.stop_event.wait(min(0.025, remaining)):
                            return
                    if interrupted:
                        break
                    k = KeyCode.from_vk(e["vk"])
                    if e["down"]:
                        self._last_bot_key = k
                        self._suppress_key_until = time.monotonic() + 0.15
                        self.keyboard.press(k)
                        held.add(k)
                        self.key_press_count += 1
                    else:
                        self.keyboard.release(k)
                        held.discard(k)
                release_all()
                while self._is_auto_paused() or not self._window_ok():
                    if sid != self.session_id or self.stop_event.wait(0.05):
                        return
                if self.stop_event.wait(0.1):
                    return
        finally:
            release_all()

    def _open_tools(self):
        from tkinter import simpledialog, filedialog, messagebox
        if getattr(self, "_tools_window", None) is not None and self._tools_window.winfo_exists():
            self._tools_window.deiconify()
            self._tools_window.lift()
            return
        win = self._tools_window = ctk.CTkToplevel(self)
        win.title("KeyPulse — Outils et préférences")
        win.geometry("460x850")
        win.protocol("WM_DELETE_WINDOW", win.withdraw)
        win.transient(self)
        def button(text, command):
            self._make_secondary_btn(win, text, command).pack(fill="x", padx=20, pady=5)
        def new_profile():
            name = simpledialog.askstring("Profil", "Nom du nouveau profil :", parent=win)
            if not name or not name.strip():
                return
            name = name.strip()
            if name in self.profiles:
                messagebox.showerror("Profil", "Ce nom existe déjà.", parent=win)
                return
            self.profiles[name] = self._collect_ui_profile()
            self.profile_menu.configure(values=list(self.profiles))
            self._apply_profile_to_ui(name)
            self._save_profiles_file()
        def rename_profile():
            old = self._current_profile_name
            name = simpledialog.askstring("Profil", "Nouveau nom :", parent=win)
            if not name or not name.strip() or name.strip() in self.profiles:
                return
            name = name.strip()
            self.profiles[name] = self._collect_ui_profile()
            del self.profiles[old]
            self.profile_menu.configure(values=list(self.profiles))
            self._apply_profile_to_ui(name)
            self._save_profiles_file()
        def delete_profile():
            name = self._current_profile_name
            if len(self.profiles) <= 1:
                return
            if messagebox.askyesno("Profil", f"Supprimer {name} ?", parent=win):
                del self.profiles[name]
                self.profile_menu.configure(values=list(self.profiles))
                self._apply_profile_to_ui(next(iter(self.profiles)))
                self._save_profiles_file()
        def export_profiles():
            path = filedialog.asksaveasfilename(parent=win, defaultextension=".json", filetypes=[("JSON", "*.json")])
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(self.profiles, f, ensure_ascii=False, indent=2)
        ctk.CTkLabel(win, text="Gestion des profils", font=self._font(18, "bold")).pack(pady=12)
        button("Créer / dupliquer le profil actuel", new_profile)
        button("Renommer le profil", rename_profile)
        button("Supprimer le profil", delete_profile)
        button("Exporter les profils JSON", export_profiles)
        button("Ouvrir le journal technique", lambda: open_path(LOG_FILE))
        ctk.CTkLabel(win, text="Préférences", font=self._font(18, "bold")).pack(pady=12)
        button("Basculer clair / sombre", lambda: (self.dark_mode_var.set(not self.dark_mode_var.get()), self._toggle_theme_mode()))
        shortcut = self._make_subcard(win)
        shortcut.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(shortcut, text="Raccourci global du mode Mini", font=self._font(13, "bold")).pack(pady=(8, 3))
        ctk.CTkLabel(shortcut, text="Touche de basculement Mini / Normal").pack(anchor="w", padx=12)
        key = self._make_option(shortcut, MINI_HOTKEY_CHOICES)
        key.set(match_choice(self.mini_hotkey_name, MINI_HOTKEY_CHOICES, "F7"))
        key.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(shortcut, text="Démarrer / Arrêter le script").pack(anchor="w", padx=12)
        start_key = self._make_option(shortcut, HOTKEY_CHOICES)
        start_key.set(match_choice(self.hotkey_name, HOTKEY_CHOICES, "F6"))
        start_key.pack(fill="x", padx=12, pady=3)
        def save_shortcut():
            if key.get().lower() == start_key.get().lower():
                _show_warning("Raccourci", "Déjà utilisé pour Start / Stop.")
                return
            self.hotkey_mod = "aucun"
            self.hotkey_name = start_key.get().lower()
            self.hotkey_key = self._parse_key(self.hotkey_name) if _PYNPUT_LOADED else None
            self.settings["start_key"] = self.hotkey_name
            self.mini_hotkey_mod = "aucun"
            self._on_mini_hotkey_changed(key.get())
            saved.configure(text="Enregistré")
        saved = self._make_secondary_btn(shortcut, "Enregistrer le raccourci", save_shortcut)
        saved.pack(fill="x", padx=12, pady=(3, 8))
        button("Réinitialiser la position Mini", self._reset_mini_position)
        button("Historique des sessions", self._show_history)
        button("Fermer", win.withdraw)

    def _save_settings(self):
        self.settings.update(mini_key=self.mini_hotkey_name, mini_mod=self.mini_hotkey_mod, mini_pos=self._mini_pos)
        try:
            with open(SETTINGS_FILE + ".tmp", "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
            os.replace(SETTINGS_FILE + ".tmp", SETTINGS_FILE)
        except OSError:
            logging.exception("Sauvegarde préférences")

    def _reset_mini_position(self):
        self._mini_pos = None
        self._save_settings()
        if self.mini_win is not None and self.is_mini:
            self.mini_win.geometry(f"+{max(20, self.winfo_screenwidth() - self.mini_win.winfo_width() - 28)}+28")

    def _show_history(self):
        old = getattr(self, "_history_window", None)
        if old is not None and old.winfo_exists():
            old.deiconify()
            old.lift()
            return
        win = self._history_window = ctk.CTkToplevel(self)
        win.protocol("WM_DELETE_WINDOW", win.withdraw)
        win.title("Historique des sessions")
        win.geometry("550x400")
        box = ctk.CTkTextbox(win)
        box.pack(fill="both", expand=True, padx=15, pady=15)
        path = os.path.join(BASE_DIR, "keypulse_history.jsonl")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                from collections import deque
                for line in deque(f, maxlen=100):
                    try:
                        r = json.loads(line)
                        box.insert("end", f"{r['date']} | {r['seconds']} s | {r['keys']} touches | {r['mouse']} souris\n")
                    except (ValueError, KeyError):
                        continue
        else:
            box.insert("end", "Aucune session enregistrée.")
        box.configure(state="disabled")

    def _make_kpi_tile(self, parent, col: int, title: str, initial: str, padx) -> ctk.CTkLabel:
        tile = self._make_card(parent, corner_radius=12)
        tile.grid(row=0, column=col, padx=padx, sticky="ew")
        ctk.CTkLabel(
            tile, text=title, font=self._font(10, "bold"), text_color=THEME["muted"]
        ).pack(anchor="w", padx=14, pady=(8, 0))
        val_lbl = ctk.CTkLabel(
            tile, text=initial, font=self._font(16, "bold"), text_color=THEME["text"]
        )
        val_lbl.pack(anchor="w", padx=14, pady=(0, 8))
        return val_lbl

    # -------------------- Onglet 1 : Spam / Macro --------------------

    def _select_spam_mode(self, selected):
        if selected.get():
            for var in (self.use_simple_var, self.use_seq_var, self.use_tempo_var):
                if var is not selected:
                    var.set(False)
        self._sync_dim_states()
        self._refresh_idle_ui()

    def _build_spam_tab(self, parent):
        p = self._profile_data
        parent.grid_columnconfigure(0, weight=1)

        key_card = self._make_subcard(parent)
        key_card.grid(row=0, column=0, pady=(4, 8), sticky="ew")
        key_card.grid_columnconfigure((0, 1), weight=1)

        self._make_switch(key_card, "Touche à spammer", self.use_simple_var, command=lambda: self._select_spam_mode(self.use_simple_var), bold=True).grid(row=0, column=0, padx=14, pady=(12, 4), sticky="w")
        ctk.CTkLabel(
            key_card, text="Preset touche spéciale", font=self._font(12, "bold"), text_color=THEME["text"]
        ).grid(row=0, column=1, padx=14, pady=(12, 4), sticky="w")

        self.key_entry = self._make_entry(key_card, initial=p.get("target_key", "e"), height=36)
        self.key_entry.grid(row=1, column=0, padx=(14, 6), pady=(0, 8), sticky="ew")

        self.preset_menu = self._make_option(
            key_card,
            values=PRESET_KEY_CHOICES,
            command=self._on_preset_selected,
            height=36,
        )
        self.preset_menu.set("Space")
        self.preset_menu.grid(row=1, column=1, padx=(6, 14), pady=(0, 8), sticky="ew")

        chips_row = ctk.CTkFrame(key_card, fg_color="transparent")
        chips_row.grid(row=2, column=0, columnspan=2, padx=14, pady=(0, 12), sticky="ew")
        for i, (label, raw) in enumerate(QUICK_KEY_CHIPS):
            chips_row.grid_columnconfigure(i, weight=1)
            ctk.CTkButton(
                chips_row,
                text=label,
                height=26,
                corner_radius=8,
                font=self._font(11, "bold"),
                fg_color=THEME["accent_soft"],
                hover_color=THEME["seg_hover"],
                text_color=THEME["accent"],
                command=lambda r=raw: self._set_entry(self.key_entry, r),
            ).grid(
                row=0,
                column=i,
                padx=(0 if i == 0 else 3, 0 if i == len(QUICK_KEY_CHIPS) - 1 else 3),
                sticky="ew",
            )

        timing_card = self._make_subcard(parent)
        timing_card.grid(row=1, column=0, pady=(0, 8), sticky="ew")
        timing_card.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            timing_card, text="Intervalle moyen (s)", font=self._font(12, "bold"), text_color=THEME["text"]
        ).grid(row=0, column=0, padx=14, pady=(12, 4), sticky="w")
        ctk.CTkLabel(
            timing_card, text="Délai avant départ (s)", font=self._font(12, "bold"), text_color=THEME["text"]
        ).grid(row=0, column=1, padx=14, pady=(12, 4), sticky="w")

        self.interval_entry = self._make_entry(timing_card, initial=p.get("spam_interval", "1.8"), height=36)
        self.interval_entry.grid(row=1, column=0, padx=(14, 6), pady=(0, 12), sticky="ew")

        self.delay_entry = self._make_entry(timing_card, initial=p.get("delay", "2"), height=36)
        self.delay_entry.grid(row=1, column=1, padx=(6, 14), pady=(0, 12), sticky="ew")

        seq_card = self._make_subcard(parent)
        seq_card.grid(row=2, column=0, pady=(0, 4), sticky="ew")
        seq_card.grid_columnconfigure(0, weight=1)

        seq_head = ctk.CTkFrame(seq_card, fg_color="transparent")
        seq_head.grid(row=0, column=0, padx=14, pady=(12, 6), sticky="ew")
        seq_head.grid_columnconfigure(0, weight=1)

        self._make_switch(
            seq_head,
            "Séquence / macro",
            self.use_seq_var,
            command=lambda: self._select_spam_mode(self.use_seq_var),
            bold=True,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            seq_head, text="séparées par virgules", font=self._font(11), text_color=THEME["muted"]
        ).grid(row=0, column=1, sticky="e")

        self.seq_entry = self._make_entry(
            seq_card, initial=p.get("sequence", "e, space"), height=36, placeholder_text="ex: e, space, f"
        )
        self.seq_entry.grid(row=1, column=0, padx=14, pady=(0, 12), sticky="ew")
        self._seq_widgets = [self.seq_entry]
        self._set_group_enabled("seq", self._seq_widgets, [], self.use_seq_var.get(), force=True)

        tempo_card = self._make_subcard(parent)
        tempo_card.grid(row=3, column=0, pady=(4, 8), sticky="ew")
        tempo_card.grid_columnconfigure((0, 1), weight=1)
        self.tempo_label = ctk.CTkLabel(tempo_card, text="")
        self._make_switch(tempo_card, "Macro enregistrée", self.use_tempo_var, command=lambda: self._select_spam_mode(self.use_tempo_var), bold=True).grid(row=0, column=0, padx=14, pady=(10, 5), sticky="w")
        self.tempo_label.grid(row=0, column=1, padx=14, pady=(10, 5), sticky="e")
        self.tempo_pad = ctk.CTkEntry(tempo_card, placeholder_text="Zone de capture clavier — cliquez sur Enregistrer")
        self.tempo_pad.grid(row=1, column=0, columnspan=2, padx=14, pady=(0, 6), sticky="ew")
        self.tempo_pad.bind("<KeyPress>", lambda e: self._tempo_key(e, True))
        self.tempo_pad.bind("<KeyRelease>", lambda e: self._tempo_key(e, False))
        self.tempo_record = self._make_secondary_btn(tempo_card, "Enregistrer", self._tempo_toggle)
        self.tempo_record.grid(row=2, column=0, columnspan=2, padx=14, pady=(0, 10), sticky="ew")
        self._tempo_refresh()

    # -------------------- Onglet 2 : Anti-AFK --------------------

    def _build_afk_tab(self, parent):
        p = self._profile_data
        parent.grid_columnconfigure(0, weight=1)

        mouse_card = self._make_subcard(parent)
        mouse_card.grid(row=0, column=0, pady=(4, 10), sticky="ew")
        mouse_card.grid_columnconfigure((0, 1), weight=1)
        mouse_card.grid_columnconfigure(2, weight=2)

        m_head = ctk.CTkFrame(mouse_card, fg_color="transparent")
        m_head.grid(row=0, column=0, columnspan=3, padx=14, pady=(12, 8), sticky="ew")
        m_head.grid_columnconfigure(0, weight=1)

        self._make_switch(
            m_head,
            "Souris / viseur (glissement fluide)",
            self.mouse_afk_var,
            command=self._sync_dim_states,
            bold=True,
        ).grid(row=0, column=0, sticky="w")

        m_lbl_amp = ctk.CTkLabel(mouse_card, text="Amplitude (px)", font=self._font(11), text_color=THEME["muted"])
        m_lbl_int = ctk.CTkLabel(mouse_card, text="Intervalle (s)", font=self._font(11), text_color=THEME["muted"])
        m_lbl_mode = ctk.CTkLabel(mouse_card, text="Mode souris", font=self._font(11), text_color=THEME["muted"])
        m_lbl_amp.grid(row=1, column=0, padx=14, sticky="w")
        m_lbl_int.grid(row=1, column=1, padx=6, sticky="w")
        m_lbl_mode.grid(row=1, column=2, padx=6, sticky="w")

        self.mouse_amp_entry = self._make_entry(mouse_card, initial=p.get("mouse_amp", "24"))
        self.mouse_amp_entry.grid(row=2, column=0, padx=(14, 5), pady=(2, 8), sticky="ew")
        self.mouse_interval_entry = self._make_entry(mouse_card, initial=p.get("mouse_interval", "8.0"))
        self.mouse_interval_entry.grid(row=2, column=1, padx=5, pady=(2, 8), sticky="ew")
        self.mouse_mode_menu = self._make_option(
            mouse_card,
            values=MOUSE_MODES,
            command=self._on_mouse_mode_changed,
            font=self._font(12),
        )
        self.mouse_mode_menu.set(match_choice(p.get("mouse_mode", ""), MOUSE_MODES, MOUSE_MODES[0]))
        self.mouse_mode_menu.grid(row=2, column=2, padx=(5, 14), pady=(2, 8), sticky="ew")

        m_lbl_glide = ctk.CTkLabel(mouse_card, text="Glissement (s)", font=self._font(11), text_color=THEME["muted"])
        m_lbl_ret = ctk.CTkLabel(mouse_card, text="Retour centre (s)", font=self._font(11), text_color=THEME["muted"])
        m_lbl_jit = ctk.CTkLabel(mouse_card, text="Jitter (%)", font=self._font(11), text_color=THEME["muted"])
        m_lbl_glide.grid(row=3, column=0, padx=14, sticky="w")
        m_lbl_ret.grid(row=3, column=1, padx=6, sticky="w")
        m_lbl_jit.grid(row=3, column=2, padx=6, sticky="w")

        self.glide_duration_entry = self._make_entry(mouse_card, initial=p.get("glide_duration", "0.55"))
        self.glide_duration_entry.grid(row=4, column=0, padx=(14, 5), pady=(2, 12), sticky="ew")
        self.return_delay_entry = self._make_entry(mouse_card, initial=p.get("return_delay", "0.85"))
        self.return_delay_entry.grid(row=4, column=1, padx=5, pady=(2, 12), sticky="ew")
        self.jitter_entry = self._make_entry(mouse_card, initial=p.get("jitter", "40"))
        self.jitter_entry.grid(row=4, column=2, padx=(5, 14), pady=(2, 12), sticky="ew")

        self._mouse_widgets = [
            self.mouse_amp_entry,
            self.mouse_interval_entry,
            self.mouse_mode_menu,
            self.glide_duration_entry,
            self.return_delay_entry,
            self.jitter_entry,
        ]
        self._mouse_labels = [m_lbl_amp, m_lbl_int, m_lbl_mode, m_lbl_glide, m_lbl_ret, m_lbl_jit]
        self._set_group_enabled("mouse", self._mouse_widgets, self._mouse_labels, self.mouse_afk_var.get(), force=True)

        move_card = self._make_subcard(parent)
        move_card.grid(row=1, column=0, pady=(0, 4), sticky="ew")
        move_card.grid_columnconfigure((0, 1, 2), weight=1)

        mv_head = ctk.CTkFrame(move_card, fg_color="transparent")
        mv_head.grid(row=0, column=0, columnspan=3, padx=14, pady=(12, 8), sticky="ew")
        mv_head.grid_columnconfigure(0, weight=1)

        self._make_switch(
            mv_head,
            "Micro-déplacement AWSD (sur place)",
            self.move_afk_var,
            command=self._sync_dim_states,
            bold=True,
        ).grid(row=0, column=0, sticky="w")

        mv_lbl_tap = ctk.CTkLabel(move_card, text="Durée appui (s)", font=self._font(11), text_color=THEME["muted"])
        mv_lbl_int = ctk.CTkLabel(move_card, text="Pause moyenne (s)", font=self._font(11), text_color=THEME["muted"])
        mv_lbl_idle = ctk.CTkLabel(move_card, text="Pause longue (%)", font=self._font(11), text_color=THEME["muted"])
        mv_lbl_tap.grid(row=1, column=0, padx=14, sticky="w")
        mv_lbl_int.grid(row=1, column=1, padx=6, sticky="w")
        mv_lbl_idle.grid(row=1, column=2, padx=6, sticky="w")

        self.tap_duration_entry = self._make_entry(move_card, initial=p.get("tap_duration", "0.08"))
        self.tap_duration_entry.grid(row=2, column=0, padx=(14, 5), pady=(2, 12), sticky="ew")
        self.move_interval_entry = self._make_entry(move_card, initial=p.get("move_interval", "14.0"))
        self.move_interval_entry.grid(row=2, column=1, padx=5, pady=(2, 12), sticky="ew")
        self.idle_chance_entry = self._make_entry(move_card, initial=p.get("idle_chance", "25"))
        self.idle_chance_entry.grid(row=2, column=2, padx=(5, 14), pady=(2, 12), sticky="ew")

        self._move_widgets = [self.tap_duration_entry, self.move_interval_entry, self.idle_chance_entry]
        self._move_labels = [mv_lbl_tap, mv_lbl_int, mv_lbl_idle]
        self._set_group_enabled("move", self._move_widgets, self._move_labels, self.move_afk_var.get(), force=True)

    # -------------------- Onglet 3 : Combiné --------------------

    def _build_combo_tab(self, parent):
        parent.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            parent,
            text="Exécute plusieurs modules en parallèle avec les réglages des onglets précédents.",
            font=self._font(12),
            text_color=THEME["muted"],
            anchor="w",
        ).grid(row=0, column=0, padx=2, pady=(4, 10), sticky="ew")

        self.combo_spam_desc = self._make_combo_tile(
            parent, 1, "Spam / Macro", "", self.combo_spam_var
        )
        self.combo_mouse_desc = self._make_combo_tile(
            parent, 2, "Souris / Viseur AFK", "", self.combo_mouse_var
        )
        self.combo_move_desc = self._make_combo_tile(
            parent, 3, "AWSD sur place", "", self.combo_move_var
        )
        self._tab_built["Combiné"] = True
        self._refresh_combo_summaries()

    def _make_combo_tile(self, parent, row: int, title: str, desc: str, var) -> ctk.CTkLabel:
        tile = self._make_subcard(parent)
        tile.grid(row=row, column=0, pady=(0, 10), sticky="ew")
        tile.grid_columnconfigure(0, weight=1)

        text_box = ctk.CTkFrame(tile, fg_color="transparent")
        text_box.grid(row=0, column=0, padx=16, pady=14, sticky="w")

        ctk.CTkLabel(
            text_box, text=title, font=self._font(13, "bold"), text_color=THEME["text"]
        ).pack(anchor="w")
        desc_lbl = ctk.CTkLabel(
            text_box, text=desc, font=self._font(11), text_color=THEME["muted"]
        )
        desc_lbl.pack(anchor="w", pady=(2, 0))

        self._make_switch(tile, "", var, command=self._on_combo_toggled).grid(
            row=0, column=1, padx=(0, 10), pady=14, sticky="e"
        )
        return desc_lbl

    def _on_combo_toggled(self):
        if self.is_mini and self.mini_win is not None and not self.running:
            self._refresh_mini_chips()

    # -------------------- Onglet 4 : Sécurité (marges resserrées pour éviter tout débordement) --------------------

    def _build_guard_tab(self, parent):
        p = self._profile_data
        parent.grid_columnconfigure(0, weight=1)

        timer_card = self._make_subcard(parent)
        timer_card.grid(row=0, column=0, pady=(0, 5), sticky="ew")
        timer_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            timer_card,
            text="Minuteur d'arrêt automatique",
            font=self._font(12, "bold"),
            text_color=THEME["text"],
        ).grid(row=0, column=0, padx=14, pady=(7, 0), sticky="w")
        ctk.CTkLabel(
            timer_card,
            text="Durée en minutes (0 = infini)",
            font=self._font(11),
            text_color=THEME["muted"],
        ).grid(row=1, column=0, padx=14, pady=(0, 7), sticky="w")

        self.duration_entry = self._make_entry(
            timer_card, initial=p.get("duration_minutes", "0"), height=30, width=92, justify="center"
        )
        self.duration_entry.grid(row=0, column=1, rowspan=2, padx=14, pady=7, sticky="e")

        pause_card = self._make_subcard(parent)
        pause_card.grid(row=1, column=0, pady=(0, 5), sticky="ew")
        pause_card.grid_columnconfigure(0, weight=1)

        self._make_switch(
            pause_card,
            "Pause auto si activité humaine",
            self.pause_human_var,
            command=self._sync_dim_states,
            bold=True,
        ).grid(row=0, column=0, padx=14, pady=8, sticky="w")

        dur_box = ctk.CTkFrame(pause_card, fg_color="transparent")
        dur_box.grid(row=0, column=1, padx=14, pady=6, sticky="e")
        ctk.CTkLabel(
            dur_box, text="Reprise (s)", font=self._font(11), text_color=THEME["muted"]
        ).pack(side="left", padx=(0, 8))
        self.human_pause_entry = self._make_entry(
            dur_box, initial=p.get("human_pause_sec", "3"), height=30, width=68, justify="center"
        )
        self.human_pause_entry.pack(side="left")
        self.human_pause_entry.bind("<KeyRelease>", self._on_human_pause_edited)
        self._guard_pause_widgets = [self.human_pause_entry]
        self._set_group_enabled("guard_pause", self._guard_pause_widgets, [], self.pause_human_var.get(), force=True)

        mini_card = self._make_subcard(parent)
        mini_card.grid(row=2, column=0, pady=(0, 5), sticky="ew")
        mini_card.grid_columnconfigure(0, weight=1)

        mini_head = ctk.CTkFrame(mini_card, fg_color="transparent")
        mini_head.grid(row=0, column=0, columnspan=2, padx=14, pady=(7, 3), sticky="ew")
        mini_head.grid_columnconfigure(0, weight=1)

        self._make_switch(
            mini_head,
            "Auto-Mini au démarrage",
            self.auto_mini_var,
            bold=True,
        ).grid(row=0, column=0, sticky="w")

        op_row = ctk.CTkFrame(mini_card, fg_color="transparent")
        op_row.grid(row=1, column=0, columnspan=2, padx=14, pady=(2, 7), sticky="ew")
        op_row.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            op_row, text="Opacité Mini", font=self._font(11), text_color=THEME["muted"]
        ).grid(row=0, column=0, padx=(0, 10), sticky="w")

        self.mini_opacity_slider = ctk.CTkSlider(
            op_row,
            from_=0.55,
            to=1.0,
            number_of_steps=9,
            variable=self.mini_opacity_var,
            command=self._on_mini_opacity_changed,
            progress_color=THEME["accent"],
            button_color=THEME["accent"],
            button_hover_color=THEME["accent_hover"],
            fg_color=THEME["switch_off"],
        )
        self.mini_opacity_slider.grid(row=0, column=1, sticky="ew")

        self.mini_opacity_lbl = ctk.CTkLabel(
            op_row,
            text=f"{int(round(self._applied_mini_opacity * 100))} %",
            width=42,
            font=self._font(11, "bold"),
            text_color=THEME["text"],
            anchor="e",
        )
        self.mini_opacity_lbl.grid(row=0, column=2, padx=(8, 0), sticky="e")

        win_card = self._make_subcard(parent)
        win_card.grid(row=3, column=0, pady=(0, 5), sticky="ew")
        win_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            win_card,
            text="Fenêtre active requise (Windows)",
            font=self._font(12, "bold"),
            text_color=THEME["text"],
        ).grid(row=0, column=0, padx=14, pady=(7, 3), sticky="w")

        self.win_filter_entry = self._make_entry(
            win_card,
            initial=p.get("window_filter", ""),
            height=30,
            placeholder_text="ex: Valorant, Minecraft (vide = toutes)",
        )
        self.win_filter_entry.grid(row=1, column=0, padx=14, pady=(0, 7), sticky="ew")
        self.win_filter_entry.bind(
            "<KeyRelease>",
            lambda _e: setattr(self, "_cached_win_filter", self.win_filter_entry.get().strip().lower()),
        )

        log_card = self._make_subcard(parent)
        log_card.grid(row=4, column=0, pady=(0, 2), sticky="ew")
        log_card.grid_columnconfigure(0, weight=1)

        log_text = ctk.CTkFrame(log_card, fg_color="transparent")
        log_text.grid(row=0, column=0, padx=14, pady=7, sticky="w")
        ctk.CTkLabel(
            log_text, text="Journal d'activité", font=self._font(12, "bold"), text_color=THEME["text"]
        ).pack(anchor="w")
        ctk.CTkLabel(
            log_text, text=os.path.basename(LOG_FILE), font=self._font(11), text_color=THEME["muted"]
        ).pack(anchor="w")

        btn_box = ctk.CTkFrame(log_card, fg_color="transparent")
        btn_box.grid(row=0, column=1, padx=14, pady=7, sticky="e")
        self._make_secondary_btn(
            btn_box, text="Ouvrir le log", command=lambda: open_path(LOG_FILE), height=28, width=96
        ).pack(side="left", padx=(0, 6))
        self._make_secondary_btn(
            btn_box, text="Dossier", command=lambda: open_path(BASE_DIR), height=28, width=72
        ).pack(side="left")

    # -------------------- Mode Mini : Capsule flottante Version C --------------------

    def _on_mini_opacity_changed(self, value: float):
        opacity = max(0.55, min(1.0, float(value)))
        if self._tab_built["Sécurité"]:
            self.mini_opacity_lbl.configure(text=f"{int(round(opacity * 100))} %")
        if abs(opacity - self._applied_mini_opacity) < 0.005:
            return
        self._applied_mini_opacity = opacity
        if self.mini_win is not None:
            try:
                self.mini_win.attributes("-alpha", opacity)
            except Exception:
                pass

    def _on_mini_hotkey_changed(self, value: str):
        choice = match_choice(value, MINI_HOTKEY_CHOICES, "F7").lower()
        if choice == self.hotkey_name and self.mini_hotkey_mod == self.hotkey_mod:
            _show_warning("Raccourci", "Ce raccourci est déjà utilisé pour Start / Stop.")
            return
        self.mini_hotkey_name = choice
        if choice == "aucun":
            self.mini_hotkey_key = None
        else:
            self.mini_hotkey_key = self._parse_key(choice) if _PYNPUT_LOADED else None
        self._save_settings()
        self._refresh_idle_ui()

    def _format_mini_hotkey(self) -> str:
        if self.mini_hotkey_name == "aucun":
            return "Mini désactivé"
        return f"{self.mini_hotkey_mod.upper() + chr(43) if self.mini_hotkey_mod != 'aucun' else ''}{self.mini_hotkey_name.upper()} Mini"

    def _bind_mini_drag(self, widget):
        widget.bind("<ButtonPress-1>", self._mini_drag_start, add="+")
        widget.bind("<B1-Motion>", self._mini_drag_move, add="+")
        widget.bind("<Double-Button-1>", lambda _e: self.exit_mini_mode(), add="+")

    def _mini_drag_start(self, event):
        if self.mini_win is None:
            return
        self._mini_drag_ox = event.x_root - self.mini_win.winfo_x()
        self._mini_drag_oy = event.y_root - self.mini_win.winfo_y()

    def _mini_drag_move(self, event):
        if self.mini_win is None:
            return
        x = event.x_root - self._mini_drag_ox
        y = event.y_root - self._mini_drag_oy
        self._mini_pos = (x, y)
        self.mini_win.geometry(f"+{x}+{y}")

    def _prewarm_mini_window(self):
        if self.closing or self.mini_win is not None:
            return
        self._ensure_mini_window()

    def _ensure_mini_window(self):
        if self.mini_win is not None:
            return

        win = tk.Toplevel(self)
        win.withdraw()
        win.title("KeyPulse Mini")
        win.overrideredirect(True)
        win.attributes("-topmost", True)

        if sys.platform == "win32":
            win.configure(bg=MINI_KEY_COLOR)
            try:
                win.wm_attributes("-transparentcolor", MINI_KEY_COLOR)
            except Exception:
                pass
            outer_bg = MINI_KEY_COLOR
            outer_radius = 16
        else:
            win.configure(bg=THEME["card"])
            outer_bg = "transparent"
            outer_radius = 12

        try:
            win.attributes("-alpha", self._applied_mini_opacity)
        except Exception:
            pass

        outer = ctk.CTkFrame(
            win,
            fg_color=THEME["card"],
            bg_color=outer_bg,
            border_width=1,
            border_color=THEME["border"],
            corner_radius=outer_radius,
        )
        outer.pack(fill="both", expand=True)
        outer.grid_columnconfigure(0, weight=1)

        row1 = ctk.CTkFrame(outer, fg_color="transparent")
        row1.grid(row=0, column=0, padx=10, pady=(8, 5), sticky="ew")
        row1.grid_columnconfigure(2, weight=1)

        grip_lbl = ctk.CTkLabel(
            row1, text="⠿", font=self._font(23, "bold"), text_color=THEME["text"], width=28, height=30, fg_color=THEME["secondary_btn"], corner_radius=7
        )
        grip_lbl.grid(row=0, column=0, padx=(0, 6))
        grip_lbl.bind("<Enter>", lambda e: grip_lbl.configure(fg_color=THEME["accent"], text_color="#FFFFFF"), add="+")
        grip_lbl.bind("<Leave>", lambda e: grip_lbl.configure(fg_color=THEME["secondary_btn"], text_color=THEME["text"]), add="+")
        grip_lbl._label.configure(cursor="fleur")
        grip_lbl.bind("<ButtonRelease-1>", lambda e: self._save_settings(), add="+")

        self.mini_pill = ctk.CTkFrame(
            row1,
            corner_radius=999,
            border_width=1,
            fg_color=THEME["idle_bg"],
            border_color=THEME["border"],
        )
        self.mini_pill.grid(row=0, column=1, sticky="w")
        self.mini_dot_lbl = ctk.CTkLabel(
            self.mini_pill, text="●", font=self._font(8), text_color=THEME["muted"]
        )
        self.mini_dot_lbl.pack(side="left", padx=(8, 4), pady=3)
        self.mini_badge_lbl = ctk.CTkLabel(
            self.mini_pill, text="Arrêté", font=self._font(11, "bold"), text_color=THEME["idle_fg"]
        )
        self.mini_badge_lbl.pack(side="left", padx=(0, 9), pady=3)

        self.mini_time_lbl = ctk.CTkLabel(
            row1, text="00:00", font=self._font(13, "bold"), text_color=THEME["text"]
        )
        self.mini_time_lbl.grid(row=0, column=2, padx=(10, 8), sticky="e")

        self.mini_toggle_btn = ctk.CTkButton(
            row1,
            text="Start",
            width=54,
            height=28,
            corner_radius=9,
            font=self._font(11, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#FFFFFF",
            command=self._toggle_on_ui_thread,
        )
        self.mini_toggle_btn.grid(row=0, column=3, padx=(0, 5))

        self.mini_expand_btn = ctk.CTkButton(
            row1,
            text="Normal",
            width=62,
            height=28,
            corner_radius=9,
            font=self._font(11, "bold"),
            fg_color=THEME["secondary_btn"],
            hover_color=THEME["secondary_hover"],
            text_color=THEME["secondary_fg"],
            command=self.exit_mini_mode,
        )
        self.mini_expand_btn.grid(row=0, column=4)

        sep = ctk.CTkFrame(outer, height=1, fg_color=THEME["subborder"], corner_radius=0)
        sep.grid(row=1, column=0, padx=11, sticky="ew")

        row2 = ctk.CTkFrame(outer, fg_color="transparent")
        row2.grid(row=2, column=0, padx=10, pady=(5, 8), sticky="ew")
        row2.grid_columnconfigure(1, weight=1)

        self.mini_mode_pill = ctk.CTkFrame(
            row2, fg_color=THEME["accent_soft"], corner_radius=7
        )
        self.mini_mode_pill.grid(row=0, column=0, padx=(0, 6), sticky="w")
        self.mini_mode_lbl = ctk.CTkLabel(
            self.mini_mode_pill,
            text="Spam",
            font=self._font(10, "bold"),
            text_color=THEME["accent"],
        )
        self.mini_mode_lbl.pack(padx=7, pady=2)

        chips_box = ctk.CTkFrame(row2, fg_color="transparent")
        chips_box.grid(row=0, column=1, sticky="w")

        self._mini_chips = []
        for _ in range(3):
            chip = ctk.CTkFrame(chips_box, fg_color=THEME["idle_bg"], corner_radius=7)
            dot = ctk.CTkLabel(chip, text="●", font=self._font(8), text_color=THEME["dim_text"])
            dot.pack(side="left", padx=(6, 3), pady=2)
            lbl = ctk.CTkLabel(chip, text="", font=self._font(10, "bold"), text_color=THEME["dim_text"])
            lbl.pack(side="left", padx=(0, 6), pady=2)
            self._mini_chips.append((chip, dot, lbl))
            for w in (chip, dot, lbl):
                self._bind_mini_drag(w)

        self.mini_counts_lbl = ctk.CTkLabel(
            row2, text="0t · 0s", font=self._font(10, "bold"), text_color=THEME["muted"]
        )
        self.mini_counts_lbl.grid(row=0, column=2, padx=(10, 2), sticky="e")

        for w in (
            outer, row1, row2, sep, chips_box,
            grip_lbl, self.mini_pill, self.mini_dot_lbl, self.mini_badge_lbl,
            self.mini_time_lbl, self.mini_mode_pill, self.mini_mode_lbl, self.mini_counts_lbl,
        ):
            self._bind_mini_drag(w)

        win.bind("<Escape>", lambda _e: self.exit_mini_mode() if self.mini_hotkey_name != "esc" else None)
        self.mini_win = win
        self._last_mini_pill_state = ("idle", 0)
        self._last_mini_btn_running = False
        self._refresh_mini_chips()

    def _refresh_mini_chips(self):
        if self.mini_win is None:
            return
        mode_name, chips = (
            self._running_mode_snapshot
            if (self.running and self._running_mode_snapshot is not None)
            else self._compute_mode_snapshot()
        )
        key = (mode_name, tuple(chips))
        if key == self._last_mini_chips_key:
            return
        self._last_mini_chips_key = key

        self.mini_mode_lbl.configure(text=mode_name)
        for i, (chip_frame, dot, lbl) in enumerate(self._mini_chips):
            if i < len(chips):
                txt, is_on = chips[i]
                if is_on:
                    chip_frame.configure(fg_color=THEME["ok_bg"])
                    dot.configure(text="●", text_color=THEME["ok_fg"])
                    lbl.configure(text=txt, text_color=THEME["ok_fg"])
                else:
                    chip_frame.configure(fg_color=THEME["idle_bg"])
                    dot.configure(text="○", text_color=THEME["dim_text"])
                    lbl.configure(text=txt, text_color=THEME["dim_text"])
                chip_frame.pack(side="left", padx=(0, 4))
            else:
                chip_frame.pack_forget()

    def _sync_mini_from_cache(self):
        if self.mini_win is None:
            return
        self._refresh_pill_style(force_mini=True)
        self._refresh_action_buttons(running=self.running)
        self._refresh_mini_chips()

        mm, ss = divmod(max(0, self._last_time_sec), 60)
        t_str = f"{mm:02d}:{ss:02d}"
        if t_str != self._last_mini_time_str:
            self._last_mini_time_str = t_str
            self.mini_time_lbl.configure(text=t_str)

        c_str = f"{self.key_press_count}t · {self.mouse_move_count}s"
        if c_str != self._last_mini_counts_str:
            self._last_mini_counts_str = c_str
            self.mini_counts_lbl.configure(text=c_str)

    def _sync_main_from_cache(self):
        self._refresh_pill_style(force_main=True)
        self._refresh_action_buttons(running=self.running)

        mm, ss = divmod(max(0, self._last_time_sec), 60)
        t_str = f"{mm:02d}:{ss:02d}"
        if t_str != self._last_main_time_str:
            self._last_main_time_str = t_str
            self.time_lbl.configure(text=t_str)

        k_str = str(self.key_press_count)
        if k_str != self._last_main_keys_str:
            self._last_main_keys_str = k_str
            self.keys_lbl.configure(text=k_str)

        m_str = str(self.mouse_move_count)
        if m_str != self._last_main_mouse_str:
            self._last_main_mouse_str = m_str
            self.mouse_lbl.configure(text=m_str)

        if self._last_status_text:
            try:
                self.status_label.configure(text=self._last_status_text)
            except Exception:
                pass

    def _cancel_restore(self):
        if self._restore_after_id is not None:
            self.after_cancel(self._restore_after_id)
            self._restore_after_id = None

    def enter_mini_mode(self):
        if self.closing or self.is_mini or self._mini_transition:
            return
        self._mini_transition = True
        try:
            self._enter_mini_impl()
        finally:
            self._mini_transition = False

    def _enter_mini_impl(self):
        self._cancel_restore()
        for name in ("_tools_window", "_history_window"):
            window = getattr(self, name, None)
            if window is not None and window.winfo_exists():
                window.withdraw()
        self._ensure_mini_window()
        if self.mini_win is None:
            return
        self.is_mini = True
        self._sync_mini_from_cache()
        self.mini_win.update_idletasks()
        if self._mini_pos is None:
            w = self.mini_win.winfo_reqwidth()
            self._mini_pos = (max(20, self.winfo_screenwidth() - w - 28), 28)
        x, y = self._mini_pos
        self.mini_win.geometry(f"+{x}+{y}")
        self.withdraw()
        self.mini_win.deiconify()
        self.mini_win.lift()
        self._mini_mapped = True
        self.attributes("-alpha", 1.0)

    def exit_mini_mode(self):
        if self.closing or self._mini_transition or self._restore_after_id is not None:
            return
        if not self.is_mini and self.state() != "withdrawn":
            return
        self._mini_transition = True
        try:
            self._exit_mini_impl()
        finally:
            self._mini_transition = False

    def _exit_mini_impl(self):
        self._cancel_restore()
        if self.mini_win is not None and self.mini_win.winfo_ismapped():
            self._mini_pos = (self.mini_win.winfo_x(), self.mini_win.winfo_y())
        self.is_mini = False
        # Map the window invisibly, then let Tk process paint events.
        self.attributes("-alpha", 0.0)
        try:
            self._sync_main_from_cache()
            self.deiconify()
            self.update_idletasks()
            self._restore_after_id = self.after(100, self._finish_restore)
        except Exception:
            self.attributes("-alpha", 1.0)
            raise

    def _finish_restore(self):
        self._restore_after_id = None
        if self.closing or self.is_mini:
            return
        try:
            self.update_idletasks()
            if self.mini_win is not None:
                self.mini_win.withdraw()
            self._mini_mapped = False
            self.lift()
        finally:
            self.attributes("-alpha", 1.0)

    def toggle_mini_mode(self):
        if self.closing or self._mini_transition or self._restore_after_id is not None:
            return
        if self.is_mini:
            self.exit_mini_mode()
        else:
            self.enter_mini_mode()

    # -------------------- Badge d'état & pause humaine --------------------

    def _pause_remaining_sec(self) -> float:
        if not self.running or self.stopping or not self._cached_pause_human:
            return 0.0
        return max(0.0, self.last_human_input_time - time.monotonic())

    def _is_auto_paused(self) -> bool:
        rem = self._pause_remaining_sec()
        if rem > 0.0:
            self.auto_paused = True
            return True
        self.auto_paused = False
        return False

    def _compute_pill_visuals(self):
        if not self.running:
            return ("idle", 0, "Arrêté", THEME["idle_bg"], THEME["idle_fg"], THEME["border"], THEME["muted"])
        rem = self._pause_remaining_sec()
        if rem > 0.0:
            self.auto_paused = True
            max_sec = max(1, math.ceil(self.human_pause_duration))
            sec = min(max_sec, max(1, math.ceil(rem)))
            return ("pause", sec, f"Pause · {sec}s", THEME["warn_bg"], THEME["warn_fg"], THEME["warn_fg"], THEME["warn_fg"])
        self.auto_paused = False
        return ("active", 0, "Actif", THEME["ok_bg"], THEME["ok_fg"], THEME["ok_fg"], THEME["ok_fg"])

    def _refresh_pill_style(self, force_main: bool = False, force_mini: bool = False):
        if self.closing:
            return
        kind, sec, text, bg, fg, border_col, dot_col = self._compute_pill_visuals()
        state_key = (kind, sec)

        if (not self.is_mini or force_main) and state_key != self._last_main_pill_state:
            prev_kind = self._last_main_pill_state[0] if self._last_main_pill_state else None
            self._last_main_pill_state = state_key
            try:
                if prev_kind != kind:
                    self.pill.configure(fg_color=bg, border_color=border_col)
                    self.dot_lbl.configure(text_color=dot_col)
                self.badge_lbl.configure(text=text, text_color=fg)
            except Exception:
                pass

        if self.mini_win is not None and (self.is_mini or force_mini) and state_key != self._last_mini_pill_state:
            prev_kind = self._last_mini_pill_state[0] if self._last_mini_pill_state else None
            self._last_mini_pill_state = state_key
            try:
                if prev_kind != kind:
                    self.mini_pill.configure(fg_color=bg, border_color=border_col)
                    self.mini_dot_lbl.configure(text_color=dot_col)
                self.mini_badge_lbl.configure(text=text, text_color=fg)
            except Exception:
                pass

    def _sync_pause_ui_now(self):
        if self.closing or not self.running:
            return
        self._refresh_pill_style()
        rem = self._pause_remaining_sec()
        if rem > 0.0:
            max_sec = max(1, math.ceil(self.human_pause_duration))
            sec = min(max_sec, max(1, math.ceil(rem)))
            self._set_status(f"En pause · reprise dans {sec}s sans activité")
        else:
            self._set_status(f"En cours · {self._format_hotkey()} pour couper")

    # -------------------- Helpers --------------------

    def _apply_topmost(self, value: bool):
        val = bool(value)
        if val == self._applied_topmost:
            return
        self._applied_topmost = val
        self.attributes("-topmost", val)

    def _toggle_topmost(self):
        self._apply_topmost(self.topmost_var.get())

    def _on_preset_selected(self, value: str):
        self._set_entry(self.key_entry, value.lower())

    def _on_mouse_mode_changed(self, value: str):
        self._cached_mouse_mode = value.lower()

    def _on_human_pause_edited(self, _event=None):
        raw = self.human_pause_entry.get().strip().replace(",", ".")
        try:
            val = float(raw)
            if val >= 0.5:
                self.human_pause_duration = val
        except ValueError:
            pass

    def _on_hotkey_changed(self, _value=None):
        if (self.hotkey_mod, self.hotkey_name) == (self.mini_hotkey_mod, self.mini_hotkey_name):
            self.mod_menu.set(self.hotkey_mod.capitalize())
            self.hotkey_menu.set(self.hotkey_name.capitalize())
            _show_warning("Raccourci", "Ce raccourci est déjà utilisé pour le mode Mini.")
            return
        self.hotkey_mod = self.hotkey_mod
        self.hotkey_name = self.hotkey_name
        self.hotkey_key = self._parse_key(self.hotkey_name) if _PYNPUT_LOADED else None
        self._refresh_idle_ui()

    def _format_hotkey(self) -> str:
        if self.hotkey_mod != "aucun":
            return f"{self.hotkey_mod.upper()}+{self.hotkey_name.upper()}"
        return self.hotkey_name.upper()

    def start_capture_hotkey(self):
        self._ensure_controllers()
        self.capturing_hotkey = True
        self.capture_btn.configure(state="disabled", text="...")
        self._set_status("Appuie sur la touche du raccourci...")

    def _key_to_name(self, key) -> str | None:
        for name, special in SPECIAL_KEYS.items():
            if key == special:
                return name
        if isinstance(key, KeyCode) and key.char:
            return key.char.lower()
        return None

    def _parse_key(self, raw: str):
        _ensure_pynput()
        cleaned = raw.strip().lower()
        if not cleaned:
            raise ValueError("La touche ne peut pas être vide.")
        if cleaned in SPECIAL_KEYS:
            return SPECIAL_KEYS[cleaned]
        if len(cleaned) == 1:
            return KeyCode.from_char(cleaned)
        raise ValueError(f"Touche non reconnue : '{raw}'.")

    def _keys_match(self, pressed_key, configured_key) -> bool:
        if configured_key is None:
            return False
        if pressed_key == configured_key:
            return True
        pv = getattr(getattr(pressed_key, "value", pressed_key), "vk", None)
        cv = getattr(getattr(configured_key, "value", configured_key), "vk", None)
        if pv is not None and cv is not None and pv == cv:
            return True
        if isinstance(pressed_key, KeyCode) and isinstance(configured_key, KeyCode):
            if pressed_key.char and configured_key.char:
                return pressed_key.char.lower() == configured_key.char.lower()
        return False

    def _modifier_ok(self) -> bool:
        return self.active_modifiers == (set() if self.hotkey_mod == "aucun" else {self.hotkey_mod})

    def _window_ok(self) -> bool:
        filt = self._cached_win_filter
        if not filt:
            return True
        return filt in get_active_window_title().lower()

    def _ensure_controllers(self):
        _ensure_pynput()
        if self.keyboard is None:
            self.keyboard = KeyboardController()
        if self.mouse is None:
            self.mouse = MouseController()
        if self.hotkey_key is None:
            try:
                self.hotkey_key = self._parse_key(self.hotkey_name)
            except ValueError:
                self.hotkey_name = "f6"
                self.hotkey_key = SPECIAL_KEYS["f6"]
        if self.mini_hotkey_key is None and self.mini_hotkey_name != "aucun":
            try:
                self.mini_hotkey_key = self._parse_key(self.mini_hotkey_name)
            except ValueError:
                self.mini_hotkey_name = "f7"
                self.mini_hotkey_key = SPECIAL_KEYS["f7"]

    def toggle(self):
        self._safe_after(0, self._toggle_on_ui_thread)

    def _toggle_on_ui_thread(self):
        with self.state_lock:
            is_running = self.running
            is_stopping = self.stopping
        if is_stopping:
            return
        if is_running:
            self.stop()
        else:
            self.start()

    def _parse_float(self, entry: ctk.CTkEntry, name: str, min_val: float, strict_gt: bool = False) -> float:
        val = float(entry.get().replace(",", "."))
        if strict_gt and val <= min_val:
            raise ValueError(f"{name} doit être > {min_val}.")
        if not strict_gt and val < min_val:
            raise ValueError(f"{name} doit être >= {min_val}.")
        return val

    # -------------------- Exécution --------------------

    def start(self):
        if self._tempo_recording:
            return
        with self.state_lock:
            if self.running or self.stopping:
                return

        self._ensure_all_tabs_built()
        self._ensure_controllers()

        active_tab = self.active_tab
        keyboard_selected = self.use_simple_var.get() or self.use_seq_var.get() or self.use_tempo_var.get()
        keyboard_requested = active_tab == "Spam / Macro" or (active_tab != "Anti-AFK" and self.combo_spam_var.get())
        use_tempo = keyboard_requested and self.use_tempo_var.get()
        if keyboard_requested and not keyboard_selected:
            _show_warning("Rien d’actif", "Activez un mode dans Spam / Macro.")
            return
        if use_tempo and not self.tempo:
            _show_warning("Macro vide", "Enregistrez une macro avant de démarrer.")
            return
        try:
            delay = self._parse_float(self.delay_entry, "Le délai", 0.0)
            spam_interval = self._parse_float(self.interval_entry, "L'intervalle spam", 0.0, strict_gt=True) if keyboard_requested and not use_tempo else 1.0
            target_key = self._parse_key(self.key_entry.get()) if keyboard_requested and self.use_simple_var.get() and not use_tempo else None
            seq_keys = [self._parse_key(x) for x in self.seq_entry.get().split(",") if x.strip()] if keyboard_requested and self.use_seq_var.get() and not use_tempo else []
            if keyboard_requested and self.use_seq_var.get() and not use_tempo and not seq_keys:
                raise ValueError("La séquence est vide.")

            mouse_amp = self._parse_float(self.mouse_amp_entry, "Amplitude souris", 1.0)
            mouse_interval = self._parse_float(self.mouse_interval_entry, "Intervalle souris", 0.0, strict_gt=True)
            glide_duration = self._parse_float(self.glide_duration_entry, "Glissement", 0.05)
            return_delay = self._parse_float(self.return_delay_entry, "Retour centre", 0.0)
            jitter_pct = self._parse_float(self.jitter_entry, "Jitter", 0.0)

            tap_duration = self._parse_float(self.tap_duration_entry, "Durée appui", 0.0, strict_gt=True)
            move_interval = self._parse_float(self.move_interval_entry, "Intervalle AWSD", 0.0, strict_gt=True)
            idle_chance = self._parse_float(self.idle_chance_entry, "Pause longue", 0.0)

            duration_minutes = self._parse_float(self.duration_entry, "Minuteur", 0.0)
            human_pause_sec = self._parse_float(self.human_pause_entry, "Reprise après pause", 0.5)
        except ValueError as exc:
            _show_error("Paramètres invalides", str(exc))
            return

        keys_to_spam = seq_keys if self.use_seq_var.get() else [target_key]

        if active_tab == "Spam / Macro":
            run_spam, run_mouse, run_move = True, False, False
        elif active_tab == "Anti-AFK":
            run_spam, run_mouse, run_move = False, self.mouse_afk_var.get(), self.move_afk_var.get()
        else:
            run_spam = self.combo_spam_var.get()
            run_mouse = self.combo_mouse_var.get()
            run_move = self.combo_move_var.get()

        if not (run_spam or run_mouse or run_move):
            _show_warning("Rien d'actif", "Active au moins un module.")
            return

        self._tempo_run = tuple(self.tempo) if use_tempo else ()
        if use_tempo:
            # Exclure les raccourcis de contrôle de la lecture.
            reserved = {getattr(getattr(k, "value", k), "vk", None) for k in (self.hotkey_key, self.mini_hotkey_key)}
            if any(e["vk"] in reserved for e in self._tempo_run):
                _show_warning("Tempo", "La séquence contient un raccourci de contrôle. Modifiez le raccourci ou réenregistrez.")
                self._tempo_run = ()
                return
        self._cached_pause_human = bool(self.pause_human_var.get())
        self._cached_win_filter = self.win_filter_entry.get().strip().lower()
        self._cached_mouse_mode = self.mouse_mode_menu.get().lower()
        self._running_mode_snapshot = self._compute_mode_snapshot()

        with self.state_lock:
            self.session_id += 1
            sid = self.session_id
            self.running = True
            self.stopping = False

        self.human_pause_duration = human_pause_sec
        self.auto_paused = False
        self.last_human_input_time = 0.0
        self._last_mouse_xy = None
        self._last_bot_key = None
        self._suppress_mouse_until = 0.0
        self._suppress_key_until = 0.0
        with self.offset_lock:
            self.pending_offset_x = 0.0
            self.pending_offset_y = 0.0

        self.stop_event.clear()
        self.key_press_count = 0
        self.mouse_move_count = 0
        self.session_start_time = time.monotonic()
        self._last_time_sec = 0

        if not self.is_mini:
            if self._last_main_time_str != "00:00":
                self._last_main_time_str = "00:00"
                self.time_lbl.configure(text="00:00")
            if self._last_main_keys_str != "0":
                self._last_main_keys_str = "0"
                self.keys_lbl.configure(text="0")
            if self._last_main_mouse_str != "0":
                self._last_main_mouse_str = "0"
                self.mouse_lbl.configure(text="0")
        elif self.mini_win is not None:
            if self._last_mini_time_str != "00:00":
                self._last_mini_time_str = "00:00"
                self.mini_time_lbl.configure(text="00:00")
            if self._last_mini_counts_str != "0t · 0s":
                self._last_mini_counts_str = "0t · 0s"
                self.mini_counts_lbl.configure(text="0t · 0s")
            self._refresh_mini_chips()

        self._refresh_action_buttons(running=True)
        self._refresh_pill_style()
        self._set_status(f"Démarrage dans {delay:.1f}s ({self._format_hotkey()} pour couper)")
        logging.info("Démarrage session #%d (spam=%s, mouse=%s, move=%s)", sid, run_spam, run_mouse, run_move)

        if self._cached_pause_human:
            self._start_mouse_listener()
        self._start_stats_loop()

        if self.auto_mini_var.get() and not self.is_mini:
            self.enter_mini_mode()

        threading.Thread(
            target=self._supervisor_loop,
            args=(
                sid, delay, duration_minutes,
                run_spam, run_mouse, run_move,
                keys_to_spam, spam_interval,
                mouse_amp, mouse_interval, glide_duration, return_delay,
                jitter_pct, tap_duration, move_interval, idle_chance,
                self._cached_mouse_mode,
            ),
            daemon=True,
        ).start()

    def _wait_human_aware(self, seconds: float, sid: int) -> bool:
        deadline = time.monotonic() + max(0.05, seconds)
        while not self.stop_event.is_set() and sid == self.session_id:
            if self._is_auto_paused():
                if self.stop_event.wait(0.1):
                    return True
                continue
            rem = deadline - time.monotonic()
            if rem <= 0:
                return False
            if self.stop_event.wait(min(0.1, rem)):
                return True
        return True

    def _jittered_wait(self, base_s: float, jitter_pct: float, sid: int, idle_chance: float = 0.0) -> bool:
        ratio = max(0.0, min(0.85, jitter_pct / 100.0))
        wait_time = max(0.05, base_s * random.uniform(1.0 - ratio, 1.0 + ratio))
        if idle_chance > 0 and random.uniform(0, 100) < idle_chance:
            wait_time += random.uniform(4.0, 12.0)
        return self._wait_human_aware(wait_time, sid)

    def _smooth_mouse_move(self, dx: float, dy: float, duration: float, sid: int, track_offset: bool = False) -> str:
        steps = max(6, int(duration / 0.035))
        prev_x = prev_y = 0.0
        dt = duration / steps

        for i in range(1, steps + 1):
            if self.stop_event.is_set() or sid != self.session_id:
                return "stop"
            if self._is_auto_paused():
                with self.offset_lock:
                    self.pending_offset_x = 0.0
                    self.pending_offset_y = 0.0
                return "paused"
            t = i / steps
            ease = 2 * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 2) / 2
            cur_x, cur_y = dx * ease, dy * ease
            step_x, step_y = cur_x - prev_x, cur_y - prev_y
            self._suppress_mouse_until = time.monotonic() + 0.14
            try:
                self.mouse.move(step_x, step_y)
            except Exception:
                pass
            if track_offset:
                with self.offset_lock:
                    self.pending_offset_x += step_x
                    self.pending_offset_y += step_y
            prev_x, prev_y = cur_x, cur_y
            if self.stop_event.wait(dt):
                return "stop"
        self.mouse_move_count += 1
        return "ok"

    def _supervisor_loop(
        self, sid, delay, duration_minutes,
        run_spam, run_mouse, run_move,
        keys_to_spam, spam_interval,
        mouse_amp, mouse_interval, glide_duration, return_delay,
        jitter_pct, tap_duration, move_interval, idle_chance,
        mouse_mode,
    ):
        try:
            if delay > 0 and self.stop_event.wait(delay):
                return

            self._safe_after(0, self._sync_pause_ui_now)
            end_time = time.monotonic() + duration_minutes * 60 if duration_minutes > 0 else None

            subs = []
            if run_spam:
                subs.append(threading.Thread(
                    target=self._tempo_loop if self._tempo_run else self._spam_loop, args=(sid,) if self._tempo_run else (sid, keys_to_spam, spam_interval, jitter_pct), daemon=True
                ))
            if run_mouse:
                subs.append(threading.Thread(
                    target=self._mouse_loop,
                    args=(sid, mouse_amp, mouse_interval, glide_duration, return_delay, jitter_pct, idle_chance, mouse_mode),
                    daemon=True,
                ))
            if run_move:
                subs.append(threading.Thread(
                    target=self._move_loop, args=(sid, tap_duration, move_interval, jitter_pct, idle_chance), daemon=True
                ))

            for t in subs:
                t.start()

            while not self.stop_event.is_set() and sid == self.session_id and any(t.is_alive() for t in subs):
                if end_time and time.monotonic() >= end_time:
                    logging.info("Minuteur atteint, arrêt auto.")
                    self.stop_event.set()
                    break
                time.sleep(0.2)

            self.stop_event.set()
        except Exception as exc:
            logging.error("Erreur superviseur : %s", exc)
        finally:
            if sid == self.session_id:
                self._safe_after(0, lambda s=sid: self._reset_ui(s))

    def _spam_loop(self, sid, keys, interval, jitter_pct):
        idx = 0
        while not self.stop_event.is_set() and sid == self.session_id:
            if self._window_ok() and not self._is_auto_paused():
                k = keys[idx % len(keys)]
                idx += 1
                try:
                    self._last_bot_key = k
                    self._suppress_key_until = time.monotonic() + 0.15
                    self.keyboard.press(k)
                    if self.stop_event.wait(random.uniform(0.03, 0.08)):
                        self.keyboard.release(k)
                        break
                    self.keyboard.release(k)
                    self.key_press_count += 1
                except Exception as exc:
                    logging.error("Erreur spam : %s", exc)
                    break
            if self._jittered_wait(interval, jitter_pct, sid, idle_chance=10.0):
                break

    def _mouse_loop(self, sid, amp, interval, glide_duration, return_delay, jitter_pct, idle_chance, mode):
        step = 0
        steps_circle = 16
        dirs = [(0, -1), (0, 1), (-1, 0), (1, 0), (-0.7, -0.7), (0.7, -0.7), (-0.7, 0.7), (0.7, 0.7)]
        mode_l = mode.lower()

        try:
            while not self.stop_event.is_set() and sid == self.session_id:
                if self._window_ok() and not self._is_auto_paused():
                    if mode_l == "aléatoire (retour centre)":
                        ux, uy = random.choice(dirs)
                        f = random.uniform(0.55, 1.2)
                        dx, dy = ux * amp * f, uy * amp * f
                        res = self._smooth_mouse_move(dx, dy, glide_duration, sid, track_offset=True)
                        if res == "stop":
                            break
                        if res == "paused":
                            if self._wait_human_aware(0.15, sid):
                                break
                            continue
                        if self._jittered_wait(return_delay, jitter_pct, sid):
                            break
                        with self.offset_lock:
                            rx, ry = -self.pending_offset_x, -self.pending_offset_y
                            self.pending_offset_x = 0.0
                            self.pending_offset_y = 0.0
                        if rx != 0.0 or ry != 0.0:
                            res = self._smooth_mouse_move(rx, ry, glide_duration * 1.1, sid, track_offset=False)
                            if res == "stop":
                                break
                            if res == "paused":
                                if self._wait_human_aware(0.15, sid):
                                    break
                                continue
                    elif mode_l == "cercle":
                        a1 = (2 * math.pi * step) / steps_circle
                        a2 = (2 * math.pi * (step + 1)) / steps_circle
                        res = self._smooth_mouse_move(
                            (math.cos(a2) - math.cos(a1)) * amp,
                            (math.sin(a2) - math.sin(a1)) * amp,
                            max(0.12, glide_duration * 0.45),
                            sid,
                        )
                        if res == "stop":
                            break
                        if res == "paused":
                            if self._wait_human_aware(0.15, sid):
                                break
                            continue
                        step = (step + 1) % steps_circle
                    else:
                        dx = amp if (step % 2 == 0) else -amp
                        res = self._smooth_mouse_move(dx, 0.0, glide_duration, sid)
                        if res == "stop":
                            break
                        if res == "paused":
                            if self._wait_human_aware(0.15, sid):
                                break
                            continue
                        step += 1

                if self._jittered_wait(interval, jitter_pct, sid, idle_chance=idle_chance):
                    break
        except Exception as exc:
            logging.error("Erreur souris : %s", exc)
        finally:
            with self.offset_lock:
                rx, ry = -self.pending_offset_x, -self.pending_offset_y
                self.pending_offset_x = 0.0
                self.pending_offset_y = 0.0
            if (rx != 0.0 or ry != 0.0) and not self.closing and not self._is_auto_paused():
                self._suppress_mouse_until = time.monotonic() + 0.15
                try:
                    self.mouse.move(rx, ry)
                except Exception:
                    pass

    def _move_loop(self, sid, tap_duration, interval, jitter_pct, idle_chance):
        pair_idx = 0
        while not self.stop_event.is_set() and sid == self.session_id:
            if self._window_ok() and not self._is_auto_paused():
                k1_n, k2_n = OPPOSITE_PAIRS[pair_idx % len(OPPOSITE_PAIRS)]
                if random.random() < 0.5:
                    k1_n, k2_n = k2_n, k1_n
                k1, k2 = KeyCode.from_char(k1_n), KeyCode.from_char(k2_n)
                d1 = max(0.03, tap_duration * random.uniform(0.75, 1.3))
                d2 = max(0.03, d1 * random.uniform(0.85, 1.15))
                try:
                    self._last_bot_key = k1
                    self._suppress_key_until = time.monotonic() + 0.15
                    self.keyboard.press(k1)
                    if self.stop_event.wait(d1):
                        self.keyboard.release(k1)
                        break
                    self.keyboard.release(k1)
                    if self.stop_event.wait(random.uniform(0.08, 0.22)):
                        break
                    self._last_bot_key = k2
                    self._suppress_key_until = time.monotonic() + 0.15
                    self.keyboard.press(k2)
                    if self.stop_event.wait(d2):
                        self.keyboard.release(k2)
                        break
                    self.keyboard.release(k2)
                    self.key_press_count += 2
                except Exception as exc:
                    logging.error("Erreur AWSD : %s", exc)
                    break
                pair_idx += 1
            if self._jittered_wait(interval, jitter_pct, sid, idle_chance=idle_chance):
                break

    def stop(self):
        with self.state_lock:
            if not self.running or self.stopping:
                return
            self.stopping = True
            sid = self.session_id
        self.stop_event.set()
        logging.info("Arrêt demandé (#%d).", sid)
        self._safe_after(0, lambda s=sid: self._reset_ui(s))

    def _reset_ui(self, sid: int | None = None):
        with self.state_lock:
            if sid is not None and sid != self.session_id:
                return
            was_running = self.running
            self.running = False
            self.stopping = False
        if was_running:
            try:
                record = dict(date=time.strftime("%Y-%m-%d %H:%M:%S"), seconds=round(time.monotonic()-self.session_start_time, 1), keys=self.key_press_count, mouse=self.mouse_move_count)
                with open(os.path.join(BASE_DIR, "keypulse_history.jsonl"), "a", encoding="utf-8") as f:
                    f.write(json.dumps(record) + "\n")
            except OSError:
                logging.exception("Historique indisponible")
        self.auto_paused = False
        self.last_human_input_time = 0.0
        self._running_mode_snapshot = None
        self._stop_stats_loop()
        self._stop_mouse_listener()
        if self.closing:
            return
        try:
            self._refresh_action_buttons(running=False)
            self._refresh_idle_ui()
            if self.is_mini and self.mini_win is not None:
                self._refresh_mini_chips()
        except Exception:
            pass

    def _refresh_idle_ui(self):
        self._refresh_pill_style()
        if not self.closing and not self.running and not self.capturing_hotkey:
            self._set_status(f"Prêt · {self._format_hotkey()} · {self._format_mini_hotkey()}")

    def _start_stats_loop(self):
        self._stop_stats_loop()
        self._schedule_stats_tick()

    def _stop_stats_loop(self):
        if self.stats_after_id:
            try:
                self.after_cancel(self.stats_after_id)
            except Exception:
                pass
            self.stats_after_id = None

    def _schedule_stats_tick(self):
        if self.closing or not self.running:
            self.stats_after_id = None
            return
        try:
            elapsed = int(time.monotonic() - self.session_start_time)
            if elapsed != self._last_time_sec:
                self._last_time_sec = elapsed
                mm, ss = divmod(elapsed, 60)
                t_str = f"{mm:02d}:{ss:02d}"
                if self.is_mini and self.mini_win is not None:
                    if t_str != self._last_mini_time_str:
                        self._last_mini_time_str = t_str
                        self.mini_time_lbl.configure(text=t_str)
                elif t_str != self._last_main_time_str:
                    self._last_main_time_str = t_str
                    self.time_lbl.configure(text=t_str)
            self._sync_pause_ui_now()

            if self.is_mini and self.mini_win is not None:
                c_str = f"{self.key_press_count}t · {self.mouse_move_count}s"
                if c_str != self._last_mini_counts_str:
                    self._last_mini_counts_str = c_str
                    self.mini_counts_lbl.configure(text=c_str)
            else:
                k_str = str(self.key_press_count)
                if k_str != self._last_main_keys_str:
                    self._last_main_keys_str = k_str
                    self.keys_lbl.configure(text=k_str)
                m_str = str(self.mouse_move_count)
                if m_str != self._last_main_mouse_str:
                    self._last_main_mouse_str = m_str
                    self.mouse_lbl.configure(text=m_str)

            self.stats_after_id = self.after(250, self._schedule_stats_tick)
        except Exception:
            self.stats_after_id = None

    # -------------------- Listeners globaux (souris actif seulement en session) --------------------

    def _mark_human_input(self, is_move: bool = False):
        if not self.running or self.stopping or not self._cached_pause_human:
            return
        now = time.monotonic()
        if is_move:
            if now - self.last_mouse_move_event_time < 0.15:
                return
            self.last_mouse_move_event_time = now
            with self.offset_lock:
                self.pending_offset_x = 0.0
                self.pending_offset_y = 0.0

        was_paused = self.auto_paused and (now < self.last_human_input_time)
        self.last_human_input_time = now + max(0.5, self.human_pause_duration)
        self.auto_paused = True
        if not was_paused:
            self._safe_after(0, self._sync_pause_ui_now)

    def _start_keyboard_listener(self):
        if self.closing or self.kb_listener is not None:
            return
        self._ensure_controllers()

        def on_press(key):
            try:
                if self._tempo_recording:
                    return
                if key in (Key.ctrl, Key.ctrl_l, Key.ctrl_r):
                    self.active_modifiers.add("ctrl")
                elif key in (Key.alt, Key.alt_l, Key.alt_r):
                    self.active_modifiers.add("alt")
                elif key in (Key.shift, Key.shift_l, Key.shift_r):
                    self.active_modifiers.add("shift")

                if self.capturing_hotkey:
                    name = self._key_to_name(key)
                    if name:
                        self.hotkey_key = key
                        self.hotkey_name = name
                        self.capturing_hotkey = False
                        self._safe_after(0, lambda n=name: self._finish_capture(n))
                    return

                if self._modifier_ok() and self._keys_match(key, self.hotkey_key):
                    now = time.monotonic()
                    if now - self.last_toggle_time >= 0.45:
                        self.last_toggle_time = now
                        self.toggle()
                    return

                if (
                    self.mini_hotkey_key is not None
                    and self.active_modifiers == (set() if self.mini_hotkey_mod == "aucun" else {self.mini_hotkey_mod})
                    and self._keys_match(key, self.mini_hotkey_key)
                ):
                    if self._mini_pressed_key is None:
                        self._mini_pressed_key = key
                    return

                if not self.running:
                    return
                now = time.monotonic()
                if (
                    now <= self._suppress_key_until
                    and self._last_bot_key is not None
                    and self._keys_match(key, self._last_bot_key)
                ):
                    return

                self._mark_human_input(is_move=False)
            except Exception as exc:
                logging.error("Erreur on_press : %s", exc)

        def on_release(key):
            try:
                if self._mini_pressed_key is not None and self._keys_match(key, self._mini_pressed_key):
                    self._mini_pressed_key = None
                    now = time.monotonic()
                    if now - self._mini_last_release >= 0.35:
                        self._mini_last_release = now
                        self._safe_after(0, self.toggle_mini_mode)
                if key in (Key.ctrl, Key.ctrl_l, Key.ctrl_r):
                    self.active_modifiers.discard("ctrl")
                elif key in (Key.alt, Key.alt_l, Key.alt_r):
                    self.active_modifiers.discard("alt")
                elif key in (Key.shift, Key.shift_l, Key.shift_r):
                    self.active_modifiers.discard("shift")
            except Exception:
                pass

        self.kb_listener = KBListener(on_press=on_press, on_release=on_release)
        self.kb_listener.start()

    def _start_mouse_listener(self):
        if self.closing or self.mouse_listener is not None:
            return
        self._ensure_controllers()

        def on_move(x, y):
            if not self.running or self.stopping or not self._cached_pause_human:
                return
            if time.monotonic() <= self._suppress_mouse_until:
                self._last_mouse_xy = (x, y)
                return
            last = self._last_mouse_xy
            self._last_mouse_xy = (x, y)
            if last is None or abs(x - last[0]) + abs(y - last[1]) < 4:
                return
            self._mark_human_input(is_move=True)

        def on_click(_x, _y, _button, pressed):
            if pressed and self.running:
                self._mark_human_input(is_move=False)

        def on_scroll(_x, _y, _dx, _dy):
            if self.running:
                self._mark_human_input(is_move=False)

        self.mouse_listener = MouseListener(on_move=on_move, on_click=on_click, on_scroll=on_scroll)
        self.mouse_listener.start()

    def _stop_mouse_listener(self):
        if self.mouse_listener is not None:
            try:
                self.mouse_listener.stop()
            except Exception:
                pass
            self.mouse_listener = None

    def _finish_capture(self, name: str):
        disp = match_choice(name, HOTKEY_CHOICES, "")
        if disp:
            self.hotkey_menu.set(disp)
        self.capture_btn.configure(state="normal", text="Capturer")
        self._refresh_idle_ui()

    # -------------------- System Tray (import différé) --------------------

    def _lazy_start_tray(self):
        if self.closing:
            return
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            logging.info("pystray/PIL absents : icône barre des tâches désactivée.")
            return
        if self.closing:
            return
        try:
            img = Image.new("RGBA", (64, 64), (15, 15, 18, 255))
            draw = ImageDraw.Draw(img)
            draw.ellipse((10, 10, 54, 54), fill=(10, 132, 255, 255))
            if os.path.isfile(ICON_FILE):
                with Image.open(ICON_FILE) as logo:
                    img = logo.convert("RGBA").resize((64, 64))
            menu = pystray.Menu(
                pystray.MenuItem("Afficher (Normal)", lambda _i, _m: self._safe_after(0, self.exit_mini_mode)),
                pystray.MenuItem("Mode Mini", lambda _i, _m: self._safe_after(0, self.enter_mini_mode)),
                pystray.MenuItem("Start / Stop", lambda _i, _m: self._safe_after(0, self.toggle)),
                pystray.MenuItem("Quitter", lambda _i, _m: self._safe_after(0, self._quit_app)),
            )
            self.tray_icon = pystray.Icon("KeyPulse", img, "KeyPulse", menu)
            self.tray_icon.run()
        except Exception as exc:
            logging.warning("Erreur system tray : %s", exc)
            self.tray_icon = None

    def _on_close(self):
        if self.tray_icon:
            self._cancel_restore()
            self.withdraw()
            self.attributes("-alpha", 1.0)
            self._set_status("Réduit dans la barre des tâches (clic droit pour quitter)")
        else:
            self._quit_app()

    def _quit_app(self):
        self._save_settings()
        self.closing = True
        if self._restore_after_id is not None:
            try:
                self.after_cancel(self._restore_after_id)
            except Exception:
                pass
            self._restore_after_id = None
        self.stop_event.set()
        self._stop_stats_loop()
        self._stop_mouse_listener()
        if self.kb_listener:
            try:
                self.kb_listener.stop()
            except Exception:
                pass
        if self.tray_icon:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
        if self.mini_win is not None:
            try:
                self.mini_win.destroy()
            except Exception:
                pass
        try:
            self.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    mutex = None
    if sys.platform == "win32":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        mutex = kernel32.CreateMutexW(None, False, "Local\\KeyPulse.Desktop.SingleInstance")
        error = ctypes.get_last_error()
        if not mutex:
            raise ctypes.WinError(error)
        if error == 183:
            kernel32.CloseHandle(mutex)
            _show_error("KeyPulse", "KeyPulse est déjà ouvert. Vérifiez la zone de notification.")
            sys.exit(0)
    try:
        app = AutoKeySpammerApp()
        app.mainloop()
    finally:
        if mutex:
            kernel32.CloseHandle(mutex)