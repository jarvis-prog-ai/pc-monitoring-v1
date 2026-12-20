"""Unit tests for ActivityPulse."""

import os
import tempfile
import unittest
from datetime import datetime

from activity_pulse.reporter import export_report, format_duration, summarize_logs
from activity_pulse.storage import ActivityStorage
from activity_pulse.tracker import categorize_activity


class TestActivityPulse(unittest.TestCase):
    def test_categorize_activity(self):
        cats = {"Coding": ["vscode", "python"], "Browser": ["chrome"]}
        self.assertEqual(categorize_activity("VSCode", "app.py", cats), "Coding")
        self.assertEqual(categorize_activity("Chrome", "GitHub", cats), "Browser")
        self.assertEqual(categorize_activity("Calculator", "Calc", cats, "Other"), "Other")

    def test_format_duration(self):
        self.assertEqual(format_duration(45), "45s")
        self.assertEqual(format_duration(125), "2m 5s")
        self.assertEqual(format_duration(3665), "1h 1m 5s")

    def test_storage_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "test.db")
            reports_dir = os.path.join(tmp, "reports")
            storage = ActivityStorage(db_path)

            now = datetime.now()
            storage.record("VS Code", "main.py", "Coding", 300, False, now)
            storage.record("Idle", "User Inactive", "Idle", 100, True, now)

            rows = storage.fetch_today()
            self.assertEqual(len(rows), 2)

            summary = summarize_logs(rows, label="Test")
            self.assertEqual(summary["active_seconds"], 300)
            self.assertEqual(summary["idle_seconds"], 100)
            self.assertEqual(summary["focus_percentage"], 75.0)

            for fmt in ("html", "md", "json", "csv"):
                out = export_report(summary, rows, reports_dir, fmt=fmt)
                self.assertTrue(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
