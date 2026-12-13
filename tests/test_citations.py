import unittest
import numpy as np
from backend.verification.verifier import EvidenceVerifier

class SameVector:
    def embed(self, texts, batch_size):
        return [np.array([1., 0.]) for _ in texts]

class CitationTests(unittest.TestCase):
    def check_answer(self, text):
        sources={"S1":{"text":"15 days of leave."},"S2":{"text":"18 days of leave."}}
        return EvidenceVerifier(SameVector()).verify(text,sources)["score"]

    def test_correct(self):
        self.assertEqual(self.check_answer("15 days [S1]. 18 days [S2]."),1.)
    def test_invented_number(self):
        self.assertIsNone(self.check_answer("50 days [S1]."))
    def test_swapped(self):
        self.assertIsNone(self.check_answer("18 days [S1]. 15 days [S2]."))
    def test_missing(self):
        self.assertIsNone(self.check_answer("15 days."))
    def test_invalid(self):
        self.assertIsNone(self.check_answer("15 days [S4]."))
    def test_no_evidence(self):
        self.assertIsNone(self.check_answer("Insufficient evidence."))
