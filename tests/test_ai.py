import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend import ai


class ContextChunkingTests(unittest.TestCase):
    def test_split_context_preserves_all_text(self):
        original_limit = ai.MAX_CONTEXT_CHARS_PER_CHUNK
        ai.MAX_CONTEXT_CHARS_PER_CHUNK = 32
        text = "first section " + ("captured page words " * 12) + "last section"
        try:
            chunks = ai._split_context(text)
        finally:
            ai.MAX_CONTEXT_CHARS_PER_CHUNK = original_limit

        self.assertGreater(len(chunks), 1)
        self.assertEqual("".join(chunks), text)

    def test_long_context_is_processed_then_synthesized_with_fallback_key(self):
        calls = []

        class FakeModels:
            def __init__(self, api_key):
                self.api_key = api_key

            async def generate_content(self, *, model, contents, config):
                prompt = "\n".join(
                    part.text
                    for content in contents
                    for part in content.parts
                    if getattr(part, "text", None)
                )
                calls.append((self.api_key, model, prompt, config.max_output_tokens))
                if self.api_key == "primary":
                    raise RuntimeError("primary unavailable")
                if "You are analyzing context part" in prompt:
                    return SimpleNamespace(text="context findings")
                return SimpleNamespace(text="complete answer")

        def fake_client(*, api_key):
            return SimpleNamespace(
                aio=SimpleNamespace(models=FakeModels(api_key))
            )

        page_text = "START_MARKER " + ("page content " * 4_000) + " END_MARKER"
        with patch.dict(os.environ, {
            "GEMINI_API_KEY": "primary",
            "GEMINI_API_KEY_2": "secondary",
            "GEMINI_MODEL": "test-model",
        }):
            with patch.object(ai.genai, "Client", side_effect=fake_client):
                result = asyncio.run(
                    ai.answer(
                        "Summarize this page",
                        {"browser": {"page_text": page_text}}
                    )
                )

        successful_calls = [call for call in calls if call[0] == "secondary"]
        chunk_calls = [
            call for call in successful_calls
            if "You are analyzing context part" in call[2]
        ]
        self.assertGreater(len(chunk_calls), 1)
        self.assertEqual(result, "complete answer")
        self.assertTrue(all(call[1] == "test-model" for call in calls))
        self.assertTrue(any("START_MARKER" in call[2] for call in chunk_calls))
        self.assertTrue(any("END_MARKER" in call[2] for call in chunk_calls))


if __name__ == "__main__":
    unittest.main()
