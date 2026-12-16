import dataclasses
import os
import re
import unittest
from pathlib import Path

from test.general import setup_multiworld

from .. import Age2World
from ..Options import Age2Options, SpiesBehavior, Techsanity
from ..generation import SlotData
from ..items.Items import Age2ItemData

AGEIPELAGO = os.environ.get("AGEIPELAGO_PATH")
XS = Path(AGEIPELAGO or ".", "age 2 files", "resources", "_common", "xs")


class TestTheOption(unittest.TestCase):
    def test_choices_and_default(self):
        self.assertEqual(SpiesBehavior.internal_name, "spies_behavior")
        self.assertEqual(SpiesBehavior.display_name, "Spies Behavior")
        self.assertEqual(SpiesBehavior.option_must_research, 0)
        self.assertEqual(SpiesBehavior.option_instant, 1)
        self.assertEqual(SpiesBehavior.default, SpiesBehavior.option_must_research)
        self.assertEqual(set(SpiesBehavior.options.values()), {0, 1})

    def test_it_sits_directly_after_tech_behavior(self):
        fields = [field.name for field in dataclasses.fields(Age2Options)]
        self.assertEqual(fields[fields.index("tech_behavior") + 1], "spies_behavior")

    def test_it_is_harmless_when_spies_is_not_shuffled(self):
        for techsanity in (Techsanity.option_none, Techsanity.option_units):
            with self.subTest(techsanity=techsanity):
                world = setup_multiworld(
                    Age2World, seed=1,
                    options={"techsanity": techsanity,
                             "spies_behavior": SpiesBehavior.option_instant}).worlds[1]
                self.assertEqual(world.fill_slot_data()["spies_behavior"],
                                 SpiesBehavior.option_instant)


@unittest.skipUnless(AGEIPELAGO, "AGEIPELAGO_PATH is not set")
class TestTheGameReadsIt(unittest.TestCase):
    def source(self, name: str) -> str:
        return (XS / name).read_text(encoding="utf-8")

    def try_apply_effect(self) -> str:
        source = self.source("Techsanity.xs")
        start = source.index("void tryApplyEffect(")
        return source[start:source.index("\n}\n", start)]

    def test_the_stub_declares_the_constant(self):
        self.assertRegex(self.source("SlotData.xs"),
                         r"(?m)^extern const int AP_TS_SPIES = -?\d+;$")

    def test_the_constant_names_the_spies_tech(self):
        declared = re.search(r"extern const int SPIES_TREASON_TECH = (\d+);",
                             self.source("AP_Constants.xs"))
        self.assertIsNotNone(declared, "AP_Constants.xs does not declare SPIES_TREASON_TECH")
        self.assertEqual(int(declared.group(1)), Age2ItemData.TECH_SPIES_TREASON.type.game_id)

    def test_spies_reads_its_own_behavior(self):
        self.assertRegex(self.source("Techsanity.xs"),
                         r'bool isSpies\(vector tech = cInvalidVector\) \{\s*'
                         r'return \(structGetInt\(tech, "id"\) == SPIES_TREASON_TECH\);')
        body = self.try_apply_effect()
        self.assertRegex(body, r'int behavior = AP_TS_BEHAVIOR;\s*'
                               r'if \(isSpies\(tech\)[^)]*\) \{\s*behavior = AP_TS_SPIES;')

    def test_a_seed_without_spies_behavior_follows_tech_behavior(self):
        self.assertEqual(SlotData.DEFAULTS[SlotData.TS_SPIES], -1)
        self.assertRegex(self.try_apply_effect(),
                         r'if \(isSpies\(tech\) && AP_TS_SPIES != -1\) \{\s*'
                         r'behavior = AP_TS_SPIES;')

    def test_the_upgrade_rule_and_startup_carve_out_hold(self):
        body = self.try_apply_effect()
        self.assertRegex(body, r'\(\w+ == BEHAVIOR_MUST_RESEARCH\)\s*'
                               r'\|\| structGetBool\(tech, "isUpgrade"\);')
        self.assertRegex(body, r'if \(atStartup && grantedByVanilla\(tech\)\s*'
                               r'&& structGetBool\(tech, "isUpgrade"\) == false\) \{\s*'
                               r'mustResearch = false;')
