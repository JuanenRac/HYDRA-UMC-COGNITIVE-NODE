# =============================================================================
# HYDRA-UMC-COGNITIVE-NODE - tests/test_confirmation_proof_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The refusals of the confirmation proof: malformed, forged, expired or misdirected proofs and unusable key files."""

import os
import tempfile
import unittest
from pathlib import Path

from hydra_umc_cognitive_node.confirmation_proof import (
    MAX_PROOF_VALIDITY_MS,
    load_proof_key,
    proof_identifier,
    sign_proof,
    verify_proof,
)

KEY = b"edge-key-" + b"0123456789abcdef" * 2
T0 = 1_700_000_000_000


def make(**changes):
    values = dict(kind="approval", action_id="act-1", subject_id="robot-1", operator="ana", approved_at_ms=T0, expires_at_ms=T0 + 10_000, approval_id="a" * 32)
    values.update(changes)
    return sign_proof(KEY, **values)


def verify(proof, now=T0 + 500, action="act-1", subject="robot-1"):
    return verify_proof(KEY, proof, expected_action_id=action, expected_subject_id=subject, now_ms=now)


class Identifier(unittest.TestCase):
    def test_a_name_that_fits_is_kept_and_one_that_does_not_is_hashed_to_a_fitting_identifier(self):
        self.assertEqual(proof_identifier("robot-1"), "robot-1")
        hashed = proof_identifier("ana maria@example.com")
        self.assertTrue(hashed.startswith("sha256:"))
        self.assertEqual(len(hashed), 64)
        self.assertEqual(hashed, proof_identifier("ana maria@example.com"))
        self.assertEqual(len(proof_identifier("x" * 65)), 64)

    def test_an_empty_identifier_is_refused(self):
        with self.assertRaises(ValueError):
            proof_identifier("")


class KeyFile(unittest.TestCase):
    def test_a_missing_file_is_a_value_error_that_does_not_name_the_path(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError) as caught:
                load_proof_key(str(Path(folder) / "none.key"))
        self.assertNotIn(folder, str(caught.exception))

    def test_a_short_key_is_refused_and_a_long_one_is_stripped(self):
        with tempfile.TemporaryDirectory() as folder:
            short = Path(folder) / "short.key"
            short.write_bytes(b"x" * 31 + b"\n")
            os.chmod(short, 0o600)
            with self.assertRaises(ValueError) as caught:
                load_proof_key(str(short))
            self.assertNotIn("xxxxx", str(caught.exception))
            good = Path(folder) / "good.key"
            good.write_bytes(b"  " + KEY + b"\r\n")
            os.chmod(good, 0o600)
            self.assertEqual(load_proof_key(str(good)), KEY)

    @unittest.skipUnless(os.name == "posix", "file modes are a POSIX matter")
    def test_a_key_readable_by_others_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "open.key"
            path.write_bytes(KEY)
            os.chmod(path, 0o644)
            with self.assertRaises(ValueError):
                load_proof_key(str(path))


class Verification(unittest.TestCase):
    def test_a_genuine_proof_passes(self):
        self.assertEqual(verify(make()), (True, ""))

    def test_everything_that_is_not_a_proof_is_not_well_formed(self):
        good = make()
        broken = [
            None, "text", 7, [], {},
            {**good, "schema_version": "2.0"},
            {**good, "kind": "root"},
            {**good, "extra": 1},
            {k: v for k, v in good.items() if k != "operator"},
            {**good, "action_id": "has space"},
            {**good, "subject_id": 5},
            {**good, "operator": ""},
            {**good, "approved_at_ms": True},
            {**good, "approved_at_ms": 1.5},
            {**good, "expires_at_ms": -1},
            {**good, "approval_id": "A" * 32},
            {**good, "approval_id": "a" * 31},
            {**good, "approval_id": 3},
            {**good, "signature": "A" * 64},
            {**good, "signature": "a" * 63},
            {**good, "signature": None},
        ]
        for proof in broken:
            with self.subTest(proof=repr(proof)[:60]):
                ok, why = verify(proof)
                self.assertFalse(ok)
                self.assertIn("well formed", why)

    def test_a_changed_field_breaks_the_signature(self):
        good = make()
        for name, value in (("operator", "eve"), ("approved_at_ms", T0 + 1), ("expires_at_ms", T0 + 20_000), ("approval_id", "b" * 32), ("kind", "voice")):
            tampered = {**good, name: value}
            ok, why = verify(tampered)
            self.assertFalse(ok, name)
            self.assertIn("signature", why)

    def test_a_proof_for_another_action_or_subject_is_refused(self):
        self.assertIn("different action", verify(make(), action="act-2")[1])
        self.assertIn("different subject", verify(make(), subject="robot-2")[1])

    def test_the_validity_must_be_positive_and_at_most_an_hour(self):
        self.assertIn("validity", verify(make(expires_at_ms=T0))[1])
        self.assertIn("validity", verify(make(expires_at_ms=T0 - 5))[1])
        self.assertIn("validity", verify(make(expires_at_ms=T0 + MAX_PROOF_VALIDITY_MS + 1), now=T0 + 1)[1])
        self.assertEqual(verify(make(expires_at_ms=T0 + MAX_PROOF_VALIDITY_MS), now=T0 + 1), (True, ""))

    def test_a_proof_given_in_the_future_is_refused_beyond_the_tolerance(self):
        proof = make()
        self.assertEqual(verify(proof, now=T0 - 5_000), (True, ""))
        self.assertIn("future", verify(proof, now=T0 - 5_001)[1])

    def test_an_expired_proof_is_refused_at_the_exact_instant(self):
        proof = make()
        self.assertEqual(verify(proof, now=T0 + 9_999), (True, ""))
        self.assertIn("expired", verify(proof, now=T0 + 10_000)[1])

    def test_a_signed_proof_without_an_identity_cannot_be_accepted(self):
        import hashlib
        import hmac

        from hydra_umc_cognitive_node import confirmation_proof as module

        proof = {"schema_version": "1.0", "kind": "voice", "action_id": "act-1", "subject_id": "robot-1", "operator": "ana",
                 "approved_at_ms": T0, "expires_at_ms": T0 + 1000}
        proof["signature"] = hmac.new(KEY, module._message(proof), hashlib.sha256).hexdigest()
        ok, why = verify(proof)
        self.assertFalse(ok)
        self.assertIn("identity", why)

    def test_signing_refuses_what_would_not_be_well_formed(self):
        with self.assertRaises(ValueError):
            make(operator="has space")
        with self.assertRaises(ValueError):
            make(kind="root")


if __name__ == "__main__":
    unittest.main()
