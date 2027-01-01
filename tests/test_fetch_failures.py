# -*- coding: utf-8 -*-
"""取り込みの失敗が成功扱いにならないことの確認（通信しない）。"""
import json
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import fetch_rowing
from common import NotFound


def data(races):
    race = {"results": [{"university": "A大学", "time": "6:00"}]}
    return {"events": {"m1x": {"races": [race] * races}}}


@mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "", "GITHUB_STEP_SUMMARY": ""})
class Failures(unittest.TestCase):
    def run_main(self, fetch, before):
        with TemporaryDirectory() as d:
            out = Path(d) / "2025.json"
            if before is not None:
                out.write_text(before, encoding="utf-8")
            with mock.patch.object(fetch_rowing, "DATA_DIR", Path(d)), \
                    mock.patch.object(fetch_rowing, "fetch", fetch), \
                    mock.patch.object(sys, "argv", ["x", "--start", "2025", "--end", "2025", "--force"]):
                code = fetch_rowing.main()
            return code, out.read_text(encoding="utf-8") if out.exists() else None

    def test_fetch_error_keeps_previous_file(self):
        def down(url):
            raise OSError("down")
        before = json.dumps(data(10))
        self.assertEqual(self.run_main(down, before), (1, before))

    def test_missing_pages_keep_previous_file(self):
        def missing(url):
            raise NotFound(url)
        before = json.dumps(data(10))
        self.assertEqual(self.run_main(missing, before), (1, before))
        # 前回が無い年度（未開催）は失敗にしない
        self.assertEqual(self.run_main(missing, None), (0, None))

    def test_shrink_is_reported(self):
        self.assertIsNone(fetch_rowing.shrink_reason(data(10), data(5)))
        self.assertIn("レース", fetch_rowing.shrink_reason(data(10), data(4)))


if __name__ == "__main__":
    unittest.main()
