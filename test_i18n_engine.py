"""Offline presentation tests. No connection, credentials or Tk display needed."""
import ast
import itertools
from pathlib import Path
import unittest

from copier import ApiError
from i18n_engine import translate_engine


NAME = "Rol oluşturuldu: Üyeler {id} (321) · 🌙"
PATH = r"D:\Kayıtlar\20261229-080524-111111111111111111.json"
NO_PERMISSION = str(ApiError(403, 50013))

# Render the engine's actual source message templates with synthetic values.
# New dynamic fields fail loudly until deliberately covered (no eval/exec).
_FIELDS = {
    **dict.fromkeys(("role_names", "', '.join(protected_names)", "channel['name']",
                    "item['name']", "role['name']", "original['name']",
                    "channel.get('name', 'isimsiz')"), (NAME,)),
    **dict.fromkeys(("channel['id']", "role['id']", "item['id']", "overwrite['id']"),
                    ("111111111111111111",)),
    **dict.fromkeys(("actor_top_role_position", "roles_to_create", "roles_to_create + 1",
                    "len(retained)", "len(protected_role_ids)", "len(unmanageable_role_ids)",
                    "len(private_channels)", "len(unsupported_roots)", "dependent_count"), ("3",)),
    **dict.fromkeys(("permission_error", "exc"), (NO_PERMISSION,)),
    "channel['type']": ("20",), "path": (PATH,),
    "label": ("Kaynak", "Hedef"), "subject": ("Bot hesabına", "Hesabına"),
}


def render(node):
    if isinstance(node, ast.Constant):
        return [node.value]
    if isinstance(node, ast.IfExp):
        return render(node.body) + render(node.orelse)
    if isinstance(node, ast.FormattedValue):
        if isinstance(node.value, ast.IfExp):
            return render(node.value)
        return _FIELDS[ast.unparse(node.value)]
    if isinstance(node, ast.JoinedStr):
        return ["".join(parts) for parts in itertools.product(*(render(v) for v in node.values))]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return [a + b for a in render(node.left) for b in render(node.right)]
    raise AssertionError(f"Uncovered engine message template: {ast.dump(node)}")


class TestEngineLanguage(unittest.TestCase):
    def test_every_engine_error_warning_and_progress_template(self):
        source = Path(__file__).with_name("copier.py").read_text(encoding="utf-8-sig")
        tree = ast.parse(source)
        sinks = {"CopyError", "Cancelled", "self.log", "warnings.add", "step", "log"}
        examples = set()
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call) or ast.unparse(call.func) not in sinks or not call.args:
                continue
            arg = call.args[0]
            if isinstance(arg, ast.Name) and arg.id == "text":  # step -> log passthrough
                continue
            examples.update(render(arg))
        self.assertGreaterEqual(len(examples), 65)
        for tr in examples:
            with self.subTest(tr=tr):
                en = translate_engine(tr, "en")
                self.assertNotEqual(en, tr)
                self.assertEqual(translate_engine(tr, "tr"), tr)
                self.assertEqual(translate_engine(en, "en"), en)
                for data in (NAME, PATH, "111111111111111111", "HTTP 403 / Discord 50013"):
                    if data in tr:
                        self.assertIn(data, en)
                self.assertNotIn("Discord işlemi reddetti", en)

    def test_http_status_details(self):
        for status, phrase in ((401,"invalid or expired"), (403,"denied"),
                               (404,"not found"), (503,"Partial changes")):
            for code in (None, 50013):
                raw = str(ApiError(status, code))
                en = translate_engine(raw, "en")
                self.assertIn(phrase, en)
                self.assertTrue(en.startswith(raw.split(": ")[0] + ": "))
                self.assertEqual(translate_engine(raw, "tr"), raw)

    def test_rate_limits_keep_wait_scope_and_no_retry_instruction(self):
        for delay, scope, code in itertools.product((None, 0., 228.), (False, True), (None, 1234)):
            raw = str(ApiError(429, code, delay, scope))
            en = translate_engine(raw, "en")
            self.assertIn("Do not retry", en)
            self.assertIn("stopped", en)
            self.assertEqual("global rate limit" in en, scope)
            self.assertEqual("/ Discord 1234" in en, code is not None)
            if delay is not None:
                self.assertIn(f"{delay:.1f} seconds", en)
            else:
                self.assertNotIn("seconds", en)
            self.assertEqual(translate_engine(raw, "tr"), raw)

    def test_privacy_cancel_and_partial_changes(self):
        raw = f"Kanal oluşturuldu ancak @everyone gizlilik izni uygulanamadı: {NAME}. Hedefte kanalı elle gizleyin. {NO_PERMISSION}"
        en = translate_engine(raw, "en")
        self.assertIn("Manually hide this channel", en)
        self.assertIn("@everyone", en)
        self.assertIn(NAME, en)
        self.assertIn("50013", en)
        cancellation = translate_engine("Durduruldu. Tamamlanan değişiklikler geri alınmadı.", "en")
        self.assertIn("not rolled back", cancellation)
        self.assertIn("Nothing was deleted", translate_engine("Yerel yapı yedeği yazılamadı; hedefte hiçbir şey silinmedi.", "en"))

    def test_unknown_detail_and_external_data_are_not_rewritten(self):
        details = ["", "HTTP 403: remote: Kanal silindi: X", "arbitrary 💚 bytes", "Yeni hata"]
        for detail in details:
            self.assertEqual(translate_engine(detail, "en"), detail)
        raw = f"SİLİNEMEDİ | Rol: {NAME} (123): custom · {NAME}"
        self.assertEqual(translate_engine(raw, "en"), f"NOT DELETED | Role: {NAME} (123): custom · {NAME}")
        connection = "Bağlantı kesildi veya zaman aşımı oluştu. Son isteğin sonucu belirsiz olabilir; tekrar önizleyin."
        raw = f"Kanal izni uygulanırken bağlantı/işlem hatası: {NAME} · Rol ID 456. {connection}"
        self.assertIn("last request may have taken effect", translate_engine(raw, "en"))


if __name__ == "__main__":
    unittest.main()
