import time
import tkinter as tk
import unittest
from itertools import combinations
from types import SimpleNamespace
from unittest.mock import patch

import customtkinter as ctk

from app import App, detect_auth_mode
from modern_ui import COLORS
from copier import CopyError, preview
from test_copier import MemoryAPI, SOURCE, TARGET


class ModernUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Exercise production UI states, but prohibit live sessions and writes.
        for name in ("DiscordAPI", "execute"):
            guard = patch(f"app.{name}", side_effect=AssertionError(f"Live {name} in GUI tests"))
            guard.start()
            cls.addClassCleanup(guard.stop)
        cls.app = App(demo=False, auth_mode="bot")
        cls.callback_errors = []
        cls.app.report_callback_exception = lambda _, exc, _tb: cls.callback_errors.append(repr(exc))
        cls.app.update()

    @classmethod
    def tearDownClass(cls):
        cls.app.motion.finish()
        cls.app.destroy()

    def setUp(self):
        self.app.motion.finish()
        self.app.busy = False
        self.app.plan = None
        self.app.demo = False
        self.app.mutating = False
        self.app.cancel.clear()
        self.app.token.set("")
        self.app.source.set("")
        self.app.target.set("")
        if self.app.log_expanded:
            self.app.toggle_log()
        self.app.set_inputs_enabled(True)
        self.app.geometry("736x560")
        self.app.update()

    def tearDown(self):
        self.app.update()
        errors = self.callback_errors[:]
        self.callback_errors.clear()
        self.assertEqual(errors, [], "Unexpected Tk callback exception")

    def preview_fixture(self):
        app = self.app
        app.token.set("synthetic-only")
        app.source.set(SOURCE)
        app.target.set(TARGET)
        app.inspected_inputs = (app.token.get(), SOURCE, TARGET)
        api = MemoryAPI()
        app.events.put(("preview", preview(api, SOURCE, TARGET)))
        app.poll()
        app.update()
        self.assertEqual(api.writes, [])

    @staticmethod
    def bounds(widget):
        x, y = widget.winfo_rootx(), widget.winfo_rooty()
        return x, y, x + widget.winfo_width(), y + widget.winfo_height()

    def assert_controls_fit(self, widgets, viewport):
        left, top, right, bottom = self.bounds(viewport)
        boxes = []
        for label, widget in widgets:
            with self.subTest(control=label):
                self.assertTrue(widget.winfo_viewable())
                x1, y1, x2, y2 = self.bounds(widget)
                self.assertTrue(left <= x1 < x2 <= right and top <= y1 < y2 <= bottom,
                                ((x1, y1, x2, y2), (left, top, right, bottom)))
                boxes.append((label, (x1, y1, x2, y2)))
        for (name, a), (other, b) in combinations(boxes, 2):
            self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3],
                             f"{name} overlaps {other}")

    def test_build_filename_selects_the_correct_authentication_mode(self):
        self.assertEqual(detect_auth_mode(argv=[], executable="Sunucu-Kopyalama_v1.0.6_Kullanıcı.exe"), "user")
        self.assertEqual(detect_auth_mode(argv=[], executable="Sunucu-Kopyalama_v1.0.6_Bot.exe"), "bot")
        self.assertEqual(detect_auth_mode(argv=["app.py", "--bot-mode"], executable="app.py"), "bot")

    def test_only_current_preview_unlocks_copy_and_all_three_edits_relock(self):
        app = self.app
        self.assertFalse(hasattr(app, "confirm_entry"))
        for variable in (app.source, app.target, app.token):
            with self.subTest(variable=str(variable)):
                self.preview_fixture()
                self.assertTrue(app.preview_panel.winfo_viewable())
                self.assertFalse(app.connection_form.winfo_viewable())
                self.assertEqual(app.copy_button.cget("state"), "normal")
                variable.set("changed")
                app.update()
                self.assertIsNone(app.plan)
                self.assertEqual(app.copy_button.cget("state"), "disabled")
                self.assertFalse(app.preview_panel.winfo_viewable())
                self.assertTrue(app.connection_form.winfo_viewable())

    def test_stale_preview_and_unreviewed_input_never_dispatch_copy(self):
        app = self.app
        app.token.set("synthetic-only")
        app.source.set(SOURCE)
        app.target.set(TARGET)
        app.inspected_inputs = (app.token.get(), app.source.get(), app.target.get())
        app.source.set(TARGET)
        app.events.put(("preview", preview(MemoryAPI(), SOURCE, TARGET)))
        app.poll()
        with patch.object(app, "work") as work:
            app.copy()
        work.assert_not_called()
        self.assertIsNone(app.plan)
        self.assertEqual(app.copy_button.cget("state"), "disabled")

    def test_animations_always_run_and_latest_progress_wins(self):
        app = self.app
        app.animate_progress(.2)
        app.animate_progress(.85)
        self.assertIn("progress", app.motion.jobs)
        self.assertFalse(hasattr(app, "reduced_motion"))
        until = time.monotonic() + .3
        while time.monotonic() < until:
            app.update()
            time.sleep(.01)
        self.assertAlmostEqual(app.bar.get(), .85)
        self.assertEqual(app.percent.cget("text"), "%85")

    def test_copy_starts_worker_directly_without_confirmation_dialog(self):
        app = self.app
        app.demo = False
        app.plan = {"target_id": "222222222222222222"}
        with patch("app.messagebox.askyesno", side_effect=AssertionError("No second confirmation")), patch.object(app, "work") as worker:
            app.copy()
        worker.assert_called_once()

    def test_failed_deletion_log_line_is_red_and_normal_line_is_not(self):
        app = self.app
        app.set_text(app.log_view, "")
        app.append_log("SİLİNEMEDİ | Rol: Test (123): HTTP403")
        app.append_log("Kanal oluşturuldu: sohbet")
        self.assertIn("error", app.log_view.tag_names("1.0"))
        self.assertNotIn("error", app.log_view.tag_names("2.0"))
        self.assertEqual(app.log_view.tag_cget("error", "foreground"), "#ff6b7d")

    def test_keyboard_button_activation_respects_disabled_state(self):
        app = self.app
        hits = []
        button = app.button(app, "Keyboard test", lambda: hits.append(True))
        button.place(x=230, y=100)
        app.update()
        tk.Misc.focus_force(button)
        app.update()
        button.event_generate("<Return>")
        app.update()
        self.assertEqual(hits, [True])
        button.configure(state="disabled")
        button.event_generate("<space>")
        app.update()
        self.assertEqual(hits, [True])
        button.destroy()

    def test_keyboard_focus_keeps_transfer_target_accessible_at_minimum_size(self):
        app = self.app
        self.preview_fixture()
        app.geometry("650x510")
        app.update()
        app.content._parent_canvas.yview_moveto(0)
        app.update()
        app.ensure_focus_visible(SimpleNamespace(widget=app.copy_button))
        app.update()
        self.assert_controls_fit([("copy", app.copy_button)], app.content._parent_canvas)

    def test_compact_form_initial_controls_fit_without_overlap_or_scroll(self):
        app = self.app
        for size in ("650x510", "736x560"):
            with self.subTest(size=size):
                app.geometry(size)
                app.update()
                canvas = app.content._parent_canvas
                canvas.yview_moveto(0)
                app.update()
                self.assertFalse(app.preview_panel.winfo_viewable())
                self.assertFalse(app.log_view.winfo_viewable())
                self.assertFalse(app.stop_button.winfo_viewable())
                fields = list(zip(("token", "source", "target"), app.fields))
                self.assertEqual(len(fields), 3)
                self.assert_controls_fit(fields + [("preview", app.preview_button)], canvas)
                self.assert_controls_fit(fields + [("preview", app.preview_button),
                    ("terminal", app.terminal_button), ("backups", app.backup_button),
                    ("log", app.log_toggle), ("status", app.status_label)], app)

    def test_larger_display_scale_keeps_controls_and_review_warning_readable(self):
        app = self.app
        # Approximate a 125% desktop in this one Tk window; do not change OS settings.
        try:
            app.geometry("650x510")
            app.update()
            ctk.set_widget_scaling(1.25)
            ctk.set_window_scaling(1.25)
            # CustomTkinter locks min/max for 1 s during a Windows DPI change.
            # Wait for its WM resize to settle before measuring the logical minimum.
            settled = tk.BooleanVar(master=app, value=False)
            app.after(1100, lambda: settled.set(True))
            app.wait_variable(settled)
            app.geometry("650x510")
            app.update()
            # CTk may re-grid hidden widgets after a DPI change. Test state as
            # displayed, not just flags: otherwise staging panels can overlap.
            for hidden in (app.preview_panel, app.copy_button, app.log_view,
                           app.progress_strip, app.stop_button):
                self.assertFalse(hidden.winfo_viewable(), str(hidden))
            self.assert_controls_fit(
                list(zip(("token", "source", "target"), app.fields)) +
                [("mask", app.token_toggle), ("preview", app.preview_button)], app.content._parent_canvas)
            self.preview_fixture()
            self.assert_controls_fit([("risk", app.warning_label), ("edit", app.edit_button),
                                      ("copy", app.copy_button)], app.content._parent_canvas)
            # Check the reverse path too: a previously approved preview remains
            # the only workspace when the DPI decreases again.
            ctk.set_widget_scaling(1)
            ctk.set_window_scaling(1)
            app.update()
            self.assertTrue(app.preview_panel.winfo_viewable())
            for hidden in (app.connection_form, app.log_view, app.progress_strip, app.stop_button):
                self.assertFalse(hidden.winfo_viewable(), str(hidden))
        finally:
            ctk.set_widget_scaling(1)
            ctk.set_window_scaling(1)
            app.update()

    def test_review_identifies_target_and_risk_before_transfer_edit_returns_to_form(self):
        app = self.app
        self.preview_fixture()
        text = app.summary.get("1.0", "end")
        self.assertIn(SOURCE, text)
        self.assertIn(TARGET, text)
        self.assertIn("sil", (text + app.warning_label.cget("text")).lower())
        self.assertTrue(app.warning_label.winfo_viewable())
        self.assertIn("sil", app.copy_button.cget("text").lower())
        self.assertTrue(app.edit_button.winfo_viewable())
        app.edit_button.invoke()
        app.update()
        self.assertTrue(app.connection_form.winfo_viewable())
        self.assertFalse(app.preview_panel.winfo_viewable())
        self.assertEqual((app.source.get(), app.target.get()), (SOURCE, TARGET))
        self.assertIsNone(app.plan)

    def test_log_drawer_toggles_without_losing_entries(self):
        app = self.app
        self.assertFalse(app.log_expanded)
        app.append_log("Offline QA")
        for expanded in (True, False, True):
            app.log_toggle.invoke()
            app.update()
            self.assertEqual(app.log_expanded, expanded)
            self.assertEqual(bool(app.log_view.winfo_viewable()), expanded)
            self.assertIn("Offline QA", app.log_view.get("1.0", "end"))

    def test_immediate_preview_error_opens_log_without_disclosing_input(self):
        app = self.app
        app.token.set("synthetic-secret-that-must-stay-masked")
        with patch("app.DiscordAPI", side_effect=CopyError("Invalid token")), patch("app.messagebox.showerror"):
            app.inspect()
        app.update()
        self.assertTrue(app.log_view.winfo_viewable())
        self.assertIn("Invalid token", app.log_view.get("1.0", "end"))
        self.assertNotIn(app.token.get(), app.log_view.get("1.0", "end"))
        self.assertFalse(app.busy)
        self.assertIsNone(app.plan)

    def test_preview_worker_locks_fields_without_starting_a_transfer(self):
        app = self.app
        app.token.set("synthetic-preview")
        app.source.set(SOURCE)
        app.target.set(TARGET)
        api = MemoryAPI()
        with patch("app.DiscordAPI", return_value=api), patch("app.threading.Thread") as thread:
            app.inspect()
            thread.return_value.start.assert_called_once()
            self.assertTrue(app.busy)
            self.assertFalse(app.mutating)
            self.assertTrue(all(field.cget("state") == "disabled" for field in app.fields))
            self.assertFalse(app.log_expanded)
            app.copy()
            self.assertEqual(thread.call_count, 1)
            thread.call_args.kwargs["target"]()  # run fake GET-only work synchronously
            self.assertEqual(api.writes, [])
        app.poll()
        app.update()
        self.assertFalse(app.busy)
        self.assertFalse(app.log_expanded)
        self.assertTrue(app.preview_panel.winfo_viewable())
        self.assertEqual(app.copy_button.cget("state"), "normal")

    def test_transfer_auto_reveals_log_and_escape_requests_cooperative_stop(self):
        app = self.app
        self.preview_fixture()
        with patch("app.threading.Thread") as thread:
            app.copy()
            thread.return_value.start.assert_called_once()
        app.update()
        self.assertTrue(app.busy)
        self.assertTrue(app.log_expanded)
        self.assertTrue(app.stop_button.winfo_viewable())
        self.assertEqual(app.copy_button.cget("state"), "disabled")
        self.assertFalse(app.cancel.is_set())
        app.focus_force()
        app.update()
        app.event_generate("<Escape>")
        app.update()
        self.assertTrue(app.cancel.is_set())
        self.assertEqual(app.stop_button.cget("state"), "disabled")
        self.assertTrue(app.busy, "Stop requests cancellation; it must not unlock inputs yet")
        app.events.put(("error", "Durduruldu."))
        with patch("app.messagebox.showerror"):
            app.poll()
        app.update()
        self.assertFalse(app.busy)
        self.assertFalse(app.stop_button.winfo_viewable())
        self.assertIsNone(app.plan)

    def test_token_mask_and_success_preview_survive_secret_clear(self):
        app = self.app
        app.token.set("synthetic-only")
        app.set_text(app.summary, "Result details")
        app.clear_token()
        self.assertEqual(app.token.get(), "")
        self.assertEqual(app.token_entry.cget("show"), "•")
        self.assertIn("Result details", app.summary.get("1.0", "end"))

    def test_error_and_cancellation_preserve_token_and_server_fields(self):
        app = self.app
        for message in ("Geçici hata", "Durduruldu. Tamamlanan değişiklikler geri alınmadı."):
            with self.subTest(message=message):
                app.token.set("synthetic-retained-token")
                app.source.set(SOURCE)
                app.target.set(TARGET)
                original_api = object()
                app.api = original_api
                app.events.put(("error", message))
                with patch("app.messagebox.showerror"):
                    app.poll()
                self.assertEqual(app.token.get(), "synthetic-retained-token")
                self.assertEqual((app.source.get(), app.target.get()), (SOURCE, TARGET))
                self.assertIs(app.api, original_api)
                app.update()
                self.assertTrue(app.log_expanded)
                self.assertTrue(app.log_view.winfo_viewable())
                self.assertIn(message, app.log_view.get("1.0", "end"))
                app.toggle_log()
                self.assertEqual(app.copy_button.cget("state"), "disabled")

    def test_preview_preserves_token_and_server_fields(self):
        app = self.app
        app.token.set("synthetic-preview-token")
        app.source.set(SOURCE)
        app.target.set(TARGET)
        app.inspected_inputs = (app.token.get(), SOURCE, TARGET)
        app.events.put(("preview", preview(MemoryAPI(), SOURCE, TARGET)))
        app.poll()
        self.assertEqual(app.token.get(), "synthetic-preview-token")
        self.assertEqual((app.source.get(), app.target.get()), (SOURCE, TARGET))
        self.assertEqual(app.copy_button.cget("state"), "normal")

    def test_completed_copy_clears_token_including_completion_with_warnings(self):
        app = self.app
        for failures in (0, 1):
            with self.subTest(failures=failures):
                app.token.set("synthetic-completion-token")
                app.events.put(("done", {"backup": "synthetic-backup.json", "deletion_failures": failures,
                                         "remaining_roles": failures, "remaining_channels": 0}))
                app.poll()
                self.assertEqual(app.token.get(), "")
                self.assertIsNone(app.api)
                self.assertEqual(app.token_entry.cget("show"), "•")

    def test_busy_input_lock_and_terminal_launch_without_secrets(self):
        app = self.app
        app.demo = False
        app.busy = False
        app.token.set("synthetic-not-shared")
        app.set_inputs_enabled(False)
        self.assertTrue(all(f.cget("state") == "disabled" for f in app.fields))
        self.assertEqual(app.token_toggle.cget("state"), "disabled")
        self.assertEqual(app.terminal_button.cget("state"), "disabled")
        app.set_inputs_enabled(True)
        self.assertTrue(all(f.cget("state") == "normal" for f in app.fields))
        with patch("app.subprocess.Popen") as launch:
            app.open_terminal()
            launch.assert_called_once()
            self.assertNotIn("synthetic-not-shared", str(launch.call_args))
            self.assertTrue(str(launch.call_args.args[0][-1]).endswith("cli.py"))

    def test_default_source_is_bot(self):
        self.assertEqual(detect_auth_mode(argv=[], executable="app.py"), "bot")

    def test_normal_text_contrast(self):
        def luminance(h):
            values = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            values = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values]
            return sum(a * b for a, b in zip(values, (.2126, .7152, .0722)))
        for fg, bg in (("text", "panel"), ("muted", "panel"), ("text", "primary"), ("text", "primary_hover"), ("text", "danger")):
            a, b = sorted((luminance(COLORS[fg]), luminance(COLORS[bg])))
            self.assertGreaterEqual((b + .05) / (a + .05), 4.5, (fg, bg))

    def test_compact_brand_mark_and_removed_dashboard_filler(self):
        app = self.app
        self.assertEqual((app.logo_image.width(), app.logo_image.height()), (32, 32))
        self.assertTrue(app.logo_label.cget("image"))
        self.assertFalse(app.log_expanded)
        pending = [app]
        texts = []
        while pending:
            widget = pending.pop()
            pending.extend(widget.winfo_children())
            try:
                texts.append(str(widget.cget("text")))
            except (tk.TclError, ValueError):
                pass
        self.assertNotIn("Aktarım merkezi", texts)
        self.assertNotIn("YALNIZCA SUNUCU YAPISI", texts)
        self.assertNotIn("Roller · Kategoriler\nKanallar ve izinler", texts)


if __name__ == "__main__":
    unittest.main()
