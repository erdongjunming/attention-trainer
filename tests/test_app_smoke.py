import tempfile
import unittest
from pathlib import Path

import theme_manager


class PersistenceSmokeTests(unittest.TestCase):
    def test_dashboard_survives_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "theme.json"
            theme_manager.save_theme_id("dashboard", path)
            self.assertEqual(theme_manager.load_theme_id(path), "dashboard")


if __name__ == "__main__":
    unittest.main()
