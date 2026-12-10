import copy
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("daily", Path(__file__).resolve().parents[1]/"tools/check-daily.py")
daily = importlib.util.module_from_spec(spec)
spec.loader.exec_module(daily)

class DailyResearchTests(unittest.TestCase):
    def setUp(self):
        self.batch = {"date":"2026-12-09","target":16,"cards":["new-card"],"shortfall":"Only one distinct, licensed source met the criteria.","sources":[{"url":"https://example.org/workflow","accessedAt":"2026-12-10T00:00:00Z"}]}
        self.cards = {"new-card":{"metadata":{"source":"https://example.org/workflow","collection":"daily-2026-12-09","tags":["approval"],"license":"MIT","licenseFile":"source-license.txt","limitations":"Reference only","executed":False,"capture":{"images":[{"source":"https://example.org/image.png","sha256":"new-hash"}]}}}}

    def test_documented_shortfall_is_valid(self):
        self.assertEqual(daily.validate_batch(self.batch, self.cards, {"old-hash"}), {"old-hash","new-hash"})

    def test_unexplained_shortfall_is_rejected(self):
        self.batch.pop("shortfall")
        with self.assertRaisesRegex(ValueError, "shortfall"):
            daily.validate_batch(self.batch, self.cards, set())

    def test_reused_capture_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate screenshot"):
            daily.validate_batch(self.batch, self.cards, {"new-hash"})

    def test_unresearched_source_is_rejected(self):
        self.cards["new-card"]["metadata"]["source"] = "https://example.org/unread"
        with self.assertRaisesRegex(ValueError, "Missing research source"):
            daily.validate_batch(self.batch, self.cards, set())

    def test_full_batch_is_valid_without_shortfall(self):
        self.batch.pop("shortfall")
        self.batch["cards"] = [f"card-{i}" for i in range(16)]
        cards = {}
        for i, key in enumerate(self.batch["cards"]):
            cards[key] = copy.deepcopy(self.cards["new-card"])
            cards[key]["metadata"]["capture"]["images"][0]["sha256"] = f"capture-{i}"
        self.assertEqual(len(daily.validate_batch(self.batch, cards, set())), 16)

if __name__ == "__main__":
    unittest.main()
