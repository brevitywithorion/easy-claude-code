import io
import runpy
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from examples import l6_advanced as advanced


class CostComparisonDemoTests(unittest.TestCase):
    def test_summary_uses_all_calls_and_comparison_uses_last_call(self):
        output = io.StringIO()
        examples_dir = str(Path(advanced.__file__).resolve().parent)
        with patch.object(sys, "path", [examples_dir, *sys.path]), redirect_stdout(output):
            demo = runpy.run_path(advanced.__file__, run_name="__main__")

        text = output.getvalue().split("═══ Part 3：费用追踪 ═══", 1)[1]
        summary, comparison = text.split("对比不同模型的费用", 1)
        tracker = demo["tracker"]

        self.assertEqual(tracker.call_count, 3)
        self.assertEqual(tracker.total_input_tokens, 5100)
        self.assertEqual(tracker.total_output_tokens, 900)
        # Claude Sonnet: 3 USD per million input tokens and 15 USD per million output tokens.
        calls = [(1200, 300), (1800, 150), (2100, 450)]
        expected = sum(inputs * 3 + outputs * 15 for inputs, outputs in calls) / 1_000_000
        self.assertAlmostEqual(tracker.total_cost_usd(), expected)

        self.assertIn("以上汇总包含全部 3 次模拟调用。", summary)
        self.assertIn("API 调用次数: 3", summary)
        self.assertIn("输入 token:   5,100", summary)
        self.assertIn("输出 token:   900", summary)
        self.assertIn(f"{expected:.6f} USD", summary)

        heading = comparison.splitlines()[0]
        self.assertIn("仅使用第 3 次调用", heading)
        self.assertIn("输入 token 2,100", heading)
        self.assertIn("输出 token 450", heading)

        rows = [line.split() for line in comparison.splitlines()[1:] if line.strip()]
        self.assertEqual([row[0] for row in rows], list(advanced.MODEL_PRICES))
        for model, amount in rows:
            with self.subTest(model=model):
                prices = advanced.MODEL_PRICES[model]
                last_call = calls[-1]
                cost = (last_call[0] * prices["input"] + last_call[1] * prices["output"]) / 1_000_000
                self.assertEqual(amount, "$" + f"{cost:.6f}")
        final = demo["t"]
        self.assertEqual(final.call_count, 1)
        self.assertEqual((final.total_input_tokens, final.total_output_tokens), (2100, 450))
