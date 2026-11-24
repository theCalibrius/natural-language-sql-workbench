"""Exercise the JSON-mode adapter without an SDK installation or a provider request."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "projects"))
from model_io import hosted_reply


class HostedContractTests(unittest.TestCase):
    def test_json_mode_and_empty_completion(self):
        client = Mock()
        module = SimpleNamespace(OpenAI=Mock(return_value=client), APIError=RuntimeError)
        completion = client.chat.completions.create
        completion.return_value.choices = [SimpleNamespace(message=SimpleNamespace(content='{"answer":"demo"}'))]
        with patch.dict(sys.modules, openai=module), patch("os.getenv", side_effect=lambda key: key == "OPENAI_API_KEY"):
            self.assertEqual(hosted_reply("Return JSON", {"question": "demo"}), '{"answer":"demo"}')
            self.assertEqual(completion.call_args.kwargs["response_format"], {"type": "json_object"})
            self.assertEqual(completion.call_args.kwargs["model"], "gpt-4o-mini")
            completion.return_value.choices = []
            with self.assertRaisesRegex(ValueError, "no text"):
                hosted_reply("Return JSON", {})
