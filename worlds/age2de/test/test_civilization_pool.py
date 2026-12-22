import pathlib
import re
import unittest

WORLD = pathlib.Path(__file__).resolve().parents[1]
CIV_READ = re.compile(r"\bscenario\.civ\b")
CIV_HOMES = {WORLD / "locations" / "Scenarios.py", WORLD / "generation" / "pools" / "CivilizationPool.py"}


class TestTheCivilizationIsReadThroughItsPool(unittest.TestCase):

    def test_no_scenario_civilisation_is_read_outside_the_pool(self):
        reads = [
            f"{path.relative_to(WORLD)}:{number}"
            for path in sorted(WORLD.rglob("*.py"))
            if path not in CIV_HOMES and not {"test", "fuzz", "AoE2ScenarioParser"} & set(path.parts)
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
            if CIV_READ.search(line)
        ]
        self.assertEqual([], reads)
