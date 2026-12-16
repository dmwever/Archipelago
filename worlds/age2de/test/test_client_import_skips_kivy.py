import subprocess
import sys
import unittest
from pathlib import Path

ARCHIPELAGO = Path(__file__).parents[3]

PROBE = """
import sys
import worlds.age2de.client.ApClient
assert "kivy" not in sys.modules, "importing the client loaded kivy"
"""


class TestImportingTheClientLeavesKivyAlone(unittest.TestCase):

    def test_kivy_waits_until_the_gui_starts(self):
        done = subprocess.run([sys.executable, "-W", "ignore", "-c", PROBE],
                              cwd=ARCHIPELAGO, capture_output=True, text=True)
        self.assertEqual(0, done.returncode, done.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
