import os
import unittest

from snip.core.codex import cli, login
from snip.core.paths import CODEX_HOME


class TestCodexLogin(unittest.TestCase):
    def test_codex_installed(self):
        self.assertIsNotNone(cli.executable())

    def test_isolated_home_without_api_keys(self):
        os.environ["OPENAI_API_KEY"] = "test"
        try:
            env = cli.env()
        finally:
            del os.environ["OPENAI_API_KEY"]
        self.assertEqual(env["CODEX_HOME"], str(CODEX_HOME))
        self.assertNotIn("OPENAI_API_KEY", env)

    def test_config_overrides(self):
        args = cli.overrides()
        self.assertIn('model_reasoning_effort="low"', args)
        self.assertIn("mcp_servers={}", args)
        self.assertIn("project_doc_max_bytes=0", args)

    def test_login_status(self):
        state = login.check()
        self.assertIn(state, (login.AuthState.CHATGPT, login.AuthState.LOGGED_OUT))
        print(f"\nCodex login: {state.name}")


if __name__ == "__main__":
    unittest.main()
