from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from fbs_brain_api.memory import Mem0Provider


class Mem0ProviderTests(unittest.TestCase):
    def test_delivery_posts_only_curated_checkpoint_content(self) -> None:
        payload = {
            "canonical_checkpoint_id": "checkpoint-1",
            "project_id": "fbs-schlenker",
            "task_id": "task-1",
            "task_title": "Deliver the Brain pilot",
            "summary": "The checkpoint is approved.",
            "blocker": None,
            "next_action": "Run the explicit delivery.",
            "evidence": [{"uri": "must-not-leave-ledger"}],
        }
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"results":[{"id":"memory-1"}]}'
        response.__enter__.return_value = response

        with patch("fbs_brain_api.memory.urlopen", return_value=response) as urlopen:
            receipt = Mem0Provider(api_key="test-key").deliver(payload)

        self.assertEqual("memory-1", receipt)
        request = urlopen.call_args.args[0]
        request_body = request.data.decode("utf-8")
        self.assertIn("The checkpoint is approved.", request_body)
        self.assertNotIn("must-not-leave-ledger", request_body)
        self.assertNotIn("evidence", request_body)


if __name__ == "__main__":
    unittest.main()
