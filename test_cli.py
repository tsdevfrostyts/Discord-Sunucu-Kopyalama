import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from cli import Terminal, main, safe_text
from test_copier import SOURCE, TARGET, TARGET_ROLE, BOT_ID, OWNER, PermissionAwareMemoryAPI


def bot_api():
    api = PermissionAwareMemoryAPI()
    api.auth_mode = "bot"
    api.user = {"id": BOT_ID, "bot": True}
    api.member_roles = {BOT_ID: [TARGET_ROLE]}
    api.states[TARGET]["guild"]["owner_id"] = OWNER
    next(r for r in api.states[TARGET]["roles"] if r["id"] == TARGET_ROLE).update(permissions="8", position=5)
    return api


class TerminalTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.api = bot_api()
        self.output = []
        self.secret = "synthetic-token-never-network"
        self.created = []

    def terminal(self, commands):
        choices = iter(commands)
        def factory(token, cancel, log, auth_mode):
            self.assertEqual(auth_mode, "bot")
            self.assertEqual(token, self.secret)
            self.api.cancel = cancel
            self.created.append(auth_mode)
            return self.api
        return Terminal(input_fn=lambda prompt: next(choices), secret_fn=lambda prompt: self.secret,
                        output=self.output.append, api_factory=factory, backups=self.root.name)

    def assert_no_token(self):
        self.assertNotIn(self.secret, "\n".join(self.output))

    def test_preview_is_read_only_and_cancelled_confirmation_does_not_write(self):
        term = self.terminal(["1", SOURCE, TARGET, "2", "3", "4", "wrong", "0"])
        self.assertEqual(term.run(), 0)
        self.assertEqual(self.created, ["bot"])
        self.assertFalse(self.api.writes)
        self.assertIn("Onay eşleşmedi", "\n".join(self.output))
        self.assertEqual(list(Path(self.root.name).iterdir()), [])
        self.assertIsNone(term.api)
        self.assert_no_token()

    def test_confirmed_transfer_uses_existing_engine(self):
        term = self.terminal(["1", SOURCE, TARGET, "2", "4", TARGET, "0"])
        self.assertEqual(term.run(), 0)
        self.assertTrue(self.api.writes)
        self.assertTrue(any(c["name"] == "sohbet" for c in self.api.states[TARGET]["channels"]))
        self.assertIn("UYARILI BİTTİ: 1 silme, 0 kanal izni başarısız.", "\n".join(self.output))
        files = list(Path(self.root.name).glob("*.json"))
        self.assertEqual(len(files), 1)
        self.assertNotIn(self.secret, files[0].read_text(encoding="utf-8"))
        self.assert_no_token()

    def test_changed_inputs_invalidate_preview(self):
        term = self.terminal(["1", SOURCE, TARGET, "2", "1", SOURCE, TARGET, "4", "0"])
        self.assertEqual(term.run(), 0)
        self.assertFalse(self.api.writes)
        self.assertIn("önizleme yap", "\n".join(self.output))

    def test_transfer_without_preview_cannot_write(self):
        term = self.terminal(["4", "0"])
        self.assertEqual(term.run(), 0)
        self.assertFalse(self.api.calls)

    def test_same_server_rejected_before_api_factory(self):
        term = self.terminal(["1", SOURCE, SOURCE, "0"])
        self.assertEqual(term.run(), 0)
        self.assertFalse(self.created)
        self.assertFalse(self.api.calls)

    def test_user_account_is_rejected_by_bot_preview(self):
        self.api.user = {"id": BOT_ID, "bot": False}
        term = self.terminal(["1", SOURCE, TARGET, "2", "4", "0"])
        self.assertEqual(term.run(), 0)
        self.assertFalse(self.api.writes)
        self.assertIn("bot token", "\n".join(self.output))

    def test_interrupt_stops_after_partial_execution(self):
        def interrupt(method, path, data):
            raise KeyboardInterrupt()
        self.api.before_write = interrupt
        term = self.terminal(["1", SOURCE, TARGET, "2", "4", TARGET])
        self.assertEqual(term.run(), 130)
        self.assertIsNone(term.api)
        self.assertIn("Durdurma", "\n".join(self.output))

    def test_terminal_sanitizes_untrusted_output_and_secrets(self):
        term = self.terminal([])
        term._secret = self.secret
        term.say("test\x1b[2J " + self.secret)
        self.assert_no_token()
        self.assertNotIn("\x1b", self.output[0])
        self.assertNotIn("\r", safe_text("a\rb"))

    def test_no_network_self_check_and_non_interactive_refusal(self):
        with patch("cli.DiscordAPI", side_effect=AssertionError("must not initialize API")):
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["--self-check"]), 0)
            self.assertEqual(json.loads(out.getvalue())["network"], "not used")
            with patch("sys.stdin.isatty", return_value=False), redirect_stderr(io.StringIO()):
                self.assertEqual(main([]), 2)


if __name__ == "__main__":
    unittest.main()
