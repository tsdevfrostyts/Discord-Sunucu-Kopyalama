"""Brand the GUI without changing file associations or system icon caches."""
import ctypes
from pathlib import Path
import sys
import tkinter as tk


APP_ID = "DevFrosty.DiscordSunucuKopyalama"


def prepare_app_identity():
    """Give the shell a stable app identity, including when launched by pythonw."""
    if sys.platform != "win32":
        return False
    try:
        setter = ctypes.WinDLL("shell32").SetCurrentProcessExplicitAppUserModelID
        setter.argtypes = [ctypes.c_wchar_p]
        setter.restype = ctypes.c_long  # HRESULT
        return setter(APP_ID) >= 0
    except (AttributeError, OSError):
        return False


def apply_window_icon(window, asset_dir):
    """Prefer the multi-resolution Windows icon; let new windows inherit it."""
    assets = Path(asset_dir)
    if sys.platform == "win32":
        icon = str(assets / "app.ico")
        try:
            # Public CustomTkinter method also suppresses its delayed default icon.
            window.iconbitmap(default=icon)
            window.iconbitmap(icon)
            return True
        except (tk.TclError, OSError):
            pass
    try:
        photo = tk.PhotoImage(master=window, file=str(assets / "logo.png"))
        window.iconphoto(True, photo)
        return True
    except (tk.TclError, OSError):
        return False
