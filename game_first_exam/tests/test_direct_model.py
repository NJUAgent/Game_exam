"""Offline wire-format tests for the Direct agent."""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from agents.common.model import ModelError, predict


class DirectModelTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {
            "DEEPSEEK_API_KEY": "test-ds", "OPENAI_API_KEY": "test-oa",
            "HTTPS_PROXY": "https://proxy.invalid", "OPENAI_BASE_URL": "https://example.invalid",
        }))
        self.connect = self.enterContext(patch("http.client.HTTPSConnection"))
        self.connection = self.connect.return_value
        self.response = self.connection.getresponse.return_value.__enter__.return_value
        self.response.status = 200
        self.result = {
            "model": "server-model-id",
            "choices": [{"message": {"content": "E"}, "finish_reason": "stop"}],
        }

    def call(self, name="deepseek/deepseek-flash", content="Choose a direction"):
        self.response.read.return_value = json.dumps(self.result).encode()
        return predict(name, [{"role": "user", "content": content}], timeout=5.5, max_tokens=16)

    def request(self, host, path, key):
        self.connect.assert_called_once_with(host, timeout=5.5)
        self.connection.request.assert_called_once()
        args, kwargs = self.connection.request.call_args
        self.assertEqual(args, ("POST", path))
        self.assertEqual(kwargs["headers"]["Authorization"], f"Bearer {key}")
        payload = json.loads(kwargs["body"])
        self.assertNotIn("tools", payload)
        self.assertFalse(payload["stream"])
        self.connection.close.assert_called_once()
        return payload

    def test_deepseek_non_thinking(self):
        self.result["usage"] = {"prompt_tokens": 80, "prompt_cache_hit_tokens": 40, "completion_tokens": 1}
        self.assertEqual(self.call(), dict(text="E", model="server-model-id", finish_reason="stop",
                                           input_tokens=80, cache_tokens=40, output_tokens=1))
        payload = self.request("api.deepseek.com", "/chat/completions", "test-ds")
        self.assertEqual(payload["model"], "deepseek-flash")
        self.assertEqual(payload["thinking"], {"type": "disabled"})
        self.assertEqual(payload["max_tokens"], 16)

    def test_openai_picture(self):
        content = [{"type": "text", "text": "Pick one action"},
                   {"type": "image_url", "image_url": {"url": "data:image/png;base64,iVBORw=="}}]
        self.result["usage"] = {"prompt_tokens_details": {"cached_tokens": 0}}
        response = self.call("openai/gpt-4.1-mini", content)
        self.assertEqual(response["cache_tokens"], 0)
        self.assertIsNone(response["input_tokens"])
        self.assertIsNone(response["output_tokens"])
        payload = self.request("api.openai.com", "/v1/chat/completions", "test-oa")
        self.assertEqual(payload["model"], "gpt-4.1-mini")
        self.assertNotIn("thinking", payload)
        self.assertEqual(payload["max_completion_tokens"], 16)
        self.assertEqual(payload["messages"][0]["content"], content)

    def test_bad_config_never_connects(self):
        with self.assertRaisesRegex(ModelError, "unsupported"):
            self.call("https://example.invalid/gpt-4o-mini")
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            with self.assertRaisesRegex(ModelError, "OPENAI_API_KEY"):
                self.call("openai/gpt-4o-mini")
        self.connect.assert_not_called()

    def test_no_redirect_and_no_error_body_in_log(self):
        self.response.status = 307
        self.result = {"error": "test-ds"}
        with self.assertRaisesRegex(ModelError, "^deepseek HTTP 307$"):
            self.call()
        self.response.read.assert_not_called()
        self.connect.assert_called_once()

    def test_network_errors_redacted_and_not_retried(self):
        for exc, message in [(TimeoutError("test-ds"), "timed out"), (OSError("test-ds"), "connection failed")]:
            with self.subTest(exc=type(exc)):
                self.connection.reset_mock()
                self.connection.request.side_effect = exc
                with self.assertRaisesRegex(ModelError, f"^deepseek (request )?{message}$"):
                    self.call()
                self.connection.request.assert_called_once()
                self.connection.close.assert_called_once()

    def test_unusable_response(self):
        self.result["choices"][0]["message"]["tool_calls"] = [{"id": "unexpected"}]
        for value in [self.result, {}, {"choices": []}]:
            self.result = value
            with self.assertRaisesRegex(ModelError, "malformed"):
                self.call()


if __name__ == "__main__":
    unittest.main()
