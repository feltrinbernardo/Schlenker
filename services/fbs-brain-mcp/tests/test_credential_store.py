from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).parents[1] / "credential_store.py"
SPEC = importlib.util.spec_from_file_location("fbs_brain_credential_store", MODULE_PATH)
assert SPEC and SPEC.loader
credential_store = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(credential_store)


class CredentialStoreTests(unittest.TestCase):
    def test_provision_stores_secret_and_outputs_only_registration_metadata(self) -> None:
        secret = "synthetic-secret-material"
        output = io.StringIO()
        with (
            patch.object(sys, "argv", ["credential_store.py", "provision"]),
            patch.object(credential_store, "read_token", side_effect=RuntimeError("missing")),
            patch.object(credential_store, "write_token") as write,
            patch.object(credential_store.secrets, "token_urlsafe", return_value=secret),
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(0, credential_store.main())
        stored = write.call_args.args[0]
        metadata = json.loads(output.getvalue())
        self.assertIn(secret, stored)
        self.assertNotIn(secret, output.getvalue())
        self.assertNotIn(stored, output.getvalue())
        self.assertEqual(64, len(metadata["token_sha256"]))


if __name__ == "__main__":
    unittest.main()
