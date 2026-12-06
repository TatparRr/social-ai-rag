import io
import os
import urllib.error
import unittest
from unittest.mock import patch

from fastapi import HTTPException

from backend import main


class GeminiTests(unittest.TestCase):
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-test"})
    @patch("backend.main._call_json_api")
    def test_generate_answer_calls_gemini_and_extracts_text(self, call_api):
        call_api.return_value = {
            "steps": [
                {
                    "type": "model_output",
                    "content": [
                        {"type": "text", "text": "Grounded "},
                        {"type": "text", "text": "answer."},
                    ],
                }
            ]
        }

        answer = main._generate_answer("Question?", "[Source 1] PDF page text")

        self.assertEqual(answer, "Grounded answer.")
        args, _ = call_api.call_args
        self.assertEqual(args[0], "https://generativelanguage.googleapis.com/v1beta/interactions")
        self.assertEqual(
            args[1],
            {"x-goog-api-key": "test-key", "Api-Revision": "2026-05-20"},
        )
        self.assertEqual(args[2]["model"], "gemini-test")
        self.assertEqual(args[2]["input"], "Question?")
        self.assertIn("[Source 1] PDF page text", args[2]["system_instruction"])

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True)
    @patch("backend.main._call_json_api")
    def test_generate_answer_uses_current_flash_lite_default(self, call_api):
        call_api.return_value = {
            "steps": [{"type": "model_output", "content": [{"type": "text", "text": "Hi."}]}]
        }

        main._generate_answer("Hi", "")

        self.assertEqual(call_api.call_args.args[2]["model"], "gemini-3.5-flash-lite")

    @patch("backend.main.urllib.request.urlopen")
    def test_provider_http_error_is_short_and_readable(self, urlopen):
        urlopen.side_effect = urllib.error.HTTPError(
            "https://example.test",
            404,
            "Not Found",
            None,
            io.BytesIO(b'{"error":{"message":"Model is unavailable"}}'),
        )

        with self.assertRaises(HTTPException) as raised:
            main._call_json_api("https://example.test", {}, {})

        self.assertEqual(
            raised.exception.detail,
            "Gemini API request failed: Model is unavailable",
        )

    @patch.dict(os.environ, {}, clear=True)
    def test_generate_answer_requires_gemini_key(self):
        with self.assertRaises(HTTPException) as raised:
            main._generate_answer("Question?", "")

        self.assertEqual(raised.exception.status_code, 503)
        self.assertIn("GEMINI_API_KEY", raised.exception.detail)

    @patch.dict(os.environ, {}, clear=True)
    @patch("backend.main._search_web", return_value=[])
    def test_chat_explains_missing_gemini_configuration(self, _search_web):
        response = main.chat(main.ChatRequest(message="Hi"))

        self.assertIn("Gemini isn't configured", response["answer"])
        self.assertIn(".env", response["answer"])

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "SERPAPI_API_KEY": "test-key"})
    @patch("backend.main._generate_answer", return_value="Hello!")
    @patch("backend.main._search_web", side_effect=HTTPException(status_code=502, detail="provider request failed"))
    def test_web_search_failure_does_not_block_gemini_answer(self, _search_web, _generate_answer):
        response = main.chat(main.ChatRequest(message="Hi", search_web=True))

        self.assertEqual(response["answer"], "Hello!")
        self.assertEqual(response["web_results"], [])
        self.assertIn("Web search is unavailable", response["warnings"][0])


if __name__ == "__main__":
    unittest.main()
