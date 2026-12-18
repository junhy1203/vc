import io
import json
import unittest
from unittest.mock import patch

from counseling import build_messages, fetch_free_models, stream_content


class CounselingTests(unittest.TestCase):
    @patch("counseling.urlopen")
    def test_fetch_free_models_returns_only_unique_free_models(self, mock_urlopen):
        response = io.BytesIO(
            json.dumps(
                {
                    "data": [
                        {"id": "vendor/free-model:free"},
                        {"id": "vendor/paid-model"},
                        {"id": "vendor/free-model:free"},
                        {"name": "invalid"},
                    ]
                }
            ).encode("utf-8")
        )
        mock_urlopen.return_value.__enter__.return_value = response

        self.assertEqual(fetch_free_models(), ["vendor/free-model:free"])

    def test_build_messages_includes_optional_profile_and_history(self):
        messages = build_messages(
            [{"role": "user", "content": "어떤 과목을 선택할까요?"}],
            {"grade": "고등학교 1학년", "interests": "생명과학", "strengths": ""},
        )

        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("고등학교 1학년", messages[1]["content"])
        self.assertEqual(
            messages[-1],
            {"role": "user", "content": "어떤 과목을 선택할까요?"},
        )

    def test_stream_content_skips_empty_chunks(self):
        class Delta:
            def __init__(self, content):
                self.content = content

        class Choice:
            def __init__(self, content):
                self.delta = Delta(content)

        class Chunk:
            def __init__(self, *choices):
                self.choices = choices

        chunks = [Chunk(), Chunk(Choice("안녕")), Chunk(Choice("하세요"))]

        self.assertEqual("".join(stream_content(chunks)), "안녕하세요")


if __name__ == "__main__":
    unittest.main()
