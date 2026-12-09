"""XS labels each row of a unit line's or tech chain's status text with the member's name, read as
`xsGetString(tooltipId - EXTENDED_TOOLTIP_OFFSET)` (#190). That holds only while every such
member's baked tooltip id is its name string id plus the offset, which these pin."""
import os
import pathlib
import re
import unittest

from ..locations.Techs import Age2TechData
from ..locations.UnitLocations import VILLAGER_LINES
from ..locations.Units import Age2UnitData
from ..locations.connections.GameStrings import (
    EXTENDED_TOOLTIP_OFFSET,
    TECH_NAME_STRINGS,
    UNIT_NAME_STRINGS,
    extended_tooltip_id,
)

AGEIPELAGO = os.environ.get("AGEIPELAGO_PATH")
AP_CONSTANTS = pathlib.Path(AGEIPELAGO or ".", "age 2 files", "resources", "_common", "xs",
                            "AP_Constants.xs")


def chained_techs() -> list[Age2TechData]:
    prerequisites = {tech.prerequisite for tech in Age2TechData if tech.prerequisite is not None}
    return [tech for tech in Age2TechData
            if tech.prerequisite is not None or tech in prerequisites]


def lined_units() -> list[Age2UnitData]:
    return [unit for unit in Age2UnitData
            if unit.line is not None and unit.line not in VILLAGER_LINES]


def xs_constant(name: str) -> int:
    found = re.search(rf"extern const int {name} = (\d+);",
                      AP_CONSTANTS.read_text(encoding="utf-8"))
    assert found is not None, f"{name} is not in {AP_CONSTANTS}"
    return int(found.group(1))


class TestRowNamesComeFromTheTooltipId(unittest.TestCase):
    @unittest.skipUnless(AGEIPELAGO, "AGEIPELAGO_PATH is not set")
    def test_the_xs_offset_matches_the_baked_one(self):
        self.assertEqual(xs_constant("EXTENDED_TOOLTIP_OFFSET"), EXTENDED_TOOLTIP_OFFSET)

    @unittest.skipUnless(AGEIPELAGO, "AGEIPELAGO_PATH is not set")
    def test_the_xs_tier_loop_reaches_every_tier(self):
        self.assertGreaterEqual(xs_constant("MAX_UNIT_TIER"),
                                max(unit.tier for unit in Age2UnitData))

    def test_no_prerequisite_chain_loops_back_on_itself(self):
        for tech in Age2TechData:
            with self.subTest(tech=tech.name):
                seen = set()
                walk = tech
                while walk is not None:
                    self.assertNotIn(walk, seen)
                    seen.add(walk)
                    walk = walk.prerequisite

    def test_every_chained_tech_reads_its_name_back_from_its_tooltip(self):
        techs = chained_techs()
        self.assertIn(Age2TechData.IRON_CASTING, techs)
        for tech in techs:
            with self.subTest(tech=tech.name):
                self.assertEqual(extended_tooltip_id(tech) - EXTENDED_TOOLTIP_OFFSET,
                                 TECH_NAME_STRINGS[tech])

    def test_every_unit_on_a_line_reads_its_name_back_from_its_tooltip(self):
        units = lined_units()
        self.assertIn(Age2UnitData.LONG_SWORDSMAN, units)
        self.assertNotIn(Age2UnitData.VILLAGER_MALE, units)
        for unit in units:
            with self.subTest(unit=unit.name):
                self.assertEqual(extended_tooltip_id(unit) - EXTENDED_TOOLTIP_OFFSET,
                                 UNIT_NAME_STRINGS[unit])
