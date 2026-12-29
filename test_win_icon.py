"""Offline identity, icon asset and native window regression tests."""
import ctypes
import math
from ctypes import wintypes
from pathlib import Path
import struct
import sys
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

import win_icon


ASSETS = Path(__file__).resolve().parent / "assets"


def icon_pixels(user, icon):
    """Return GDI color bits, excluding the OS-specific HICON handle value."""
    class IconInfo(ctypes.Structure):
        _fields_ = [("icon", wintypes.BOOL), ("x", wintypes.DWORD), ("y", wintypes.DWORD),
                    ("mask", wintypes.HBITMAP), ("color", wintypes.HBITMAP)]

    info = IconInfo()
    user.GetIconInfo.argtypes = [wintypes.HICON, ctypes.POINTER(IconInfo)]
    user.GetIconInfo.restype = wintypes.BOOL
    if not user.GetIconInfo(icon, ctypes.byref(info)):
        raise ctypes.WinError()
    gdi = ctypes.WinDLL("gdi32")
    gdi.GetBitmapBits.argtypes = [wintypes.HBITMAP, ctypes.c_long, ctypes.c_void_p]
    gdi.GetBitmapBits.restype = ctypes.c_long
    gdi.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    try:
        length = gdi.GetBitmapBits(info.color, 0, None)
        raw = ctypes.create_string_buffer(length)
        if length <= 0 or gdi.GetBitmapBits(info.color, length, raw) != length:
            raise ValueError("Cannot read icon color bitmap")
        return raw.raw
    finally:
        for obj in (info.mask, info.color):
            if obj:
                gdi.DeleteObject(obj)


class IconTests(unittest.TestCase):
    def test_icon_directory_contains_small_and_large_frames(self):
        data = (ASSETS / "app.ico").read_bytes()
        reserved, fmt, count = struct.unpack_from("<HHH", data)
        self.assertEqual((reserved, fmt), (0, 1))
        sizes = set()
        for i in range(count):
            w, h, _, _, _, depth, length, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
            self.assertEqual(w, h)
            self.assertEqual(depth, 32)
            self.assertGreater(length, 0)
            self.assertLessEqual(offset + length, len(data))
            sizes.add(w or 256)
        self.assertTrue({16, 20, 24, 32, 40, 48, 64, 128, 256} <= sizes)

    def test_nonwindows_uses_png_without_shell_calls(self):
        window = Mock()
        with patch.object(sys, "platform", "linux"), patch.object(tk, "PhotoImage") as image:
            self.assertFalse(win_icon.prepare_app_identity())
            self.assertTrue(win_icon.apply_window_icon(window, ASSETS))
            image.assert_called_once_with(master=window, file=str(ASSETS / "logo.png"))
            window.iconphoto.assert_called_once_with(True, image.return_value)
            window.iconbitmap.assert_not_called()

    def test_missing_assets_are_nonfatal(self):
        window = Mock()
        window.iconbitmap.side_effect = tk.TclError("missing ICO")
        with patch.object(sys, "platform", "win32"), patch.object(tk, "PhotoImage", side_effect=tk.TclError("missing PNG")):
            self.assertFalse(win_icon.apply_window_icon(window, ASSETS / "missing"))

    @unittest.skipUnless(sys.platform == "win32", "Windows Shell and Tk integration")
    def test_windows_app_id_and_both_real_window_icons(self):
        self.assertTrue(win_icon.prepare_app_identity())
        shell = ctypes.WinDLL("shell32")
        name = ctypes.c_wchar_p()
        getter = shell.GetCurrentProcessExplicitAppUserModelID
        getter.argtypes = [ctypes.POINTER(ctypes.c_wchar_p)]
        getter.restype = ctypes.c_long
        self.assertEqual(getter(ctypes.byref(name)), 0)
        try:
            self.assertEqual(name.value, win_icon.APP_ID)
        finally:
            free = ctypes.WinDLL("ole32").CoTaskMemFree
            free.argtypes = [ctypes.c_void_p]
            free.restype = None
            free(ctypes.cast(name, ctypes.c_void_p))

        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        self.assertTrue(win_icon.apply_window_icon(root, ASSETS))
        root.update_idletasks()
        user = ctypes.WinDLL("user32")
        user.GetParent.argtypes = [wintypes.HWND]
        user.GetParent.restype = wintypes.HWND
        wrapper = user.GetParent(root.winfo_id())
        user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
        user.SendMessageW.restype = ctypes.c_ssize_t
        small, large = (user.SendMessageW(wrapper, 0x7F, slot, 0) for slot in (0, 1))  # WM_GETICON
        self.assertTrue(small and large)
        self.assertNotEqual(small, large)
        # Compare actual Windows color bitmaps with the shell's rendition of our asset.
        user.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                    ctypes.c_int, ctypes.c_int, wintypes.UINT]
        user.LoadImageW.restype = wintypes.HICON
        user.DestroyIcon.argtypes = [wintypes.HICON]
        for icon in (small, large):
            actual = icon_pixels(user, icon)
            # A square 32bpp project icon. Use the size chosen by Tk at this DPI.
            side = math.isqrt(len(actual) // 4)
            self.assertEqual(side * side * 4, len(actual))
            ref = user.LoadImageW(None, str(ASSETS / "app.ico"), 1, side, side, 0x10)
            self.assertTrue(ref)
            try:
                self.assertEqual(actual, icon_pixels(user, ref))
            finally:
                user.DestroyIcon(ref)


if __name__ == "__main__":
    unittest.main()
