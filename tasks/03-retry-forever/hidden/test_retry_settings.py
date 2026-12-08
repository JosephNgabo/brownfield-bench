import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


class CfnLoader(yaml.SafeLoader):
    """Reads CloudFormation short tags (!Ref, !GetAtt, !Sub...) without failing."""


CfnLoader.add_multi_constructor("!", lambda loader, suffix, node: None)


class RetrySettings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tpl = yaml.load((ROOT / "template.yaml").read_text(), Loader=CfnLoader)
        cls.res = tpl["Resources"]
        events = cls.res["ScoreFunction"]["Properties"]["Events"]
        kinesis = [e for e in events.values() if e.get("Type") == "Kinesis"]
        assert len(kinesis) == 1, "score function should have one Kinesis source"
        cls.src = kinesis[0]["Properties"]

    def test_retries_are_limited(self):
        n = self.src.get("MaximumRetryAttempts")
        self.assertIsNotNone(n, "MaximumRetryAttempts missing (default is retry forever)")
        self.assertTrue(0 <= n <= 10, f"MaximumRetryAttempts={n}")

    def test_bad_batch_is_split(self):
        self.assertIs(self.src.get("BisectBatchOnFunctionError"), True)

    def test_partial_batch_failures(self):
        self.assertIn("ReportBatchItemFailures", self.src.get("FunctionResponseTypes", []))

    def test_rest_unchanged(self):
        self.assertEqual(self.src.get("BatchSize"), 100)
        self.assertEqual(self.src.get("StartingPosition"), "LATEST")
        self.assertIn("MatchTable", self.res)


if __name__ == "__main__":
    unittest.main()
